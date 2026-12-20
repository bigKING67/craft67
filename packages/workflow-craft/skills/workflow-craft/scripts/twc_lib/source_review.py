"""Bounded navigation hints derived from the exact bytes used for live identity checks."""
from dataclasses import dataclass

from . import workspace


@dataclass(frozen=True)
class _Location:
    # Equality includes every eligible path, even when only the first three are shown.
    paths: tuple
    hint: dict


def _lines(data):
    if len(data) > 128 * 1024:
        return None
    data = bytes(data)  # Historical blobs may be read-only views into a Git batch.
    if b'\0' in data:
        return None
    try:
        data.decode('utf-8')
    except UnicodeDecodeError:
        return None
    # Git counts LF boundaries, including in files containing bare CR bytes.
    lines = data.split(b'\n')
    return [line + b'\n' for line in lines[:-1]] + ([lines[-1]] if lines[-1] else [])


def _ranges(before, after):
    # One enclosing span per side, with two context lines even for pure insertions.
    old, new = _lines(before), _lines(after)
    if old is None or new is None:
        return {}
    limit = min(len(old), len(new))
    start = end = 0
    while start < limit and old[start] == new[start]:
        start += 1
    while end < limit - start and old[-end-1] == new[-end-1]:
        end += 1
    return {key: [max(1, start - 1), min(len(lines), len(lines) - end + 2)]
            for key, lines in (('historical_lines', old), ('current_lines', new)) if lines}


def describe(snapshot, paths, scope):
    changed = sorted(path for path in paths if len(path) <= 256 and path.isprintable()
                     and workspace.in_scope(path, scope)
                     and snapshot.historical[path] != snapshot.current[path])
    if not changed:
        return None
    files = [dict(path=p, **_ranges(snapshot.historical[p], snapshot.current[p])) for p in changed[:3]]
    result = dict(commit=snapshot.receipt['commit'], files=files)
    if len(changed) > len(files):
        result['more_files'] = len(changed) - len(files)
    return _Location(tuple(changed), result)


def common(states, heads, changes):
    """Only share a hint when all current differences point to the same source."""
    shared = None
    for name, state in states.items():
        if state.get('reason') == 'evidence_order_unresolved':
            return None
        if state.get('reason') != 'preservation_changed':
            continue
        hint = changes.get(name)
        if not hint or len(heads.get(name, {})) != 1 or (shared and hint != shared):
            return None
        shared = hint
    return shared.hint if shared else None
