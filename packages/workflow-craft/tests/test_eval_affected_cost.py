"""End-to-end controls for the offline affected-check cost experiment."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_affected_cost as experiment


class AffectedCostTest(unittest.TestCase):
    def test_complete_and_hidden_dependency(self):
        report = experiment.experiment(1, scales=(2,))
        self.assertEqual(report['status'], 'passed')
        fixed = report['cases']['2-fixed']
        hidden = report['cases']['2-hidden_failure']
        for case in (fixed, hidden):
            self.assertEqual(case['affected']['median']['first_checks'], 1)
            self.assertEqual(case['affected']['median']['total_checks'], 2)
            self.assertEqual(case['full']['median']['total_checks'], 2)
        self.assertEqual(hidden['affected']['samples'][0]['final'], 'failed')
        self.assertEqual(fixed['affected']['samples'][0]['final'], 'passed')
