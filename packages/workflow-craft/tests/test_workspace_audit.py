"""Read-only worktree audit classification and safety tests."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import lifecycle, policy, workspace


class WorkspaceAuditTests(TaskFixture):
    def add_worktree(self, name, branch, start_ref='HEAD'):
        path = self.root.parent / name
        self.git('worktree', 'add', '-q', '-b', branch, str(path), start_ref)
        return path.resolve()

    def by_path(self, report):
        return {Path(row['path']).resolve(): row for row in report['worktrees']}

    def test_audit_classifies_worktrees_and_never_modifies_state(self):
        head = self.git('rev-parse', 'HEAD')
        wt_safe = self.add_worktree('wt-safe', 'feat/safe', head)
        wt_unmerged = self.add_worktree('wt-unmerged', 'feat/unmerged', head)
        (wt_unmerged / 'a.txt').write_text('ahead commit\n')
        subprocess.run(['git', '-C', str(wt_unmerged), 'commit', '-qam', 'unmerged'], check=True)

        wt_wip = self.add_worktree('wt-wip', 'feat/wip', head)
        (wt_wip / 'a.txt').write_text('dirty tracked change\n')

        wt_scratch = self.add_worktree('wt-scratch', 'feat/scratch', head)
        (wt_scratch / 'scratch.tmp').write_text('untracked\n')

        wt_session = self.add_worktree('wt-session', 'feat/session', head)
        config, sha = policy.load(wt_session)
        lifecycle.create(wt_session, config, sha, 'local:active', 'contract.json', None, 'sess-1', offline=True)

        wt_locked = self.add_worktree('wt-locked', 'feat/locked', head)
        self.git('worktree', 'lock', str(wt_locked))

        wt_missing = self.add_worktree('wt-missing', 'feat/missing', head)
        shutil.rmtree(wt_missing)

        before_local = (self.root / '.workflow/local').exists()
        report = workspace.audit(self.root, head)
        self.assertEqual(report['action'], 'audit_worktrees')
        self.assertTrue(report['advisory_only'])
        self.assertTrue(report['deletes_nothing'])
        self.assertEqual((self.root / '.workflow/local').exists(), before_local)

        rows = self.by_path(report)
        self.assertEqual(rows[self.root.resolve()]['bucket'], 'main_worktree')
        self.assertTrue(rows[self.root.resolve()]['is_main'])

        self.assertEqual(rows[wt_safe]['bucket'], 'safe_to_prune_candidate')
        self.assertTrue(rows[wt_safe]['merged_into_base'])
        self.assertEqual((rows[wt_safe]['wip_count'], rows[wt_safe]['untracked_count']), (0, 0))

        self.assertEqual(rows[wt_unmerged]['bucket'], 'unmerged')
        self.assertFalse(rows[wt_unmerged]['merged_into_base'])

        self.assertEqual(rows[wt_wip]['bucket'], 'wip_uncommitted')
        self.assertEqual(rows[wt_wip]['wip_count'], 1)
        self.assertEqual(rows[wt_wip]['untracked_count'], 0)

        self.assertEqual(rows[wt_scratch]['bucket'], 'untracked_only')
        self.assertEqual(rows[wt_scratch]['wip_count'], 0)
        self.assertEqual(rows[wt_scratch]['untracked_count'], 1)

        self.assertEqual(rows[wt_session]['bucket'], 'in_use_session')
        self.assertEqual(rows[wt_session]['active_sessions'], 1)
        self.assertEqual(rows[wt_session]['bound_tasks'], ['local:active'])

        self.assertEqual(rows[wt_locked]['bucket'], 'locked')
        self.assertTrue(rows[wt_locked]['locked'])

        self.assertEqual(rows[wt_missing]['bucket'], 'prunable_missing')
        self.assertFalse(rows[wt_missing]['exists'])

        # Clearing the session binding removes in_use_session protection (task dir remains untracked).
        lifecycle.transition(wt_session, config, sha, 'finish', None, 'sess-1')
        after_finish = self.by_path(workspace.audit(self.root, head))[wt_session]
        self.assertEqual(after_finish['active_sessions'], 0)
        self.assertEqual(after_finish['bucket'], 'untracked_only')

    def test_corrupt_session_binding_fails_closed_as_unknown_and_cli_runs_audit(self):
        wt_bad = self.add_worktree('wt-bad', 'feat/bad')
        sessions_dir = wt_bad / '.workflow/local/sessions'
        sessions_dir.mkdir(parents=True)
        (sessions_dir / 'corrupt.json').write_text('{not valid json')

        run = subprocess.run(
            [sys.executable, '-B', str(RUNTIME / 'twc.py'), '--project', str(self.root),
             'workspace', 'audit', '--base-ref', self.base],
            capture_output=True, text=True, check=True,
        )
        report = json.loads(run.stdout)
        self.assertEqual(report['status'], 'ok')
        self.assertEqual(self.by_path(report)[wt_bad]['bucket'], 'unknown')
        self.assertTrue(wt_bad.is_dir())
