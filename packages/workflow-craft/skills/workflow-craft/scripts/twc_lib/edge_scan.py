"""Exhaustively trim template edges around an intact public input, within one batch."""
from . import example_checks
from .models import WorkflowError, canonical, digest


def extend(values, seeds, variants):
    # Explicit duplicates have already been rejected. Keep their original order
    # and append each new window once, including overlaps across templates.
    seen = set(values)
    used = len(canonical(values))
    for seed in seeds:
        for template in variants:
            left, right = template.split('{input}')
            # Each different length alone accounts for at least one distinct case.
            if len(left) + len(right) + 1 > example_checks.MAX_CASES:
                raise WorkflowError('preserve edge scan exceeds 128 inputs')
            for i in range(len(left) + 1):
                for j in range(len(right), -1, -1):
                    value = left[i:] + seed + right[:j]
                    if value in seen:
                        continue
                    used += 1 + len(canonical(value))
                    if len(values) >= example_checks.MAX_CASES or used > example_checks.MAX_INPUT_BYTES:
                        raise WorkflowError('preserve edge scan exceeds 128 inputs or 8192 encoded bytes')
                    seen.add(value)
                    values.append(value)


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
