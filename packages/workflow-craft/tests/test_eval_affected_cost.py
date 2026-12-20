"""End-to-end controls for the offline affected-check cost experiment."""
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_affected_cost as experiment


class AffectedCostTest(unittest.TestCase):
    def test_read_only_objects_are_cleaned_even_when_a_measurement_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp).resolve() / 'seed'
            obj = Path('.git/objects/ab/example')
            (source / obj).parent.mkdir(parents=True)
            (source / obj).write_bytes(b'original')
            (source / obj).chmod(stat.S_IREAD)
            with self.assertRaisesRegex(RuntimeError, 'measurement failed'):
                with experiment.trial_copy(source) as repo:
                    self.assertFalse((repo / obj).stat().st_mode & stat.S_IWRITE)
                    raise RuntimeError('measurement failed')
            self.assertEqual(list(source.parent.iterdir()), [source])
            self.assertEqual((source / obj).read_bytes(), b'original')
            self.assertFalse((source / obj).stat().st_mode & stat.S_IWRITE)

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
