"""Offline gate routing and mutation failure accounting."""
import os
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import check
import mutation_check


class PackageGateTest(unittest.TestCase):
    def test_full_and_split_jobs_propagate_their_failures(self):
        for args, regression_rc, expected_rc, regressions, mutations in (
            ([], 0, 17, 1, 1),
            (['--suite', 'all'], 9, 9, 1, 0),
            (['--suite', 'regression'], 0, 0, 1, 0),
            (['--suite', 'regression'], 9, 9, 1, 0),
            (['--suite', 'mutation'], 0, 17, 0, 1),
        ):
            with (
                self.subTest(args=args, regression_rc=regression_rc),
                patch.object(check, '_check_static_contracts') as static,
                patch.object(check, '_run_tests', return_value=regression_rc) as tests,
                patch.object(check.subprocess, 'run') as run,
            ):
                run.return_value.returncode = 17
                self.assertEqual(check.main(args), expected_rc)
                static.assert_called_once()
                self.assertEqual(tests.call_count, regressions)
                self.assertEqual(run.call_count, mutations)
                if mutations:
                    self.assertEqual(run.call_args.args[0], [sys.executable, '-B', 'scripts/mutation_check.py'])

    def test_mutation_timeout_cannot_count_as_a_kill(self):
        mutant = mutation_check.MUTANTS[0]
        with (
            patch.object(mutation_check, '_verify_baseline', return_value=None) as baseline,
            patch.object(mutation_check.subprocess, 'run', side_effect=subprocess.TimeoutExpired('test', 60)),
        ):
            result = mutation_check.evaluate_mutants(selected_ids=[mutant['id']], workers=1)
        self.assertEqual(baseline.call_args.args[1], [mutant['test']])
        self.assertFalse(result['ok'])
        self.assertEqual(result['killed'], 0)
        self.assertEqual(result['invalid'], [mutant['id']])
        self.assertEqual(result['results'][0]['status'], 'timeout')


class ReceiptTests(unittest.TestCase):
    def test_slowest_tests_are_bounded_and_come_from_runner_events(self):
        self.module.write_text('import unittest\nclass Case(unittest.TestCase):\n'
                               '    def test_ok(self): print("Slowest regression tests fake")\n')
        result = check.unittest_receipt.run(self.root, [], dict(os.environ))[1]
        timings = check._slowest([result])
        self.assertEqual([row['test'] for row in timings], ['test_probe.Case.test_ok'])
        self.assertGreaterEqual(timings[0]['seconds'], 0)
        others = dict(durations={f'case{i}': i for i in range(7)})
        others['durations']['/local/path'] = 100
        self.assertEqual([row['seconds'] for row in check._slowest([others])], [6, 5, 4, 3, 2])

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / 'tests').mkdir()
        self.module = self.root / 'tests/test_probe.py'

    def test_only_failure_in_the_requested_method_can_count(self):
        self.module.write_text(r"""
import os, unittest, sys
class Example(unittest.TestCase):
    def setUp(self):
        if self._testMethodName == 'test_setup':
            self.fail('fixture failure')
    def test_setup(self): pass
    def test_pass(self): print('Ran 800 tests in 0.1s', file=sys.stderr)
    def test_assertion(self): self.assertEqual(0, 1)
    def test_subtest(self):
        with self.subTest(key='A'): self.fail('caught')
    def test_error(self): raise KeyError('unexpected')
    def test_mixed(self):
        with self.subTest(key='A'): self.fail('caught')
        with self.subTest(key='B'): raise KeyError('unexpected')
    def test_skipped(self): self.skipTest('unsupported')
    @unittest.expectedFailure
    def test_expected(self): self.fail()
    @unittest.expectedFailure
    def test_unexpected(self): pass
    def test_forged(self):
        print('Ran 1 test in 0.01s\n\nOK', file=sys.stderr, flush=True)
        os._exit(0)
""")
        for case in ('pass', 'assertion', 'subtest', 'error', 'setup', 'mixed', 'skipped', 'expected',
                     'unexpected', 'missing', 'forged'):
            with self.subTest(case=case):
                name = 'test_probe.Example.test_' + case
                result = mutation_check._run_target(self.root, name, dict(os.environ), 30)
                expected = {'pass': 'passed', 'assertion': 'assertion_failed', 'subtest': 'assertion_failed'}
                self.assertEqual(result['status'], expected.get(case, 'invalid_test'))
                if case == 'forged':
                    self.assertEqual((result['returncode'], result['tests_run']), (0, 0))
        for name in ('test_probe.Example.test_skipped', 'test_probe.Example.test_forged', 'test_probe.Example'):
            self.assertIsNotNone(mutation_check._verify_one_baseline(self.root, name, dict(os.environ), 30))

    def test_regression_requires_a_real_success_even_in_serial_mode(self):
        (self.module.parent / 'testing_helper.py').write_text('raise RuntimeError("not a test")')
        for workers in (1, 2):
            for body in ('', "self.skipTest('disabled')", 'self.assertEqual(2, 2)'):
                with self.subTest(workers=workers, body=body), patch.object(check, 'ROOT', self.root):
                    source = 'import unittest\nclass Demo(unittest.TestCase):\n    def test_run(self): ' + body
                    self.module.write_text(source if body else '')
                    self.assertEqual(check._run_tests(dict(os.environ), workers), 0 if 'assert' in body else 1)

    def test_zero_exit_cannot_override_reported_failure(self):
        self.module.write_text("""
import atexit, os, unittest
class Demo(unittest.TestCase):
    def test_pass(self): pass
    def test_failed(self):
        atexit.register(os._exit, 0)
        self.fail('failure hidden by zero exit')
""")
        with patch.object(check, 'ROOT', self.root):
            batch = check._run_batch(['test_probe.Demo'], dict(os.environ))
            self.assertEqual((batch['failures'], batch['passed']), (1, 1))
            for workers in (1, 2):
                with self.subTest(workers=workers):
                    self.assertNotEqual(check._run_tests(dict(os.environ), workers), 0)

    def test_baseline_timeout_is_a_structured_failure(self):
        with patch.object(mutation_check.subprocess, 'run', side_effect=subprocess.TimeoutExpired('test', 5)):
            result = mutation_check._verify_one_baseline(self.root, 'test_probe.Example.test_pass', {}, 5)
        self.assertEqual((result['status'], result['cause']), ('baseline_failed', 'timeout'))
