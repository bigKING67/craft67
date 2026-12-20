"""A check must discriminate its approved bad inputs, not merely exit nonzero."""
import re

from . import preservation, regression
from .models import WorkflowError, digest

ENV = 'WC_NEGATIVE_CONTROL'
EXIT = 17
_FIELDS = ('status', 'exit_code', 'output_bytes', 'output_sha256')


def _identifier(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', value)


def cases(check):
    return ['historical'] if 'regression' in check else check.get('negative_controls')


def validate(check):
    if 'regression' in check:
        regression.validate(check)
    elif 'negative_controls' not in check:
        return
    names = cases(check)
    if (not isinstance(names, list) or not names or not all(map(_identifier, names))
            or len(names) != len(set(names))):
        raise WorkflowError('negative_controls requires distinct case IDs (1-64 letters, digits, hyphens or underscores)')
    if any(key.upper() == ENV for key in check.get('env', {})):
        raise WorkflowError(ENV + ' is reserved for negative_controls')


def preview(plan):
    checks = plan['checks'].values()
    extra = sum(len(cases(check) or ()) for check in checks)
    total = preservation.preview(plan, extra)
    if extra:
        modes = []
        if any('regression' in check for check in checks):
            modes.append('regression: after the current check passes, run historical code in a second temporary directory '
                         'using only input_paths, replacing regression.paths from the pinned commit. '
                         'No WC_NEGATIVE_CONTROL. Expected case: historical. Executes old code without a sandbox')
        if any('negative_controls' in check for check in checks):
            modes.append('After each passing check, rerun its argv once per listed case with WC_NEGATIVE_CONTROL set')
        plan['negative_control_protocol'] = dict(
            max_invocations=total,
            execution='. '.join(modes),
            expected_exit=EXIT, expected_output='wc-reject <case> followed by LF or CRLF, no other output')
    return plan


def receipt(case, result):
    return dict(case=case, **{key: result[key] for key in _FIELDS})


def reason(row):
    if row['status'] == 'passed':
        return 'negative_control_accepted'
    if row['status'] != 'failed':
        return 'negative_control_incomplete'
    if row['exit_code'] == EXIT:
        for ending in (b'\n', b'\r\n'):
            expected = b'wc-reject ' + row['case'].encode('ascii') + ending
            if row['output_bytes'] == len(expected) and row['output_sha256'] == digest(expected):
                return None
    return 'negative_control_mismatch'


def _valid_row(row):
    if not isinstance(row, dict) or set(row) - {'regression'} != {'case', *_FIELDS} or not _identifier(row['case']):
        return False
    if 'regression' in row and (row['case'] != 'historical' or not regression.valid(row['regression'])):
        return False
    code, state = row['exit_code'], row['status']
    return (type(row['output_bytes']) is int and row['output_bytes'] >= 0
            and isinstance(row['output_sha256'], str) and re.fullmatch('[0-9a-f]{64}', row['output_sha256'])
            and (code is None or type(code) is int)
            and (state == 'incomplete' or (state == 'not_run' and code is None)
                 or (state == 'passed' and code == 0)
                 or (state == 'failed' and code is not None and code != 0)))


def valid(rows):
    return (isinstance(rows, list) and bool(rows) and all(map(_valid_row, rows))
            and len({row['case'] for row in rows}) == len(rows))


def historical_marker(check):
    row = dict(case='historical', **{key: check.get(key) for key in _FIELDS})
    return _valid_row(row) and reason(row) is None


def satisfied(check, observed):
    expected = cases(check)
    if not expected:
        return 'negative_controls' not in observed
    rows = observed.get('negative_controls')
    if not valid(rows) or [row['case'] for row in rows] != expected:
        return False
    commit = check.get('regression', {}).get('commit')
    return all(reason(row) is None and row.get('regression', {}).get('commit') == commit for row in rows)
