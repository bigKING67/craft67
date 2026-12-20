"""Compare only explicitly preserved behavior, without retaining either output."""
import json
import re

from . import edge_scan, example_checks, regression, round_history
from .models import WorkflowError, canonical, digest

_MARKER = '{input}'
_BASE = {'count', 'inputs_sha256', 'snapshot'}
_FIELDS = {'status', 'exit_code', 'output_bytes', 'output_sha256'}


def _encode(values):
    return json.dumps(values, ensure_ascii=True, separators=(',', ':'))


def expand(check):
    spec = check['preserve']
    seeds, variants = spec.get('inputs'), spec.get('variants', [])
    if (not isinstance(seeds, list) or not isinstance(variants, list)
            or not 1 <= len(seeds) * (1 + len(variants)) <= example_checks.MAX_CASES):
        raise WorkflowError('preserve requires 1 to 128 expanded inputs')
    if (any(not isinstance(x, str) or len(x) > example_checks.MAX_INPUT_BYTES or not x.strip()
            for x in seeds + variants) or any(x.count(_MARKER) != 1 for x in variants)):
        raise WorkflowError('Use nonempty strings and exactly one {input} per variant')
    values = [template.replace(_MARKER, seed) for seed in seeds for template in [_MARKER, *variants]]
    if len(values) != len(set(values)) or len(_encode(values)) > example_checks.MAX_INPUT_BYTES:
        raise WorkflowError('preserve requires distinct expanded inputs within 8192 encoded bytes')
    if 'shrink' in spec:
        if spec['shrink'] != 'edges' or not variants:
            raise WorkflowError('preserve shrink requires "edges" and at least one variant')
        edge_scan.extend(values, seeds, variants)
    return values


def validate(check):
    if 'preserve' not in check:
        return
    spec = check['preserve']
    if (not isinstance(spec, dict) or set(spec) - {'commit', 'paths', 'inputs', 'variants', 'shrink'}
            or any(k in check for k in ('negative_controls', 'regression', 'example_adapter', 'unittest_min_passed'))
            or any(k.upper() in (example_checks.ENV, 'WC_NEGATIVE_CONTROL') for k in check.get('env', {}))):
        raise WorkflowError('Use preserve alone with commit, paths, inputs and optional variants')
    regression.validate(dict(check, regression={k: spec.get(k) for k in ('commit', 'paths')}))
    expand(check)


def preview(plan, extra):
    cases, scans = {}, {}
    for name, check in plan['checks'].items():
        if 'preserve' not in check:
            continue
        values, spec = expand(check), check['preserve']
        cases[name] = len(values)
        if 'shrink' in spec:
            explicit = len(spec['inputs']) * (1 + len(spec['variants']))
            scans[name] = dict(generated=len(values) - explicit, inputs_sha256=digest(canonical(values)))
    total = len(plan['checks']) + extra + len(cases)
    if cases:
        plan['preservation_protocol'] = dict(
            cases=cases, max_invocations=total,
            execution='Run the same adapter on current files and then pinned historical code in separate '
                      'temporary directories without a sandbox. Both must pass with identical output.')
    if scans:
        plan['preservation_protocol'].update(
            edge_scans=scans, disclosure='All outer trims around each seed are tested. Resume may display '
                                         'the shortest public difference, other differing inputs, adjacent '
                                         'matches, previously repaired inputs (including nonadjacent ones) '
                                         'and output equality relationships, including input pairs '
                                         'equal now but different historically. For repeated edge patterns, '
                                         'resume may show a differing and a passing input from distinct seeds.')
    return total


class Probe:
    def __init__(self, values):
        self.values = values
        self.buffer = bytearray()

    def configure(self, env):
        env.pop('WC_NEGATIVE_CONTROL', None)
        env[example_checks.ENV] = _encode(self.values)

    def feed(self, block):
        self.buffer.extend(block[:example_checks.MAX_OUTPUT_BYTES + 1 - len(self.buffer)])

    def apply(self, result):
        if result['status'] != 'passed':
            return
        try:
            data = self.buffer.decode('utf-8')
            lines = data.split('\n')
            rows = lines[:-1]
            if (len(self.buffer) <= example_checks.MAX_OUTPUT_BYTES and lines[-1] == ''
                    and len(rows) == len(self.values) and len({x.endswith('\r') for x in rows}) == 1
                    and all(x.strip() and '\r' not in x.removesuffix('\r') for x in rows)):
                self.rows = rows
                return
        except UnicodeDecodeError:
            pass
        result.update(status='incomplete', reason='preservation_output_invalid')


def compare(check, snapshot, run, observe_drift, drift, *, parents=()):
    values = expand(check)
    current, old = Probe(values), Probe(values)
    result = run(current, None)
    receipt = result['preservation'] = dict(count=len(values), inputs_sha256=digest(canonical(values)), snapshot=snapshot)
    if result['status'] != 'passed':
        return result
    observe_drift()
    if drift:
        result.update(status='incomplete', reason='preservation_input_drift')
        return result
    baseline = run(old, 'preserve')
    receipt['baseline'] = {k: baseline[k] for k in _FIELDS}
    result['ended_at'] = baseline['ended_at']
    result['duration_seconds'] = round(result['duration_seconds'] + baseline['duration_seconds'], 3)
    if baseline['status'] != 'passed':
        result.update(status='incomplete', reason='preservation_baseline_failed')
        return result
    differences = [i for i, (a, b) in enumerate(zip(current.rows, old.rows, strict=True), 1) if a != b]
    receipt['changed'] = len(differences)
    if 'shrink' in check['preserve']:
        edge_scan.record(result, receipt, values, differences, current.rows, old.rows)
    if differences:
        receipt['first_difference'] = differences[0]
        result.update(status='incomplete', reason='preservation_changed')
    round_history.record(result, differences, list(parents))
    return result


def _hash(value):
    return isinstance(value, str) and bool(re.fullmatch('[0-9a-f]{64}', value))


def _output(row):
    return (type(row.get('output_bytes')) is int and row['output_bytes'] >= 0
            and _hash(row.get('output_sha256')))


def _comparison(row, result, old):
    count, changed = result['count'], result.get('changed')
    if (type(changed) is not int or not 0 <= changed <= count or old['exit_code'] != 0
            or any(not 2 * count <= x['output_bytes'] <= example_checks.MAX_OUTPUT_BYTES for x in (old, row))):
        return False
    keys = _BASE | {'baseline', 'changed'}
    if 'edge_scan' in result:
        if not edge_scan.valid(row, result):
            return False
        keys.add('edge_scan')
    if 'contrast_pairs' in row and not edge_scan.valid_pairs(row['contrast_pairs'], result.get('edge_scan'), count):
        return False
    if changed == 0:
        return (set(result) == keys and row['status'] == 'passed' and row.get('reason') is None
                and old['output_sha256'] == row['output_sha256'] and old['output_bytes'] == row['output_bytes'])
    first = result.get('first_difference')
    return (set(result) == keys | {'first_difference'} and type(first) is int and 1 <= first <= count - changed + 1
            and row['status'] == 'incomplete' and row.get('reason') == 'preservation_changed'
            and old['output_sha256'] != row['output_sha256'])


def valid(row):
    result = row.get('preservation')
    if (not isinstance(result, dict) or not _BASE.issubset(result)
            or type(result['count']) is not int or not 1 <= result['count'] <= example_checks.MAX_CASES
            or not _hash(result['inputs_sha256']) or not regression.valid(result['snapshot'], allow_equal=True)
            or not _output(row) or {'negative_controls', 'example_result', 'candidate_regression', 'unittest'} & row.keys()):
        return False
    if 'contrast_pairs' in row and not result.get('changed'):
        return False
    if 'baseline' not in result:
        return set(result) == _BASE and row['status'] != 'passed' and row.get('reason') != 'preservation_changed'
    old = result['baseline']
    if (not isinstance(old, dict) or set(old) != _FIELDS or not _output(old) or row['exit_code'] != 0
            or (old['exit_code'] is not None and type(old['exit_code']) is not int)):
        return False
    if old['status'] == 'passed':
        return _comparison(row, result, old)
    return (set(result) == _BASE | {'baseline'} and row['status'] == 'incomplete'
            and row.get('reason') == 'preservation_baseline_failed'
            and (old['status'] == 'incomplete' or (old['status'] == 'failed' and bool(old['exit_code']))
                 or (old['status'] == 'not_run' and old['exit_code'] is None)))


def satisfied(check, row):
    if 'preserve' not in check:
        return 'preservation' not in row and 'comparison' not in row and 'contrast_pairs' not in row
    values = expand(check)
    result = row.get('preservation')
    return (valid(row) and result['count'] == len(values) and result['inputs_sha256'] == digest(canonical(values))
            and result['snapshot']['commit'] == check['preserve']['commit']
            and edge_scan.bound(check['preserve'], result, values) and round_history.bound(row)
            and edge_scan.pairs_bound(row, values))


def summary(row):
    receipt = row['preservation']
    view = {k: receipt[k] for k in ('count', 'changed', 'first_difference') if k in receipt}
    if index := receipt.get('edge_scan', {}).get('shortest'):
        view['shortest_difference'] = index
    return view


def show_regressions(checks, changes):
    for name, delta in changes.items():
        if 'shrink' not in checks[name]['preserve']:
            continue
        values = expand(checks[name])
        if 'first_regression' in delta:
            value = values[delta['first_regression'] - 1]
            if edge_scan._public(value):
                delta['regressed_input'] = value
        history = delta.get('repair_history', {})
        for key in ('reopened', 'keep_passing'):
            candidates = (values[i - 1] for i in history.get(key + '_indices', ()))
            examples = [value for value in candidates if edge_scan._public(value)]
            if examples:
                delta[key + '_inputs'] = examples


def show_examples(config, states, heads):
    # check_states already checked command, policy, receipt, live files and drift.
    # Concurrent observations must also agree on *all* changed positions.
    for name, candidates in heads.items():
        info = states[name].get('preservation', {})
        index = info.get('shortest_difference')
        if not index:
            continue
        scans = [row['preservation']['edge_scan'] for _, _, row in candidates.values()]
        if not scans or any(scan != scans[0] for scan in scans):
            continue
        values = expand(config['checks'][name])
        if example := edge_scan.counterexample(values, scans[0]):
            info['counterexample'] = example
        links = [row.get('contrast_pairs') for _, _, row in candidates.values()]
        if links[0] and all(link == links[0] for link in links):
            info['same_now_must_differ'] = [
                dict(repair=values[i - 1], keep=values[j - 1]) for i, j in links[0]['indices']]
