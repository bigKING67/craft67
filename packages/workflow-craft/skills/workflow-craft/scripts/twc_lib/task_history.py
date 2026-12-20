"""Detect task revision rollback against committed ancestors, including merged branches."""
import json
import re

from . import layout, records, workspace
from .models import WorkflowError, task_label


class ShallowHistory(WorkflowError):
    """A shallow boundary may have hidden a newer revision of the same task."""


class RevisionRollback(WorkflowError):
    def __init__(self, label, current, highest):
        self.task = label
        self.current = current
        self.highest = highest
        super().__init__(f'Task revision rollback for {label}: current {current}, committed {highest}. '
                         'Restore the latest task record, review it, then use prepare --update-contract for changes.')


class RevisionCollision(WorkflowError):
    def __init__(self, label, revision, state):
        self.task = label
        self.current = revision
        self.reopen = state in ('completed', 'archived')
        super().__init__(f'Conflicting contracts for {label} at revision {revision}. '
                         'Review both branches, reopen closed work, then use prepare --update-contract.')


def _objects(root, names):
    # Read every merge parent. Default history simplification can hide a discarded side branch.
    component = next(iter(names)) if len(names) == 1 else '*'
    patterns = [f':(glob){prefix}/{component}/task.json' for prefix in layout.TASK_PATHS]
    raw = workspace.git(root, '--no-replace-objects', 'log', '--no-show-signature', '--no-color',
                        '--full-history', '-m', '--format=',
                        '--no-renames', '--no-abbrev', '--raw', '-z', '--diff-filter=AMT', 'HEAD', '--', *patterns)
    fields = raw.split(b'\0')
    if fields.pop() or len(fields) % 2:
        raise WorkflowError('Incomplete Git task history')
    for header, path in zip(fields[::2], fields[1::2]):
        if path.count(b'/') != 3:
            raise WorkflowError('Unexpected path in Git task history')
        name = path.split(b'/')[-2].decode('ascii', errors='replace')
        if name not in names:
            continue
        parts = header.split()
        if len(parts) != 5 or not re.fullmatch(rb'[0-9a-f]{40}|[0-9a-f]{64}', parts[3]):
            raise WorkflowError('Invalid Git task history entry')
        if parts[1] in (b'100644', b'100755'):
            yield name, parts[3]


def _batches(root, objects):
    # Check sizes before reading payloads. A branch can contain arbitrary historic files.
    raw = workspace.git(root, '--no-replace-objects', 'cat-file', '--batch-check',
                        stdin=b''.join(oid + b'\n' for oid in objects))
    rows = raw.splitlines()
    if len(rows) != len(objects):
        raise WorkflowError('Incomplete Git task object list')
    batch, size = [], 0
    for oid, header in zip(objects, rows):
        fields = header.split()
        if len(fields) != 3 or fields[:2] != [oid, b'blob'] or not fields[2].isdigit():
            raise WorkflowError('Missing Git task object')
        length = int(fields[2])
        if length > 4 * 1024 * 1024:
            raise WorkflowError('Historical task record exceeds 4 MiB')
        if size + length > 8 * 1024 * 1024:
            yield batch
            batch, size = [], 0
        batch.append((oid, length))
        size += length
    if batch:
        yield batch


def _read(root, batch):
    raw = workspace.git(root, '--no-replace-objects', 'cat-file', '--batch',
                        stdin=b''.join(oid + b'\n' for oid, _ in batch))
    offset = 0
    for oid, length in batch:
        header = oid + b' blob %d\n' % length
        start = offset + len(header)
        end = start + length
        if raw[offset:start] != header or raw[end:end + 1] != b'\n':
            raise WorkflowError('Incomplete Git task object')
        offset = end + 1
        try:
            yield oid, json.loads(raw[start:end].decode('utf-8'))
        except (ValueError, RecursionError):
            # Conflict markers and other non-records cannot attest a revision.
            continue


def require_current(root, entries, *, reopening=False):
    """Check one task or a whole graph with a single path-limited traversal."""
    selected = {task_label(ref).replace(':', '-', 1): (ref, task) for ref, task in entries}
    if not selected:
        return
    if workspace.git(root, 'rev-parse', '--is-shallow-repository').strip() != b'false':
        raise ShallowHistory('Incomplete task history in shallow repository. Review the task in a full clone.')
    objects = {}
    # A byte-identical committed record has the same revision. Most active tasks
    # have just one committed snapshot, so no cat-file subprocess is needed.
    current_ids = {}
    for name, oid in _objects(root, selected):
        if name not in current_ids and selected[name][1]:
            data = (json.dumps(selected[name][1], ensure_ascii=False, indent=2) + '\n').encode('utf-8')
            current_ids[name] = workspace._blob_id('sha1' if len(oid) == 40 else 'sha256', data).encode()
        if oid == current_ids.get(name):
            continue
        objects.setdefault(oid, set()).add(name)
    if not objects:
        return
    high = {}
    collision = set()
    for batch in _batches(root, objects):
        for oid, prior in _read(root, batch):
            for name in objects[oid]:
                try:
                    records.validate(prior, selected[name][0], 'TaskRecord')
                except (WorkflowError, RecursionError):
                    continue
                high[name] = max(high.get(name, 0), prior['revision'])
                current = selected[name][1]
                if (current and prior['revision'] == current['revision']
                        and prior['contract_sha256'] != current['contract_sha256']):
                    collision.add(name)
    for name, highest in high.items():
        ref, task = selected[name]
        current = task['revision'] if task else 0
        if current < highest:
            raise RevisionRollback(task_label(ref), current, highest)
        # Reopening invalidates completion. It cannot certify a collision, and a
        # closed task must be reopened before prepare can resolve its contract.
        if name in collision and not reopening:
            state = (task.get('execution') or {}).get('state')
            raise RevisionCollision(task_label(ref), current, state)
