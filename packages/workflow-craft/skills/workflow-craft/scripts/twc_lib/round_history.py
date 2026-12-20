"""Advisory changes between observed comparisons. Never supersede another code tree."""
import re

from . import example_checks
from .models import canonical, digest


def _hash(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value) is not None


def valid(value):
    if not isinstance(value, dict) or set(value) != {'indices', 'parents', 'sha256'}:
        return False
    positions, parents = value['indices'], value['parents']
    return (isinstance(positions, list) and len(positions) <= example_checks.MAX_CASES
            and all(type(i) is int and 1 <= i <= example_checks.MAX_CASES for i in positions)
            and positions == sorted(set(positions))
            and isinstance(parents, list) and all(map(_hash, parents)) and parents == sorted(set(parents))
            and _hash(value['sha256']))


def _checksum(row, indices, parents):
    # Detect inconsistent records, not a signature or authentication mechanism.
    return digest(canonical([row['check'], row['preservation'], row['output_sha256'], row['output_bytes'],
                             indices, parents]))


def record(row, indices, parents):
    row['comparison'] = dict(indices=indices, parents=parents, sha256=_checksum(row, indices, parents))


def bound(row):
    receipt = row['preservation']
    if 'changed' not in receipt:
        return 'comparison' not in row
    link = row.get('comparison')
    if not valid(link):
        return False
    indices = link['indices']
    return (len(indices) == receipt['changed']
            and (not indices or (indices[0] == receipt.get('first_difference') and indices[-1] <= receipt['count']))
            and ('edge_scan' not in receipt or receipt['edge_scan']['indices'] == indices)
            and link['sha256'] == _checksum(row, indices, link['parents']))


def heads(nodes):
    seen = {parent for check in nodes.values() for parent in check['comparison']['parents']}
    return sorted(nodes.keys() - seen)


def bind_plan(plan, history):
    if not history:
        return plan
    observed = {name: heads(nodes) for name, nodes in history.items()}
    plan = dict(plan, comparison_heads=observed)
    if plan.get('plan_sha256'):
        plan['plan_sha256'] = digest(canonical([plan['plan_sha256'], observed]))
    return plan


def _previous(nodes, row):
    """Compare two contiguous candidate groups. Both must be repeatable."""
    current = row['preservation']
    seen = set()
    cursor = group = row
    while len(parents := cursor['comparison']['parents']) == 1:
        key = parents[0]
        if key in seen or key not in nodes:
            return None
        seen.add(key)
        prior = nodes[key]
        other = prior['preservation']
        if group['preservation']['snapshot']['current_sha256'] != other['snapshot']['current_sha256']:
            if group is not row:
                break
            group = prior
        if (current['inputs_sha256'] != other['inputs_sha256']
                or current['snapshot']['historical_sha256'] != other['snapshot']['historical_sha256']
                or current['baseline'] != other['baseline']
                or group['output_sha256'] != prior['output_sha256']
                or group['comparison']['indices'] != prior['comparison']['indices']):
            return None
        cursor = prior
    return group if group is not row else None


def _changes(prior, row):
    before = set(prior['comparison']['indices'])
    after = set(row['comparison']['indices'])
    if not before and not after:
        return None
    fixed = before - after
    regressed = after - before
    delta = dict(fixed=len(fixed), regressed=len(regressed), remaining=len(before & after),
                 preserved=row['preservation']['count'] - len(before | after))
    if regressed:
        index = min(regressed)
        delta.update(signal='mixed' if fixed else 'regression', first_regression=index)
    else:
        delta['signal'] = 'improved' if fixed else 'unchanged'
    return delta


# Bound the amount of old behavior carried into a repair. Each round is
# a contiguous group of identical candidate snapshots, including its retries.
_MAX_ROUNDS = 6
_MAX_EXAMPLES = 3


def _recent(nodes, prior, row):
    rows = [row, prior]
    while len(rows) < _MAX_ROUNDS:
        older = _previous(nodes, rows[-1])
        if older is None:
            break
        rows.append(older)
    observed = {}
    for item in rows:
        key = item['preservation']['snapshot']['current_sha256']
        outcome = item['output_sha256'], item['comparison']['indices']
        if observed.setdefault(key, outcome) != outcome:
            return []  # The same candidate behaved differently after a later edit.
    return rows[::-1]


def _repair_history(rows):
    if len(rows) < 3 or not rows[-1]['comparison']['indices']:
        return None
    rounds = [set(item['comparison']['indices']) for item in rows]
    # A position can be reopened only after an observed mismatch and repair.
    repaired = set()
    flips = {}
    for before, after in zip(rounds, rounds[1:]):
        repaired.update(before - after)
        for index in before ^ after:
            flips[index] = flips.get(index, 0) + 1
    if not repaired:
        return None
    current = rounds[-1]
    watch = dict(rounds=len(rounds))
    for name, indices in (('reopened', repaired & current), ('keep_passing', repaired - current)):
        watch[name] = len(indices)
        watch[name + '_indices'] = sorted(indices, key=lambda i: (-flips[i], i))[:_MAX_EXAMPLES]
    return watch


def analyze(history, current):
    """The sole cross-tree head must also be the selected current observation."""
    changes, windows = {}, {}
    for name, nodes in history.items():
        keys = heads(nodes)
        if len(keys) != 1 or set(keys) != set(current.get(name, ())):
            continue
        row = nodes[keys[0]]
        prior = _previous(nodes, row)
        if not prior:
            continue
        recent = _recent(nodes, prior, row)
        if recent:
            windows[name] = recent
        if delta := _changes(prior, row):
            if watch := _repair_history(recent):
                delta['repair_history'] = watch
            changes[name] = delta
    return changes, windows


def project(history, current):
    return analyze(history, current)[0]
