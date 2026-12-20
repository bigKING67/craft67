"""Task revisions, concurrent sessions and real unmerged Git records."""
import json
import subprocess
import sys
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import context, evidence, handoff, lifecycle, records, tasks
from twc_lib.models import WorkflowError, canonical, digest


class ContinuityTests(TaskFixture):
    def cli(self, *args, session='author', expected=0):
        result = subprocess.run([sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(self.root),
                                 '--session', session, *args], capture_output=True, timeout=60)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def start(self):
        self.git('switch', '-qc', 'topic')
        self.cli('task', 'create', '--task', 'pr:3', '--contract', 'contract.json', '--offline')
        self.cli('task', 'start', '--task', 'pr:3')
        self.verify(session='author')
        self.cli('handoff', '--draft', '--done', 'Checked first requirement', '--next', 'Review the change')
        self.commit_task()

    def update(self, **changes):
        (self.root / 'contract.json').write_text(json.dumps(dict(self.contract, **changes)))
        return self.prepare(update_contract=True, session='editor')

    def test_reverting_contract_text_cannot_restore_old_evidence_or_handoff(self):
        self.start()
        self.assertTrue(self.cli('check', '--gate', '--require-task')['gate']['passed'])
        self.update(goal='Changed requirement')
        self.assertEqual(self.update()['revision'], 3)
        self.commit_task()
        view = self.cli('resume', '--brief')
        self.assertEqual(view['checks']['unit']['status'], 'stale')
        self.assertIn('contract_revision_changed', view['last_handoff']['stale_reasons'])
        self.assertEqual(view['binding_drift'], dict(previous_revision=1, current_revision=3))
        self.assertNotIn('verify: unit', view['next_actions'])
        self.assertFalse(self.cli('check', '--gate', '--require-task', expected=1)['gate']['passed'])
        self.cli(*view['next_actions'][-1].split())
        self.assertNotIn('binding_drift', self.cli('resume', '--compact'))
        result = self.verify(session='author')
        self.assertEqual(result['task_revision'], 3)
        summary = json.loads((self.root / result['task_evidence']).read_bytes())
        self.assertEqual(summary['task_revision'], 3)
        self.assertEqual(summary['checks'][0]['supersedes'], [])
        self.cli('handoff', '--draft', '--done', 'Rechecked latest contract', '--next', 'Independent review')
        self.cli('task', 'complete')
        self.commit_task()
        self.assertTrue(self.cli('check', '--gate', '--require-task')['gate']['passed'])

    def test_rollback_cannot_revive_prior_evidence_even_after_commit(self):
        self.start()
        path = self.root / '.workflow/tasks/pr-3/task.json'
        first = path.read_bytes()
        self.update(goal='Change scope of the goal')
        self.update()
        self.commit_task()
        latest = path.read_bytes()
        path.write_bytes(first)
        self.assertEqual(self.cli('resume', '--brief').get('reason'), 'task_revision_rollback')
        self.commit_task()
        for flag in ('--compact', '--brief'):
            view = self.cli('resume', flag)
            self.assertEqual((view['status'], view['revision'], view['highest_committed_revision']), ('blocked', 1, 3))
            self.assertNotIn('checks', view)
            self.assertFalse(view['merge_authorized'])
        result = self.cli('check', '--gate', '--require-task', expected=1)
        self.assertFalse(result['gate']['passed'])
        self.assertTrue(any('Task revision rollback' in issue for issue in result['problems']))
        for args in [('task', 'complete'), ('task', 'start', '--task', 'pr:3'),
                     ('handoff', '--draft', '--done', 'Stale attempt', '--next', 'Review it')]:
            self.assertIn('revision rollback', self.cli(*args, expected=2)['message'])
        with patch.object(evidence, 'execute', side_effect=AssertionError('must not run')):
            with self.assertRaisesRegex(WorkflowError, 'revision rollback'):
                self.verify(session='author')
        with self.assertRaisesRegex(WorkflowError, 'revision rollback'):
            self.prepare(session='author', update_contract=True)
        self.assertEqual(self.git('status', '--porcelain'), '')
        path.write_bytes(latest)
        self.assertEqual(self.cli('resume', '--brief')['checks']['unit']['status'], 'stale')
        self.cli('task', 'start', '--task', 'pr:3')
        self.verify(session='author')
        self.cli('handoff', '--draft', '--done', 'Rechecked latest contract', '--next', 'Review report')
        self.commit_task()
        self.assertTrue(self.cli('check', '--gate', '--require-task')['gate']['passed'])

    def test_discarded_merge_parent_and_unrelated_branch_are_distinct(self):
        self.start()
        self.git('switch', '-qc', 'alternate')
        self.update(goal='Another requirement')
        self.update()
        self.commit_task()
        self.git('switch', '-q', 'topic')
        self.assertTrue(self.cli('check', '--gate', '--require-task')['gate']['passed'])
        self.git('merge', '-q', '--no-edit', '--no-ff', '-s', 'ours', 'alternate')
        self.assertEqual(self.cli('resume', '--brief').get('reason'), 'task_revision_rollback')
        self.assertFalse(self.cli('check', '--gate', '--require-task', expected=1)['gate']['passed'])

    def test_shallow_task_branch_cannot_certify_complete_revision_history(self):
        self.start()
        clone = self.root.parent / 'shallow'
        self.git('clone', '-q', '--depth=2', '--no-local', self.root.as_uri(), str(clone))
        def run(*args, expected):
            result = subprocess.run([sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(clone),
                                     '--session', 'receiver', *args], capture_output=True, timeout=60)
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
            return json.loads(result.stdout)
        gate = run('check', '--gate', '--task', 'pr:3', '--base-ref', self.git('rev-parse', 'HEAD'), expected=1)
        self.assertFalse(gate['gate']['passed'])
        self.assertTrue(any('shallow repository' in issue for issue in gate['problems']))
        self.git('-C', str(clone), 'fetch', '-q', '--depth=1', 'origin', self.base)
        view = run('resume', '--task', 'pr:3', '--brief', expected=0)
        self.assertEqual(view['reason'], 'shallow_task_history')
        self.assertNotIn('checks', view)
        denied = run('task', 'start', '--task', 'pr:3', expected=2)
        self.assertIn('shallow repository', denied['message'])
        self.git('-C', str(clone), 'fetch', '-q', '--unshallow', 'origin')
        view = run('resume', '--task', 'pr:3', '--brief', expected=0)
        self.assertEqual(view['checks']['unit']['status'], 'passed')

    def test_stale_session_cannot_run_checks_or_overwrite_newer_work(self):
        self.start()
        self.update(goal='New goal for another member')
        self.verify(session='editor')
        self.commit_task()
        with patch.object(evidence, 'execute', side_effect=AssertionError('check must not run')):
            with self.assertRaisesRegex(WorkflowError, 'contract revision changed'):
                self.verify(session='author')
        with self.assertRaisesRegex(WorkflowError, 'contract revision changed'):
            self.prepare(session='author', update_contract=True)
        for args in [('task', 'complete'), ('task', 'pause'), ('task', 'start'),
                     ('handoff', '--draft', '--done', 'Old work', '--next', 'Review it')]:
            result = self.cli(*args, expected=2)
            self.assertIn('contract revision changed', result['message'])
        self.assertEqual(self.git('status', '--porcelain', '--', '.workflow/tasks'), '')
        self.assertTrue(self.cli('task', 'finish')['binding_cleared'])

    def test_legacy_record_does_not_certify_a_later_revision(self):
        self.prepare()
        result = self.verify()
        summary = json.loads((self.root / result['task_evidence']).read_bytes())
        ref = summary['task_ref']
        task = tasks.load(self.root, ref)
        summary.pop('task_revision')
        records.validate(summary, ref, 'VerificationRecord')
        self.assertTrue(records.same_revision(summary, task))
        self.assertFalse(records.same_revision(summary, dict(task, revision=3)))
        for invalid in (True, 0, -1, 1.0, '1', None):
            with self.assertRaisesRegex(WorkflowError, 'task_revision'):
                records.validate(dict(summary, task_revision=invalid), ref, 'VerificationRecord')
        bound = context.binding(self.root)
        self.assertTrue(tasks.binding_changed(dict(bound, contract_sha256='a' * 64), task))

    def test_revision_drift_during_execution_and_failure_streak_isolation(self):
        self.prepare()
        path = self.root / '.workflow/tasks/pr-3/task.json'
        original = evidence.execute
        def change(*args, **kwargs):
            result = original(*args, **kwargs)
            row = json.loads(path.read_bytes())
            path.write_text(json.dumps(dict(row, revision=3)))
            return result
        with patch.object(evidence, 'execute', side_effect=change):
            result = self.verify()
        self.assertIn('task_contract_changed_during_execution', result['drift'])
        self.assertEqual(result['status'], 'incomplete')
        fail = dict(status='failed', contract_sha256='a' * 64, policy_sha256='b' * 64,
                    task_revision=1, checks=[dict(check='unit', status='failed', argv=['unit'], cwd='.')])
        first = dict(fail, run_id='first')
        second = dict(fail, run_id='second', checks=[dict(fail['checks'][0], supersedes=[digest(canonical(first))])])
        old = {'unit': {digest(canonical(row)): ('a', row, row['checks'][0]) for row in (first, second)}}
        fail = dict(fail, checks=[dict(fail['checks'][0], supersedes=[digest(canonical(second))])])
        self.assertEqual(evidence._consecutive_failure_streak(old, dict(fail, task_revision=3))[0], 1)
        self.assertEqual(evidence._consecutive_failure_streak(old, fail)[0], 3)

    def _prepare_conflict(self, name):
        rel = '.workflow/tasks/pr-3/' + name
        path = self.root / rel
        original = path.read_bytes()
        self.git('switch', '-qc', 'other')
        if name == 'task.json':
            self.git('rm', '-q', '--', rel)
        else:
            path.write_bytes(b'{"competing": true}\n')
            self.git('add', '--', rel)
        self.git('commit', '-qm', 'other version')
        self.git('switch', '-q', 'topic')
        path.write_bytes(original.rstrip() + b'  \n')
        self.git('add', '--', rel)
        self.git('commit', '-qm', 'local version')
        return rel, path

    def _merge(self, rel):
        result = subprocess.run(['git', '-C', str(self.root), 'merge', '--no-edit', 'other'], capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.git('diff', '--name-only', '--diff-filter=U'), rel)

    def _merge_conflict(self, name):
        self.start()
        rel, path = self._prepare_conflict(name)
        self._merge(rel)
        return rel, path

    def test_conflict_during_handoff_preserves_both_files(self):
        self.start()
        rel, path = self._prepare_conflict('handoff.json')
        markdown = path.with_suffix('.md')
        previous = markdown.read_bytes()
        config, sha = self.configuration()
        def refresh(*args):
            self._merge(rel)
            return dict(status='not_refreshed')
        with patch.object(handoff, '_collect_platform_readiness', side_effect=refresh):
            with self.assertRaisesRegex(WorkflowError, 'unfinished Git operation'):
                handoff.draft(self.root, config, sha, done=['Prepared report'], next_steps=['Inspect report'],
                              session='author')
        self.assertIn(b'<<<<<<<', path.read_bytes())
        self.assertEqual(markdown.read_bytes(), previous)

    def test_conflict_during_prepare_cannot_replace_a_valid_task(self):
        self.start()
        rel, path = self._prepare_conflict('task.json')
        previous = path.read_bytes()
        def refresh(*args):
            self._merge(rel)
            return dict(status='not_refreshed')
        with patch.object(context, 'platform_snapshot', side_effect=refresh):
            with self.assertRaisesRegex(WorkflowError, 'unfinished Git operation'):
                self.update(goal='New goal during merge')
        self.assertEqual(path.read_bytes(), previous)

    def test_task_revision_changes_during_prepare_without_pending_git_operation(self):
        self.prepare()
        path = self.root / '.workflow/tasks/pr-3/task.json'
        original = json.loads(path.read_bytes())
        def refresh(*args):
            path.write_text(json.dumps(dict(original, revision=3)))
            return dict(status='not_refreshed')
        with patch.object(context, 'platform_snapshot', side_effect=refresh):
            with self.assertRaisesRegex(WorkflowError, 'Task changed during preparation'):
                self.update(goal='Overlapping edit')
        self.assertEqual(json.loads(path.read_bytes()), dict(original, revision=3))

    def test_conflict_during_verification_never_publishes_shared_summary(self):
        self.start()
        rel, path = self._prepare_conflict('handoff.json')
        folder = path.parent / 'evidence'
        before = sorted(folder.iterdir())
        original = evidence.execute
        def run(*args, **kwargs):
            result = original(*args, **kwargs)
            self._merge(rel)
            return result
        with patch.object(evidence, 'execute', side_effect=run):
            with self.assertRaisesRegex(WorkflowError, 'unfinished Git operation'):
                self.verify(session='author')
        self.assertEqual(sorted(folder.iterdir()), before)
        self.assertIn(b'<<<<<<<', path.read_bytes())

    def test_conflicted_handoff_is_read_only_and_preserved(self):
        rel, path = self._merge_conflict('handoff.json')
        conflicted = path.read_bytes()
        self.assertIn(b'<<<<<<<', conflicted)
        view = self.cli('resume', '--brief')
        self.assertEqual(view['conflicts'], dict(code=[], task_metadata=[rel]))
        self.assertFalse(view['merge_authorized'])
        self.assertIn('resolve_git_conflicts_before_verification', view['next_actions'])
        self.assertFalse(any(s.startswith(('commit', 'verify')) for s in view['next_actions']))
        self.cli('handoff', '--draft', '--done', 'Do not write', '--next', 'Inspect conflict', expected=2)
        self.assertEqual(path.read_bytes(), conflicted)
        refused = self.cli('check', '--gate', '--require-task', expected=1)
        self.assertIn('unresolved Git conflicts', refused['problems'])

    def test_valid_task_in_unmerged_index_and_clean_pending_merge(self):
        rel, path = self._merge_conflict('task.json')
        before = path.read_bytes()
        self.assertEqual(json.loads(before)['execution']['state'], 'in_progress')
        config, sha = self.configuration()
        for resolved in (False, True):
            if resolved:
                self.git('add', '--', rel)
                self.assertEqual(self.git('status', '--porcelain'), '')
            view = self.cli('resume', '--compact')
            self.assertEqual(view['conflicts']['task_metadata'], [] if resolved else [rel])
            self.assertEqual(view['git_operation'], 'merge')
            self.assertIn('finish_git_operation_before_verification', view['next_actions'])
            with patch.object(evidence, 'execute', side_effect=AssertionError('must not run')):
                with self.assertRaisesRegex(WorkflowError, 'unfinished Git operation'):
                    self.verify(session='author')
            with self.assertRaisesRegex(WorkflowError, 'unfinished Git operation'):
                lifecycle.transition(self.root, config, sha, 'complete', session='author')
            with self.assertRaisesRegex(WorkflowError, 'unfinished Git operation'):
                self.prepare(session='author')
            self.assertEqual(path.read_bytes(), before)
            gate = self.cli('check', '--gate', '--require-task', expected=1)
            self.assertIn('unfinished Git operation: merge', gate['problems'])
        self.git('commit', '-qm', 'finish deliberate merge')
        self.assertEqual(self.cli('resume', '--brief')['checks']['unit']['status'], 'passed')
        self.assertTrue(self.cli('check', '--gate', '--require-task')['gate']['passed'])
