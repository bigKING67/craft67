"""Exhaustively trim template edges around an intact public input, within one batch."""
import re

from . import example_checks
from .models import WorkflowError, canonical, digest


def _trims(variants):
    for template in variants:
        left, right = template.split('{input}')
        # Each different length alone accounts for at least one distinct case.
        if len(left) + len(right) + 1 > example_checks.MAX_CASES:
            raise WorkflowError('preserve edge scan exceeds 128 inputs')
        for i in range(len(left) + 1):
            for j in range(len(right), -1, -1):
                yield left[i:], right[:j]


def extend(values, seeds, variants):
    # Explicit duplicates have already been rejected. Keep their original order
    # and append each new window once, including overlaps across templates.
    seen = set(values)
    used = len(canonical(values))
    for seed in seeds:
        for left, right in _trims(variants):
            value = left + seed + right
            if value in seen:
                continue
            used += 1 + len(canonical(value))
            if len(values) >= example_checks.MAX_CASES or used > example_checks.MAX_INPUT_BYTES:
                raise WorkflowError('preserve edge scan exceeds 128 inputs or 8192 encoded bytes')
            seen.add(value)
            values.append(value)


def _pattern(values, indices, before, after):
    failed = indices & after
    passing = indices - after
    fixed = passing & before
    regressed = failed - before
    if not passing or not failed or (len(failed) < 2 and not (fixed and regressed)):
        return None
    if not all(_public(values[i - 1]) for i in indices):
        return None
    return dict(tested=len(indices), changed=len(failed), fixed=len(fixed), regressed=len(regressed),
                repair=values[min(regressed or failed) - 1], keep=values[min(fixed or passing) - 1])


def patterns(spec, values, before, after):
    """Compare the same measured trim across seeds. Never infer output equality."""
    if not after or spec.get('shrink') != 'edges' or len(spec['inputs']) < 2:
        return
    positions = {value: i for i, value in enumerate(values, 1)}
    seen = set()
    for left, right in _trims(spec['variants']):
        if not left and not right:
            continue
        indices = frozenset(positions[left + seed + right] for seed in spec['inputs'])
        if indices in seen:
            continue
        seen.add(indices)
        if result := _pattern(values, indices, before, after):
            yield dict(prefix_chars=len(left), suffix_chars=len(right), **result)


def shortest(values, indices):
    return min(indices, key=lambda i: len(values[i - 1]), default=None)


def _public(value):
    return len(value) <= 128 and value.isprintable()


def _neighbors(values, indices, index):
    """An adjacent input is evidence only if both versions agreed on it."""
    result = {}
    if index is None:
        return result
    value = values[index - 1]
    changed = set(indices)
    for i, other in enumerate(values, 1):
        if i in changed or not _public(other):
            continue
        if other in (value[1:], value[:-1]):
            result.setdefault('shorter_match', i)
        if value in (other[1:], other[:-1]):
            result.setdefault('longer_match', i)
    return result


def _relation(value, current, old):
    if value == old:
        return 'historical'
    if value == current:
        return 'candidate'
    return 'neither'


_MAX_PAIRS = 3


def _edge(first, second):
    if not _public(first) or not _public(second):
        return None
    short, long = sorted((first, second), key=len)
    if long.startswith(short):
        return 'prefix'
    if long.endswith(short):
        return 'suffix'
    return None


def contrasts(values, indices, current):
    """Find passing inputs collapsed onto a failure by the current candidate."""
    changed = set(indices)
    pairs = []
    for i in indices:
        used = set()
        for j, other in enumerate(values, 1):
            if j in changed or current[i - 1] != current[j - 1]:
                continue
            side = _edge(values[i - 1], other)
            if side and side not in used:
                pairs.append([i, j])
                used.add(side)
                if len(pairs) == _MAX_PAIRS:
                    return pairs
    return pairs


def _pair_checksum(scan, pairs):
    return digest(canonical([scan['sha256'], pairs]))


def valid_pairs(link, scan, count):
    if not isinstance(link, dict) or set(link) != {'indices', 'sha256'}:
        return False
    pairs = link['indices']
    if not isinstance(pairs, list) or not 1 <= len(pairs) <= _MAX_PAIRS:
        return False
    changed = set(scan['indices']) if scan else set()
    for pair in pairs:
        if not (isinstance(pair, list) and len(pair) == 2
                and all(type(i) is int and 1 <= i <= count for i in pair)
                and pair[0] != pair[1]):
            return False
        if scan and (pair[0] not in changed or pair[1] in changed):
            return False
    if not all(a < b for a, b in zip(pairs, pairs[1:])):
        return False
    # A missing scan is a binding failure, not a malformed task. Never use its pairs.
    if scan is None:
        return isinstance(link['sha256'], str) and re.fullmatch('[0-9a-f]{64}', link['sha256']) is not None
    return link['sha256'] == _pair_checksum(scan, pairs)


def pairs_bound(row, values):
    if 'contrast_pairs' not in row:
        return True
    scan = row['preservation'].get('edge_scan')
    if not scan:
        return False
    neighbors = _neighbors(values, scan['indices'], scan['shortest'])
    used = set()
    for i, j in row['contrast_pairs']['indices']:
        side = _edge(values[i - 1], values[j - 1])
        if not side or (i, side) in used:
            return False
        used.add((i, side))
        if i == scan['shortest'] and any(j == k and scan['relations'][label] != 'candidate'
                                         for label, k in neighbors.items()):
            return False
    return True


def _checksum(row, receipt, scan):
    # An internal consistency check, not a signature or proof of provenance.
    return digest(canonical([receipt['inputs_sha256'], receipt['snapshot'], row['output_sha256'],
                             receipt['baseline']['output_sha256'], scan['indices'], scan['shortest'], scan['relations']]))


def record(row, receipt, values, indices, current, old):
    index = shortest(values, indices)
    neighbors = _neighbors(values, indices, index)
    relations = {label: _relation(old[i - 1], current[index - 1], old[index - 1]) for label, i in neighbors.items()}
    scan = receipt['edge_scan'] = dict(indices=indices, shortest=index, relations=relations)
    scan['sha256'] = _checksum(row, receipt, scan)
    # Sibling metadata lets older readers validate the original receipt unchanged.
    if pairs := contrasts(values, indices, current):
        row['contrast_pairs'] = dict(indices=pairs, sha256=_pair_checksum(scan, pairs))


def _relations(items):
    return (isinstance(items, dict) and set(items) <= {'shorter_match', 'longer_match'}
            and all(v in ('historical', 'candidate', 'neither') for v in items.values()))


def valid(row, receipt):
    scan = receipt['edge_scan']
    if (not isinstance(scan, dict) or set(scan) != {'indices', 'shortest', 'relations', 'sha256'}
            or not _relations(scan['relations'])):
        return False
    indices, index = scan['indices'], scan['shortest']
    if (not isinstance(indices, list) or len(indices) != receipt['changed']
            or any(type(i) is not int or not 1 <= i <= receipt['count'] for i in indices)
            or indices != sorted(set(indices))):
        return False
    if indices:
        if type(index) is not int or index not in indices or indices[0] != receipt.get('first_difference'):
            return False
    elif index is not None or scan['relations']:
        return False
    return scan['sha256'] == _checksum(row, receipt, scan)


def bound(spec, receipt, values):
    if 'changed' not in receipt:
        return True
    if 'shrink' not in spec:
        return 'edge_scan' not in receipt
    scan = receipt.get('edge_scan')
    return bool(scan and scan['shortest'] == shortest(values, scan['indices'])
                and scan['relations'].keys() == _neighbors(values, scan['indices'], scan['shortest']).keys())


def counterexample(values, scan):
    """Show only approved policy data and equality relations, never process output."""
    indices, index = scan['indices'], scan['shortest']
    value = values[index - 1]
    if not _public(value):
        return None
    result = dict(input=value)
    for label, i in _neighbors(values, indices, index).items():
        result[label] = values[i - 1]
        source = scan['relations'][label]
        if source != 'neither':
            result.setdefault(source + '_same_as', []).append(label)
    # A single surface form is easy to overfit. Give a few other observed changes.
    others = [values[i - 1] for i in indices if i != index and _public(values[i - 1])]
    if others:
        result['also_changed'] = others[:3]
    return result
