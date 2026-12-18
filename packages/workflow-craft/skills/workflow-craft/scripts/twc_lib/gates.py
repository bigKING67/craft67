"""Immutable acceptance pinning, protected gate checks, and deterministic PR CI gate."""
import os
from pathlib import Path, PurePosixPath, PureWindowsPath

from . import layout, sessions
from .models import WorkflowError, digest, relative_path, task_label, task_ref
from .workspace import branch_changes, code_identity, git, in_scope, inspect

BOOTSTRAP_PATHS = (
    '.workflow/config.toml',
    '.workflow/toolchain.lock.json',
    '.workflow/.gitignore',
    '.workflow/.gitattributes',
    '.team-workflow/config.toml',
    '.team-workflow/toolchain.lock.json',
    '.team-workflow/.gitignore',
    '.team-workflow/.gitattributes',
    '.agents/skills/workflow-craft',
    '.claude/skills/workflow-craft',
    '.agents/skills/team-workflow-craft',
    '.claude/skills/team-workflow-craft',
)


def _valid_rel_syntax(value):
    if not isinstance(value, str):
        return False
    stripped = value.strip()
    if not stripped or stripped != value or any(ch in value for ch in ('\0', '\r', '\n', '\\')):
        return False
    posix = PurePosixPath(value)
    return (
        not posix.is_absolute()
        and not PureWindowsPath(value).drive
        and '..' not in posix.parts
        and posix.as_posix() not in ('', '.')
    )


def _is_forbidden_lock_target(rel_posix):
    forbidden = tuple(f'{name}/{sub}' for name in layout.NAMES for sub in ('tasks', 'local'))
    return any(rel_posix == prefix or rel_posix.startswith(prefix + '/') for prefix in forbidden)


def _check_no_symlinks_along(root, rel_posix):
    current = root
    for part in Path(rel_posix).parts:
        current = current / part
        if layout.unsafe(current):
            raise WorkflowError('Locked path cannot traverse or name a symlink: ' + rel_posix)


def _is_git_ignored(root, rel_posix):
    return bool(git(root, 'check-ignore', '--no-index', rel_posix, allowed=(0, 1)).strip())


def validate_protected_paths_config(integration):
    if 'protected_paths' not in integration:
        return
    paths = integration.get('protected_paths')
    if not isinstance(paths, list) or any(not _valid_rel_syntax(item) for item in paths):
        raise WorkflowError('integration.protected_paths must be an array of repository-relative paths')


def check_protected_paths_escape(root, config):
    for item in (config.get('integration') or {}).get('protected_paths', ()):
        relative_path(root, item)


def _collect_locked_dir_files(root, target_dir, dir_rel):
    collected = []
    for entry in sorted(target_dir.rglob('*')):
        rel = entry.relative_to(root).as_posix()
        if entry.is_symlink() or layout.unsafe(entry):
            if not _is_git_ignored(root, rel):
                raise WorkflowError('Locked directory cannot contain a symlink: ' + rel)
            continue
        if entry.is_dir():
            continue
        if _is_git_ignored(root, rel):
            continue
        if not entry.is_file():
            raise WorkflowError('Locked path must contain regular files only: ' + rel)
        collected.append(rel)
    if not collected:
        raise WorkflowError('Locked directory contains no committable non-ignored files: ' + dir_rel)
    return collected


def snapshot_locked_paths(root, locked_paths):
    """Expand files and non-ignored directory members into sorted {path, sha256} bindings."""
    if not locked_paths:
        return []
    files = {}
    for raw in locked_paths:
        cleaned = raw.strip().rstrip('/')
        if not _valid_rel_syntax(cleaned):
            raise WorkflowError('Contract locked_paths entries must be repository-relative paths')
        target = relative_path(root, cleaned, must_exist=True)
        rel = target.relative_to(root).as_posix()
        if _is_forbidden_lock_target(rel):
            raise WorkflowError('Contract locked_paths cannot target .workflow/tasks/ or .workflow/local/')
        _check_no_symlinks_along(root, rel)
        if target.is_file():
            if _is_git_ignored(root, rel):
                raise WorkflowError('Locked file cannot be Git-ignored: ' + rel)
            files[rel] = digest(target.read_bytes())
        elif target.is_dir():
            for child_rel in _collect_locked_dir_files(root, target, rel):
                files[child_rel] = digest((root / child_rel).read_bytes())
        else:
            raise WorkflowError('Locked path must be a regular file or directory: ' + rel)
    return [dict(path=path, sha256=files[path]) for path in sorted(files)]


def validate_contract_locked_paths(value, root):
    if 'locked_paths' not in value:
        return
    items = value.get('locked_paths')
    if not isinstance(items, list) or any(not isinstance(x, str) or not x.strip() for x in items):
        raise WorkflowError('Contract locked_paths must be a string array of repository-relative paths')
    snapshot_locked_paths(root, items)


def _current_locked_file_set(root, locked_paths):
    discovered = set()
    drifted = set()
    for raw in locked_paths:
        cleaned = raw.strip().rstrip('/')
        try:
            target = relative_path(root, cleaned)
        except WorkflowError:
            drifted.add(cleaned)
            continue
        rel = target.relative_to(root).as_posix()
        if os.path.lexists(target) and (target.is_symlink() or layout.unsafe(target)):
            drifted.add(rel)
            continue
        if not target.exists():
            drifted.add(rel)
        elif target.is_file():
            if _is_git_ignored(root, rel):
                drifted.add(rel)
            else:
                discovered.add(rel)
        elif target.is_dir():
            try:
                discovered.update(_collect_locked_dir_files(root, target, rel))
            except WorkflowError:
                drifted.add(rel)
        else:
            drifted.add(rel)
    return discovered, drifted


def stale_locked_paths(root, task):
    """Return sorted locked paths whose content, type, or directory membership drifted since prepare."""
    recorded = (task or {}).get('locked') or []
    declared = ((task or {}).get('contract') or {}).get('locked_paths') or []
    if not recorded and not declared:
        return []
    stale = set()
    recorded_map = {}
    for row in recorded:
        rel = row['path']
        recorded_map[rel] = row['sha256']
        try:
            path = relative_path(root, rel)
            _check_no_symlinks_along(root, rel)
        except WorkflowError:
            stale.add(rel)
            continue
        if not path.is_file() or _is_git_ignored(root, rel) or digest(path.read_bytes()) != row['sha256']:
            stale.add(rel)
    if declared:
        discovered, dir_drifted = _current_locked_file_set(root, declared)
        stale.update(dir_drifted)
        stale.update(discovered ^ set(recorded_map))
    return sorted(stale)


def protected_branch_changes(root, config, code):
    protected = (config.get('integration') or {}).get('protected_paths') or ()
    if not protected:
        return []
    changed = branch_changes(root, code.get('merge_base'), code.get('changes', ()))
    return [path for path in changed if in_scope(path, protected)]


def classify_protected_changes(protected_modified, scope):
    outside = [path for path in protected_modified if not scope or not in_scope(path, scope)]
    inside = [path for path in protected_modified if scope and in_scope(path, scope)]
    return outside, inside


def _is_task_ancestor(tree, ancestor_label, label):
    visited = set()
    current = label
    while current and current not in visited:
        visited.add(current)
        row = tree.get(current)
        parent = ((row or {}).get('execution') or {}).get('parent')
        if parent is None:
            return False
        parent_label = task_label(parent)
        if parent_label == ancestor_label:
            return True
        current = parent_label
    return False


def _overlapping_paths(scope_a, scope_b):
    found = {path for path in scope_a if in_scope(path, scope_b)}
    found.update(path for path in scope_b if in_scope(path, scope_a))
    return sorted(found)


def active_scope_overlaps(tree, focus_label=None):
    """Detect non-lineage active (planning/in_progress) lifecycle tasks with overlapping scopes."""
    active = []
    for label in sorted(tree):
        row = tree[label]
        state = (row.get('execution') or {}).get('state')
        scope = (row.get('contract') or {}).get('scope') or ()
        if state in ('planning', 'in_progress') and scope:
            active.append((label, state, tuple(scope)))
    overlaps = []
    for idx, (label_a, state_a, scope_a) in enumerate(active):
        for label_b, state_b, scope_b in active[idx + 1:]:
            if focus_label is not None and focus_label not in (label_a, label_b):
                continue
            if _is_task_ancestor(tree, label_a, label_b) or _is_task_ancestor(tree, label_b, label_a):
                continue
            shared = _overlapping_paths(scope_a, scope_b)
            if shared:
                overlaps.append(dict(
                    tasks=[label_a, label_b],
                    states={label_a: state_a, label_b: state_b},
                    overlapping_paths=shared,
                    concurrent_in_progress=(state_a == 'in_progress' and state_b == 'in_progress'),
                ))
    return overlaps


def _safe_tree_overlaps(root, config, focus_label=None):
    from . import lifecycle
    try:
        tree = lifecycle.graph(root, config)
    except WorkflowError:
        return []
    return active_scope_overlaps(tree, focus_label=focus_label)


def attach_transition_overlaps(result, root, config, ref, action):
    if action in ('start', 'reopen') and result.get('status') == 'ok':
        result['scope_overlaps'] = _safe_tree_overlaps(root, config, task_label(ref))
    return result


def _unbound_lifecycle_start_action(task, bound, session):
    state = ((task or {}).get('execution') or {}).get('state')
    if state not in ('planning', 'in_progress', 'paused'):
        return None
    active_session = sessions.selected(session)
    if active_session and bound and bound.get('task_ref') == task.get('task_ref'):
        return None
    sid = active_session or '<session-id>'
    return f'task start --session {sid} --task {task_label(task["task_ref"])}'


def resume_gate_projection(root, config, task, code, scope, *, bound=None, session=None):
    stale_locked = stale_locked_paths(root, task)
    protected_modified = protected_branch_changes(root, config, code)
    outside_protected, inside_protected = classify_protected_changes(protected_modified, scope)
    state = ((task or {}).get('execution') or {}).get('state')
    overlaps = (
        _safe_tree_overlaps(root, config, task_label(task['task_ref']))
        if state in ('planning', 'in_progress') else []
    )
    actions = []
    adopt_action = _unbound_lifecycle_start_action(task, bound, session)
    if adopt_action:
        actions.append(adopt_action)
    if stale_locked:
        actions.append('restore_locked_paths_or_review_contract_update')
    if outside_protected:
        actions.append('revert_protected_paths_outside_scope')
    elif inside_protected:
        actions.append('request_integrator_review_for_protected_paths')
    if any(item['concurrent_in_progress'] for item in overlaps):
        actions.append('resolve_concurrent_in_progress_scope_overlap')
    return dict(
        stale_locked=stale_locked,
        protected_changes=protected_modified,
        scope_overlaps=overlaps,
    ), actions


def handoff_gate_checks(root, config, record, contract, code, blockers, unknowns):
    if stale_locked_paths(root, record):
        blockers.append('locked_acceptance_modified')
    scope = contract.get('scope', ()) if contract else ()
    outside_protected, inside_protected = classify_protected_changes(
        protected_branch_changes(root, config, code), scope,
    )
    if outside_protected:
        blockers.append('protected_path_modified')
    elif inside_protected:
        unknowns.append('protected_gate_review_required')


def lifecycle_gate_blockers(root, config, row, code, problems):
    if stale_locked_paths(root, row):
        problems.append('locked_acceptance_modified')
    scope = (row.get('contract') or {}).get('scope', ())
    outside_protected, _ = classify_protected_changes(
        protected_branch_changes(root, config, code), scope,
    )
    if outside_protected:
        problems.append('protected_path_modified')


def _allowed_task_paths(task, handoff):
    contract = task.get('contract') or {}
    allowed = list(contract.get('scope', ()))
    allowed.extend(contract.get('contracts', ()))
    allowed.extend(contract.get('locked_paths', ()))
    allowed.extend(row['path'] for row in task.get('sources', ()))
    allowed.extend(row['path'] for row in task.get('locked', ()))
    allowed.extend(row['path'] for row in (handoff or {}).get('proof_artifacts', ()))
    completion = ((task.get('execution') or {}).get('completion') or {})
    allowed.extend(row['path'] for row in completion.get('review_sources', ()))
    return allowed


def _evaluate_one_task_gate(root, config, policy_hash, runtime, code, name):
    from . import tasks
    ref = task_ref(config, name.replace('-', ':', 1))
    task = tasks.load(root, ref)
    if not task or not task.get('contract'):
        return ['task contract missing'], []
    issues = []
    stale_src = tasks.stale_sources(root, task)
    if stale_src:
        issues.append('contract or referenced spec changed since prepare: ' + ', '.join(stale_src))
    stale_lock = stale_locked_paths(root, task)
    if stale_lock:
        issues.append('locked acceptance paths modified since prepare: ' + ', '.join(stale_lock))
    states = tasks.check_states(config, ref, task, tasks.evidence(root, ref), code, policy_hash, runtime)
    if not states:
        issues.append('no verification checks configured')
    else:
        bad_checks = [f'{chk}={row["status"]}' for chk, row in states.items() if row['status'] != 'passed']
        if bad_checks:
            issues.append('checks not passed for current code: ' + ', '.join(bad_checks))
    criteria = tasks.acceptance_states(task, states)
    bad_ac = [row['id'] for row in criteria if row['status'] in ('pending', 'failed', 'unknown_check')]
    if bad_ac:
        issues.append('automated acceptance criteria not verified: ' + ', '.join(bad_ac))
    handoff = tasks.latest_handoff(root, ref)
    if not handoff:
        issues.append('handoff.json missing')
    else:
        if handoff.get('contract_sha256') != task['contract_sha256'] or code_identity(handoff.get('code') or {}) != code_identity(code):
            issues.append('handoff is stale for current code or contract')
        if handoff.get('readiness') == 'not_ready' or handoff.get('blockers'):
            issues.append('handoff is not_ready: ' + ', '.join(handoff.get('blockers') or ['readiness=not_ready']))
    return issues, _allowed_task_paths(task, handoff)


def _resolve_gate_task_names(root, config, code, explicit):
    from . import tasks
    if explicit:
        return [tasks.key(task_ref(config, explicit))]
    return tasks.touched(root, code)


def _safe_gate_label(config, name):
    try:
        return task_label(task_ref(config, name.replace('-', ':', 1)))
    except WorkflowError:
        return name


def _check_gate_overlaps(overlaps, disallow_scope_overlap, gate_problems):
    if not disallow_scope_overlap:
        return
    for item in overlaps:
        if item['concurrent_in_progress']:
            pair = ' vs '.join(item['tasks'])
            paths = ', '.join(item['overlapping_paths'])
            gate_problems.append(f'concurrent in_progress tasks have overlapping scope ({pair}: {paths})')


def evaluate_gate(result, root, config, policy_hash, *, explicit=None, gate=False,
                  require_task=False, allow_protected=False, disallow_scope_overlap=False):
    if not gate:
        if require_task or allow_protected or disallow_scope_overlap:
            raise WorkflowError('--require-task, --allow-protected, and --disallow-scope-overlap require --gate')
        return result
    from . import policy as policy_mod
    if policy_hash is None:
        _, policy_hash = policy_mod.load(root)
    runtime = policy_mod.runtime_identity()
    code = inspect(root, config['integration']['base_ref'])
    gate_problems = []
    protected_modified = protected_branch_changes(root, config, code)
    if protected_modified and not allow_protected:
        gate_problems.append('protected paths modified without --allow-protected: ' + ', '.join(protected_modified))
    if code['dirty'] or code['task_metadata_changes']:
        gate_problems.append('uncommitted changes present; commit or discard before passing gate')
    if not code['fingerprint_complete']:
        gate_problems.append('workspace fingerprint is incomplete')
    if config['integration'].get('require_fresh_base') and not code['base_is_ancestor']:
        gate_problems.append('integration base_ref is not an ancestor of HEAD')

    gate_names = _resolve_gate_task_names(root, config, code, explicit)
    if require_task and not gate_names:
        gate_problems.append('no task record touched on this branch (--require-task)')

    report_map = {row['task']: row for row in result['tasks']}
    allowed_paths = list(BOOTSTRAP_PATHS)
    for name in gate_names:
        try:
            task_issues, task_allowed = _evaluate_one_task_gate(root, config, policy_hash, runtime, code, name)
        except WorkflowError as exc:
            task_issues, task_allowed = [str(exc)], []
        allowed_paths.extend(task_allowed)
        if name in report_map:
            report_map[name]['problems'].extend(task_issues)
        else:
            row = dict(task=name, problems=list(task_issues))
            result['tasks'].append(row)
            report_map[name] = row

    if gate_names:
        changed = branch_changes(root, code.get('merge_base'), code.get('changes', ()))
        outside = [path for path in changed if not in_scope(path, allowed_paths)]
        if outside:
            gate_problems.append('branch changes outside task scope: ' + ', '.join(outside))

    overlaps = _safe_tree_overlaps(root, config)
    _check_gate_overlaps(overlaps, disallow_scope_overlap, gate_problems)

    result['problems'].extend(gate_problems)
    has_any_problem = bool(result['problems']) or any(row['problems'] for row in result['tasks'])
    result['status'] = 'attention_required' if has_any_problem else 'ok'
    result['gate'] = dict(
        enabled=True,
        passed=not has_any_problem,
        evaluated_tasks=[_safe_gate_label(config, name) for name in gate_names],
        protected_changes=protected_modified,
        scope_overlaps=overlaps,
        allow_protected=bool(allow_protected),
        require_task=bool(require_task),
        disallow_scope_overlap=bool(disallow_scope_overlap),
    )
    return result
