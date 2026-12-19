"""Failure cases for the optional full-history replay."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_repairs as replay


class RepairReplayTests(unittest.TestCase):
    def test_clone_transfers_committed_state_without_unpublished_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve() / 'source'
            repo.mkdir()
            replay.git(repo, 'init', '-q', '-b', 'task/repair')
            replay.identity(repo)
            replay.git(repo, 'commit', '-qm', 'initial', '--allow-empty')
            marker = repo / '.git/objects/pack/tmp_pack_local'
            marker.write_bytes(b'unpublished')
            orphan = replay.git(repo, 'hash-object', '-w', str(marker))
            dest = replay.clone(repo, 'resumed')
            self.assertEqual(replay.git(dest, 'rev-parse', 'HEAD'), replay.git(repo, 'rev-parse', 'HEAD'))
            self.assertEqual(marker.read_bytes(), b'unpublished')
            self.assertFalse((dest / marker.relative_to(repo)).exists())
            self.assertEqual(replay.git(repo, 'cat-file', '-t', orphan), 'blob')
            self.assertNotEqual(replay.run_process(dest, ['git', 'cat-file', '-e', orphan]).returncode, 0)
            for path in (repo, dest):
                self.assertEqual(replay.git(path, 'config', '--local', 'maintenance.auto'), 'false')
                self.assertEqual(replay.git(path, 'config', '--local', 'gc.auto'), '0')

    def test_source_mismatch_rejected_before_execution(self):
        with patch.object(replay, 'execute', return_value=b'changed module') as read:
            with self.assertRaisesRegex(RuntimeError, 'source_mismatch'):
                replay.historical('models', replay.BASE, replay.FILES['models'])
        self.assertEqual(read.call_count, 1)

    def test_incomplete_coverage_or_wrong_failure_does_not_count(self):
        with patch.object(replay, 'execute', return_value=b'9 9'):
            with self.assertRaisesRegex(RuntimeError, 'supplemental_regressions'):
                replay.supplemental(None, 'models', 10)
        failure = dict(status='failed', checks=[dict(check='regression', exit_code=1)])
        with patch.object(replay, 'cli', side_effect=[dict(policy_sha256='preview'), failure]):
            with self.assertRaisesRegex(RuntimeError, 'wrong_failure_mode'):
                replay.verify(None, 'repair', failed=True)
        with patch.object(replay, 'cli', return_value=dict(gate=dict(passed=False), tasks=[], problems=['unrelated'])):
            with self.assertRaisesRegex(RuntimeError, 'incorrect_rejection'):
                replay.rejected(None, 'handoff is stale')
