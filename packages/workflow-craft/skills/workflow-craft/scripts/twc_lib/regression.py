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
_BATCH = 2 * 1024 * 1024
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


def _entries(root, commit, paths, remaining):
    # Bound the whole historical snapshot before asking Git for any bodies.
    raw = workspace.git(root, '--no-replace-objects', '--literal-pathspecs',
                        'ls-tree', '-l', '-z', commit, '--', *paths)
    entries = {}
    for entry in raw.split(b'\0')[:-1]:
        meta, _, path = entry.partition(b'\t')
        fields = meta.split()
        name = os.fsdecode(path)
        if (len(fields) != 4 or fields[0] not in (b'100644', b'100755') or fields[1] != b'blob'
                or not fields[3].isdigit() or name in entries):
            raise WorkflowError('regression historical path must be a regular blob at the pinned commit')
        size = int(fields[3])
        remaining -= size
        if remaining < 0:
            raise WorkflowError('regression historical inputs exceed 32 MiB')
        entries[name] = (fields[2], size)
    if not raw.endswith(b'\0') or entries.keys() != set(paths):
        raise WorkflowError('regression historical paths do not match the pinned commit')
    return entries


def _historical(root, commit, paths, remaining, algorithm):
    entries = _entries(root, commit, paths, remaining)
    # communicate() may copy its entire stdout. Group small blobs and fetch
    # oversized ones individually, largest first, before retaining other bodies.
    result, batch, total = {}, {}, 0
    for name, (oid, size) in sorted(entries.items(), key=lambda row: -row[1][1]):
        if batch and total + size > _BATCH:
            result.update(_read_batch(root, batch, algorithm))
            batch, total = {}, 0
        batch[name] = (oid, size)
        total += size
    result.update(_read_batch(root, batch, algorithm))
    return result


def _read_batch(root, entries, algorithm):
    request = b''.join(oid + b'\n' for oid, _ in entries.values())
    raw = workspace.git(root, '--no-replace-objects', 'cat-file', '--batch', stdin=request)
    result = {}
    # Keep one read-only backing buffer, including for repeated or binary blobs.
    view = memoryview(raw)
    offset = 0
    for name, (oid, size) in entries.items():
        header = oid + b' blob %d\n' % size
        start = offset + len(header)
        end = start + size
        data = view[start:end]
        if (not raw.startswith(header, offset) or raw[end:end + 1] != b'\n'
                or workspace._blob_id(algorithm, data).encode('ascii') != oid):
            raise WorkflowError('regression historical blob does not match the pinned tree')
        result[name] = data
        offset = end + 1
    if offset != len(raw):
        raise WorkflowError('unexpected trailing historical blob data')
    return result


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
    spec = check['preserve'] if 'preserve' in check else check['regression']
    commit = spec['commit']
    algorithm = _pinned_commit(root, commit)
    _tracked(root, check['input_paths'])
    current = {}
    left = _LIMIT
    for name in check['input_paths']:
        raw = _read(root, name, left)
        data = _canonical(root, name, raw, algorithm)
        current[name] = data
        left -= len(raw)
    paths = set(spec['paths'])
    shared = sum(len(data) for name, data in current.items() if name not in paths)
    historical = current | _historical(root, commit, spec['paths'], _LIMIT - shared, algorithm)
    if current == historical and 'preserve' not in check:
        raise WorkflowError('regression requires a change from the historical inputs')
    script = acceptance._script(check)
    locks = {r['path']: r['sha256'] for r in (task or {}).get('locked', ())}
    if script not in locks or any(digest(current[k]) != locks[k] for k in current.keys() & locks.keys()):
        raise WorkflowError('regression requires a task with a current locked evaluation script')
    if 'preserve' in check and current.keys() - paths - locks.keys():
        raise WorkflowError('All shared preserve inputs must be locked by the task')
    if locks.keys() & set(spec['paths']):
        raise WorkflowError('regression cannot replace a locked acceptance input')
    return Snapshots(current, historical, dict(commit=commit, current_sha256=_identity(current),
                                              historical_sha256=_identity(historical)))


def identities(root, checks, task, *, strict=False, on_snapshot=None):
    result = {}
    for name, cfg in checks.items():
        if 'regression' in cfg or 'preserve' in cfg:
            if root is None:
                result[name] = None
                continue
            try:
                snapshot = capture(Path(root), cfg, task)
            except (OSError, ValueError, WorkflowError):
                if strict:
                    raise
                result[name] = None
            else:
                result[name] = snapshot.receipt
                if on_snapshot is not None:
                    on_snapshot(name, snapshot)
                del snapshot
    return result


def observed_input(observed):
    if 'preservation' in observed:
        return observed['preservation'].get('snapshot')
    if observed.get('status') != 'passed' and 'candidate_regression' in observed:
        return observed['candidate_regression']
    rows = observed.get('negative_controls') or []
    return rows[0].get('regression') if len(rows) == 1 else None


def matches(check, observed, identity):
    if 'regression' not in check and 'preserve' not in check:
        return True
    return bool(identity and observed_input(observed) == identity)


def valid(value, *, allow_equal=False):
    return (isinstance(value, dict) and set(value) == {'commit', 'current_sha256', 'historical_sha256'}
            and isinstance(value['commit'], str) and _COMMIT.fullmatch(value['commit'])
            and all(isinstance(value[k], str) and re.fullmatch(r'[0-9a-f]{64}', value[k])
                    for k in ('current_sha256', 'historical_sha256'))
            and (allow_equal or value['current_sha256'] != value['historical_sha256']))
