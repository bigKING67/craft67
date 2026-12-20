"""Operator protocol invariants without history, browsers, Node or model calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_blind as trial


class BlindTrialTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'trial'
        self.enterContext(patch.object(trial.data, 'inputs', side_effect=lambda name: {
            trial.data.CASES[name]['path']: b'baseline', 'public': b'frozen'}))
        self.enterContext(patch.object(trial, 'context', return_value={'resume': b'json', 'plain': b'note'}))
        self.approved = trial.prepare(self.root)
        self.worker = self.root / 'work/versions/plain'

    def test_protocol_and_public_side_are_frozen(self):
        for name in ('public', 'HANDOFF', 'extra'):
            path = self.worker / name
            previous = path.read_bytes() if path.exists() else None
            path.write_bytes(b'changed')
            with self.assertRaises(RuntimeError):
                trial.capture(self.root, approved_protocol=self.approved)
            if previous is not None:
                path.write_bytes(previous)
            else:
                path.unlink()
        with patch.object(trial.data, 'inputs', return_value={'other': b'new'}):
            with self.assertRaisesRegex(RuntimeError, 'protocol_changed'):
                trial.capture(self.root, approved_protocol=self.approved)

    def test_extended_pairs_and_support_files_are_frozen(self):
        self.assertEqual(set(trial.data.CASES), {
            'versions', 'wait', 'clip', 'headings', 'finitejson', 'statusrename', 'weight', 'stockcode',
            'sourceid', 'reportid', 'receiptid', 'treelink', 'toml', 'deepjson', 'literal', 'session',
            'gitlocal', 'runs', 'state', 'ancestors'})
        for case in trial.data.CASES.values():
            self.assertLess(case['old_pass'], case['total'])
        support = self.root / 'work/headings/resume/public'
        support.write_bytes(b'changed')
        with self.assertRaisesRegex(RuntimeError, 'fixture_changed'):
            trial.capture(self.root, approved_protocol=self.approved)

    def test_changed_note_with_matching_local_digest_cannot_replace_reviewed_input(self):
        with self.assertRaises(TypeError):
            trial.capture(self.root)
        path = self.root / 'protocol.json'
        original = path.read_bytes()
        changed = json.loads(original)
        (self.root / 'work/clip/plain/HANDOFF').write_bytes(b'changed')
        changed['files']['clip']['plain'] = trial.digest(b'changed')
        path.write_bytes(trial.encode(changed))
        with self.assertRaisesRegex(RuntimeError, 'unapproved_protocol'):
            trial.capture(self.root, approved_protocol=trial.digest(original))
        self.assertFalse((self.root / 'first').exists())

    def test_missing_and_symlinked_target_are_not_submissions(self):
        target = self.worker / 'scripts/versions.py'
        target.unlink()
        with self.assertRaisesRegex(RuntimeError, 'missing_input'):
            trial.capture(self.root, approved_protocol=self.approved)
        try:
            target.symlink_to(self.worker / 'public')
        except OSError:
            self.skipTest('symlinks unavailable')
        with self.assertRaisesRegex(RuntimeError, 'unsafe_input'):
            trial.capture(self.root, approved_protocol=self.approved)

    def test_bad_manifest_or_one_changed_source_prevents_all_execution(self):
        approved = trial.capture(self.root, approved_protocol=self.approved)
        with self.assertRaises(FileExistsError):
            trial.capture(self.root, approved_protocol=self.approved)
        with patch.object(trial, 'grade') as run:
            with self.assertRaisesRegex(RuntimeError, 'unapproved_packet'):
                trial.score(self.root, 'f' * 64)
            (self.root / 'first/wait-resume.source').write_bytes(b'different')
            with self.assertRaisesRegex(RuntimeError, 'submission_changed'):
                trial.score(self.root, approved)
            run.assert_not_called()

    def test_duplicate_entry_cannot_replace_a_missing_pair(self):
        trial.capture(self.root, approved_protocol=self.approved)
        path = self.root / 'first/manifest.json'
        manifest = json.loads(path.read_bytes())
        manifest['entries'][-1] = manifest['entries'][0]
        path.write_bytes(trial.encode(manifest))
        with self.assertRaisesRegex(RuntimeError, 'incomplete_pairs'):
            trial.score(self.root, trial.digest(path.read_bytes()))

    def test_report_counts_one_first_attempt_and_links_only_failed_retries(self):
        def grade(name, source):
            return dict(accepted=source == b'correct', check_ms=1)

        target = self.worker / 'scripts/versions.py'
        target.write_bytes(b'correct')
        first = trial.capture(self.root, approved_protocol=self.approved)
        target.write_bytes(b'changed')
        (self.root / 'work/wait/resume/src/server/browser-core/wait.mjs').write_bytes(b'correct')
        second = trial.capture(self.root, first, approved_protocol=self.approved)
        with patch.object(trial, 'grade', side_effect=grade):
            report = trial.score(self.root, first)
            self.assertEqual(report['summary']['plain']['first_pass'], 1)
            self.assertEqual(report['summary']['resume']['first_pass'], 0)
            with self.assertRaisesRegex(RuntimeError, 'passing_submission_replaced'):
                trial.score(self.root, second, retry=True)

    def test_scoring_rejects_ambiguous_denominators_and_execution_errors(self):
        with patch.object(trial.m, 'run_process') as public, patch.object(trial.m, 'execute', return_value=b'9 9'):
            public.return_value.returncode = 0
            with self.assertRaisesRegex(RuntimeError, 'score_invalid'):
                trial.grade('versions', b'candidate')
            public.return_value.returncode = 1
            with self.assertRaisesRegex(RuntimeError, 'invalid_public_execution'):
                trial.grade('versions', b'candidate')
