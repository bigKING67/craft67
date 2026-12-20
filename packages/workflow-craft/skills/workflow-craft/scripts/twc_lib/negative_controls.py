"""A check must discriminate its approved bad inputs, not merely exit nonzero."""
import re

from .models import WorkflowError, digest

ENV = 'WC_NEGATIVE_CONTROL'
EXIT = 17
_FIELDS = ('status', 'exit_code', 'output_bytes', 'output_sha256')


def _identifier(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', value)


def validate(check):
    if 'negative_controls' not in check:
        return
    names = check['negative_controls']
    if (not isinstance(names, list) or not names or not all(map(_identifier, names))
            or len(names) != len(set(names))):
        raise WorkflowError('negative_controls requires distinct case IDs (1-64 letters, digits, hyphens or underscores)')
    if any(key.upper() == ENV for key in check.get('env', {})):
        raise WorkflowError(ENV + ' is reserved for negative_controls')


def preview(plan):
    checks = plan['checks'].values()
    extra = sum(len(check.get('negative_controls', ())) for check in checks)
    if extra:
        plan['negative_control_protocol'] = dict(
            max_invocations=len(plan['checks']) + extra,
            execution='After each passing check, rerun its argv once per listed case with WC_NEGATIVE_CONTROL set',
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
    if not isinstance(row, dict) or set(row) != {'case', *_FIELDS} or not _identifier(row['case']):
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


def satisfied(check, observed):
    expected = check.get('negative_controls')
    if not expected:
        return 'negative_controls' not in observed
    rows = observed.get('negative_controls')
    return (valid(rows) and [row['case'] for row in rows] == expected
            and all(reason(row) is None for row in rows))
