"""Recovery projections must preserve blockers and never imply authorization."""
import json
import subprocess
import sys
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import context, policy, tasks, workspace


class ResumeBriefTests(TaskFixture):
    def cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, '-B', str(RUNTIME / 'twc.py'), '--project', str(self.root), *args],
                                capture_output=True, timeout=60)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def compare(self, *args):
        full = self.cli(*args, '--compact')
        short = self.cli(*args, '--brief')
        for name in ('next_actions', 'next_actions_note', 'blocked_by', 'stale_sources', 'stale_locked',
                     'stale_proofs', 'scope_overlaps', 'protected_changes', 'acceptance', 'goal'):
            self.assertEqual(short[name], full[name], name)
        for name, check in full['checks'].items():
            self.assertEqual(short['checks'][name]['status'], check['status'])
            self.assertEqual(short['checks'][name].get('reason'), check.get('reason'))
        self.assertFalse(short['merge_authorized'])
        self.assertNotIn('commits_since_handoff', short)
        self.assertNotIn('handed_off_by', short)
        return short

    def test_one_scan_for_binding_or_branch_and_no_clock_cache(self):
        self.prepare()
        self.verify()
        self.commit_task()
        config, sha = self.configuration()
        runtime = policy.runtime_identity()
        for binding in (context.binding(self.root), None):
            with patch.object(tasks, 'inspect', wraps=workspace.inspect) as inspect:
                view = tasks.resume(self.root, config, sha, runtime, binding)
                self.assertEqual(view['checks']['unit']['status'], 'passed')
                self.assertEqual(inspect.call_count, 1)
        (self.root / 'a.txt').write_text('changed\n')
        self.assertEqual(self.resume()['checks']['unit']['status'], 'stale')

    def test_rename_into_scope_reports_both_staged_and_worktree_source(self):
        (self.root / 'other.txt').write_text('owned by another session\n')
        self.git('add', 'other.txt')
        self.git('commit', '-qm', 'other file')
        self.contract_file('rename.json', scope=['new.txt'])
        config, sha = self.configuration()
        context.prepare(self.root, config, sha, 'pr:3', 'rename.json', offline=True)
        self.git('mv', 'other.txt', 'new.txt')
        view = self.compare('resume')
        self.assertEqual(view['code']['outside_scope'], ['other.txt'])
        self.assertEqual(view['code']['staged_outside_scope'], ['other.txt'])
        self.assertIn('review_staged_files_outside_scope_before_commit', view['next_actions'])

    def test_previous_handoff_detects_replaced_evidence_and_changed_code(self):
        cfg = self.root / '.workflow/config.toml'
        cfg.write_text(cfg.read_text().replace(self.base, 'main'))
        self.git('commit', '-qam', 'set integration branch')
        self.git('checkout', '-qb', 'feature')
        self.prepare()
        self.verify()
        self.draft()
        self.commit_task()
        view = self.compare('resume')
        self.assertEqual(view['last_handoff']['freshness'], 'current')
        self.assertEqual(view['last_handoff']['stale_reasons'], [])
        self.cli('check', '--gate')
        self.verify()
        self.commit_task()
        updated = self.compare('resume')
        self.assertEqual(updated['last_handoff']['freshness'], 'stale')
        self.assertIn('evidence_changed', updated['last_handoff']['stale_reasons'])
        self.assertIn('review_stale_handoff_before_reuse', updated['next_actions'])
        stale = self.cli('check', '--gate', '--allow-protected', expected=1)
        self.assertIn('evidence_changed', str(stale['tasks'][0]['problems']))
        self.draft()
        self.commit_task()
        self.cli('check', '--gate')
        self.assertEqual(self.resume()['last_handoff']['freshness'], 'current')
        (self.root / 'a.txt').write_text('update\n')
        dirty = self.compare('resume')
        self.assertIn('code_or_base_changed', dirty['last_handoff']['stale_reasons'])
        self.assertEqual(dirty['checks']['unit']['status'], 'stale')
        self.assertIn('verify: unit', dirty['next_actions'])

    def test_scope_of_cross_task_rename_preserves_both_owners(self):
        self.prepare()
        note = '.workflow/tasks/pr-3/note.md'
        (self.root / note).write_text('shared proof')
        self.prepare('pr:4', rebind=True)
        self.commit_task()
        target = '.workflow/tasks/pr-4/note.md'
        self.git('mv', note, target)
        view = self.compare('resume')
        self.assertEqual(set(view['code']['task_metadata_changes']), {note, target})
        self.assertIn('review_other_task_metadata_before_commit', view['next_actions'])
        self.assertTrue(any(action.startswith('commit_task_metadata:') for action in view['next_actions']))

    def test_cleanliness_and_repository_drift_do_not_invalidate_matching_code_evidence(self):
        self.prepare()
        (self.root / 'a.txt').write_text('same bytes before and after commit')
        self.verify()
        self.draft()
        self.git('commit', '-qam', 'commit implementation')
        view = self.compare('resume')
        self.assertEqual(view['checks']['unit']['status'], 'passed')
        self.assertIn('workspace_cleanliness_changed', view['last_handoff']['stale_reasons'])
        self.draft()
        self.git('remote', 'set-url', 'origin', 'https://gitea.example.invalid/team/different.git')
        other = self.compare('resume')
        self.assertIn('repository_mismatch', other['last_handoff']['stale_reasons'])
        self.assertEqual(other['last_handoff']['freshness'], 'stale')

    def test_changed_proof_and_other_task_metadata_remain_actionable(self):
        self.prepare()
        note = self.root / '.workflow/tasks/pr-3/note.md'
        note.write_text('reviewed')
        self.verify()
        self.cli('handoff', '--draft', '--done', 'verified code', '--next', 'review changes',
                 '--proof', '.workflow/tasks/pr-3/note.md')
        self.commit_task()
        note.write_text('amended')
        self.commit_task()
        self.assertIn('proof_changed', self.compare('resume')['last_handoff']['stale_reasons'])
        self.prepare('pr:4', rebind=True)
        self.commit_task()
        note.write_text('other task in progress')
        view = self.compare('resume')
        self.assertIn('review_other_task_metadata_before_commit', view['next_actions'])
        self.assertFalse(any(action.startswith('commit_task_metadata') for action in view['next_actions']))

    def test_planning_hint_can_be_executed_and_cannot_steal_a_session(self):
        self.contract_file('waiting.json', dependencies=['pr:99'])
        self.cli('--session', 'current', 'task', 'create', '--task', 'pr:3', '--offline', '--contract', 'waiting.json')
        self.cli('--session', 'other', 'task', 'create', '--task', 'pr:4', '--offline', '--contract', 'contract.json')
        view = self.compare('--session', 'current', 'resume')
        self.assertEqual(view['blocked_by'], [dict(task='pr:99', status='missing')])
        hint = view['next_actions'][0]
        self.assertEqual(hint, 'task start --session current --task pr:3')
        self.cli('--session', 'other', *hint.split(), expected=2)
        self.assertEqual(self.cli(*hint.split())['execution_state'], 'in_progress')
        preview = self.compare('--session', 'current', 'resume', '--task', 'pr:4')
        self.assertIn('<new-session-id>', preview['next_actions'][0])
        self.assertEqual(self.cli('--session', 'current', 'resume', '--brief')['task'], 'pr:3')
