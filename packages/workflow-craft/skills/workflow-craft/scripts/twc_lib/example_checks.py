"""Compare approved adapter output with public cases, without trusting a script's pass count."""
import json

from .models import WorkflowError, canonical, digest

ENV = 'WC_EXAMPLE_INPUTS'
MAX_CASES = 128
MAX_INPUT_BYTES = 8192
MAX_OUTPUT_BYTES = 32768


def validate_policy(check):
    if 'example_adapter' not in check:
        return
    if check['example_adapter'] is not True or check.get('layer') != 'eval':
        raise WorkflowError('example_adapter requires true and layer = "eval"')
    if any(k in check for k in ('negative_controls', 'regression', 'unittest_min_passed')):
        raise WorkflowError('Use separate checks for example_adapter and other output protocols')
    if any(key.upper() == ENV for key in check.get('env', {})):
        raise WorkflowError(ENV + ' is reserved for public examples')


def _inputs(cases):
    return json.dumps([x for x, _ in cases], ensure_ascii=True, separators=(',', ':'))


def _outputs(cases):
    for ending in ('\n', '\r\n'):
        yield ''.join(y + ending for _, y in cases).encode('utf-8')


def _validate_cases(cases):
    if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise WorkflowError('An adapter needs 1 to 128 public examples')
    seen = set()
    for pair in cases:
        if (not isinstance(pair, list) or len(pair) != 2
                or any(not isinstance(v, str) or not v.strip() for v in pair)):
            raise WorkflowError('Public examples require input and expected strings')
        key, expected = pair
        if key in seen or '\r' in expected or '\n' in expected:
            raise WorkflowError('Use distinct example inputs and single-line expected values')
        seen.add(key)
    try:
        if len(_inputs(cases)) > MAX_INPUT_BYTES or any(len(buf) > MAX_OUTPUT_BYTES for buf in _outputs(cases)):
            raise WorkflowError('Public examples exceed 8 KiB encoded inputs or 32 KiB expected output')
        ''.join(x for x, _ in cases).encode('utf-8')
    except UnicodeError as exc:
        raise WorkflowError('Public examples must be valid Unicode') from exc


def render(spec, checks, seen):
    if (not isinstance(spec, dict) or set(spec) != {'check', 'cases'}
            or not isinstance(spec['check'], str) or spec['check'] not in checks or spec['check'] in seen):
        raise WorkflowError('Bind public examples to a unique check of this acceptance item')
    seen.add(spec['check'])
    _validate_cases(spec['cases'])
    return ''.join(line(x, y) for x, y in spec['cases'])


def line(source, expected):
    return f'\nExample {json.dumps(source, ensure_ascii=False)} -> {json.dumps(expected, ensure_ascii=False)}'


def adapter(checks, item):
    names = [n for n in dict.fromkeys(item.get('checks', [])) if checks.get(n, {}).get('example_adapter')]
    if len(names) > 1:
        raise WorkflowError('Use a separate acceptance item per example adapter')
    return names[0] if names else None


def validate_bindings(config, contract, *, selected=None):
    used = set()
    for item in contract['acceptance']:
        if not isinstance(item, dict):
            continue
        if selected is not None and selected.isdisjoint(item.get('checks', [])):
            continue
        name = adapter(config.get('checks', {}), item)
        if name != item.get('examples', {}).get('check') or (name and name in used):
            raise WorkflowError('Map each example_adapter once and supply --example on its acceptance item')
        if name:
            used.add(name)


def bindings(task):
    contract = (task or {}).get('contract') or {}
    return {item['examples']['check']: item['examples']['cases'] for item in contract.get('acceptance', [])
            if isinstance(item, dict) and 'examples' in item}


def require_selected(config, checks, task):
    contract = (task or {}).get('contract')
    bound = bindings(task)
    selected = {name for name, check in checks.items() if check.get('example_adapter') or name in bound}
    if not selected:
        return
    if contract:
        validate_bindings(config, contract, selected=selected)
    for name in sorted(selected):
        if name not in bound:
            raise WorkflowError(f'{name} needs a task with public examples. Review the contract before execution')


def _identity(cases):
    return dict(count=len(cases), cases_sha256=digest(canonical(cases)))


def _matches(cases, row):
    return any(row.get('output_bytes') == len(buf) and row.get('output_sha256') == digest(buf)
               for buf in _outputs(cases))


def satisfied(check, row, cases):
    if not check.get('example_adapter'):
        return not cases and 'example_result' not in row
    return bool(cases and row.get('reason') is None and row.get('example_result') == _identity(cases)
                and _matches(cases, row))


def confirmed_mismatch(row, cases):
    receipt = row.get('example_result') or {}
    return (row.get('status') == 'incomplete' and row.get('exit_code') == 0 and cases
            and {k: v for k, v in receipt.items() if k != 'first_mismatch'} == _identity(cases)
            and not _matches(cases, row))


def valid(receipt, status):
    if not isinstance(receipt, dict) or set(receipt) - {'count', 'cases_sha256', 'first_mismatch'}:
        return False
    size, sha = receipt.get('count'), receipt.get('cases_sha256')
    if not (type(size) is int and 1 <= size <= MAX_CASES and isinstance(sha, str)
            and len(sha) == 64 and all(c in '0123456789abcdef' for c in sha)):
        return False
    pos = receipt.get('first_mismatch')
    return 'first_mismatch' not in receipt or (status == 'incomplete' and type(pos) is int and 1 <= pos <= size)


class Observation:
    def __init__(self, cases, env):
        self.cases = cases
        env[ENV] = _inputs(cases)
        self.prefix = bytearray()

    def feed(self, block):
        self.prefix.extend(block[:MAX_OUTPUT_BYTES + 1 - len(self.prefix)])

    def apply(self, result):
        if result['status'] != 'passed':
            return
        receipt = result['example_result'] = _identity(self.cases)
        if _matches(self.cases, result):
            return
        result.update(status='incomplete', reason='example_output_mismatch')
        # A line number is a hint only. Exact length and digest decide acceptance.
        rows = self.prefix.replace(b'\r\n', b'\n').split(b'\n')
        for index, (_, expected) in enumerate(self.cases):
            if index >= len(rows) - 1 or rows[index] != expected.encode('utf-8'):
                receipt['first_mismatch'] = index + 1
                break
