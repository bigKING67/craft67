"""Read the entire Git root; create new worktrees only on explicit request."""
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.parse import urlsplit, urlunsplit

from . import layout
from .models import WorkflowError, canonical, digest


def git(root, *args, allowed=(0,), stdin=None):
    try:
        result = subprocess.run(['git', '-C', str(root), *args], capture_output=True, input=stdin,
                                timeout=30, env=dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1'))
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise WorkflowError('Git unavailable or timed out') from exc
    if result.returncode not in allowed:
        # Raw stderr may contain credential-bearing remote URLs.
        raise WorkflowError(f'Git {args[0]} failed (exit {result.returncode})')
    return result.stdout


def succeeds(root, *args):
    try:
        git(root, *args)
        return True
    except WorkflowError:
        return False


def root_for(path):
    return Path(os.fsdecode(git(path, 'rev-parse', '--show-toplevel')).strip()).resolve()


def resolve(root, ref):
    if not ref or ref.startswith('-') or any(c in ref for c in '\n\r\0'):
        raise WorkflowError('Invalid Git revision')
    value = git(root, 'rev-parse', '--verify', '--end-of-options', ref + '^{commit}')
    return value.decode().strip()


def resolve_base(root, ref, *, remotes=None):
    """Resolve integration.base_ref; an absent local branch may use its only remote-tracking copy.

    A member who cloned a task branch has origin/main but no local main.
    """
    if not ref or ref.startswith('-') or any(c in ref for c in '\n\r\0'):
        raise WorkflowError('Invalid Git revision')
    resolved = git(root, 'rev-parse', '--verify', '-q', '--end-of-options', ref + '^{commit}', allowed=(0, 1, 128))
    if resolved.strip():
        return resolved.decode().strip(), ref
    if ref and not ref.startswith(('-', 'refs/')) and succeeds(root, 'check-ref-format', f'refs/heads/{ref}'):
        if remotes is None:
            remotes = git(root, 'remote').decode().split()
        # An explicit remote/name must not fall back to another remote's branch
        # named remote/name. Slashes in ordinary branch names remain valid.
        candidates = [] if '/' in ref and ref.split('/', 1)[0] in remotes else remotes
        found = []
        for name in candidates:
            oid = git(root, 'rev-parse', '--verify', '-q', '--end-of-options', f'refs/remotes/{name}/{ref}^{{commit}}',
                      allowed=(0, 1, 128)).decode().strip()
            if oid:
                found.append((oid, f'{name}/{ref}'))
        if len(found) == 1:
            return found[0]
    raise WorkflowError(f'integration.base_ref "{ref}" does not resolve in this clone; fetch it, or set base_ref '
                        f'to a remote-tracking ref such as origin/{ref}')


def safe_remote(value):
    if '://' in value:
        url = urlsplit(value)
        host = url.hostname or ''
        try:
            port = f':{url.port}' if url.port else ''
        except ValueError:
            return '<invalid remote>'
        return urlunsplit((url.scheme, host + port, url.path, '', ''))
    # SCP-style ssh remote: username is not needed in a shared artifact.
    return value.split('@', 1)[-1].split('?', 1)[0].split('#', 1)[0]


def paths_from_status(raw):
    fields = raw.split(b'\0')
    changes = []
    i = 0
    while i < len(fields) and fields[i]:
        item = fields[i]
        code, path = item[:2].decode('ascii'), os.fsdecode(item[3:])
        entry = dict(status=code, path=path)
        if 'R' in code or 'C' in code:
            i += 1
            entry['from'] = os.fsdecode(fields[i])
        changes.append(entry)
        i += 1
    return changes


CODE_PATHS = ('--', '.', *(':(exclude)' + path for path in layout.TASK_PATHS))


def in_scope(path, scope):
    # Git emits canonical POSIX paths. Keep the hashed contract bytes unchanged.
    path = PurePosixPath(path).as_posix()
    for item in scope:
        prefix = PurePosixPath(item).as_posix()
        if path == prefix or path.startswith(prefix + '/'):
            return True
    return False


def branch_changes(root, merge_base, changes=(), *, head='HEAD'):
    """Committed changes since merge_base plus uncommitted working-tree paths (excluding task records)."""
    names = set()
    if merge_base:
        raw = git(root, 'diff', '--no-renames', '--name-only', '-z', merge_base, head, *CODE_PATHS)
        names.update(os.fsdecode(path) for path in raw.split(b'\0') if path)
    for item in changes:
        names.add(item['path'])
        if item.get('from'):
            names.add(item['from'])
    return sorted(names)


def _blob_id(algorithm, data):
    blob = hashlib.new(algorithm, b'blob %d\0' % len(data))
    blob.update(data)
    return blob.hexdigest()


def _tree(root, changes, algorithm):
    """Content identity of the working tree, excluding Workflow Craft task metadata.

    Equal content gives an equal hash whether it is committed, staged or only in the
    working tree, so committing task evidence does not invalidate the evidence itself.
    """
    if algorithm not in ('sha1', 'sha256'):
        return None, False
    file_mode = None
    entries, complete, regular = {}, True, []
    for row in git(root, 'ls-files', '-s', '-z', *CODE_PATHS).split(b'\0'):
        if not row:
            continue
        meta, path = row.split(b'\t', 1)
        mode, oid, stage = meta.decode().split()
        if stage != '0':
            complete = False  # Unresolved merge entries have no single content.
        entries[os.fsdecode(path)] = (mode, oid)
    for item in changes:
        for name in filter(None, (item.get('from'), item['path'])):
            path = root / name
            if path.is_symlink():
                entries[name] = ('120000', _blob_id(algorithm, os.fsencode(os.readlink(path))))
            elif path.is_file():
                if file_mode is None:
                    file_mode = git(root, 'config', '--bool', 'core.fileMode', allowed=(0, 1)).decode().strip() != 'false'
                indexed = entries.get(name, ('100644',))[0]
                mode = ('100755' if os.stat(path).st_mode & 0o100 else '100644') if file_mode else indexed
                entries[name] = (mode, None)
                regular.append(name)
            elif path.exists():
                complete = False  # Dirty submodule/nested repository contents are not bound.
            else:
                entries.pop(name, None)
    if regular:
        # Same clean filters (eol, LFS) Git applies on add; without -w no Git objects are written.
        names = sorted(set(regular))
        if any('\n' in name for name in names):
            return None, False
        oids = git(root, 'hash-object', '--stdin-paths', stdin=os.fsencode('\n'.join(names)) + b'\n').decode().split()
        if len(oids) != len(names):
            return None, False
        for name, oid in zip(names, oids):
            entries[name] = (entries[name][0], oid)
    return digest(canonical(sorted([path, *value] for path, value in entries.items()))), complete


def scoped(snapshot, scope):
    """Project both sides of a rename without repeating the worktree scan."""
    paths = dict.fromkeys(name for item in snapshot['changes']
                          for name in (item['path'], item.get('from') if 'R' in item['status'] else None) if name)
    return dict(snapshot,
                outside_scope=[path for path in paths if scope and not in_scope(path, scope)],
                staged_outside_scope=[path for path in snapshot['staged'] if scope and not in_scope(path, scope)])


def _git_context(root, *, with_head=False):
    # Use the current worktree's administrative directory, not the shared common dir.
    revision = ('--verify', '--end-of-options', 'HEAD^{commit}') if with_head else ()
    raw = git(root, 'rev-parse', '--show-object-format', '--absolute-git-dir', *revision)
    algorithm, _, directory = raw.removesuffix(b'\n').partition(b'\n')
    head = None
    if with_head:
        directory, _, oid = directory.rpartition(b'\n')
        head = oid.decode('ascii')
        if not re.fullmatch(r'(?:[0-9a-f]{40}|[0-9a-f]{64})', head):
            raise WorkflowError('Cannot resolve HEAD')
    git_dir = Path(os.fsdecode(directory))
    if not git_dir.is_absolute():
        raise WorkflowError('Cannot locate the Git worktree state')
    return algorithm.decode('ascii'), git_dir, head


def _operation(git_dir):
    markers = (('rebase-merge', 'rebase'), ('rebase-apply', 'rebase_or_am'), ('MERGE_HEAD', 'merge'),
               ('CHERRY_PICK_HEAD', 'cherry_pick'), ('REVERT_HEAD', 'revert'), ('sequencer/todo', 'sequencer'))
    return next((name for marker, name in markers if os.path.lexists(git_dir / marker)), None)


def _unmerged(rows):
    return sorted(row['path'] for row in rows if row['status'] in ('DD', 'AU', 'UD', 'UA', 'DU', 'AA', 'UU'))


def require_settled(root, snapshot=None):
    if snapshot is None:
        pending = _operation(_git_context(root)[1]) or git(root, 'ls-files', '--unmerged', '-z')
    else:
        pending = snapshot.get('git_operation') or any(snapshot.get('conflicts', {}).values())
    if pending:
        raise WorkflowError('Unresolved Git conflicts or unfinished Git operation; inspect git status and resume first')


def _pathspec_status(root, status):
    return (paths_from_status(git(root, *status, *CODE_PATHS)),
            paths_from_status(git(root, *status, '--no-renames', '--', *layout.TASK_PATHS)))


def _status(root):
    """Read code and task metadata together unless pathspecs can change rename matching."""
    status = ('status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignore-submodules=none')
    # Match ls-files' interpretation of CODE_PATHS even with non-default Git pathspec semantics.
    if any(key in os.environ for key in ('GIT_LITERAL_PATHSPECS', 'GIT_ICASE_PATHSPECS',
                                         'GIT_GLOB_PATHSPECS', 'GIT_NOGLOB_PATHSPECS')):
        return _pathspec_status(root, status)
    rows = paths_from_status(git(root, *status, '--', '.'))
    changes, metadata = [], []
    for row in rows:
        path = row['path']
        # A cross-boundary rename can otherwise hide either the deletion or the addition.
        # Even unpaired additions/deletions can change Git's rename limit for a pathspec.
        if any(flag in row['status'] for flag in 'RCAD'):
            return _pathspec_status(root, status)
        is_task = any(path == folder or path.startswith(folder + '/') for folder in layout.TASK_PATHS)
        (metadata if is_task else changes).append(row)
    return changes, metadata


def inspect(root, base_ref, scope=()):
    algorithm, git_dir, head = _git_context(root, with_head=True)
    remote_names = git(root, 'remote').decode().splitlines()
    base, resolved_ref = resolve_base(root, base_ref, remotes=remote_names)
    branch = git(root, 'symbolic-ref', '--short', '-q', 'HEAD', allowed=(0, 1)).decode().strip() or None
    changes, metadata = _status(root)
    task_changes = [row['path'] for row in metadata]
    conflicts = dict(code=_unmerged(changes), task_metadata=_unmerged(metadata))
    operation = _operation(git_dir)
    tree, complete = (None, False) if operation or any(conflicts.values()) else _tree(root, changes, algorithm)
    # A clean index needs no second index-to-HEAD scan. Preserve Git's own
    # no-renames diff for all staged or ambiguous cases, including conflicts.
    if any(row['status'][0] not in (' ', '?') or 'R' in row['status'] or 'C' in row['status']
           for row in changes):
        staged_raw = git(root, 'diff', '--cached', '--no-renames', '--name-only', '-z', *CODE_PATHS)
        staged = [os.fsdecode(path) for path in staged_raw.split(b'\0') if path]
    else:
        staged = []
    remotes = {}
    for name in remote_names:
        url = git(root, 'remote', 'get-url', name).decode().strip()
        remotes[name] = safe_remote(url)
    merge_base = git(root, 'merge-base', base, head, allowed=(0, 1)).decode().strip() or None
    shared = [item['path'] for item in changes if item['path'] in ('catalog.json', 'package-lock.json', 'uv.lock', '.cnb.yml')
              or item['path'].startswith(('.github/', '.gitea/', 'migrations/'))]
    snapshot = dict(root=str(root), head=head, base=base, base_ref=base_ref, base_ref_resolved=resolved_ref, branch=branch,
                    base_is_ancestor=merge_base == base, merge_base=merge_base, remote_freshness='unverified',
                    remotes=remotes, dirty=bool(changes), changes=changes, shared_paths=shared, staged=staged,
                    git_operation=operation, conflicts=conflicts, task_metadata_changes=task_changes,
                    tree_sha256=tree, fingerprint_complete=complete and tree is not None)
    return scoped(snapshot, scope)


def code_identity(snapshot):
    return {key: snapshot.get(key) for key in ('tree_sha256', 'base', 'fingerprint_complete')}


def portable(snapshot):
    """Code facts safe to commit: no local absolute paths, remotes or file listings."""
    return {key: snapshot.get(key) for key in ('branch', 'head', 'base', 'base_ref', 'base_is_ancestor',
                                                'tree_sha256', 'fingerprint_complete', 'dirty')}


def repository_identity(config, snapshot):
    """Match the configured platform to a Git remote without probing SSH aliases/network."""
    source = config.get('coordination')
    if not source:
        return 'not_configured'
    expected = urlsplit(source['base_url'])
    repo = source['repository'].strip('/').lower()
    paths = {repo, expected.path.strip('/').lower() + '/' + repo}
    known_mismatch = False
    for remote in snapshot['remotes'].values():
        if '://' in remote:
            parts = urlsplit(remote)
            host, path = parts.hostname, parts.path.strip('/')
        elif ':' in remote and not remote.startswith('/'):
            host, path = remote.split(':', 1)
        else:
            continue
        if host and host.lower() == expected.hostname.lower():
            if path.removesuffix('.git').lower() in paths:
                return 'matched'
            known_mismatch = True
    return 'mismatch' if known_mismatch else 'unverified'


def create(root, destination, branch, base_ref, apply=False):
    destination = Path(destination).expanduser().absolute()
    if destination.exists() or destination.is_symlink():
        raise WorkflowError('Worktree destination already exists')
    if destination.resolve().is_relative_to(root.resolve()):
        raise WorkflowError('Create a sibling worktree, not one nested inside the current repository')
    if any(p.is_symlink() for p in (destination, *destination.parents)):
        raise WorkflowError('Worktree destination cannot traverse symlinks')
    if not destination.parent.is_dir():
        raise WorkflowError('Worktree parent directory must already exist')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/-]*', branch):
        raise WorkflowError('Invalid branch name')
    git(root, 'check-ref-format', '--branch', branch)
    base = resolve_base(root, base_ref)[0]
    plan = dict(action='create_worktree', destination=str(destination), branch=branch, base=base,
                applied=False, service_isolation='not_provided')
    if apply:
        git(root, 'worktree', 'add', '-b', branch, str(destination), base)
        plan['applied'] = True
    return plan


def _parse_worktrees(raw):
    entries, current = [], {}
    for token in raw.split(b'\0'):
        if not token:
            if current:
                entries.append(current)
                current = {}
            continue
        text = os.fsdecode(token)
        key, _, value = text.partition(' ')
        if key == 'worktree':
            if current:
                entries.append(current)
            current = dict(path=value, head=None, branch=None, detached=False, bare=False, locked=False, prunable=False)
        elif key == 'HEAD':
            current['head'] = value
        elif key == 'branch':
            current['branch'] = value.removeprefix('refs/heads/')
        elif key in ('detached', 'bare', 'locked', 'prunable'):
            current[key] = True
    if current:
        entries.append(current)
    return entries


def _worktree_bindings(wt_path):
    """Read active workflow bindings inside a worktree without creating or modifying files."""
    from .models import read_json, task_label
    found = [wt_path / name for name in layout.NAMES if os.path.lexists(wt_path / name)]
    if not found:
        return dict(active_sessions=0, has_workspace_binding=False, tasks=[], status='none')
    if len(found) > 1 or layout.unsafe(found[0]) or not found[0].is_dir():
        return dict(active_sessions=0, has_workspace_binding=False, tasks=[], status='unsafe')
    local = found[0] / 'local'
    if not os.path.lexists(local):
        return dict(active_sessions=0, has_workspace_binding=False, tasks=[], status='none')
    if layout.unsafe(local) or not local.is_dir():
        return dict(active_sessions=0, has_workspace_binding=False, tasks=[], status='unsafe')
    active_sessions = 0
    has_binding = False
    bound_tasks = set()
    try:
        binding_file = local / 'binding.json'
        if os.path.lexists(binding_file):
            if layout.unsafe(binding_file) or not binding_file.is_file():
                return dict(active_sessions=0, has_workspace_binding=False, tasks=[], status='unsafe')
            data = read_json(binding_file)
            if isinstance(data, dict) and data.get('cleared') is not True:
                has_binding = True
                if data.get('task_ref'):
                    bound_tasks.add(task_label(data['task_ref']))
        sessions_dir = local / 'sessions'
        if os.path.lexists(sessions_dir):
            if layout.unsafe(sessions_dir) or not sessions_dir.is_dir():
                return dict(active_sessions=0, has_workspace_binding=False, tasks=[], status='unsafe')
            for item in sorted(sessions_dir.glob('*.json')):
                if layout.unsafe(item) or not item.is_file():
                    return dict(active_sessions=0, has_workspace_binding=False, tasks=[], status='unsafe')
                data = read_json(item)
                if isinstance(data, dict) and data.get('cleared') is not True:
                    active_sessions += 1
                    if data.get('task_ref'):
                        bound_tasks.add(task_label(data['task_ref']))
    except (WorkflowError, OSError):
        return dict(active_sessions=0, has_workspace_binding=False, tasks=[], status='unreadable')
    return dict(active_sessions=active_sessions, has_workspace_binding=has_binding,
                tasks=sorted(bound_tasks), status='ok')


def audit(root, base_ref):
    """Read-only inventory and cleanup classification for all Git worktrees."""
    base, resolved_ref = resolve_base(root, base_ref)
    raw = git(root, 'worktree', 'list', '--porcelain', '-z')
    entries = _parse_worktrees(raw)
    status_args = ('status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignore-submodules=none')
    rows, counts = [], {}
    for index, entry in enumerate(entries):
        wt_path = Path(entry['path'])
        is_main = index == 0
        exists = wt_path.exists()
        unsafe_path = layout.unsafe(wt_path) or (exists and not wt_path.is_dir())
        wip_count = None
        untracked_count = None
        merged = None
        bindings = dict(active_sessions=0, has_workspace_binding=False, tasks=[], status='not_checked')
        if exists and not unsafe_path and not entry['bare'] and not entry['prunable']:
            bindings = _worktree_bindings(wt_path)
            try:
                changes = paths_from_status(git(wt_path, *status_args))
                untracked_count = sum(1 for item in changes if item['status'] == '??')
                wip_count = len(changes) - untracked_count
            except WorkflowError:
                wip_count = untracked_count = None
            head = entry.get('head')
            if head and re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', head):
                merged = succeeds(root, 'merge-base', '--is-ancestor', '--end-of-options', head, base)
        if is_main:
            bucket = 'main_worktree'
        elif entry['prunable'] or not exists:
            bucket = 'prunable_missing'
        elif entry['locked']:
            bucket = 'locked'
        elif entry['bare'] or unsafe_path or wip_count is None or bindings['status'] in ('unsafe', 'unreadable'):
            bucket = 'unknown'
        elif bindings['active_sessions'] > 0 or bindings['has_workspace_binding']:
            bucket = 'in_use_session'
        elif wip_count > 0:
            bucket = 'wip_uncommitted'
        elif untracked_count > 0:
            bucket = 'untracked_only'
        elif merged is not True:
            bucket = 'unmerged'
        else:
            bucket = 'safe_to_prune_candidate'
        counts[bucket] = counts.get(bucket, 0) + 1
        rows.append(dict(path=entry['path'], is_main=is_main, branch=entry['branch'], head=entry['head'],
                         detached=entry['detached'], bare=entry['bare'], locked=entry['locked'],
                         prunable=entry['prunable'], exists=exists, wip_count=wip_count,
                         untracked_count=untracked_count, merged_into_base=merged,
                         active_sessions=bindings['active_sessions'],
                         has_workspace_binding=bindings['has_workspace_binding'],
                         bound_tasks=bindings['tasks'], bucket=bucket))
    return dict(action='audit_worktrees', status='ok', base_ref=base_ref, base_ref_resolved=resolved_ref,
                base=base, total=len(rows), by_bucket=dict(sorted(counts.items())), worktrees=rows,
                advisory_only=True, deletes_nothing=True,
                note='advisory only; verify active host sessions/chats and uncommitted files before running git worktree remove')
