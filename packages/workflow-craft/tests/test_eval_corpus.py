"""Public toy corpus exercises the same replay path as private local cases."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_corpus as replay


class CorpusTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.case = self.root / 'private-id'
        for name, data in [('original', b'1'), ('partial', b'2'), ('fixed', b'0'), ('submission', b'3')]:
            replay.save(self.case / name, {'result.txt': data})
        replay.save(self.case / 'public', {'public.py': b"int(open('result.txt').read())\n"})
        replay.save(self.case / 'hidden', {'boundary.py': b"""from pathlib import Path
if int(Path('result.txt').read_bytes()) != 0:
    print('wc-reject historical')
    raise SystemExit(17)
"""})

    def cli(self, *args, expected=0):
        proc = subprocess.run([sys.executable, '-B', replay.__file__, '--corpus', self.root, *args],
                              capture_output=True, timeout=240)
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        self.assertNotIn(b'private-id', proc.stdout)
        self.assertNotIn(b'result.txt', proc.stdout)
        return json.loads(proc.stdout)

    def test_reviewed_snapshot_survives_clone_but_missing_provenance_does_not(self):
        replay.save(self.case / 'submission', {'result.txt': b'2'})
        plan = self.cli()
        self.assertEqual(plan['mode'], 'preview')
        report = self.cli('--execute', '--approved', plan['approval'])
        self.assertTrue(report['passed'])
        self.assertEqual(report['summary'], [dict(accepted=0, submissions=1, deferred=1, incomplete=0)])
        row = report['results'][0][0]
        self.assertEqual(report['cost_totals'][0]['complete_cases'], 1)
        self.assertEqual({k: report['cost_totals'][0][k] for k in row['cost']}, row['cost'])
        self.assertGreater(row['cost']['git_calls'], 0)
        self.assertGreater(row['cost']['wc_outer_calls'], 0)
        self.assertEqual(row['cost']['verify_direct'], 7)
        self.assertEqual(row['cost']['verify_historical'], 1)
        self.assertGreater(row['cost']['resume_bytes'], 0)
        self.assertEqual(set(row['variant_cost']), {'submission', 'fixed'})
        for key in row['cost']:
            self.assertLessEqual(sum(v[key] for v in row['variant_cost'].values()), row['cost'][key])
        for key in ('partial_rejected', 'reference_passed', 'resumed', 'stripped_rejected'):
            self.assertTrue(row[key])

    def test_exception_preserves_other_scores_without_counting_a_rejection(self):
        passed = dict(unrelated='deferred', submission_passed=True)
        with patch.object(replay.Trial, 'replay', side_effect=[ValueError('private output'), passed]):
            rows = replay.compare({}, [{}, {}])
        report, code = replay.summarize([rows, [passed, passed]])
        self.assertEqual(code, 2)
        self.assertFalse(report['passed'])
        self.assertNotIn('private output', json.dumps(report))
        self.assertEqual(report['summary'][0], dict(accepted=1, submissions=1, deferred=1, incomplete=1))
        self.assertEqual(report['summary'][1]['accepted'], 2)

    def test_no_execution_after_approval_drift(self):
        plan = self.cli()
        replay.save(self.case / 'submission', {'result.txt': b'4'})
        self.assertNotEqual(plan['approval'], self.cli()['approval'])
        self.assertFalse(self.cli('--execute', '--approved', plan['approval'], expected=2)['passed'])
        self.assertFalse(self.cli('--execute', expected=2)['passed'])

    def test_preview_binds_hidden_files_runtime_order_and_workers(self):
        paths = [replay.CLI, replay.CLI]

        def plan(workers=1):
            return replay.snapshot(self.root, paths, workers)[2]['approval']
        original = plan()
        paths[0] = Path(os.path.relpath(replay.CLI))
        self.assertEqual(original, plan())
        self.assertNotEqual(original, plan(2))
        replay.save(self.case / 'hidden', {'extra': b'only hidden'})
        changed = plan()
        self.assertNotEqual(original, changed)
        with tempfile.TemporaryDirectory() as tmp:
            replay.save(Path(tmp), {'scripts/wc.py': b'exit()', 'VERSION': b'0.1'})
            paths[0] = Path(tmp) / 'scripts/wc.py'
            other = plan()
            self.assertNotEqual(changed, other)
            paths.reverse()
            self.assertNotEqual(other, plan())

    def test_controls_must_differ_and_not_overlap_checks(self):
        for data in (b'0', b'1'):
            replay.save(self.case / 'partial', {'result.txt': data})
            with self.assertRaisesRegex(ValueError, 'invalid controls'):
                replay.read_case(self.case)
        replay.save(self.case / 'partial', {'result.txt': b'2'})
        replay.save(self.case / 'hidden', {'Result.txt': b'injected'})
        with self.assertRaisesRegex(ValueError, 'input collision'):
            replay.read_case(self.case)

    def test_forbidden_directories_and_unreviewed_environment(self):
        with patch.dict(os.environ, PRIVATE_TOKEN='value', GIT_DIR='other'):
            env = replay.environment(self.root)
        self.assertNotIn('PRIVATE_TOKEN', env)
        self.assertNotIn('GIT_DIR', env)
        self.assertEqual(env['GOPROXY'], 'off')
        replay.save(self.case / 'original', {'.GIT/HEAD': b'no'})
        with self.assertRaisesRegex(ValueError, 'unsafe entry'):
            replay.read_case(self.case)

    def test_refuse_symlinked_fixture(self):
        try:
            (self.case / 'public/link').symlink_to(self.case / 'hidden/boundary.py')
        except OSError:
            self.skipTest('symlink unavailable')
        with self.assertRaisesRegex(ValueError, 'unsafe entry'):
            replay.read_case(self.case)
