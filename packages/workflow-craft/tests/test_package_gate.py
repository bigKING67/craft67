"""Offline gate routing and mutation failure accounting."""
from pathlib import Path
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
