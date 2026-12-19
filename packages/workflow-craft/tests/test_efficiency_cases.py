"""Initial, complete and public-only repairs in disposable fixtures."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_efficiency as trial
from efficiency_cases import CASES


def source(case, kind):
    return {key: case[kind][key].decode() for key in case['editable']}


class EfficiencyCasesTest(unittest.TestCase):
    def test_controls(self):
        for name, case in CASES.items():
            if case['language'] == 'node' and not shutil.which('node'):
                with self.subTest(case=name):
                    self.skipTest('Node required for JavaScript controls')
                continue
            for kind, public, accepted in [('files', False, False), ('fixed', True, True), ('partial', True, False)]:
                with self.subTest(case=name, control=kind):
                    result = trial.grade(case, source(case, kind))
                    self.assertEqual((result['public'], result['accepted']), (public, accepted))
                    self.assertEqual(bool(result['missed']), not accepted)

    def test_frozen_pair_and_approval(self):
        case = CASES['expenses']
        with tempfile.TemporaryDirectory() as tmp, patch.dict(CASES, {'expenses': case}, clear=True):
            root = Path(tmp) / 'trial'
            protocol = trial.prepare(root)
            for arm in trial.ARMS:
                view = trial.interact(root, 'expenses', arm)
                self.assertIn(case['goal'], view['handoff'])
                if arm == 'resume':
                    self.assertNotIn(case['obsolete'], view['handoff'])
                else:
                    trial.interact(root, 'expenses', arm, source(case, 'partial'))
                trial.interact(root, 'expenses', arm, source(case, 'fixed'))
            manifest = trial.capture(root)
            with patch.object(trial, 'run_check') as check:
                with self.assertRaisesRegex(RuntimeError, 'unapproved_manifest'):
                    trial.score(root, '0'*64)
                check.assert_not_called()
            report = trial.score(root, manifest)
            self.assertEqual(report['protocol'], protocol)
            plain, resumed = report['cases']
            self.assertEqual(plain['first'], dict(public=True, accepted=False, missed=[2]))
            self.assertTrue(plain['final']['accepted'] and resumed['first']['accepted'])
            self.assertEqual([(row['operations'], row['rework']) for row in report['cases']], [(3, 1), (2, 0)])
            self.assertTrue(all(row['elapsed_ms'] >= 0 for row in report['cases']))
            path = root / 'protocol.json'
            changed = json.loads(path.read_bytes())
            changed['notes']['expenses']['plain'] += 'changed'
            path.write_bytes(trial.encode(changed))
            with self.assertRaisesRegex(RuntimeError, 'protocol_mismatch'):
                trial.score(root, manifest)

    def test_invalid_inputs_never_execute(self):
        case = CASES['expenses']
        with self.assertRaisesRegex(RuntimeError, 'scope_changed'):
            trial.candidate(case, {**source(case, 'fixed'), '../outside.py': 'pass'})
        with self.assertRaisesRegex(RuntimeError, 'invalid_clock'):
            trial.validate(case, [dict(start=5, end=6, source=None), dict(start=1, end=2, source={})])
        with self.assertRaisesRegex(RuntimeError, 'missing_attempt'):
            trial.validate(case, [dict(start=1, end=2, source=None)])


if __name__ == '__main__':
    unittest.main()
