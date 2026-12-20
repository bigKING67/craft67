"""Require actual successes in an explicitly selected standard unittest report."""
import json
from pathlib import Path
import sys
import unittest

from test_tasks import TaskFixture
from twc_lib import ci_checks, evidence, policy, records, unittest_report
from twc_lib.models import WorkflowError


class SummaryTests(unittest.TestCase):
    def test_fragmented_report_and_invalid_or_multiple_summaries(self):
        valid = b'-' * 70 + b'\r\nRan 4 tests in 0.002s\r\n\r\nOK (skipped=2, expected failures=1)\r\n'
        summary = unittest_report.Summary()
        for byte in valid:
            summary.feed(bytes([byte]))
        self.assertEqual(summary.read(), dict(ran=4, passed=1, skipped=2, expected_failures=1))
        for invalid in (b'', b'OK', valid[:-9], valid + b'unrelated', valid.replace(b'4 tests', b'2 tests'),
                        valid.replace(b'expected failures', b'skipped'), valid + b'x' * 70000 + b'\n' + valid,
                        valid.replace(b'OK', b'FAILED'), valid.replace(b'4 tests', b'9' * 6000 + b' tests')):
            with self.subTest(length=len(invalid)):
                summary = unittest_report.Summary()
                summary.feed(invalid)
                self.assertIsNone(summary.read())
        result = dict(status='passed', exit_code=0)
        empty = unittest_report.Summary()
        empty.feed(b'-' * 70 + b'\nRan 0 tests in 0.000s\n\nOK\n')
        empty.apply(result, 1)
        self.assertEqual(result['status'], 'incomplete')
        self.assertEqual(result['unittest']['passed'], 0)

    def test_threshold_type_and_ci_binding(self):
        for minimum in (True, False, 0, -1, '1', 1.5, 10**9):
            with self.subTest(minimum=minimum), self.assertRaisesRegex(WorkflowError, 'unittest_min_passed'):
                policy._validate_single_check('unit', dict(argv=['python'], unittest_min_passed=minimum))
        with self.assertRaisesRegex(WorkflowError, 'unittest_min_passed'):
            ci_checks._step(Path.cwd(), 'unit', dict(argv=['python'], unittest_min_passed=1))


class UnittestEvidenceTests(TaskFixture):
    def setup_suite(self, minimum):
        source = """import unittest
class Suite(unittest.TestCase):
    @unittest.skip('private reason')
    def test_skip(self): pass
    @unittest.expectedFailure
    def test_expected(self): self.fail('expected')
    def test_pass(self): self.assertEqual(3 + 4, 7)
if __name__ == '__main__': unittest.main()
"""
        (self.root / 'suite.py').write_text(source)
        cfg = self.root / '.workflow/config.toml'
        policy_text = cfg.read_text().split('[checks.')[0]
        argv = json.dumps([sys.executable, '-I', '-B', 'suite.py'])
        cfg.write_text(policy_text + f'[checks.unit]\nargv = {argv}\nhermetic = true\nunittest_min_passed = {minimum}\n'
                       + f'[checks.other]\nargv = {argv}\n')
        self.git('add', '--', 'suite.py', '.workflow/config.toml')
        self.git('commit', '-qm', 'approve test result policy')
        self.prepare()

    def test_real_skip_only_exit_zero_and_silent_success_do_not_certify(self):
        self.setup_suite(2)
        run = self.verify()
        row, other = run['checks']
        self.assertEqual((row['exit_code'], row['status'], row['reason'], other['status']),
                         (0, 'incomplete', 'unittest_too_few_passed', 'not_run'))
        self.assertEqual(row['unittest'], dict(ran=3, passed=1, skipped=1, expected_failures=1))
        self.assertEqual(run['failure_guidance']['unit'], 'inspect_unittest_discovery_and_skips')
        self.assertEqual(self.resume()['checks']['unit']['status'], 'incomplete')
        check = self.configuration()[0]['checks']['unit']
        skip = dict(check, argv=check['argv'] + ['Suite.test_skip'], unittest_min_passed=1)
        for config, status, reason in [
                (skip, 'incomplete', 'unittest_too_few_passed'),
                (dict(check, argv=[sys.executable, '-c', 'pass']), 'incomplete', 'unittest_summary_invalid'),
                (dict(argv=skip['argv']), 'passed', None)]:
            result = evidence.execute(self.root, 'unit', config, 'UNUSED_TOKEN')
            self.assertEqual((result['exit_code'], result['status'], result['reason']), (0, status, reason))

    def test_portable_evidence_and_pending_recheck_minimum(self):
        self.setup_suite(1)
        run = self.verify(selected=['unit'])
        self.assertEqual(run['status'], 'passed')
        path = self.root / run['task_evidence']
        original = json.loads(path.read_bytes())
        row = original['checks'][0]
        self.assertEqual(evidence.execution_summary(run)['checks'][0]['unittest'], row['unittest'])
        self.assertNotIn('private reason', path.read_text())
        self.assertEqual(self.resume()['checks']['unit']['status'], 'passed')
        self.assertIn('unit', evidence.verify(self.root, *self.configuration(), pending=True)['retained'])
        for changes in (dict(passed=True), dict(passed=0), dict(skipped=-1), dict(unexpected=4)):
            with self.subTest(changes=changes), self.assertRaisesRegex(WorkflowError, 'check.unittest'):
                records._check(dict(row, unittest=dict(row['unittest'], **changes)), portable=True)
        del row['unittest']
        path.write_text(json.dumps(original))
        self.assertEqual(self.resume()['checks']['unit']['status'], 'incomplete')
        pending = evidence.verify(self.root, *self.configuration(), pending=True)
        self.assertEqual(pending['retained'], {})
        self.assertEqual(pending['pending_reasons'].get('unit'), 'unittest_result_missing_or_insufficient')
