"""Opt-in check of a single standard unittest summary. Project output is unattested."""
import re

# Count headers across the entire stream, including at read boundaries. Keep only
# the suffix needed for a complete final summary. Never persist the matched text.
_HEADER = b'\nRan '
_FINAL = re.compile(
    rb'\n-{70}\r?\nRan ([0-9]{1,9}) tests? in [0-9]+(?:\.[0-9]+)?s\r?\n\r?\n'
    rb'OK(?: \((?:(?:skipped|expected failures)=[0-9]{1,9})'
    rb'(?:, (?:skipped|expected failures)=[0-9]{1,9})?\))?\r?\n?\Z'
)
_COUNTS = re.compile(rb'(skipped|expected failures)=([0-9]{1,9})')


class Summary:
    def __init__(self):
        self.headers = 0
        self.tail = b'\n'

    def feed(self, block):
        self.headers += (self.tail[-(len(_HEADER) - 1):] + block).count(_HEADER)
        self.tail = (self.tail + block)[-512:]

    def read(self):
        match = _FINAL.search(self.tail)
        if self.headers != 1 or not match:
            return None
        counts = _COUNTS.findall(match[0])
        if len(dict(counts)) != len(counts):
            return None
        extras = dict(counts)
        ran = int(match[1])
        skipped = int(extras.get(b'skipped', 0))
        expected = int(extras.get(b'expected failures', 0))
        if skipped + expected > ran:
            return None
        return dict(ran=ran, skipped=skipped, expected_failures=expected, passed=ran - skipped - expected)

    def apply(self, result, minimum):
        if result['status'] != 'passed':
            return
        report = self.read()
        if report is None:
            result.update(status='incomplete', reason='unittest_summary_invalid')
            return
        result['unittest'] = report
        if report['passed'] < minimum:
            result.update(status='incomplete', reason='unittest_too_few_passed')


def valid(report):
    return (isinstance(report, dict) and set(report) == {'ran', 'skipped', 'expected_failures', 'passed'}
            and all(type(value) is int and 0 <= value <= 999999999 for value in report.values())
            and report['ran'] == report['passed'] + report['skipped'] + report['expected_failures'])


def satisfied(check, observed):
    minimum = check.get('unittest_min_passed')
    if minimum is None:
        return True
    report = observed.get('unittest')
    return valid(report) and report['passed'] >= minimum
