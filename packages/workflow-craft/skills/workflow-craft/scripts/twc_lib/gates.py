"""Immutable acceptance pinning, protected gate checks, and deterministic PR CI gate."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import tomllib

from . import acceptance, layout, records, sessions
from .models import WorkflowError, digest, is_task_dependency_ref, relative_path, task_label, task_ref
from .workspace import branch_changes, code_identity, git, in_scope, inspect, repository_identity, resolve_base

DEFAULT_GATE_PATHS = (
    '.workflow/config.toml',
    '.workflow/toolchain.lock.json',
    '.team-workflow/config.toml',
    '.team-workflow/toolchain.lock.json',
    '.agents/skills/workflow-craft',
    '.claude/skills/workflow-craft',
    '.agents/skills/team-workflow-craft',
    '.claude/skills/team-workflow-craft',
)
BOOTSTRAP_METADATA_PATHS = (
    '.workflow/.gitignore',
    '.workflow/.gitattributes',
    '.team-workflow/.gitignore',
    '.team-workflow/.gitattributes',
)
BOOTSTRAP_PATHS = DEFAULT_GATE_PATHS + BOOTSTRAP_METADATA_PATHS


def _git_object_format(root):
    alg = git(root, 'rev-parse', '--show-object-format', allowed=(0, 128)).decode().strip() or 'sha1'
    return alg if alg in ('sha1', 'sha256') else None


def canonical_file_digest(root, rel, path, algorithm=None):
    """SHA-256 of canonical repository content; avoids false CRLF drift under core.autocrlf."""
    raw = path.read_bytes()
    if b'\r\n' not in raw:
        return digest(raw)
    lf = raw.replace(b'\r\n', b'\n')
    alg = algorithm or _git_object_format(root)
    if alg in ('sha1', 'sha256'):
        actual_rel = path.relative_to(root).as_posix()
        git_oid = git(root, 'hash-object', '--', actual_rel, allowed=(0, 128)).decode().strip()
        lf_oid = hashlib.new(alg, b'blob %d\0' % len(lf) + lf).hexdigest()
        if git_oid and git_oid == lf_oid:
            return digest(lf)
    _ = rel
    return digest(raw)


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


def _ignored_files(root, paths):
    # Keep tracked tests even when ignore rules match. NUL framing avoids
    # quoting, encoding and command-line size limits for explicit file locks.
    if not paths:
        return set()
    data = b''.join(os.fsencode(rel) + b'\0' for rel in sorted(paths))
    raw = git(root, 'check-ignore', '--stdin', '-z', stdin=data, allowed=(0, 1))
    ignored = {os.fsdecode(path) for path in raw.split(b'\0') if path}
    if not ignored.issubset(paths):
        raise WorkflowError('Unexpected path in Git ignore results')
    return ignored


def proof_digest(root, relative, *, legacy_sha=None):
    """Bind only portable, committable proof files. Older v2 records hashed raw bytes."""
    path = relative_path(root, relative, must_exist=True)
    rel = path.relative_to(root).as_posix()
    _check_no_symlinks_along(root, rel)
    if not path.is_file():
        raise WorkflowError('Proof artifact must be a regular repository file without symlinks')
    if git(root, 'check-ignore', '--no-index', '--', rel, allowed=(0, 1)).strip():
        raise WorkflowError('Proof artifact must be committable, not Git-ignored')
    if not 0 < path.stat().st_size <= 4 * 1024 * 1024:
        raise WorkflowError('Proof artifact must be nonempty and at most 4 MiB')
    if legacy_sha and digest(path.read_bytes()) == legacy_sha:
        return legacy_sha
    return canonical_file_digest(root, relative, path)


_GLOB_CHARS = ('*', '?', '[', ']')


def _has_glob(value):
    return isinstance(value, str) and any(ch in value for ch in _GLOB_CHARS)


def validate_protected_paths_config(integration):
    if 'protected_paths' not in integration:
        return
    paths = integration.get('protected_paths')
    if not isinstance(paths, list) or any(not _valid_rel_syntax(item) for item in paths):
        raise WorkflowError('integration.protected_paths must be an array of repository-relative paths')
    if any(_has_glob(item) for item in paths):
        raise WorkflowError('integration.protected_paths must use literal file/directory paths (e.g. ".github"), not glob patterns')


def check_protected_paths_escape(root, config):
    for item in (config.get('integration') or {}).get('protected_paths', ()):
        relative_path(root, item)


def _collect_locked_dir_files(root, dir_rel):
    # Query membership in one pass, without walking ignored cache directories
    # or starting one Git process per file. Retain both staged and new files.
    members = git(root, '--literal-pathspecs', 'ls-files', '-z', '--cached', '--others',
                  '--exclude-standard', '--', dir_rel)
    collected = []
    for rel in sorted({os.fsdecode(raw) for raw in members.split(b'\0') if raw}):
        _check_no_symlinks_along(root, rel)
        if not (root / rel).is_file():
            raise WorkflowError('Locked path must contain regular files only: ' + rel)
        collected.append(rel)
    if not collected:
        raise WorkflowError('Locked directory contains no committable non-ignored files: ' + dir_rel)
    return collected


def _lock_paths(locked_paths):
    return [raw.strip().rstrip('/') for raw in locked_paths]


def snapshot_locked_paths(root, locked_paths):
    """Expand files and non-ignored directory members into sorted {path, sha256} bindings."""
    if not locked_paths:
        return []
    explicit, files = set(), set()
    alg = _git_object_format(root)
    for cleaned in _lock_paths(locked_paths):
        if not _valid_rel_syntax(cleaned):
            raise WorkflowError('Contract locked_paths entries must be repository-relative paths')
        target = relative_path(root, cleaned, must_exist=True)
        rel = target.relative_to(root).as_posix()
        if _is_forbidden_lock_target(rel):
            raise WorkflowError('Contract locked_paths cannot target .workflow/tasks/ or .workflow/local/')
        _check_no_symlinks_along(root, rel)
        if target.is_file():
            explicit.add(rel)
        elif target.is_dir():
            files.update(_collect_locked_dir_files(root, rel))
        else:
            raise WorkflowError('Locked path must be a regular file or directory: ' + rel)
    ignored = _ignored_files(root, explicit)
    if ignored:
        raise WorkflowError('Locked file cannot be Git-ignored: ' + min(ignored))
    return [dict(path=path, sha256=canonical_file_digest(root, path, root / path, algorithm=alg))
            for path in sorted(files | explicit)]


def validate_contract_locked_paths(value, root):
    if 'locked_paths' not in value:
        return
    items = value.get('locked_paths')
    if not isinstance(items, list) or any(not isinstance(x, str) or not x.strip() for x in items):
        raise WorkflowError('Contract locked_paths must be a string array of repository-relative paths')
    snapshot_locked_paths(root, items)


def _current_locked_file_set(root, locked_paths):
    discovered = set()
    explicit = set()
    drifted = set()
    for cleaned in _lock_paths(locked_paths):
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
            explicit.add(rel)
        elif target.is_dir():
            try:
                discovered.update(_collect_locked_dir_files(root, rel))
            except WorkflowError:
                drifted.add(rel)
        else:
            drifted.add(rel)
    ignored = _ignored_files(root, explicit)
    return discovered | (explicit - ignored), drifted | ignored


def stale_locked_paths(root, task):
    """Return sorted locked paths whose content, type, or directory membership drifted since prepare."""
    recorded = (task or {}).get('locked') or []
    declared = ((task or {}).get('contract') or {}).get('locked_paths') or []
    if not recorded and not declared:
        return []
    stale = set()
    recorded_map = {}
    alg = _git_object_format(root)
    for row in recorded:
        rel = row['path']
        recorded_map[rel] = row['sha256']
        try:
            path = relative_path(root, rel)
            _check_no_symlinks_along(root, rel)
        except WorkflowError:
            stale.add(rel)
            continue
        if not path.is_file() or canonical_file_digest(root, rel, path, algorithm=alg) != row['sha256']:
            stale.add(rel)
    if declared:
        discovered, dir_drifted = _current_locked_file_set(root, declared)
        stale.update(dir_drifted)
        stale.update(discovered ^ set(recorded_map))
    return sorted(stale)


def _paths_in_commit(root, commit, paths):
    if not commit or not paths:
        return set()
    raw = git(root, '--literal-pathspecs', 'ls-tree', '-r', '--name-only', '-z', commit, '--', *paths)
    return {os.fsdecode(item) for item in raw.split(b'\0') if item}


def _baseline_config(root, merge_base):
    if not merge_base:
        return None, None
    for name in layout.NAMES:
        rel = f'{name}/config.toml'
        if rel not in _paths_in_commit(root, merge_base, (rel,)):
            continue
        try:
            raw = git(root, 'show', f'{merge_base}:{rel}')
            parsed = tomllib.loads(raw.decode('utf-8'))
        except (WorkflowError, OSError, ValueError):
            return None, 'baseline config.toml at merge_base could not be parsed'
        if isinstance(parsed, dict):
            return parsed, None
        return None, 'baseline config.toml at merge_base is invalid'
    return None, None


def _baseline_gate_prefixes(root, merge_base):
    present = _paths_in_commit(root, merge_base, DEFAULT_GATE_PATHS)
    if not present:
        return ()
    return tuple(prefix for prefix in DEFAULT_GATE_PATHS if any(in_scope(path, (prefix,)) for path in present))


def _effective_protected_paths(root, config, merge_base, *, include_baseline_gates=False):
    effective = set((config.get('integration') or {}).get('protected_paths') or ())
    base_cfg, _ = _baseline_config(root, merge_base)
    if isinstance(base_cfg, dict):
        base_protected = (base_cfg.get('integration') or {}).get('protected_paths') or ()
        if isinstance(base_protected, list):
            effective.update(item for item in base_protected if _valid_rel_syntax(item) and not _has_glob(item))
    if include_baseline_gates:
        effective.update(_baseline_gate_prefixes(root, merge_base))
    return sorted(effective)


def protected_branch_changes(root, config, code, *, include_baseline_gates=False, changed=None):
    protected = _effective_protected_paths(
        root, config, code.get('merge_base'), include_baseline_gates=include_baseline_gates,
    )
    if not protected:
        return []
    if changed is None:
        changed = branch_changes(root, code.get('merge_base'), code.get('changes', ()))
    return [path for path in changed if in_scope(path, protected)]


def classify_protected_changes(protected_modified, scope, *, root=None, task=None, merge_base=None):
    pinned = {row['path'] for row in (task or {}).get('locked') or ()}
    stale = set(stale_locked_paths(root, task)) if (root is not None and pinned) else set()
    baseline = _paths_in_commit(root, merge_base, protected_modified) if (root is not None and merge_base) else set()
    outside, review_only = [], []
    for path in protected_modified:
        is_new_locked = (
            path in pinned
            and path not in stale
            and path not in baseline
            and not in_scope(path, DEFAULT_GATE_PATHS)
        )
        if (scope and in_scope(path, scope)) or is_new_locked:
            review_only.append(path)
        else:
            outside.append(path)
    return outside, review_only


def _bootstrap_allowed_paths(root, merge_base):
    existing_gates = set(_baseline_gate_prefixes(root, merge_base))
    allowed = list(BOOTSTRAP_METADATA_PATHS)
    allowed.extend(path for path in DEFAULT_GATE_PATHS if path not in existing_gates)
    return allowed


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


def task_dependency_blockers(tree, label, *, root, config, policy_hash, runtime, code, cache=None):
    """Return unsatisfied workflow task dependencies declared in contract.dependencies."""
    row = tree.get(label)
    deps = ((row or {}).get('contract') or {}).get('dependencies') or ()
    blockers = []
    for dep in dict.fromkeys(d for d in deps if is_task_dependency_ref(d)):
        if dep == label:
            blockers.append(dict(task=dep, status='self_dependency'))
            continue
        upstream = tree.get(dep)
        if upstream is None:
            blockers.append(dict(task=dep, status='missing'))
            continue
        state = (upstream.get('execution') or {}).get('state') or 'unmanaged'
        if state in ('completed', 'archived'):
            from . import lifecycle
            if lifecycle.completion_problems(root, config, policy_hash, runtime, tree, upstream, code, cache):
                blockers.append(dict(task=dep, status='stale_completion'))
            continue
        blockers.append(dict(task=dep, status=state))
    return blockers


def dependency_cycle_problems(tree):
    """Visit each dependency edge once and give a concrete witness for each cyclic DFS tree."""
    edges = {
        label: tuple(dict.fromkeys(dep for dep in (row.get('contract') or {}).get('dependencies', ())
                                   if is_task_dependency_ref(dep) and dep in tree))
        for label, row in tree.items()
    }
    problems = [f'task dependency is self-referential: {node}' for node in edges if node in edges[node]]
    visited = set()
    for start in edges:
        if start in visited:
            continue
        visited.add(start)
        path = [start]
        active = {start: 0}
        stack = [iter(edges[start])]
        reported = False
        while stack:
            child = next(stack[-1], None)
            if child is None:
                stack.pop()
                del active[path.pop()]
            elif child not in visited:
                visited.add(child)
                active[child] = len(path)
                path.append(child)
                stack.append(iter(edges[child]))
            elif not reported and child in active and child != path[-1]:
                cycle = path[active[child]:] + [child]
                problems.append('task dependency cycle: ' + ' -> '.join(cycle))
                reported = True
    return problems


def guardrail_advisories(root, config):
    """Read-only setup hints for autonomous/cloud-session readiness; never fails doctor status."""
    advisories = []
    if not (config.get('integration') or {}).get('protected_paths'):
        advisories.append('no_protected_paths_configured')
    checks = config.get('checks') or {}
    if not checks:
        advisories.append('no_checks_configured')
    else:
        declared_layers = {cfg.get('layer') for cfg in checks.values() if cfg.get('layer')}
        if declared_layers and declared_layers.issubset({'static', 'unit'}):
            advisories.append('unit_or_static_checks_only')
    if not any(os.path.lexists(root / rel) for rel in ('.github/CODEOWNERS', 'CODEOWNERS', 'docs/CODEOWNERS')):
        advisories.append('codeowners_missing')
    if not any(os.path.lexists(root / rel) for rel in ('REVIEW.md', '.github/REVIEW.md')):
        advisories.append('review_guidelines_missing')
    return advisories


def _unbound_lifecycle_start_action(task, bound, session):
    state = ((task or {}).get('execution') or {}).get('state')
    if state not in ('planning', 'in_progress', 'paused'):
        return None
    active_session = sessions.selected(session)
    sid = active_session or '<session-id>'
    if active_session and bound:
        if bound.get('task_ref') != task.get('task_ref'):
            sid = '<new-session-id>'
        elif state == 'in_progress':
            return None
    return f'task start --session {sid} --task {task_label(task["task_ref"])}'


def _task_branch_review(root, config, task, code, handoff):
    changed = branch_changes(root, code.get('merge_base'), code.get('changes', ()))
    protected = protected_branch_changes(root, config, code, changed=changed)
    outside = _outside_scope(root, code, changed, _allowed_task_paths(root, code, task, handoff))
    return protected, outside


def _covered_by_peers(root, config, code, task, paths, *, tree=None):
    """Peer scopes explain ownership, never evidence or approval. Only count delivery participants."""
    from . import lifecycle, tasks
    selected = tasks.touched(root, code)
    if tree is None:
        tree = lifecycle.graph(root, config)
    peers = [path for name in selected if name != tasks.key(task['task_ref'])
             for path in ((tree.get(name.replace('-', ':', 1)) or {}).get('contract') or {}).get('scope', ())]
    return bool(paths) and all(in_scope(path, peers) for path in paths)


def resume_gate_projection(root, config, task, code, scope, *, tree, policy_hash, runtime,
                           bound=None, session=None, handoff=None):
    stale_locked = stale_locked_paths(root, task)
    protected_modified, outside = _task_branch_review(root, config, task, code, handoff)
    outside_protected, inside_protected = classify_protected_changes(
        protected_modified, scope, root=root, task=task, merge_base=code.get('merge_base'),
    )
    state = ((task or {}).get('execution') or {}).get('state')
    label = task_label(task['task_ref'])
    overlaps = (
        active_scope_overlaps(tree, focus_label=label)
        if tree and state in ('planning', 'in_progress') else []
    )
    blocked_by = (
        task_dependency_blockers(
            tree, label, root=root, config=config, policy_hash=policy_hash, runtime=runtime, code=code,
        )
        if tree and state not in ('completed', 'archived') else []
    )
    actions = []
    adopt_action = _unbound_lifecycle_start_action(task, bound, session)
    if adopt_action:
        actions.append(adopt_action)
    if blocked_by:
        actions.append('wait_for_upstream_task_dependencies: ' + ', '.join(row['task'] for row in blocked_by))
    if stale_locked:
        actions.append('restore_locked_paths_or_review_contract_update')
    if outside:
        actions.append('review_branch_changes_outside_task_scope')
    if outside_protected:
        actions.append('review_protected_changes_with_other_tasks'
                       if _covered_by_peers(root, config, code, task, outside_protected, tree=tree)
                       else 'revert_protected_paths_outside_scope')
    elif inside_protected:
        actions.append('request_integrator_review_for_protected_paths')
    if any(item['concurrent_in_progress'] for item in overlaps):
        actions.append('resolve_concurrent_in_progress_scope_overlap')
    return dict(
        stale_locked=stale_locked,
        branch_outside_scope=outside,
        protected_changes=protected_modified,
        scope_overlaps=overlaps,
        blocked_by=blocked_by,
    ), actions


def handoff_gate_checks(root, config, record, contract, code, blockers, unknowns, proofs):
    stale_locked = stale_locked_paths(root, record)
    if stale_locked:
        blockers.append('locked_acceptance_modified')
    scope = contract.get('scope', ()) if contract else ()
    protected, outside = _task_branch_review(root, config, record, code, proofs)
    if outside:
        # Other task contracts may cover these paths in a combined delivery.
        unknowns.append('branch_scope_review_required')
    outside_protected, inside_protected = classify_protected_changes(
        protected, scope,
        root=root, task=record, merge_base=code.get('merge_base'),
    )
    if outside_protected:
        if _covered_by_peers(root, config, code, record, outside_protected):
            unknowns.append('protected_peer_scope_review_required')
        else:
            blockers.append('protected_path_modified')
    elif inside_protected:
        unknowns.append('protected_gate_review_required')
    return stale_locked


def lifecycle_gate_blockers(root, config, row, code, problems):
    if stale_locked_paths(root, row):
        problems.append('locked_acceptance_modified')
    scope = (row.get('contract') or {}).get('scope', ())
    outside_protected, _ = classify_protected_changes(
        protected_branch_changes(root, config, code), scope,
        root=root, task=row, merge_base=code.get('merge_base'),
    )
    if outside_protected:
        problems.append('protected_path_modified')


def _proof_bindings(task, handoff):
    completion = (task.get('execution') or {}).get('completion') or {}
    yield from completion.get('review_sources', ())
    yield from (handoff or {}).get('proof_artifacts', ())
    yield from ((handoff or {}).get('independent_review') or {}).get('notes', ())


def stale_proofs(root, task, handoff):
    stale = set()
    for row in _proof_bindings(task, handoff):
        try:
            if proof_digest(root, row['path'], legacy_sha=row['sha256']) == row['sha256']:
                continue
        except (WorkflowError, OSError):
            pass
        stale.add(row['path'])
    return sorted(stale)


def handoff_drift(config, task, handoff, code, states):
    """Compare portable inputs rather than treating a historical readiness label as live."""
    reasons = []
    saved = handoff['code']
    if handoff['contract_sha256'] != task['contract_sha256']:
        reasons.append('contract_changed')
    if not records.same_revision(handoff, task):
        reasons.append('contract_revision_changed')
    if not code['fingerprint_complete'] or code_identity(saved) != code_identity(code):
        reasons.append('code_or_base_changed')
    if saved['dirty'] != code['dirty']:
        reasons.append('workspace_cleanliness_changed')
    if repository_identity(config, code) == 'mismatch':
        reasons.append('repository_mismatch')
    elif 'configured_repository_differs_from_git_remote' in handoff['blockers']:
        reasons.append('repository_match_changed')
    previous = handoff['checks']
    if set(previous) != set(states) or any(
            (previous[name].get('status'), previous[name].get('evidence')) != (state['status'], state['evidence'])
            for name, state in states.items()):
        reasons.append('evidence_changed')
    return reasons


def _allowed_task_paths(root, code, task, handoff):
    contract = task.get('contract') or {}
    allowed = list(contract.get('scope', ()))
    allowed.extend(contract.get('contracts', ()))
    allowed.extend(_lock_paths(contract.get('locked_paths', ())))
    allowed.extend(row['path'] for row in task.get('sources', ()))
    allowed.extend(row['path'] for row in task.get('locked', ()))
    # Attaching a pre-existing file documents it, but cannot expand the edit scope.
    proofs = {PurePosixPath(row['path']).as_posix() for row in _proof_bindings(task, handoff)}
    if proofs and code.get('merge_base'):
        existing = _paths_in_commit(root, code['merge_base'], sorted(proofs))
        allowed.extend(sorted(proofs - existing))
    return allowed


def _baseline_task_record(root, merge_base, name):
    if not merge_base:
        return None, None
    for folder in layout.NAMES:
        rel = f'{folder}/tasks/{name}/task.json'
        if rel not in _paths_in_commit(root, merge_base, (rel,)):
            continue
        try:
            raw = git(root, 'show', f'{merge_base}:{rel}')
            parsed = json.loads(raw.decode('utf-8'))
        except (WorkflowError, OSError, ValueError):
            return None, f'baseline task.json at merge_base could not be parsed: {rel}'
        if isinstance(parsed, dict):
            return parsed, None
        return None, f'baseline task.json at merge_base is invalid: {rel}'
    return None, None


def _baseline_locked_issues(root, merge_base, name, task):
    base_task, err = _baseline_task_record(root, merge_base, name)
    if err:
        return [err]
    if not isinstance(base_task, dict):
        return []
    base_locked = base_task.get('locked') or []
    if not base_locked:
        return []
    issues = []
    stale_base = stale_locked_paths(root, base_task)
    if stale_base:
        issues.append('baseline locked acceptance paths modified since merge_base: ' + ', '.join(stale_base))
    current_map = {row['path']: row['sha256'] for row in (task.get('locked') or ()) if isinstance(row, dict) and 'path' in row}
    dropped = sorted(
        row['path'] for row in base_locked
        if isinstance(row, dict) and current_map.get(row.get('path')) != row.get('sha256')
    )
    if dropped:
        issues.append('baseline locked acceptance paths removed or weakened in task contract: ' + ', '.join(dropped))
    # Equal hashes for today's files do not preserve a directory's membership lock.
    old_paths = _lock_paths((base_task.get('contract') or {}).get('locked_paths', ()))
    new_paths = _lock_paths((task.get('contract') or {}).get('locked_paths', ()))
    narrowed = sorted(path for path in old_paths if not in_scope(path, new_paths))
    if narrowed:
        issues.append('baseline locked path declarations removed or weakened: ' + ', '.join(narrowed))
    return issues


def _other_task_lock_issues(root, code, tree, touched, selected, changed):
    """Enforce baseline locks independently of PR task selection, including L0 changes."""
    issues = []
    selected = set(selected)
    by_name = {label.replace(':', '-', 1): row for label, row in tree.items()}
    for name in sorted(touched - selected):
        # An explicit --task must not hide a change to another task's contract.
        issues.extend(_baseline_locked_issues(root, code['merge_base'], name, by_name.get(name, {})))
    for name, row in by_name.items():
        if name in selected or name in touched or not row.get('locked'):
            continue
        # Untouched metadata is byte-identical to the baseline. Only compare this
        # branch's delta, without re-hashing historical tasks or their old evidence.
        paths = _lock_paths((row.get('contract') or {}).get('locked_paths', ()))
        pinned = {item['path'] for item in row['locked']}
        hits = [path for path in changed if path in pinned or in_scope(path, paths)]
        if hits:
            issues.append(f'baseline locked acceptance paths modified ({task_label(row["task_ref"])}): ' + ', '.join(hits))
    return issues


def _unowned_protected(root, code, tree, selected, protected):
    """Recompute joint ownership from current contracts, independently of advisory handoff text."""
    outside = protected
    for name in selected:
        task = tree.get(name.replace('-', ':', 1)) or {}
        scope = (task.get('contract') or {}).get('scope', ())
        outside, _ = classify_protected_changes(outside, scope, root=root, task=task,
                                                 merge_base=code.get('merge_base'))
        if not outside:
            break
    return outside


def _acceptance_issues(root, config, policy_hash, runtime, code, tree, task, coverage, strict):
    from . import lifecycle
    issues = []
    if coverage['manual'] and (strict or config['workflow_owner'] != 'trellis'):
        if lifecycle.completion_problems(root, config, policy_hash, runtime, tree, task, code):
            issues.append('manual acceptance requires current task completion and review evidence: '
                          + ', '.join(coverage['manual']))
    if strict:
        if not coverage['pairs'] and not coverage['gaps']:
            issues.append('independent acceptance requires an automated criterion')
        for reason, ids in coverage['gaps'].items():
            issues.append(f'independent acceptance {reason}: ' + ', '.join(ids))
    return issues


def _evaluate_one_task_gate(root, config, policy_hash, runtime, code, name, tree, *, allow_protected, require_independent):
    from . import tasks
    ref = task_ref(config, name.replace('-', ':', 1))
    task = tasks.load(root, ref)
    if not task or not task.get('contract'):
        return ['task contract missing'], [], None
    issues = []
    stale_src = tasks.stale_sources(root, task)
    if stale_src:
        issues.append('contract or referenced spec changed since prepare: ' + ', '.join(stale_src))
    stale_lock = stale_locked_paths(root, task)
    if stale_lock:
        issues.append('locked acceptance paths modified since prepare: ' + ', '.join(stale_lock))
    if not allow_protected:
        issues.extend(_baseline_locked_issues(root, code.get('merge_base'), name, task))
    states = tasks.check_states(config, ref, task, tasks.evidence(root, ref), code, policy_hash, runtime)
    if not states:
        issues.append('no verification checks configured')
    else:
        bad_checks = [f'{chk}={row["status"]}' for chk, row in states.items() if row['status'] != 'passed']
        if bad_checks:
            issues.append('checks not passed for current code: ' + ', '.join(bad_checks))
    criteria = tasks.acceptance_states(task, states)
    coverage = acceptance.coverage(config, task, criteria, stale_lock)
    issues.extend(_acceptance_issues(root, config, policy_hash, runtime, code, tree, task, coverage, require_independent))
    bad_ac = [row['id'] for row in criteria if row['status'] in ('pending', 'failed', 'unknown_check')]
    if bad_ac:
        issues.append('automated acceptance criteria not verified: ' + ', '.join(bad_ac))
    handoff = tasks.latest_handoff(root, ref)
    stale_artifacts = stale_proofs(root, task, handoff)
    if stale_artifacts:
        issues.append('proof or review artifacts changed or unavailable: ' + ', '.join(stale_artifacts))
    if not handoff:
        issues.append('handoff.json missing')
    else:
        drift = handoff_drift(config, task, handoff, code, states)
        if drift:
            issues.append('handoff is stale: ' + ', '.join(drift))
        if handoff.get('readiness') == 'not_ready' or handoff.get('blockers'):
            issues.append('handoff is not_ready: ' + ', '.join(handoff.get('blockers') or ['readiness=not_ready']))
    return issues, _allowed_task_paths(root, code, task, handoff), coverage


def _outside_scope(root, code, changed, allowed_paths):
    # Only query the baseline for bootstrap paths that actually changed.
    outside = [path for path in changed if not in_scope(path, allowed_paths)]
    bootstrap = (_bootstrap_allowed_paths(root, code.get('merge_base'))
                 if any(in_scope(path, DEFAULT_GATE_PATHS) for path in outside) else BOOTSTRAP_METADATA_PATHS)
    return [path for path in outside if not in_scope(path, bootstrap)]


def _check_branch_scope(root, code, tree, touched, gate_names, allowed_paths, allow_protected):
    problems = []
    changed = branch_changes(root, code.get('merge_base'), code.get('changes', ()))
    if not allow_protected:
        problems.extend(_other_task_lock_issues(root, code, tree, touched, gate_names, changed))
    if gate_names:
        outside = _outside_scope(root, code, changed, allowed_paths)
        if outside:
            problems.append('branch changes outside task scope: ' + ', '.join(outside))
    return problems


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


def _collect_workspace_gate_problems(root, config, code, allow_protected, trusted_base_ref=None):
    problems = []
    _, baseline_error = _baseline_config(root, code.get('merge_base'))
    if baseline_error:
        problems.append(baseline_error)
    if trusted_base_ref:
        try:
            configured_base = resolve_base(root, config['integration']['base_ref'])[0]
        except WorkflowError:
            configured_base = None
        if configured_base != code['base']:
            problems.append('configured integration.base_ref does not match trusted --base-ref')
    protected_modified = protected_branch_changes(root, config, code, include_baseline_gates=True)
    if protected_modified and not allow_protected:
        problems.append('protected paths modified without --allow-protected: ' + ', '.join(protected_modified))
    if code['dirty'] or code['task_metadata_changes']:
        problems.append('uncommitted changes present; commit or discard before passing gate')
    if any(code['conflicts'].values()):
        problems.append('unresolved Git conflicts')
    if code['git_operation']:
        problems.append('unfinished Git operation: ' + code['git_operation'])
    if not code['fingerprint_complete']:
        problems.append('workspace fingerprint is incomplete')
    if config['integration'].get('require_fresh_base') and not code['base_is_ancestor']:
        problems.append('integration base_ref is not an ancestor of HEAD (in CI ensure git checkout fetch-depth: 0)')
    return problems, protected_modified


def _evaluate_gate_tasks(result, root, config, policy_hash, runtime, code, gate_names, tree, *,
                         allow_protected, require_independent):
    report_map = {row['task']: row for row in result['tasks']}
    allowed_paths = []
    for name in gate_names:
        try:
            task_issues, task_allowed, coverage = _evaluate_one_task_gate(
                root, config, policy_hash, runtime, code, name, tree, allow_protected=allow_protected,
                require_independent=require_independent,
            )
        except WorkflowError as exc:
            task_issues, task_allowed, coverage = [str(exc)], [], None
        allowed_paths.extend(task_allowed)
        if name in report_map:
            report_map[name]['problems'].extend(task_issues)
        else:
            row = dict(task=name, problems=list(task_issues))
            result['tasks'].append(row)
            report_map[name] = row
        if coverage is not None:
            report_map[name]['acceptance_coverage'] = coverage
    return allowed_paths


def evaluate_gate(result, root, config, policy_hash, tree, *, explicit=None, gate=False,
                  require_task=False, require_independent=False, allow_protected=False,
                  disallow_scope_overlap=False, base_ref=None):
    require_task = require_task or require_independent
    if not gate:
        if require_task or allow_protected or disallow_scope_overlap or base_ref:
            raise WorkflowError('--require-task, --require-independent, --allow-protected, --disallow-scope-overlap, and --base-ref require --gate')
        return result
    from . import policy as policy_mod, tasks
    if policy_hash is None:
        _, policy_hash = policy_mod.load(root)
    effective_base_ref = policy_mod.validate_base_ref(base_ref) if base_ref is not None else config['integration']['base_ref']
    runtime = policy_mod.runtime_identity()
    code = inspect(root, effective_base_ref)
    gate_problems, protected_modified = _collect_workspace_gate_problems(
        root, config, code, allow_protected, trusted_base_ref=base_ref,
    )

    touched = set(tasks.touched(root, code))
    gate_names = [tasks.key(task_ref(config, explicit))] if explicit else sorted(touched)
    if require_task and not touched.intersection(gate_names):
        gate_problems.append('no task record touched on this branch (--require-task)')
    if require_independent and touched.difference(gate_names):
        gate_problems.append('--require-independent must evaluate all touched tasks')

    allowed_paths = _evaluate_gate_tasks(
        result, root, config, policy_hash, runtime, code, gate_names, tree, allow_protected=allow_protected,
        require_independent=require_independent,
    )
    if gate_names and allow_protected and protected_modified:
        unowned = _unowned_protected(root, code, tree, gate_names, protected_modified)
        if unowned:
            gate_problems.append('protected changes outside selected task scopes: ' + ', '.join(unowned))
    gate_problems.extend(_check_branch_scope(root, code, tree, touched, gate_names, allowed_paths, allow_protected))
    overlaps = active_scope_overlaps(tree)
    _check_gate_overlaps(overlaps, disallow_scope_overlap, gate_problems)

    result['problems'].extend(gate_problems)
    has_any_problem = bool(result['problems']) or any(row['problems'] for row in result['tasks'])
    result['status'] = 'attention_required' if has_any_problem else 'ok'
    result['gate'] = dict(
        enabled=True,
        passed=not has_any_problem,
        base_ref=effective_base_ref,
        head=code['head'],
        base=code['base'],
        tree_sha256=code['tree_sha256'],
        evaluated_tasks=[_safe_gate_label(config, name) for name in gate_names],
        protected_changes=protected_modified,
        scope_overlaps=overlaps,
        allow_protected=bool(allow_protected),
        require_task=bool(require_task),
        require_independent=bool(require_independent),
        disallow_scope_overlap=bool(disallow_scope_overlap),
    )
    return result
