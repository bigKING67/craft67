"""Run a locked check on two file sets, with only selected source files replaced."""
from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import tempfile

from . import acceptance, layout, workspace
from .models import WorkflowError, canonical, digest

_LIMIT = 32 * 1024 * 1024
_COMMIT = re.compile(r'(?:[0-9a-f]{40}|[0-9a-f]{64})')


def _literal(value):
    if not isinstance(value, str) or not value or value != value.strip():
        return False
    path = PurePosixPath(value)
    forbidden = {'.git', *layout.NAMES, '..'}
    return (bool(path.parts) and value == path.as_posix() and not path.is_absolute()
            and not PureWindowsPath(value).drive and not any(c in value for c in '\0\n\r\\:*?[]')
            and all(part.casefold() not in forbidden and not part.endswith(('.', ' ')) for part in path.parts))


def _paths(paths):
    return (isinstance(paths, list) and bool(paths) and all(map(_literal, paths))
            and len(set(map(str.casefold, paths))) == len(paths))


def validate(check):
    spec = check.get('regression')
    if (not isinstance(spec, dict) or set(spec) != {'commit', 'paths'}
            or not isinstance(spec['commit'], str) or not _COMMIT.fullmatch(spec['commit'])):
        raise WorkflowError('regression requires a full lowercase commit ID and paths')
    inputs = check.get('input_paths')
    if (not _paths(inputs) or not _paths(spec['paths']) or not set(spec['paths']).issubset(inputs)):
        raise WorkflowError('regression paths must be literal files listed in input_paths')
    script = acceptance._script(check)
    if (check.get('layer') != 'eval' or check.get('hermetic') is not True
            or script not in inputs or script in spec['paths'] or 'negative_controls' in check):
        raise WorkflowError('regression requires a hermetic eval with a fixed direct script and no negative_controls')


def _pinned_commit(root, commit):
    algorithm = workspace.git(root, 'rev-parse', '--show-object-format').strip()
    if (len(commit) != {b'sha1': 40, b'sha256': 64}.get(algorithm)
            or workspace.git(root, '--no-replace-objects', 'rev-parse', '--verify', '--end-of-options',
                             commit + '^{commit}').strip() != commit.encode('ascii')
            or not workspace.succeeds(root, '--no-replace-objects', 'merge-base', '--is-ancestor', commit, 'HEAD')):
        raise WorkflowError('regression commit must be a full locally available ancestor ID')
    return algorithm.decode('ascii')


def _canonical(root, name, raw, algorithm):
    # Mirror the task lock's CRLF rule, but hash the exact bytes we captured.
    if b'\r\n' in raw:
        lf = raw.replace(b'\r\n', b'\n')
        oid = workspace.git(root, 'hash-object', '--path=' + name, '--stdin', stdin=raw).strip()
        if oid == workspace._blob_id(algorithm, lf).encode('ascii'):
            return lf
    return raw


def _tracked(root, names):
    raw = workspace.git(root, '--literal-pathspecs', 'ls-files', '-s', '-z', '--', *names)
    tracked = set()
    for entry in raw.split(b'\0')[:-1]:
        meta, _, path = entry.partition(b'\t')
        mode, _, stage = meta.split()
        if mode in (b'100644', b'100755') and stage == b'0':
            tracked.add(os.fsdecode(path))
    if tracked != set(names):
        raise WorkflowError('regression input_paths must name individually tracked regular files')


def _read(root, name, remaining):
    path = root
    for part in PurePosixPath(name).parts:
        path = path / part
        if layout.unsafe(path):
            raise WorkflowError('regression inputs cannot be symlinks or reparse points')
    if not path.is_file() or path.stat().st_size > remaining:
        raise WorkflowError('regression inputs require regular files within 32 MiB per snapshot')
    with path.open('rb') as stream:
        data = stream.read(remaining + 1)
    if len(data) > remaining:
        raise WorkflowError('regression input changed size')
    return data


def _historical(root, commit, name, remaining):
    def git(*args):
        return workspace.git(root, '--no-replace-objects', '--literal-pathspecs', *args)

    raw = git('ls-tree', '-z', commit, '--', name)
    meta, _, path = raw.partition(b'\t')
    if path != os.fsencode(name) + b'\0' or not meta.startswith((b'100644 blob ', b'100755 blob ')):
        raise WorkflowError('regression historical path must be a regular blob at the pinned commit')
    oid = meta.split()[2].decode('ascii')
    if int(git('cat-file', '-s', oid)) > remaining:
        raise WorkflowError('regression historical inputs exceed 32 MiB')
    return git('cat-file', 'blob', oid)


def _identity(files):
    return digest(canonical({name: digest(data) for name, data in files.items()}))


@dataclass(frozen=True)
class Snapshots:
    current: dict
    historical: dict
    receipt: dict

    @contextmanager
    def directory(self, historical):
        files = self.historical if historical else self.current
        with tempfile.TemporaryDirectory(prefix='wc-check-') as temp:
            root = Path(temp).resolve()
            for name, data in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(data)
            yield root
            if layout.unsafe(root) or any(_read(root, name, len(data)) != data for name, data in files.items()):
                raise WorkflowError('regression input changed during execution')


def capture(root, check, task=None):
    spec = check['regression']
    commit = spec['commit']
    algorithm = _pinned_commit(root, commit)
    _tracked(root, check['input_paths'])
    current, historical = {}, {}
    left = old_left = _LIMIT
    for name in check['input_paths']:
        raw = _read(root, name, left)
        data = _canonical(root, name, raw, algorithm)
        current[name] = data
        left -= len(raw)
        old = _historical(root, commit, name, old_left) if name in spec['paths'] else data
        if len(old) > old_left:
            raise WorkflowError('regression historical inputs exceed 32 MiB')
        historical[name] = old
        old_left -= len(old)
    if current == historical:
        raise WorkflowError('regression requires a change from the historical inputs')
    script = acceptance._script(check)
    locks = {r['path']: r['sha256'] for r in (task or {}).get('locked', ())}
    if script not in locks or any(digest(current[k]) != locks[k] for k in current.keys() & locks.keys()):
        raise WorkflowError('regression requires a task with a current locked evaluation script')
    if locks.keys() & set(spec['paths']):
        raise WorkflowError('regression cannot replace a locked acceptance input')
    return Snapshots(current, historical, dict(commit=commit, current_sha256=_identity(current),
                                              historical_sha256=_identity(historical)))


def identities(root, checks, task, *, strict=False):
    result = {}
    for name, cfg in checks.items():
        if 'regression' in cfg:
            if root is None:
                result[name] = None
                continue
            try:
                result[name] = capture(Path(root), cfg, task).receipt
            except (OSError, ValueError, WorkflowError):
                if strict:
                    raise
                result[name] = None
    return result


def matches(check, observed, identity):
    if 'regression' not in check:
        return True
    rows = observed.get('negative_controls') or []
    return bool(identity and len(rows) == 1 and rows[0].get('regression') == identity)


def valid(value):
    return (isinstance(value, dict) and set(value) == {'commit', 'current_sha256', 'historical_sha256'}
            and isinstance(value['commit'], str) and _COMMIT.fullmatch(value['commit'])
            and all(isinstance(value[k], str) and re.fullmatch(r'[0-9a-f]{64}', value[k])
                    for k in ('current_sha256', 'historical_sha256'))
            and value['current_sha256'] != value['historical_sha256'])
