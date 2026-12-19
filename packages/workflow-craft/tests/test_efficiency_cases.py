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
                    if kind == 'partial':
                        expected = {'expenses': [2], 'chunks': [4], 'event_snapshot': [3], 'booking': [3, 4]}
                        self.assertEqual(result['missed'], expected[name])

    def test_frozen_pair_and_approval(self):
        case = CASES['expenses']
        with tempfile.TemporaryDirectory() as tmp, patch.dict(CASES, {'expenses': case}, clear=True):
            root = Path(tmp) / 'trial'
            protocol = trial.prepare(root)
            for arm in trial.ARMS:
                view = trial.interact(root, 'expenses', arm)
                self.assertIn(case['goal'], view['handoff'])
                if arm == 'plain':
                    self.assertEqual(view, trial.interact(root, 'expenses', arm))
                if arm == 'resume':
                    self.assertNotIn(case['obsolete'], view['handoff'])
                else:
                    trial.interact(root, 'expenses', arm, source(case, 'partial'))
                trial.interact(root, 'expenses', arm, source(case, 'fixed'))
            manifest = trial.capture(root, protocol)
            with patch.object(trial, 'run_check') as check:
                with self.assertRaisesRegex(RuntimeError, 'unapproved_manifest'):
                    trial.score(root, '0'*64)
                check.assert_not_called()
            report = trial.score(root, manifest)
            self.assertEqual(report['protocol'], protocol)
            plain, resumed = report['cases']
            self.assertEqual(plain['first'], dict(public=True, accepted=False, missed=[2]))
            self.assertTrue(plain['final']['accepted'] and resumed['first']['accepted'])
            self.assertEqual([(row['operations'], row['rework']) for row in report['cases']], [(4, 1), (2, 0)])
            self.assertTrue(all(row['elapsed_ms'] >= 0 for row in report['cases']))
            path = root / 'protocol.json'
            changed = json.loads(path.read_bytes())
            changed['notes']['expenses']['plain'] += 'changed'
            path.write_bytes(trial.encode(changed))
            with self.assertRaisesRegex(RuntimeError, 'protocol_mismatch'):
                trial.score(root, manifest)
            with self.assertRaisesRegex(RuntimeError, 'unapproved_protocol'):
                trial.capture(root, protocol)

    def test_unapproved_protocol_and_unsafe_logs(self):
        case = CASES['expenses']
        with tempfile.TemporaryDirectory() as tmp, patch.dict(CASES, {'expenses': case}, clear=True):
            root = Path(tmp) / 'trial'
            protocol = trial.prepare(root)
            target = Path(tmp) / 'target'
            target.write_bytes(b'untouched')
            log = root / 'expenses-plain.jsonl'
            try:
                log.symlink_to(target)
            except OSError as exc:
                self.skipTest(f'symlinks unavailable: {exc}')
            with patch.object(trial, 'run_check') as check:
                for submission in (None, source(case, 'fixed')):
                    with self.assertRaisesRegex(RuntimeError, 'unsafe_log'):
                        trial.interact(root, 'expenses', 'plain', submission)
                check.assert_not_called()
            self.assertEqual(target.read_bytes(), b'untouched')
            with self.assertRaisesRegex(RuntimeError, 'unapproved_protocol'):
                trial.capture(root, '0' * 64)
            with self.assertRaisesRegex(RuntimeError, 'unsafe_log'):
                trial.capture(root, protocol)
            log.unlink()
            log.mkdir()
            with self.assertRaisesRegex(RuntimeError, 'unsafe_log'):
                trial.interact(root, 'expenses', 'plain')

    def test_invalid_event_shapes_and_clocks(self):
        case = CASES['expenses']
        valid = source(case, 'fixed')
        first = dict(start=1, end=2, source=None)
        for bad in [dict(start=2.0, end=3, source=valid),
                    dict(start=True, end=3, source=valid),
                    dict(start=2, end=3, source=None),
                    dict(start=2, end=3, source=valid, extra=True),
                    {'start': 2}]:
            with self.subTest(event=bad), self.assertRaises(RuntimeError):
                trial.validate(case, [dict(first, binding={}), dict(bad, binding={})], binding={})

    def test_invalid_inputs_never_execute(self):
        case = CASES['expenses']
        with self.assertRaisesRegex(RuntimeError, 'scope_changed'):
            trial.candidate(case, {**source(case, 'fixed'), '../outside.py': 'pass'})
        with self.assertRaisesRegex(RuntimeError, 'invalid_clock'):
            trial.validate(case, [dict(start=5, end=6, source=None, binding={}),
                                  dict(start=1, end=2, source={}, binding={})], binding={})
        with self.assertRaisesRegex(RuntimeError, 'missing_attempt'):
            trial.validate(case, [dict(start=1, end=2, source=None, binding={})], binding={})


if __name__ == '__main__':
    unittest.main()
