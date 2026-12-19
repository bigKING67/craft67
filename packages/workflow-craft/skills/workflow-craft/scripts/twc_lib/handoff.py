"""Draft handoff material on the task branch. Readiness is advisory and never merge authorization."""
from . import acceptance, actors, gates, sessions, task_history, tasks
from .context import binding, platform_snapshot
from .models import WorkflowError, envelope, relative_path, task_ref, task_label
from .policy import runtime_identity
from .workspace import inspect, portable, repository_identity, require_settled


def _proof_artifacts(root, ref, paths):
    result = []
    handoff_files = {tasks.directory(root, ref) / 'handoff.json', tasks.directory(root, ref) / 'handoff.md'}
    for relative in dict.fromkeys(paths):
        path = relative_path(root, relative, must_exist=True)
        if path in handoff_files:
            raise WorkflowError('The handoff being drafted cannot serve as its own proof artifact')
        result.append(dict(path=relative, sha256=gates.proof_digest(root, relative)))
    return result


def _independent_review(root, ref, review_by, review_notes, session):
    if review_by is None and not review_notes:
        return None
    reviewer = 'unspecified'
    if review_by is not None:
        if not isinstance(review_by, str) or any(ch in review_by for ch in ('\0', '\r', '\n')) or tasks.placeholder(review_by):
            raise WorkflowError('Independent reviewer must be a single-line non-placeholder session ID or handle')
        reviewer = review_by.strip()
        active = sessions.selected(session)
        if active and reviewer == active:
            raise WorkflowError('Independent review must use a separate reviewer session or handle, not the authoring session')
    notes = _proof_artifacts(root, ref, review_notes) if review_notes else []
    return dict(reviewer=reviewer, notes=notes, authority='local_review_record_not_merge_approval')


def _resolve_handoff_target(root, config, task, session):
    current_binding = binding(root, session)
    ref = tasks.current(root, config, task, current_binding, session=session)[0]
    if not ref:
        raise WorkflowError('No current task; pass --task local:<slug>|issue:<N>|pr:<N> or run prepare first')
    if ref != task_ref(config, task_label(ref)):
        raise WorkflowError('Task belongs to another configured instance/repository')
    if task and current_binding and current_binding.get('task_ref') != ref:
        raise WorkflowError('Requested task does not match the current workspace task binding')
    record = tasks.load(root, ref)
    if not record:
        raise WorkflowError('Task record missing; run prepare for this task first')
    task_history.require_current(root, [(ref, record)])
    tasks.require_current_binding(current_binding, record)
    if record.get('execution'):
        sessions.require(session)
        if not current_binding or current_binding.get('task_ref') != ref or record['execution']['state'] == 'archived':
            raise WorkflowError('Bind this lifecycle task in the current session before drafting its handoff')
    return ref, record


def _collect_workspace_readiness(root, config, ref, record, contract, code, done, remaining, next_steps, online):
    blockers, unknowns = [], []
    local = ref['type'] == 'local'
    actor = actors.snapshot(root, config, online)
    if local and actor['member']['status'] != 'available':
        unknowns.append('member_name_missing')
    if not local and not actors.attributed(actor, ref['instance'], ref['provider']):
        unknowns.append('handoff_actor_unverified')
    if not local and actor['git']['status'] != 'available':
        unknowns.append('git_identity_incomplete')
    code['repository_identity'] = repository_identity(config, code)
    if code['repository_identity'] == 'mismatch':
        blockers.append('configured_repository_differs_from_git_remote')
    elif not local and code['repository_identity'] != 'matched':
        unknowns.append('git_remote_identity_unverified')
    if not contract:
        blockers.append('task_contract_missing')
    if local and contract and contract.get('integrator'):
        # A project mode change must never remove the task's existing review requirement.
        unknowns.append('task_integrator_review_required')
    if tasks.stale_sources(root, record):
        blockers.append('task_or_interface_contract_changed')
    if not done or not next_steps:
        blockers.append('completion_or_next_step_missing')
    if remaining:
        blockers.append('work_remaining')
    if code['dirty']:
        blockers.append('uncommitted_work_not_portable')
    if not code['base_is_ancestor']:
        blockers.append('local_base_not_integrated')
    if not code['fingerprint_complete']:
        blockers.append('workspace_fingerprint_incomplete')
    return actor, blockers, unknowns


def _collect_verification_readiness(root, config, ref, record, code, policy_hash, local, blockers, unknowns):
    rows = tasks.evidence(root, ref)
    runtime = runtime_identity()
    states = tasks.check_states(config, ref, record, rows, code, policy_hash, runtime)
    criteria = tasks.acceptance_states(record, states)
    if any(row['status'] in ('failed', 'incomplete', 'not_run') for row in states.values()):
        blockers.append('verification_not_passed')
    if not states or any(row['status'] in ('missing', 'stale') for row in states.values()):
        unknowns.append('required_verification_missing')
    if rows and not any(tasks.fresh(row, ref, record, code, policy_hash, runtime) for _, row in rows):
        blockers.append('stale_or_unrelated_evidence')
    if any(row['status'] in ('pending', 'failed', 'unknown_check') for row in criteria):
        blockers.append('acceptance_not_verified')
    if any(row['status'] == 'needs_review' for row in criteria):
        unknowns.append('acceptance_needs_human_review')
    for row in states.values():
        if not local and row['status'] == 'passed' and not actors.attributed(row['actor'], ref['instance'], ref['provider']):
            unknowns.append('verification_actor_unverified')
    return states, criteria


def _collect_platform_readiness(config, ref, code, online, local, blockers, unknowns):
    platform = platform_snapshot(config, ref) if online or local else dict(status='not_refreshed', data=None)
    if local:
        return platform  # No external task is implied by a project-local contract.
    if platform.get('status') != 'observed':
        unknowns.append('platform_not_current')
    elif ref['type'] == 'pr':
        change = platform.get('change', {})
        data = change.get('data') or {}
        if change.get('status') != 'observed':
            unknowns.append('pr_not_current')
        elif (data.get('head') or {}).get('sha') != code['head'] or (data.get('base') or {}).get('sha') != code['base']:
            blockers.append('platform_head_or_base_differs')
    else:
        unknowns.append('issue_has_no_verified_delivery_pr')
    return platform


def _format_evidence_line(name, row):
    layer = f' [{row["layer"]}]' if row.get('layer') else ''
    duration = f' ({row["duration_seconds"]}s)' if row.get('duration_seconds') is not None else ''
    executor = f' — executed by {actors.label(row["actor"])}' if row['evidence'] else ''
    return f'{name}{layer}: {row["status"]}{duration} — {row["evidence"] or "none"}{executor}'


def _render_handoff_markdown(
    ref, record, code, actor, handoff, *, done, next_steps, criteria, states,
    proof_summary, guardrails_added, proof_artifacts, independent_review, readiness, local,
):
    lines = [
        f'# Handoff: {ref.get("repository", ref.get("project_id"))} {task_label(ref)}', '',
        f'Readiness: {readiness}; draft only; merge authorization: false.', '',
        f'Instance: {ref.get("instance", "local project")}', f'Branch: {code["branch"]}',
        f'Head: {code["head"]}', f'Base: {code["base"]}', f'Task revision: {record["revision"]}', '',
        f'Prepared by: {actors.label(record.get("recorded_by"))}',
        f'Handed off by: {actors.label(actor)}',
        f'Integrator (task contract, not merge authority): {handoff["integrator"] or "unknown"}', '',
        ('The next session runs `resume`; commit and sharing require separate authorization.' if local else
         'Commit this directory on the task branch and push it; the next member runs `resume`.'),
    ]
    proof_lines = [
        f'{layer}: {info["passed"]}/{info["total"]} passed ({", ".join(info["checks"])})'
        for layer, info in proof_summary['layers'].items()
    ]
    if proof_summary['total_duration_seconds'] is not None:
        proof_lines.append(f'Total observed check duration: {proof_summary["total_duration_seconds"]}s')
    if proof_summary['non_hermetic_checks']:
        proof_lines.append('Non-hermetic checks (external env/services): ' + ', '.join(proof_summary['non_hermetic_checks']))
    if proof_summary['unit_only_warning']:
        proof_lines.append('Warning: only static/unit layers passed; integration/e2e/runtime behavior not yet proven')
    for reason, ids in proof_summary['acceptance_coverage']['gaps'].items():
        proof_lines.append(f'Independent check gap ({reason}) for ' + ', '.join(ids))
    sections = [
        ('Proof Summary', proof_lines),
        ('Completed', done),
        ('Remaining', handoff['remaining']),
        ('Next steps', next_steps),
        ('Acceptance', [f'{row["id"]} [{row["status"]}] {row["text"]}' for row in criteria]),
        ('Blockers', handoff['blockers']),
        ('Unknown', handoff['unknowns']),
        ('Evidence', [_format_evidence_line(name, row) for name, row in states.items()]),
    ]
    if guardrails_added:
        sections.append(('Guardrails Added', guardrails_added))
    if proof_artifacts:
        sections.append(('Proof Artifacts', [f'{item["path"]} (sha256: {item["sha256"][:12]})' for item in proof_artifacts]))
    if independent_review:
        review_lines = [f'Reviewer (local record, not merge approval): {independent_review["reviewer"]}']
        review_lines.extend(
            f'Note: {item["path"]} (sha256: {item["sha256"][:12]})'
            for item in independent_review.get('notes', ())
        )
        sections.append(('Independent Review', review_lines))
    for label, items in sections:
        lines.extend(['', f'## {label}', ''] + [f'- {item}' for item in items])
    return '\n'.join(lines) + '\n'


@sessions.serialized
def draft(root, config, policy_hash, task=None, done=(), remaining=(), next_steps=(), online=False, session=None,
          guardrails=(), proof_files=(), review_by=None, review_notes=()):
    for text in (*done, *remaining, *next_steps, *guardrails):
        if tasks.placeholder(text):
            raise WorkflowError('Handoff entries must describe real work; placeholder text is rejected')
    ref, record = _resolve_handoff_target(root, config, task, session)
    contract = record.get('contract')
    code = inspect(root, config['integration']['base_ref'], contract.get('scope', ()) if contract else ())
    require_settled(root, code)
    local = ref['type'] == 'local'
    actor, blockers, unknowns = _collect_workspace_readiness(
        root, config, ref, record, contract, code, done, remaining, next_steps, online,
    )
    proof_artifacts = _proof_artifacts(root, ref, proof_files)
    independent_review = _independent_review(root, ref, review_by, review_notes, session)
    stale_locked = gates.handoff_gate_checks(root, config, record, contract, code, blockers, unknowns,
                                            dict(proof_artifacts=proof_artifacts, independent_review=independent_review))
    states, criteria = _collect_verification_readiness(
        root, config, ref, record, code, policy_hash, local, blockers, unknowns,
    )
    platform = _collect_platform_readiness(config, ref, code, online, local, blockers, unknowns)
    readiness = 'not_ready' if blockers else 'unknown' if unknowns else 'advisory_ready'
    open_criteria = [f'{row["id"]} ({row["status"]}): {row["text"]}' for row in criteria if row['status'] != 'verified']
    proof_summary = tasks.proof_summary(config, states)
    proof_summary['acceptance_coverage'] = acceptance.coverage(config, record, criteria, stale_locked)
    guardrails_added = [item.strip() for item in dict.fromkeys(guardrails)]
    extra = dict(independent_review=independent_review) if independent_review is not None else {}
    handoff = envelope('Handoff', task_ref=ref, task_revision=record['revision'],
                       contract_sha256=record['contract_sha256'], code=portable(code),
                       actor=actor, prepared_by=record.get('recorded_by'),
                       integrator=contract.get('integrator') if contract else None,
                       done=list(done), remaining=list(remaining) + open_criteria, next_steps=list(next_steps),
                       acceptance=criteria, checks=states, proof_summary=proof_summary,
                       guardrails_added=guardrails_added, proof_artifacts=proof_artifacts,
                       **extra,
                       platform=dict(status=platform.get('status')),
                       readiness=readiness, blockers=sorted(set(blockers)), unknowns=sorted(set(unknowns)),
                       merge_authorized=False, published=False,
                       readiness_scope='local_task' if local else 'platform_handoff',
                       trust='local evidence is not proof of honest execution or server approval')
    markdown = _render_handoff_markdown(
        ref, record, code, actor, handoff, done=done, next_steps=next_steps, criteria=criteria,
        states=states, proof_summary=proof_summary, guardrails_added=guardrails_added,
        proof_artifacts=proof_artifacts, independent_review=independent_review,
        readiness=readiness, local=local,
    )
    tasks.require_unchanged(root, ref, record)
    folder = tasks.directory(root, ref)
    tasks.write(tasks.target(root, ref, 'handoff.json'), handoff)
    tasks.write(tasks.target(root, ref, 'handoff.md'), markdown, text=True)
    relative = folder.relative_to(root).as_posix()
    return dict(handoff=relative + '/handoff.json', markdown=relative + '/handoff.md',
                next_step=tasks.commit_hint(root, ref), **handoff)
