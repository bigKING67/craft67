"""Read-only progress across complete, comparable preservation checks."""
from itertools import pairwise

from . import edge_scan, preservation
from .models import canonical


def _groups(checks):
    groups = {}
    for name, check in sorted(checks.items()):
        if 'preserve' in check:
            # Only the input selection may differ. Include env, cwd, adapter,
            # shared files, replacement paths and the pinned commit in the key.
            spec = {k: v for k, v in check['preserve'].items() if k not in ('inputs', 'variants', 'shrink')}
            key = canonical(dict(check, preserve=spec))
            groups.setdefault(key, []).append(name)
    return groups.values()


def _streak(rows):
    steps = 0
    for current, prev in pairwise(reversed(rows)):
        old = len(prev['comparison']['indices'])
        if not old or len(current['comparison']['indices']) < old:
            break
        steps += 1
    return steps


def _signal(fixed, regressed):
    if not fixed:
        return 'regression' if regressed else 'unchanged'
    if not regressed:
        return 'improved'
    if regressed > fixed:
        return 'fixes_outweighed'
    return 'fixes_offset' if fixed == regressed else 'fewer_with_regressions'


def _repeatable(names, windows):
    # Partial overlaps support only position verdicts. For identical ordered
    # batches we also know whether the complete output was repeatable.
    seen = {}
    for name in names:
        for row in windows[name]:
            receipt = row['preservation']
            for field, result in (('current_sha256', row), ('historical_sha256', receipt['baseline'])):
                key = receipt['inputs_sha256'], receipt['snapshot'][field]
                output = result['output_sha256'], result['output_bytes']
                if seen.setdefault(key, output) != output:
                    return False
    return True


def _summary(names, checks, windows):
    if not _repeatable(names, windows):
        return None
    outcomes, losses, pairs, stalled = {}, {}, {}, {}
    patterns = []
    snapshots = None
    for name in names:
        rows = windows[name]
        previous, current = rows[-2:]
        transition = (previous['preservation']['snapshot'], current['preservation']['snapshot'])
        if snapshots is not None and transition != snapshots:
            return None
        snapshots = transition
        before = set(previous['comparison']['indices'])
        after = set(current['comparison']['indices'])
        values = preservation.expand(checks[name])
        patterns.extend(dict(check=name, **pattern) for pattern in
                        edge_scan.patterns(checks[name]['preserve'], values, before, after))
        for i, value in enumerate(values, 1):
            state = i in before, i in after
            if outcomes.setdefault(value, state) != state:
                return None  # Batch-sensitive or conflicting observations.
        if lost := after - before:
            losses[name] = len(lost)
        if links := previous.get('contrast_pairs', {}).get('indices'):
            pairs[name] = dict(total=len(links), resolved=sum(i not in after and j not in after for i, j in links),
                               keep_lost=sum(j in after for _, j in links))
        steps = _streak(rows)
        if steps >= 2:
            stalled[name] = steps
    return _report(names, list(outcomes.values()), losses, pairs, stalled, patterns)


def _report(names, states, losses, pairs, stalled, patterns):
    fixed, regressed, remaining = (states.count(s) for s in ((True, False), (False, True), (True, True)))
    if not (fixed or regressed or remaining):
        return None
    if len(names) == 1 and not (patterns or pairs or stalled or (fixed and regressed)):
        return None  # The per-check delta already covers this case.
    result = dict(checks=names, inputs=len(states), before=fixed + remaining, after=regressed + remaining,
                  fixed=fixed, regressed=regressed, signal=_signal(fixed, regressed))
    if losses:
        result['review_first'] = sorted(losses, key=lambda k: (-losses[k], k))
    if pairs:
        result['previous_pairs'] = pairs
    if stalled:
        result['non_decreasing_steps'] = stalled
    if patterns:
        patterns.sort(key=lambda p: (-p['regressed'], -p['fixed'], -p['changed']))
        result['edge_patterns'] = patterns[:3]
    return result


def summarize(checks, windows):
    """Do not turn partial coverage into a smaller, apparently better result."""
    if not windows:
        return []
    return [report for names in _groups(checks) if all(k in windows for k in names)
            and (report := _summary(names, checks, windows))]
