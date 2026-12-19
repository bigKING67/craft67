import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/workflow-craft/scripts'))
from twc_lib import workspace


class SnapshotEfficiencyTest(unittest.TestCase):
    def test_staged_matches_git_across_fresh_observations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                return subprocess.run(['git', '-C', tmp, *args], check=True, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE).stdout
            git('init', '-q')
            git('config', 'user.name', 'Test')
            git('config', 'user.email', 'test@example.invalid')
            (root / 'original').write_text('content\n')
            git('add', '.')
            git('commit', '-qm', 'initial')
            original_git = workspace.git
            def check(expected_diff_calls):
                calls = []
                def record(path, *args, **kwargs):
                    calls.append(args)
                    return original_git(path, *args, **kwargs)
                with mock.patch.object(workspace, 'git', side_effect=record):
                    snapshot = workspace.inspect(root, 'HEAD')
                oracle = git('diff', '--cached', '--no-renames', '--name-only', '-z', *workspace.CODE_PATHS)
                self.assertEqual(snapshot['staged'], [os.fsdecode(x) for x in oracle.split(b'\0') if x])
                self.assertEqual(sum(c[:2] == ('diff', '--cached') for c in calls), expected_diff_calls)
            check(0)
            (root / 'original').write_text('changed\n')
            check(0)
            git('add', 'original')
            check(1)
            git('mv', 'original', 'renamed')
            check(1)
            git('commit', '-qm', 'rename')
            (root / 'new').write_text('new\n')
            git('add', '-N', 'new')
            check(0)
            git('add', 'new')
            check(1)


if __name__ == '__main__':
    unittest.main()
