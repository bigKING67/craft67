"""Task records that travel with the branch: contract, evidence summaries and the latest handoff.

They are committed with the task branch so the next member can continue from a clone.
They reference, but never replace, platform assignment/status or Git review.
"""
import json
import os
import re
import uuid

from . import acceptance, actors, card, example_checks, failure_signals, gates, layout, negative_controls, preservation, records, regression, repair_progress, round_history, sessions, source_review, task_history, unittest_report
from .models import WorkflowError, acceptance_items, canonical, digest, now, read_json, relative_path, task_ref, task_label
from .workspace import code_identity, git, inspect, portable, require_settled, scoped, succeeds

PLACEHOLDER = re.compile(r'^(todo|tbd|tba|wip|fixme|n/?a|none|null|\.{2,}|…+|-+|\?+|待定|待补充|待填写?|无|略|同上)$', re.I)
NEXT_ACTIONS_NOTE = 'advisory backlog; do not execute writes or checks during read-only inspection'
CHECK_FIELDS = ('check', 'cwd', 'status', 'exit_code', 'reason', 'started_at', 'ended_at',
                'duration_seconds', 'output_sha256', 'output_bytes', 'supersedes')
OPTIONAL_CHECK_META_FIELDS = ('layer', 'tier', 'hermetic', 'unittest', 'negative_controls', 'candidate_regression', 'example_result', 'preservation', 'comparison', 'contrast_pairs')
LAYER_ORDER = ('static', 'unit', 'integration', 'e2e', 'runtime', 'eval', 'unspecified')
HIGHER_VERIFICATION_LAYERS = frozenset(('integration', 'e2e', 'runtime', 'eval'))


def key(ref):
    return task_label(ref).replace(':', '-', 1)


def directory(root, ref):
    return layout.directory(root) / 'tasks' / key(ref)


def _safe_task_dir(root, ref):
    wf_dir = layout.directory(root)
    tasks_dir = wf_dir / 'tasks'
    task_dir = tasks_dir / key(ref)
    for ancestor in (wf_dir, tasks_dir, task_dir):
        if ancestor.is_symlink():
            raise WorkflowError('Task metadata path cannot contain a symlink')
    return task_dir


def target(root, ref, *parts):
    """Committable destination under the task directory; no symlinks, not Git-ignored."""
    path = directory(root, ref).joinpath(*parts)
    current = root
    for part in path.relative_to(root).parts:
        current = current / part
        if current.is_symlink():
            raise WorkflowError('Task metadata path cannot contain a symlink')
    if git(root, 'check-ignore', '--no-index', path.relative_to(root).as_posix(), allowed=(0, 1)).strip():
        raise WorkflowError('Task metadata is Git-ignored; it must be committable with the task branch')
    return path


def write(path, value, text=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f'.{path.name}.{uuid.uuid4().hex}.tmp')
    with temporary.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(value if text else json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    os.replace(temporary, path)


def contract_hash(contract, sources, locked=None):
    payload = dict(contract=contract, sources=sources)
    if locked:
        payload['locked'] = locked
    return digest(canonical(payload))


def load(root, ref):
    path = _safe_task_dir(root, ref) / 'task.json'
    if path.is_symlink():
        raise WorkflowError('Task record cannot be a symlink')
    if not path.exists():
        return None
    value = read_json(path)
    records.validate(value, ref, 'TaskRecord')
    try:
        derived = acceptance_items(value.get('contract'))
    except WorkflowError as exc:
        raise WorkflowError(f'Task record {key(ref)} was edited outside prepare; invalid acceptance') from exc
    if (value.get('contract_sha256') != contract_hash(value.get('contract'), value.get('sources'), value.get('locked'))
            or value.get('acceptance') != derived):
        raise WorkflowError(f'Task record {key(ref)} was edited outside prepare; review and rerun prepare --update-contract')
    return value


def require_unchanged(root, ref, expected):
    """The session lock cannot prevent an external Git operation during a platform read."""
    require_settled(root)
    if load(root, ref) != expected:
        raise WorkflowError('Task changed during preparation; resume and review the current task before writing')


def upsert(root, ref, contract, sources, actor, update=False, locked=None, *, existing):
    """Record the contract once; later changes must be explicit and invalidate older evidence."""
    require_unchanged(root, ref, existing)
    collision = False
    try:
        task_history.require_current(root, [(ref, existing)])
    except task_history.RevisionCollision:
        if not update or contract is None:
            raise
        collision = True
    if contract is None and update:
        raise WorkflowError('--update-contract requires --contract')
    if existing and contract is None:
        return existing, 'unchanged'
    sha = contract_hash(contract, sources, locked)
    if existing and existing['contract_sha256'] == sha and not collision:
        return existing, 'unchanged'
    if existing and existing['contract'] is not None and not update:
        raise WorkflowError('Task contract or referenced files changed since the recorded revision; '
                            'review the change and rerun prepare with --update-contract')
    history = list(existing.get('history', [])) if existing else []
    if existing:
        history.append(dict(revision=existing['revision'], contract_sha256=existing['contract_sha256'],
                            superseded_at=now()))
    value = dict(schema_version=2, kind='TaskRecord', task_ref=ref,
                 revision=existing['revision'] + 1 if existing else 1,
                 contract=contract, acceptance=acceptance_items(contract), sources=sources,
                 contract_sha256=sha, recorded_by=actor, recorded_at=now(), history=history,
                 authority='derived from the platform task and repository files; not an owner/status record')
    if locked:
        value['locked'] = locked
    if existing and existing.get('execution'):
        value['execution'] = existing['execution']
    write(target(root, ref, 'task.json'), value)
    return value, 'updated' if existing else 'created'


def stale_sources(root, task):
    stale = []
    for source in (task or {}).get('sources', []):
        path = relative_path(root, source['path'])
        if not path.is_file() or gates.canonical_file_digest(root, source['path'], path) != source['sha256']:
            stale.append(source['path'])
    return stale


def preflight(root, ref):
    target(root, ref, 'evidence', 'probe.json')
    target(root, ref, 'handoff.json')


def save_evidence(root, ref, task, record):
    """Commit-safe summary: hashes and statuses only, no local paths, remotes or output."""
    summary = dict(schema_version=2, kind='VerificationRecord', run_id=record['run_id'],
                   created_at=record['created_at'], task_ref=ref, task_revision=task['revision'],
                   contract_sha256=task['contract_sha256'], policy_sha256=record['policy_sha256'],
                   toolchain=record['toolchain'], actor=record['actor'], provenance=record['provenance'],
                   status=record['status'], drift=record['drift'],
                   code=portable(record['after']) if record.get('after') else None,
                    checks=[dict({name: row.get(name) for name in CHECK_FIELDS},
                                 **{meta: row[meta] for meta in OPTIONAL_CHECK_META_FIELDS if row.get(meta) is not None},
                                 command_sha256=records.command_hash(row['argv'], row.get('cwd', '.')))
                            for row in record['checks']])
    stamp = re.sub(r'\D', '', record['created_at'][:26])
    path = target(root, ref, 'evidence', f'{stamp}-{record["run_id"]}.json')
    if path.exists():
        raise WorkflowError('Evidence destination already exists')
    write(path, summary)
    return path.relative_to(root).as_posix()


def evidence(root, ref):
    folder = _safe_task_dir(root, ref) / 'evidence'
    if folder.is_symlink():
        raise WorkflowError('Evidence directory cannot be a symlink')
    rows = []
    for path in folder.glob('*.json') if folder.is_dir() else ():
        if path.is_symlink():
            raise WorkflowError('Evidence record cannot be a symlink')
        rows.append((path.relative_to(root).as_posix(), records.validate(read_json(path), ref, 'VerificationRecord')))
    # Stable presentation only: wall clocks do not establish observation order.
    return _unique_runs(sorted(rows, key=lambda row: (row[1]['created_at'], row[0])))


def _unique_runs(rows):
    """A copied verification file is still one attempt. Never pick a winner on ID collision."""
    seen, unique = {}, []
    for path, row in rows:
        run_id = row.get('run_id')
        if run_id is None:  # Older records may have no run ID.
            key = ('legacy', digest(canonical(row)))
        elif isinstance(run_id, str) and run_id:
            key = ('run', run_id)
        else:
            raise WorkflowError('Invalid verification run ID')
        if key in seen:
            if canonical(seen[key]) != canonical(row):
                raise WorkflowError('Conflicting evidence for the same verification run ID')
            continue
        seen[key] = row
        unique.append((path, row))
    return unique


def same_context(row, ref, task, code, policy_hash, runtime):
    return (isinstance(row, dict) and row.get('kind') == 'VerificationRecord' and row.get('schema_version') == 2
            and row.get('task_ref') == ref and row.get('contract_sha256') == task['contract_sha256']
            and records.same_revision(row, task)
            and row.get('policy_sha256') == policy_hash and row.get('toolchain') == runtime
            and isinstance(row.get('code'), dict)
            and code_identity(row['code']) == code_identity(code))


def fresh(row, ref, task, code, policy_hash, runtime):
    return same_context(row, ref, task, code, policy_hash, runtime) and not row.get('drift')


def _observation_graph(config, ref, task, rows, code, policy_hash, runtime):
    """Observations per check, addressed by the complete shared record's hash.

    Each actual attempt names the heads it observed before execution. Links are
    check-specific: an unattempted or independently selected check cannot supersede
    another check's result. Legacy records are unordered roots, never rewritten.
    """
    observations = {name: {} for name in config.get('checks', {})}
    for path, row in rows:
        if not same_context(row, ref, task, code, policy_hash, runtime):
            continue
        sha = digest(canonical(row))
        for check in row['checks']:
            if check['check'] not in observations or (check['status'] == 'not_run' and check['started_at'] is None
                                                     and check.get('reason') == 'earlier_check_did_not_complete'):
                continue
            observations[check['check']][sha] = (path, row, check)
    return observations


def _heads(graph):
    observations = {}
    for name, candidates in graph.items():
        superseded = {sha for _, _, check in candidates.values() for sha in check.get('supersedes', [])}
        observations[name] = {sha: value for sha, value in candidates.items() if sha not in superseded}
    return observations


def observations(config, ref, task, rows, code, policy_hash, runtime):
    graph = _observation_graph(config, ref, task, rows, code, policy_hash, runtime)
    return graph, _heads(graph)


def check_observations(config, ref, task, rows, code, policy_hash, runtime):
    return observations(config, ref, task, rows, code, policy_hash, runtime)[1]


def _matches_round(row, ref, task, base, policy_hash, runtime):
    code = row.get('code') or {}
    return (records.same_revision(row, task) and row.get('task_ref') == ref
            and row.get('contract_sha256') == task['contract_sha256'] and row.get('policy_sha256') == policy_hash
            and row.get('toolchain') == runtime and row.get('run_id') and not row.get('drift')
            and code.get('fingerprint_complete') and code.get('tree_sha256') and code.get('base') == base)


def comparison_history(checks, ref, task, rows, code, policy_hash, runtime):
    """Cross-tree forest only for completed comparisons, separate from gate observations."""
    nodes = {name: {} for name, cfg in checks.items() if 'preserve' in cfg}
    if not nodes or not task or not code or not code.get('fingerprint_complete'):
        return {}
    for _, row in rows:
        if not _matches_round(row, ref, task, code['base'], policy_hash, runtime):
            continue
        key = None
        for check in row['checks']:
            name = check['check']
            if (name in nodes and 'comparison' in check and 'changed' in check.get('preservation', {})
                    and records.check_command(check) == records.check_command(checks[name])
                    and preservation.satisfied(checks[name], check)):
                key = key or digest(canonical(row))
                nodes[name][key] = check
    return nodes


def _round_changes(view, config, ref, task, rows, code, policy_hash, runtime, heads):
    if view['stale_locked'] or view['stale_sources'] or view.get('binding_drift'):
        return
    checks = config.get('checks', {})
    history = comparison_history(checks, ref, task, rows, code, policy_hash, runtime)
    current = {k: heads[k] for k in history if view['checks'][k]['status'] == 'passed'
               or view['checks'][k].get('reason') == 'preservation_changed'}
    changes, windows = round_history.analyze(history, current)
    if changes:
        preservation.show_regressions(checks, changes)
        view['behavior_changes'] = changes
        if progress := repair_progress.summarize(checks, windows):
            view['repair_progress'] = progress


def _check_meta(expected):
    meta = {}
    if 'layer' in expected:
        meta['layer'] = expected['layer']
    if 'tier' in expected:
        meta['tier'] = expected['tier']
    if 'hermetic' in expected:
        meta['hermetic'] = expected['hermetic']
    return meta


def _attempt_summary(config, task, rows, code, policy_hash, runtime, live_inputs):
    """Unordered work counts for this revision. Historical attempts never certify current code."""
    counts = {}
    checks = config.get('checks', {})
    commands = {name: records.check_command(c) for name, c in checks.items()}
    for _, row in rows:
        if (row['contract_sha256'] != task['contract_sha256'] or not records.same_revision(row, task)
                or row['policy_sha256'] != policy_hash or row['toolchain'] != runtime):
            continue
        current_tree = bool(row.get('code')) and code_identity(row['code']) == code_identity(code)
        for check in row['checks']:
            name = check['check']
            if name not in checks or check['status'] == 'not_run':
                continue
            command = records.check_command(check)
            if command != commands[name]:
                continue
            count = counts.setdefault(name, dict(attempts=0, failed=0, incomplete=0, current=0))
            count['attempts'] += 1
            if row['drift'] or check['status'] == 'incomplete':
                count['incomplete'] += 1
            else:
                current = (current_tree and regression.matches(checks[name], check, live_inputs.get(name))
                           and preservation.satisfied(checks[name], check))
                count['current'] += int(current)
                count['failed'] += int(check['status'] == 'failed')
    return counts


def _mark_stale(states, ref, task, rows, code, policy_hash, runtime):
    for path, row in rows:
        if not same_context(row, ref, task, code, policy_hash, runtime):
            # Recorded, but for other code, contract, policy or toolchain: rerun, not "never ran".
            for check in row.get('checks', []) if isinstance(row, dict) else ():
                state = states.get(check.get('check'))
                if state and state['status'] == 'missing' and check.get('status') != 'not_run':
                    state.update(status='stale', evidence=path, actor=row.get('actor'))


def _current_inputs(code, checks, heads, task, *, changes=None):
    def collect(name, snapshot):
        spec = checks[name].get('preserve')
        if not spec or len(heads[name]) != 1:
            return
        _, _, row = next(iter(heads[name].values()))
        if row.get('reason') == 'preservation_changed' and regression.matches(checks[name], row, snapshot.receipt):
            scope = (task.get('contract') or {}).get('scope', ())
            changes[name] = source_review.describe(snapshot, spec['paths'], scope)

    observed = {name: checks[name] for name, candidates in heads.items() if candidates}
    return regression.identities(code.get('root'), observed, task, on_snapshot=collect if changes is not None else None)


def _example_issue(option, expected, check, cases):
    if not expected.get('example_adapter') or not example_checks.confirmed_mismatch(check, cases):
        option.update(status='incomplete', reason='example_evidence_inconsistent')
        return
    option.update(status='incomplete', reason='example_output_mismatch')
    if index := check['example_result'].get('first_mismatch'):
        option['example_index'] = index


def _consensus(options, meta):
    if len({(option['status'], option.get('reason')) for option in options}) > 1:
        return dict(status='incomplete', evidence=None, actor=None, reason='evidence_order_unresolved',
                    evidence_candidates=sorted(option['evidence'] for option in options), **meta)
    # A shared status need not imply agreement on the exit code or output line.
    result = options[0]
    for field in ('exit_code', 'example_index', 'preservation'):
        if any(option.get(field) != result.get(field) for option in options):
            result.pop(field, None)
    return result


def check_states(config, ref, task, rows, code, policy_hash, runtime, *, heads=None, live_inputs=None):
    """Observed successors win; incomparable conflicting results cannot certify completion."""
    checks_cfg = config.get('checks', {})
    states = {
        name: dict(status='missing', evidence=None, actor=None, **_check_meta(cfg))
        for name, cfg in checks_cfg.items()
    }
    _mark_stale(states, ref, task, rows, code, policy_hash, runtime)
    if heads is None:
        heads = check_observations(config, ref, task, rows, code, policy_hash, runtime)
    if live_inputs is None:
        live_inputs = _current_inputs(code, checks_cfg, heads, task)
    examples = example_checks.bindings(task)
    for name, candidates in heads.items():
        options = []
        expected = checks_cfg[name]
        meta = _check_meta(expected)
        command = records.check_command(expected)
        for path, row, check in candidates.values():
            matches = records.check_command(check) == command
            same_inputs = regression.matches(expected, check, live_inputs.get(name))
            bound = preservation.satisfied(expected, check)
            passed = (matches and same_inputs and bound and check.get('status') == 'passed' and check.get('exit_code') == 0
                      and example_checks.satisfied(expected, check, examples.get(name))
                      and unittest_report.satisfied(expected, check)
                      and negative_controls.satisfied(expected, check))
            option = dict(status='incomplete' if row.get('drift') else 'passed' if passed
                          else check['status'] if check['status'] in ('failed', 'not_run')
                          else 'incomplete', evidence=path, actor=row.get('actor'), **meta)
            if not matches:
                option.update(status='incomplete', reason='command_changed')
            elif not same_inputs:
                option.update(status='incomplete', reason='regression_inputs_changed')
            elif not bound:
                option.update(status='incomplete', reason='preservation_evidence_inconsistent')
            elif 'preserve' in expected and check.get('reason') == 'preservation_changed' and not row.get('drift'):
                option.update(reason='preservation_changed', preservation=preservation.summary(check))
            elif check.get('reason') == 'example_output_mismatch' and not row.get('drift'):
                _example_issue(option, expected, check, examples.get(name))
            elif option['status'] == 'failed':
                option['exit_code'] = check['exit_code']
            if isinstance(check.get('duration_seconds'), (int, float)) and not isinstance(check.get('duration_seconds'), bool):
                option['duration_seconds'] = round(float(check['duration_seconds']), 3)
            options.append(option)
        if options:
            states[name] = _consensus(options, meta)
    return states


def proof_summary(config, states):
    """Structured layer/tier/hermeticity overview for Proof-First resume and handoff."""
    checks_cfg = config.get('checks', {})
    by_layer = {}
    non_hermetic = []
    fast_checks = []
    total_duration = 0.0
    has_duration = False
    passed_declared_layers = set()

    for name, state in states.items():
        cfg = checks_cfg.get(name, {})
        layer = cfg.get('layer') or 'unspecified'
        bucket = by_layer.setdefault(layer, dict(total=0, passed=0, checks=[]))
        bucket['total'] += 1
        bucket['checks'].append(name)
        if state.get('status') == 'passed':
            bucket['passed'] += 1
            if layer != 'unspecified':
                passed_declared_layers.add(layer)
        if cfg.get('hermetic') is False:
            non_hermetic.append(name)
        if cfg.get('tier') == 'fast':
            fast_checks.append(name)
        dur = state.get('duration_seconds')
        if isinstance(dur, (int, float)) and not isinstance(dur, bool):
            total_duration += float(dur)
            has_duration = True

    ordered_layers = {layer: by_layer[layer] for layer in LAYER_ORDER if layer in by_layer}
    passed_layers = [layer for layer, info in ordered_layers.items() if info['passed'] > 0]
    incomplete_layers = [layer for layer, info in ordered_layers.items() if info['passed'] < info['total']]
    unit_only_warning = (
        bool(passed_declared_layers)
        and passed_declared_layers.issubset({'static', 'unit'})
        and not (passed_declared_layers & HIGHER_VERIFICATION_LAYERS)
    )
    return dict(
        layers=ordered_layers,
        passed_layers=passed_layers,
        incomplete_layers=incomplete_layers,
        fast_checks=fast_checks,
        non_hermetic_checks=non_hermetic,
        unit_only_warning=unit_only_warning,
        total_duration_seconds=round(total_duration, 3) if has_duration else None,
    )


def acceptance_states(task, states):
    result = []
    for item in task.get('acceptance', []):
        if not item['checks']:
            status = 'needs_review'
        elif any(name not in states for name in item['checks']):
            status = 'unknown_check'
        elif all(states[name]['status'] == 'passed' for name in item['checks']):
            status = 'verified'
        elif any(states[name]['status'] in ('failed', 'incomplete') for name in item['checks']):
            status = 'failed'
        else:
            status = 'pending'
        result.append(dict(item, status=status))
    return result


def latest_handoff(root, ref):
    path = _safe_task_dir(root, ref) / 'handoff.json'
    if path.is_symlink():
        raise WorkflowError('Handoff record cannot be a symlink')
    return records.validate(read_json(path), ref, 'Handoff') if path.exists() else None


def touched(root, code):
    """Task directories changed on this branch since it left the integration base."""
    names = set()
    if code.get('merge_base'):
        raw = git(root, 'diff', '--no-renames', '--name-only', '-z', code['merge_base'], 'HEAD', '--', *layout.TASK_PATHS)
        names.update(os.fsdecode(path) for path in raw.split(b'\0') if path)
    names.update(code.get('task_metadata_changes', []))
    return sorted({name[len(prefix) + 1:].split('/', 1)[0]
                   for name in names for prefix in layout.TASK_PATHS if name.startswith(prefix + '/')})


def current(root, config, explicit=None, bound=None, code=None, session=None):
    """Explicit task → local binding → the single task directory this branch changed."""
    if bound:
        code = code or inspect(root, config['integration']['base_ref'])
        ref = bound.get('task_ref')
        if ref != task_ref(config, task_label(ref)):
            raise WorkflowError('Task belongs to another configured instance/repository; prepare with --rebind')
        if ('branch' not in bound or bound['branch'] != code['branch']
                or not (directory(root, ref) / 'task.json').is_file()):
            raise WorkflowError('Task binding conflicts with this branch; review the current task and run prepare --rebind')
    if explicit:
        return task_ref(config, explicit), 'explicit', []
    if bound:
        return bound.get('task_ref'), 'binding', []
    if sessions.selected(session):
        return None, 'session_unbound', []
    code = code or inspect(root, config['integration']['base_ref'])
    candidates = touched(root, code)
    if len(candidates) == 1:
        match = re.fullmatch(r'(issue|pr)-([1-9][0-9]*)|(local)-([a-z0-9][a-z0-9_-]{0,63})', candidates[0])
        if match:
            return task_ref(config, candidates[0].replace('-', ':', 1)), 'branch_changes', candidates
    return None, 'unresolved', candidates


def binding_changed(bound, task):
    if not bound or not task or bound.get('task_ref') != task['task_ref']:
        return False
    return (not records.same_revision(bound, task)
            or bound.get('contract_sha256', task['contract_sha256']) != task['contract_sha256'])


def require_current_binding(bound, task):
    if binding_changed(bound, task):
        raise WorkflowError('Task contract revision changed; review resume and explicitly adopt the current contract')


def _refresh_actions(task, session):
    label = task_label(task['task_ref'])
    state = (task.get('execution') or {}).get('state')
    if not state:
        return ['review_changed_contract', f'prepare --task {label} --offline']
    if state in ('completed', 'archived'):
        return ['review_changed_contract', 'task finish']
    sid = sessions.selected(session) or '<session-id>'
    return ['review_changed_contract', f'task start --session {sid} --task {label}']


def placeholder(text):
    core = text.strip().strip('。.;；:：')
    return not core or bool(PLACEHOLDER.fullmatch(core))


def commit_hint(root, ref):
    folder = directory(root, ref).relative_to(root).as_posix()
    return f'git add -- {folder} && git commit -m "wc: update {key(ref)}" -- {folder}'


def _resume_no_task(resolved_by, candidates, member, member_actions, session):
    if sessions.selected(session):
        return dict(status='no_task', resolved_by=resolved_by, candidates=[], member=member,
                    session=sessions.selected(session),
                    next_actions=member_actions + ['task list', 'resume --task <existing-task>',
                                                   'task start --task <reviewed-task> when resumption is authorized'],
                    next_actions_note=NEXT_ACTIONS_NOTE)
    hint = ('prepare --task local:<slug>|issue:<N>|pr:<N> [--contract <path>]'
            if not candidates else 'resume --task <one of the candidates>')
    return dict(status='no_task', resolved_by=resolved_by, candidates=candidates, member=member,
                next_actions=member_actions + [hint], next_actions_note=NEXT_ACTIONS_NOTE)


def _commits_since_handoff(root, handoff):
    code_obj = (handoff or {}).get('code')
    start = code_obj.get('head') if isinstance(code_obj, dict) else None
    if isinstance(start, str) and re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', start):
        if succeeds(root, 'merge-base', '--is-ancestor', '--end-of-options', start, 'HEAD'):
            return git(root, 'log', '--format=%h %an: %s', '-n', '20', f'{start}..HEAD').decode(
                'utf-8', errors='replace').splitlines()
    return []


def _collect_resume_actions(root, ref, code, stale, gate_actions, states, criteria, repeated):
    actions = []
    if not code['base_is_ancestor']:
        actions.append('integrate_latest_base')
    if stale:
        actions.append('review_contract_change_then_prepare_--update-contract')
    actions.extend(gate_actions)
    if code['staged_outside_scope']:
        actions.append('review_staged_files_outside_scope_before_commit')
    if repeated:
        actions.append('diagnose_same_failure_before_retry: ' + ', '.join(sorted(repeated)))
    unbound = sorted(name for name, row in states.items() if row.get('reason') == 'example_binding_required')
    if unbound:
        actions.append('review_example_bindings_then_prepare_--update-contract: ' + ', '.join(unbound))
    rerun = sorted(name for name, row in states.items() if row['status'] != 'passed' and name not in repeated
                   and name not in unbound and row.get('reason') != 'example_sources_changed')
    if rerun:
        actions.append('verify: ' + ', '.join(rerun))
    actions += [f'review {row["id"]}: {row["text"]}' for row in criteria if row['status'] == 'needs_review']
    if code['dirty']:
        actions.append('commit_code_changes_with_pathspec')
    own = directory(root, ref).relative_to(root).as_posix() + '/'
    if any(path.startswith(own) for path in code['task_metadata_changes']):
        actions.append('commit_task_metadata: ' + commit_hint(root, ref))
    if any(not path.startswith(own) for path in code['task_metadata_changes']):
        actions.append('review_other_task_metadata_before_commit')
    if not actions:
        actions.append('handoff --draft --done ... --next ...')
    return actions


def _handoff_view(config, handoff, task, code, states, stale, gate_view):
    if not handoff:
        return None
    reasons = gates.handoff_drift(config, task, handoff, code, states)
    if stale or gate_view['stale_locked']:
        reasons.append('contract_input_changed')
    if gate_view['stale_proofs']:
        reasons.append('proof_changed')
    result = {name: handoff.get(name) for name in (
        'created_at', 'readiness', 'done', 'remaining', 'next_steps', 'blockers', 'unknowns')}
    if handoff.get('guardrails_added'):
        result['guardrails_added'] = handoff['guardrails_added']
    return dict(result, freshness='stale' if reasons else 'current', stale_reasons=reasons)


def _bounds(task):
    contract = task.get('contract') or {}
    return dict(scope=contract.get('scope', []), non_goals=contract.get('non_goals', []),
                locked_paths=contract.get('locked_paths', []), sources=[row['path'] for row in task['sources']],
                **{key: contract[key] for key in ('risk', 'complexity') if key in contract})


def _interrupted(snapshot):
    conflicts = snapshot['conflicts']
    actions = []
    if any(conflicts.values()):
        actions.append('resolve_git_conflicts_before_verification')
    if snapshot['git_operation']:
        actions.append('finish_git_operation_before_verification')
    return dict(status='blocked', git_operation=snapshot['git_operation'], conflicts=conflicts,
                next_actions=actions, next_actions_note=NEXT_ACTIONS_NOTE, merge_authorized=False)


def _brief_handoff(last, criteria):
    if not last:
        return None
    result = {k: v for k, v in last.items() if k not in ('created_at', 'done')}
    if last['freshness'] != 'current':
        return result
    # Only shorten the exact suffix appended by handoff.draft. Earlier items are user notes.
    opened = [row for row in criteria if row['status'] not in ('verified', 'locally_reviewed')]
    labels = [f'{row["id"]} ({row["status"]})' for row in opened]
    suffix = [f'{label}: {row["text"]}' for label, row in zip(labels, opened)]
    if suffix and last['remaining'][-len(suffix):] == suffix:
        result['remaining'] = last['remaining'][:-len(suffix)] + labels
    return result


def _brief(view):
    """Preserve actionable state, not actors, commit subjects, or duplicated evidence detail."""
    result = {key: view[key] for key in (
        'status', 'resolved_by', 'session', 'goal', 'integrator', 'revision', 'acceptance', 'stale_sources',
        'stale_locked', 'stale_proofs', 'blocked_by', 'scope_overlaps', 'protected_changes',
        'next_actions', 'next_actions_note', 'bounds', 'branch_outside_scope')}
    label = task_label(view['task_ref'])
    result.update(task=label, detail='resume --task ' + label, merge_authorized=False)
    if 'binding_drift' in view:
        result['binding_drift'] = view['binding_drift']
    result['checks'] = {name: {k: row[k] for k in ('status', 'reason', 'exit_code', 'example_index', 'preservation') if k in row}
                        for name, row in view['checks'].items()}
    history = {name: row for name, row in view['verification_attempts'].items()
               if row['failed'] or row['incomplete'] or row['attempts'] > 1}
    if history:
        result['verification_attempts'] = history
    if 'repeated_failures' in view:
        result['repeated_failures'] = view['repeated_failures']
    for key in ('failure_guidance', 'repair_focus', 'behavior_changes', 'repair_progress', 'compare_with_history'):
        if key in view:
            result[key] = view[key]
    if 'evidence_causes' in view:
        result['evidence_causes'] = view['evidence_causes']
    result['execution'] = {key: value for key, value in view['execution'].items()
                           if key in ('state', 'completion', 'completion_problems', 'parent', 'children')}
    result['code'] = {key: value for key, value in view['code'].items()
                      if key not in ('tree_sha256', 'base', 'base_ref')}
    result['proof_warnings'] = {key: view['proof_summary'][key] for key in ('unit_only_warning', 'non_hermetic_checks')
                                if view['proof_summary'].get(key)}
    gaps = view['acceptance_coverage']['gaps']
    if gaps:
        result['proof_warnings']['independent_gaps'] = gaps
    result['last_handoff'] = _brief_handoff(view['last_handoff'], view['acceptance'])
    return result


def _focus(brief):
    """Elide optional empty sections, never false, zero, or unknown check state."""
    result = brief.copy()
    for key in ('integrator', 'session', 'stale_sources', 'stale_locked', 'stale_proofs', 'blocked_by',
                'scope_overlaps', 'protected_changes', 'branch_outside_scope', 'proof_warnings', 'last_handoff'):
        if result[key] in (None, '', [], {}):
            del result[key]
    for key in ('execution', 'code', 'last_handoff'):
        if key in result:
            result[key] = {k: v for k, v in result[key].items() if v not in (None, [], {})}
    last = result.get('last_handoff')
    if last and last['freshness'] == 'stale':
        # Superseded directions remain available in detail, never in the active plan.
        last.pop('remaining', None)
        last.pop('next_steps', None)
        last['instructions_omitted'] = True
    return result


def _resume_criteria(task, states, execution):
    """Local review applies only while completion is current. It never replaces a check."""
    criteria = acceptance_states(task, states)
    if execution['completion'] == 'current':
        reviewed = set(execution['reviewed_acceptance'])
        for row in criteria:
            if row['status'] == 'needs_review' and row['id'] in reviewed:
                row['status'] = 'locally_reviewed'
    return criteria


def _card_snapshot(result, task, code, policy_hash, runtime, handoff, rows):
    """Bind even changes hidden by the reading view, such as two dirty edits on the same path."""
    if not code['fingerprint_complete'] or not code['tree_sha256'] or card.drifted(result):
        return None
    # The worktree digest deliberately masks staged content. Bind the raw index
    # delta against this HEAD too, even for a second edit of an already dirty file.
    index = None
    if code['staged'] or code['task_metadata_changes']:
        index = digest(git(code['root'], 'diff-index', '--cached', '--raw', '--no-abbrev', '--no-renames',
                           '--ignore-submodules=none', '-z', code['head'], '--'))
    return digest(canonical(dict(snapshot=code, index=index, task=task,
                                 policy=policy_hash, runtime=runtime, handoff=handoff,
                                 observations=[digest(canonical(row)) for _, row in rows], view=result)))


def _collision_view(root, config, bound, exc):
    actions = ['review_conflicting_contracts']
    if exc.reopen:
        actions.append('task reopen --task ' + exc.task)
    update = f'prepare --task {exc.task} --contract <path> --update-contract'
    # The graph can be blocked by a task other than the one requested by resume.
    ref = task_ref(config, exc.task)
    if bound and (bound['task_ref'] != ref or binding_changed(bound, load(root, ref))):
        update += ' --rebind'
    actions.append(update)
    return dict(status='blocked', reason='task_revision_collision', task=exc.task,
                revision=exc.current, next_actions=actions, next_actions_note=NEXT_ACTIONS_NOTE,
                merge_authorized=False)


def _mark_unavailable_examples(config, task, states, stale):
    bindings = example_checks.bindings(task)
    for name, check in config.get('checks', {}).items():
        if not (name in bindings or check.get('example_adapter')):
            continue
        if name not in bindings or not check.get('example_adapter'):
            states[name] = dict(status='incomplete', reason='example_binding_required', **_check_meta(check))
        elif stale:
            states[name] = dict(status='stale', reason='example_sources_changed', **_check_meta(check))


def _diagnose_failures(view, config, actionable, repeated, binding_drift, changes):
    if repeated:
        view['repeated_failures'] = repeated
    guidance = failure_signals.current_guidance(config, actionable)
    if guidance:
        for name, signal in repeated.items():
            if signal['reason'] == 'same_example_mismatch' and guidance.get(name) == 'compare_public_example_outputs':
                guidance[name] = 'isolate_example_and_recheck_previous_behavior'
            if signal['reason'] == 'same_preservation_difference' and guidance.get(name) == 'review_preservation_difference':
                guidance[name] = 'isolate_changed_input_and_confirm_preservation_scope'
        view['failure_guidance'] = guidance
        if not (view['stale_sources'] or view['stale_locked'] or binding_drift):
            preservation.show_examples(config, view['checks'], actionable)
            if hint := source_review.common(view['checks'], actionable, changes):
                view['compare_with_history'] = hint
            focus = failure_signals.repair_focus(view['acceptance'], view['checks'], guidance)
            if focus:
                view['repair_focus'] = focus


def resume(root, config, policy_hash, runtime, bound, explicit=None, session=None, *,
           brief=False, focus=False, track_context=False, track_card=False):
    """Read-only start-of-session view of where the task stands."""
    member = actors.member_name(root)
    member_actions = []
    if member['status'] != 'available':
        member['message'] = actors.MEMBER_NAME_PROMPT
        member_actions.append('configure_member_name')
    # Branch selection and evidence evaluation must describe the same inspection.
    snapshot = inspect(root, config['integration']['base_ref'])
    # Never parse conflicted task records or give commit advice during a pending merge.
    if snapshot['git_operation'] or any(snapshot['conflicts'].values()):
        return _interrupted(snapshot)
    ref, resolved_by, candidates = current(root, config, explicit, bound, code=snapshot, session=session)
    if not ref:
        return _resume_no_task(resolved_by, candidates, member, member_actions, session)
    task = load(root, ref)
    if not task:
        return dict(status='no_task_record', task_ref=ref, resolved_by=resolved_by, member=member,
                    next_actions=member_actions + [f'prepare --task {task_label(ref)} --contract <path>'],
                    next_actions_note=NEXT_ACTIONS_NOTE)
    from . import lifecycle
    try:
        tree = lifecycle.graph(root, config)
    except task_history.ShallowHistory:
        return dict(status='blocked', reason='shallow_task_history', task=task_label(ref),
                    next_actions=['review_task_in_full_clone'], next_actions_note=NEXT_ACTIONS_NOTE,
                    merge_authorized=False)
    except task_history.RevisionCollision as exc:
        return _collision_view(root, config, bound, exc)
    except task_history.RevisionRollback as exc:
        return dict(status='blocked', reason='task_revision_rollback', task=exc.task,
                    revision=exc.current, highest_committed_revision=exc.highest,
                    next_actions=['review_task_history_and_restore_latest_revision'],
                    next_actions_note=NEXT_ACTIONS_NOTE, merge_authorized=False)
    scope = (task.get('contract') or {}).get('scope', ())
    code = scoped(snapshot, scope)
    rows = evidence(root, ref)
    graph, heads = observations(config, ref, task, rows, code, policy_hash, runtime)
    changes = {}
    live_inputs = _current_inputs(code, config.get('checks', {}), heads, task, changes=changes)
    states = check_states(config, ref, task, rows, code, policy_hash, runtime, heads=heads, live_inputs=live_inputs)
    handoff = latest_handoff(root, ref)
    stale = stale_sources(root, task)
    gate_view, gate_actions = gates.resume_gate_projection(
        root, config, task, code, scope, bound=bound, session=session,
        tree=tree, policy_hash=policy_hash, runtime=runtime, handoff=handoff,
    )
    _mark_unavailable_examples(config, task, states, stale or gate_view['stale_locked'])
    ignore = {'regression_inputs_changed', 'evidence_order_unresolved', 'example_evidence_inconsistent',
              'preservation_evidence_inconsistent', 'example_binding_required', 'example_sources_changed'}
    actionable = {name: candidates for name, candidates in heads.items() if states[name].get('reason') not in ignore}
    repeated = failure_signals.repeated_failures(config, graph, actionable)
    gate_view['stale_proofs'] = gates.stale_proofs(root, task, handoff)
    if gate_view['stale_proofs']:
        gate_actions.append('review_changed_proof_or_review_artifacts')
    last = _handoff_view(config, handoff, task, code, states, stale, gate_view)
    if last and last['freshness'] == 'stale':
        gate_actions.append('review_stale_handoff_before_reuse')
    execution = lifecycle.view(root, config, policy_hash, runtime, task, code, tree)
    criteria = _resume_criteria(task, states, execution)
    actions = _collect_resume_actions(root, ref, code, stale, gate_actions, states, criteria, repeated)
    view = dict(status='ok', task_ref=ref, resolved_by=resolved_by, revision=task['revision'], execution=execution,
                session=sessions.selected(session), bounds=_bounds(task),
                goal=(task.get('contract') or {}).get('goal'), integrator=(task.get('contract') or {}).get('integrator'),
                acceptance=criteria, checks=states, proof_summary=proof_summary(config, states), stale_sources=stale,
                acceptance_coverage=acceptance.coverage(config, task, criteria, gate_view['stale_locked']),
                verification_attempts=_attempt_summary(config, task, rows, code, policy_hash, runtime, live_inputs),
                **gate_view,
                code=dict(portable(code), staged_outside_scope=code['staged_outside_scope'],
                          outside_scope=code['outside_scope'], task_metadata_changes=code['task_metadata_changes']),
                last_handoff=last, member=member, next_actions=member_actions + actions,
                next_actions_note=NEXT_ACTIONS_NOTE)
    _diagnose_failures(view, config, actionable, repeated, binding_changed(bound, task), changes)
    causes = failure_signals.evidence_causes(config, ref, task, rows, code, policy_hash, runtime, heads, states)
    if causes:
        view['evidence_causes'] = causes
    if binding_changed(bound, task):
        view['binding_drift'] = dict(previous_revision=bound.get('task_revision'), current_revision=task['revision'])
        view['next_actions'] = member_actions + _refresh_actions(task, session)
    _round_changes(view, config, ref, task, rows, code, policy_hash, runtime, actionable)
    if focus:
        result = _focus(_brief(view))
        if track_card:
            result['card_sha256'] = _card_snapshot(result, task, code, policy_hash, runtime, handoff, rows)
        if track_context:
            # Only the reading context, never an approval or a cache of results.
            result['context_sha256'] = digest(canonical(dict(
                task=ref, revision=task['revision'], contract=task['contract_sha256'],
                acceptance=task['acceptance'], policy=policy_hash, runtime=runtime,
                branch=code['branch'], session=view['session'])))
        return result
    if brief:
        return _brief(view)
    return dict(view, handed_off_by=None if not handoff else handoff.get('actor'),
                commits_since_handoff=_commits_since_handoff(root, handoff))


def _validate_record(path, value, ref, kind):
    try:
        records.validate(value, ref, kind, portable=True)
    except WorkflowError as exc:
        return [f'{path}: {exc}']
    return []


def _check_single_task_dir(root, config, name):
    match = re.fullmatch(r'(issue|pr)-([1-9][0-9]*)|(local)-([a-z0-9][a-z0-9_-]{0,63})', name)
    if not match:
        return dict(task=name, problems=['directory name is not local-<slug>, issue-<N> or pr-<N>'])
    rows = []
    ref = task_ref(config, name.replace('-', ':', 1))
    try:
        task = load(root, ref)
        if not task:
            rows.append('task.json missing; keep unregistered drafts outside .workflow/tasks/ and register with task create or prepare')
        else:
            unknown = sorted({c for item in task['acceptance'] for c in item['checks']} - set(config.get('checks', {})))
            if unknown:
                rows.append('acceptance references unconfigured checks: ' + ', '.join(unknown))
        for path, value in evidence(root, ref):
            rows += _validate_record(path, value, ref, 'VerificationRecord')
        handoff = latest_handoff(root, ref)
        if handoff:
            rows += _validate_record(f'{name}/handoff.json', handoff, ref, 'Handoff')
            if any(placeholder(item) for field in ('done', 'next_steps') for item in handoff.get(field, [])
                   if isinstance(item, str)):
                rows.append('handoff contains placeholder text')
    except WorkflowError as exc:
        rows.append(str(exc))
    return dict(task=name, problems=rows)


def check(root, config, explicit=None, *, gate=False, require_task=False, require_independent=False, allow_protected=False,
          disallow_scope_overlap=False, base_ref=None, policy_hash=None):
    """Deterministic structure lint of committed task metadata; safe to run in CI."""
    problems = []
    local = layout.relative(root, 'local')
    if git(root, 'ls-files', '--', local).strip():
        problems.append(local + ' is tracked; it holds local-only snapshots')
    base = layout.directory(root) / 'tasks'
    if base.is_symlink():
        return dict(status='attention_required', tasks=[], problems=['task directory is a symlink'])
    names = [key(task_ref(config, explicit))] if explicit else sorted(
        path.name for path in base.iterdir() if path.is_dir()) if base.is_dir() else []
    reports = [_check_single_task_dir(root, config, name) for name in names]
    tree = {}
    try:
        from . import lifecycle
        tree = lifecycle.graph(root, config)
        problems.extend(gates.dependency_cycle_problems(tree))
    except WorkflowError as exc:
        problems.append(str(exc))
    status = 'attention_required' if problems or any(row['problems'] for row in reports) else 'ok'
    return gates.evaluate_gate(
        dict(status=status, tasks=reports, problems=problems),
        root, config, policy_hash, tree,
        explicit=explicit, gate=gate, require_task=require_task, require_independent=require_independent,
        allow_protected=allow_protected, disallow_scope_overlap=disallow_scope_overlap,
        base_ref=base_ref,
    )
