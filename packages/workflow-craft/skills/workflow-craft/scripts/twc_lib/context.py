"""Rebuildable task snapshots, never a second owner/status database."""
import json
import os
from pathlib import Path

from . import actors, example_checks, gates, layout, sessions, tasks
from .models import (WorkflowError, acceptance_items, envelope, now,
                     read_json, relative_path, save_local, task_ref, validate_contract)
from .providers import from_config, ProviderError
from .workspace import git, inspect, repository_identity, require_settled


def provider(config):
    return from_config(config)


def observe(call):
    try:
        return dict(status='observed', observed_at=now(), data=call())
    except ProviderError as exc:
        return dict(status=exc.code, observed_at=now(), data=None)


def platform_snapshot(config, ref, offline=False):
    if ref['type'] == 'local':
        return dict(status='not_applicable', observed_at=now(), data=None)
    if offline:
        return dict(status='offline', observed_at=now(), data=None)
    api = provider(config)
    if ref['type'] == 'pr':
        change = observe(lambda: api.get_change(ref['number']))
        task = dict(change)
        task['change'] = change
        task['reviews'] = observe(lambda: api.get_reviews(ref['number']))
        data = change.get('data') or {}
        sha = (data.get('head') or {}).get('sha')
        task['checks'] = observe(lambda: api.get_checks(sha)) if sha else dict(status='unknown', data=None)
        task['checks_coverage'] = 'head_commit_statuses_only; merge-preview and server gates unverified'
        return task
    return observe(lambda: api.get_task(ref['number']))


def binding(root, session=None):
    value = sessions.read(root, session)
    if value is None:
        return None
    # Legacy v2 bindings already point to a local packet containing the prepared branch.
    packet = value.get('packet')
    if 'branch' not in value and isinstance(packet, str) and packet.startswith(('.workflow/local/packets/', '.team-workflow/local/packets/')):
        source = relative_path(root, packet)
        if source.is_file():
            snapshot = read_json(source)
            if isinstance(snapshot, dict) and isinstance(snapshot.get('code'), dict) and 'branch' in snapshot['code']:
                value['branch'] = snapshot['code']['branch']
    return value


@sessions.serialized
def prepare(root, config, policy_hash, task, contract_path=None, offline=False, rebind=False, update_contract=False,
            session=None):
    from .policy import load, require_lock
    require_lock(root)
    if load(root)[1] != policy_hash:
        raise WorkflowError('Project policy changed before prepare; reload it')
    session = sessions.selected(session)
    ref = task_ref(config, task)
    current = None if rebind else binding(root, session)
    if current and not rebind:
        tasks.current(root, config, bound=current)
        if current.get('task_ref') != ref:
            raise WorkflowError('Workspace is bound to a different task; use another worktree or explicit --rebind')
    sessions.path(root, session, writing=True)
    existing = tasks.load(root, ref)
    if update_contract:
        tasks.require_current_binding(current, existing)
    if existing and existing.get('execution'):
        sessions.require(session)
        if existing['execution']['state'] in ('completed', 'archived'):
            raise WorkflowError('Reopen the completed/archived task before changing its contract or binding')
    contract = None
    sources = []
    locked = []
    if contract_path:
        path = relative_path(root, contract_path, must_exist=True)
        contract = validate_contract(read_json(path), root, personal=(ref['type'] == 'local'
                                     and config.get('development_mode') == 'personal'))
        example_checks.validate_bindings(config, contract)
        sources.append(dict(path=contract_path, sha256=gates.canonical_file_digest(root, contract_path, path)))
        for name in contract['contracts']:
            path = relative_path(root, name, must_exist=True)
            if not path.is_file():
                raise WorkflowError('Contract references must name files')
            sources.append(dict(path=name, sha256=gates.canonical_file_digest(root, name, path)))
        locked = gates.snapshot_locked_paths(root, contract.get('locked_paths', ()))
    code = inspect(root, config['integration']['base_ref'], contract['scope'] if contract else ())
    require_settled(root, code)
    code['repository_identity'] = repository_identity(config, code)
    if code['repository_identity'] == 'mismatch':
        raise WorkflowError('Configured repository differs from the Git remote on this instance')
    platform = platform_snapshot(config, ref, offline)
    if platform['status'] == 'observed':
        is_pr = bool(platform['data'].get('pull_request'))
        if ref['type'] == 'issue' and is_pr:
            raise WorkflowError('Issue number is a pull request; use pr:<number>')
    actor = actors.snapshot(root, config, online=not offline and ref['type'] != 'local')
    record, record_status = tasks.upsert(root, ref, contract, sources if contract else [], actor, update_contract,
                                         locked=locked if contract else None, existing=existing)
    packet = envelope('WorkPacket', task_ref=ref, workflow_owner=config['workflow_owner'], actor=actor,
                      contract=contract, sources=sources, locked=locked, platform=platform, code=code,
                      policy_sha256=policy_hash, authority='derived_snapshot',
                      warnings=[('Local task contract; no platform assignment or approval is implied.' if ref['type'] == 'local'
                                 else 'Refresh platform facts before assignment/integration; dependencies are references, not resolved.')])
    path = save_local(root, 'packets', packet)
    sessions.bind(root, record, code['branch'], session, packet=path)
    return dict(packet=path, task_ref=ref, platform_status=platform['status'],
                contract_status='provided' if record['contract'] else 'missing', code=code, actor=actor,
                task_record=(tasks.directory(root, ref) / 'task.json').relative_to(root).as_posix(),
                task_record_status=record_status, revision=record['revision'], acceptance=record['acceptance'],
                next_step='commit the task record on the task branch: ' + tasks.commit_hint(root, ref))


def _safe_contract_destination(root, output_path):
    dest = relative_path(root, output_path)
    rel = dest.relative_to(root).as_posix()
    if not rel.endswith('.json'):
        raise WorkflowError('Contract output must be a repository-relative .json path')
    forbidden = tuple(f'{name}/{sub}' for name in layout.NAMES for sub in ('tasks', 'local'))
    if any(rel == prefix or rel.startswith(prefix + '/') for prefix in forbidden):
        raise WorkflowError(
            'Contract output must be outside .workflow/tasks/ and .workflow/local/ '
            '(for example .workflow/plans/<slug>.json or docs/<slug>.json)'
        )
    current = root
    for part in Path(rel).parts:
        current = current / part
        if layout.unsafe(current):
            raise WorkflowError('Contract output path cannot traverse or name a symlink')
    if git(root, 'check-ignore', '--no-index', rel, allowed=(0, 1)).strip():
        raise WorkflowError('Contract output is Git-ignored; choose a committable path')
    if os.path.lexists(dest):
        raise WorkflowError('Contract destination already exists; inspect it or choose a new path')
    return dest, rel


def _build_contract_acceptance(config, checked_acceptance, plain_acceptance):
    configured = config.get('checks', {})
    items = []
    for raw in checked_acceptance:
        if not isinstance(raw, str) or ':' not in raw:
            raise WorkflowError('--checked-acceptance must use "<check1,check2>:<text>"')
        names_raw, text = raw.split(':', 1)
        checks = [part.strip() for part in names_raw.split(',') if part.strip()]
        if not checks or not text.strip():
            raise WorkflowError('--checked-acceptance requires at least one check name and acceptance text')
        unknown = [name for name in checks if name not in configured]
        if unknown:
            available = ', '.join(sorted(configured)) or 'none configured'
            raise WorkflowError(
                f'Unknown check name in --checked-acceptance: {", ".join(unknown)} (configured: {available})'
            )
        if tasks.placeholder(text):
            raise WorkflowError('Acceptance criteria must describe real behavior; placeholder text is rejected')
        items.append(dict(text=text.strip(), checks=list(dict.fromkeys(checks))))
    for text in plain_acceptance:
        if not isinstance(text, str) or tasks.placeholder(text):
            raise WorkflowError('Acceptance criteria must describe real behavior; placeholder text is rejected')
        items.append(text.strip())
    return items


def _add_examples(acceptance, examples, config):
    numbered = acceptance_items({'acceptance': acceptance})
    indexes = {item['id']: index for index, item in enumerate(numbered)}
    seen = {}
    for example in examples:
        if not isinstance(example, (list, tuple)) or len(example) != 3:
            raise WorkflowError('--example requires AC_ID INPUT EXPECTED')
        identifier, source, expected = example
        if not isinstance(identifier, str) or identifier not in indexes:
            raise WorkflowError(f'Unknown acceptance ID in --example: {identifier}')
        if any(not isinstance(v, str) or not v.strip() or v.strip().casefold() in
               ('todo', 'tbd', 'tba', 'fixme', '待定', '待补充', '待填写') for v in (source, expected)):
            raise WorkflowError('--example input and expected must be nonempty and not placeholder text')
        if source.startswith('--') or expected.startswith('--'):
            raise WorkflowError('Missing --example value or ambiguous option; quote option-like data as JSON strings')
        key = (identifier, source)
        if key in seen and seen[key] != expected:
            raise WorkflowError(f'Conflicting --example expected values for {identifier}')
        seen[key] = expected
    for (identifier, source), expected in seen.items():
        index = indexes[identifier]
        item = acceptance[index]
        name = example_checks.adapter(config.get('checks', {}), numbered[index])
        if name:
            spec = item.setdefault('examples', dict(check=name, cases=[]))
            spec['cases'].append([source, expected])
        elif isinstance(item, str):
            acceptance[index] = item + example_checks.line(source, expected)
        else:
            item['text'] += example_checks.line(source, expected)
    return {identifier for identifier, _ in seen}


def _clarifications(config, numbered, supplied):
    checks = config.get('checks', {})
    return [dict(id=item['id'], hint='Provide a public example with the input form, expected behavior, and opposite boundary.')
            for item in numbered if item['id'] not in supplied
            and any(checks.get(name, {}).get('layer') == 'eval' for name in item['checks'])]


def init_contract(root, config, output_path, goal, scope, non_goals=(), checked_acceptance=(),
                  plain_acceptance=(), contract_refs=(), dependencies=(), integrator=None,
                  complexity='L1', risk='normal', locked_paths=(), apply=False, examples=()):
    """Preview or write a schema-validated contract JSON outside .workflow/tasks/."""
    if not isinstance(goal, str) or tasks.placeholder(goal):
        raise WorkflowError('Contract goal must describe real work; placeholder text is rejected')
    dest, rel = _safe_contract_destination(root, output_path)
    acceptance = _build_contract_acceptance(config, checked_acceptance, plain_acceptance)
    supplied = _add_examples(acceptance, examples, config)
    personal = config.get('development_mode') == 'personal'
    contract = dict(
        goal=goal.strip(),
        non_goals=[item.strip() for item in non_goals],
        scope=[item.strip() for item in scope],
        dependencies=[item.strip() for item in dependencies],
        acceptance=acceptance,
        contracts=[item.strip() for item in contract_refs],
        complexity=complexity,
        risk=risk,
    )
    if locked_paths:
        contract['locked_paths'] = [item.strip() for item in locked_paths]
    if integrator is not None:
        contract['integrator'] = integrator.strip()
    elif not personal:
        contract['integrator'] = ''
    validated = validate_contract(contract, root, personal=personal)
    if apply:
        example_checks.validate_bindings(config, validated)
    if personal and integrator is None:
        validated = {k: v for k, v in validated.items() if k != 'integrator'}
    numbered = acceptance_items(validated)
    payload = json.dumps(validated, ensure_ascii=False, indent=2) + '\n'
    result = dict(
        action='init_contract',
        status='ok',
        applied=False,
        output=rel,
        contract=validated,
        acceptance=numbered,
        next_step=f'review and rerun with --apply, then register with task create --task local:<slug> --contract {rel}',
    )
    clarifications = _clarifications(config, numbered, supplied)
    if clarifications:
        result['clarification_needed'] = clarifications
    if apply:
        with sessions.workspace_lock(root):
            dest, rel = _safe_contract_destination(root, output_path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open('x', encoding='utf-8', newline='\n') as stream:
                stream.write(payload)
        result['applied'] = True
        result['next_step'] = f'task create --task local:<slug> --contract {rel}'
    return result
