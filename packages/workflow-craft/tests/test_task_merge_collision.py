"""Two valid, individually current task contracts can collide on merge."""
from test_tasks import TaskFixture
from test_workflow import wc
from twc_lib import task_history, tasks
from twc_lib.models import WorkflowError


class TaskMergeCollisionTests(TaskFixture):
    def cli(self, *args):
        return wc.run(wc.parser().parse_args(['--project', str(self.root), '--session', 'owner', *args]))

    def branches(self, *, complete=False, merge=True):
        self.cli('task', 'create', '--task', 'pr:3', '--contract', 'contract.json', '--offline')
        self.cli('task', 'start', '--task', 'pr:3')
        self.commit_task()
        base = self.git('rev-parse', 'HEAD')
        for name in ('alice', 'bob'):
            self.git('switch', '-qc', name, base)
            self.contract_file('contract.json', goal='Requirement from ' + name)
            update = self.prepare(update_contract=True, rebind=True, session='owner')
            self.assertEqual(update['revision'], 2)
            self.commit_task()
        self.assertEqual(self.verify(session='owner')['status'], 'passed')
        self.cli('handoff', '--draft', '--done', 'Verified selected scope', '--next', 'Review the change')
        if complete:
            self.assertEqual(self.cli('task', 'complete')['execution_state'], 'completed')
        self.commit_task()
        self.assertTrue(self.cli('check', '--gate', '--require-task')['gate']['passed'])
        if merge:
            self.git('merge', '-s', 'ours', '--no-edit', 'alice')
        return update['task_ref']

    def test_three_branch_merge_requires_highest_revision_before_collision_resolution(self):
        ref = self.branches(merge=False)
        self.git('switch', '-qc', 'charlie')
        self.contract_file('contract.json', goal='Requirement from Charlie')
        self.assertEqual(self.prepare(update_contract=True, rebind=True, session='owner')['revision'], 3)
        self.commit_task()
        self.git('switch', 'bob')
        self.git('merge', '-s', 'ours', '--no-edit', 'alice')
        self.git('merge', '-s', 'ours', '--no-edit', 'charlie')
        with self.assertRaises(task_history.RevisionRollback) as raised:
            task_history.require_current(self.root, [(ref, tasks.load(self.root, ref))])
        self.assertEqual((raised.exception.current, raised.exception.highest), (2, 3))
        with self.assertRaises(task_history.RevisionRollback):
            self.prepare(update_contract=True, rebind=True, session='owner')
        self.git('checkout', 'charlie', '--', '.workflow/tasks/pr-3/task.json', 'contract.json')
        task_history.require_current(self.root, [(ref, tasks.load(self.root, ref))])
        self.prepare(rebind=True, session='owner')
        self.assertEqual(self.cli('resume')['checks']['unit']['status'], 'stale')

    def test_multiple_closed_collisions_can_be_reopened_then_resolved_individually(self):
        def cli(number, *args):
            return wc.run(wc.parser().parse_args([
                '--project', str(self.root), '--session', f'owner-{number}', *args]))

        for number in (3, 4):
            name = f'contract-{number}.json'
            self.contract_file(name)
            cli(number, 'task', 'create', '--task', f'pr:{number}', '--contract', name, '--offline')
        self.commit_task()
        base = self.git('rev-parse', 'HEAD')
        for branch in ('alice', 'bob'):
            self.git('switch', '-qc', branch, base)
            for number in (3, 4):
                label, name = f'pr:{number}', f'contract-{number}.json'
                self.contract_file(name, goal=f'{branch} requirement {number}')
                cli(number, 'task', 'start', '--task', label)
                cli(number, 'prepare', '--task', label, '--contract', name, '--offline', '--update-contract')
                self.assertEqual(self.verify(session=f'owner-{number}')['status'], 'passed')
                self.assertEqual(cli(number, 'task', 'complete')['execution_state'], 'completed')
                self.commit_task()
        self.git('merge', '-s', 'ours', '--no-edit', 'alice')
        for number in (3, 4):
            self.assertEqual(cli(number, 'task', 'reopen', '--task', f'pr:{number}')['execution_state'], 'in_progress')
        for number in (3, 4):
            label, name = f'pr:{number}', f'contract-{number}.json'
            result = cli(number, 'prepare', '--task', label, '--contract', name, '--offline', '--update-contract', '--rebind')
            self.assertEqual(result['revision'], 3)
        for number in (3, 4):
            self.assertEqual(cli(number, 'resume')['checks']['unit']['status'], 'stale')

    def test_adopting_other_branch_provides_actionable_rebind(self):
        self.branches(merge=False)
        self.git('merge', '-s', 'ours', '--no-commit', 'alice')
        self.git('checkout', 'alice', '--', '.workflow/tasks/pr-3/task.json', 'contract.json')
        self.git('commit', '-qm', 'select Alice contract in Bob session')
        blocked = self.cli('resume', '--card', '--adaptive')
        self.assertEqual(blocked.get('reason'), 'task_revision_collision')
        action = blocked['next_actions'][-1]
        self.assertIn('--rebind', action.split())
        with self.assertRaisesRegex(WorkflowError, 'revision changed'):
            self.prepare(update_contract=True, session='owner')
        self.assertEqual(self.cli(*action.replace('<path>', 'contract.json').split(), '--offline')['revision'], 3)
        self.assertEqual(self.cli('resume')['checks']['unit']['status'], 'stale')

    def test_merge_during_check_stops_controls_and_invalidates_run(self):
        program = """from pathlib import Path
import os, subprocess
case = os.environ.get('WC_NEGATIVE_CONTROL')
if case:
    print('wc-reject ' + case)
    raise SystemExit(17)
if Path('.workflow/local/merge').exists():
    subprocess.run(['git', 'merge', '-q', '-s', 'ours', '--no-edit', 'alice'], check=True)
"""
        self.checks([('unit', program, 30)])
        cfg = self.root / '.workflow/config.toml'
        cfg.write_text(cfg.read_text() + 'negative_controls = ["wrong"]\n')
        self.git('commit', '-qam', 'pin check that merges a branch')
        self.branches(merge=False)
        (self.root / '.workflow/local/merge').touch()
        run = self.verify(session='owner')
        self.assertEqual(run['status'], 'incomplete')
        self.assertIn('task_history_changed_during_execution', run['drift'])
        self.assertNotIn('negative_controls', run['checks'][0])
        self.assertEqual(self.cli('resume').get('reason'), 'task_revision_collision')

    def test_same_revision_divergence_requires_explicit_new_revision(self):
        ref = self.branches()
        before = tasks.load(self.root, ref)
        blocked = self.cli('resume', '--card', '--adaptive')
        self.assertEqual(blocked.get('reason'), 'task_revision_collision')
        self.assertEqual((blocked['status'], blocked['task'], blocked['revision']), ('blocked', 'pr:3', 2))
        self.assertNotIn('checks', blocked)
        self.assertFalse(blocked['merge_authorized'])
        gate = self.cli('check', '--gate', '--require-task')
        self.assertFalse(gate['gate']['passed'])
        self.assertTrue(any('Conflicting' in p for p in gate['problems']))
        with self.assertRaises(task_history.RevisionCollision):
            self.verify(session='owner')
        with self.assertRaises(task_history.RevisionCollision):
            self.prepare(session='owner')
        with self.assertRaises(task_history.RevisionCollision):
            self.cli('task', 'complete')
        self.assertEqual(self.git('status', '--porcelain'), '')
        result = self.prepare(update_contract=True, rebind=True, session='owner')
        resolved = tasks.load(self.root, ref)
        self.assertEqual((result['task_record_status'], resolved['revision']), ('updated', 3))
        self.assertEqual(before['contract_sha256'], resolved['contract_sha256'])
        self.assertEqual(self.cli('resume')['checks']['unit']['status'], 'stale')
        self.assertEqual(self.verify(session='owner')['status'], 'passed')
        self.cli('handoff', '--draft', '--done', 'Verified new revision', '--next', 'Review the merged scope')
        self.commit_task()
        self.assertTrue(self.cli('check', '--gate', '--require-task')['gate']['passed'])

    def test_completed_collision_can_be_reopened_but_cannot_be_certified(self):
        self.branches(complete=True)
        with self.assertRaises(WorkflowError):
            self.prepare(update_contract=True, session='owner')
        with self.assertRaises(task_history.RevisionCollision):
            self.cli('task', 'archive')
        self.assertEqual(self.cli('task', 'reopen', '--task', 'pr:3')['execution_state'], 'in_progress')
        self.assertEqual(self.cli('resume').get('reason'), 'task_revision_collision')
        self.assertEqual(self.prepare(update_contract=True, session='owner')['revision'], 3)
        self.assertEqual(self.cli('resume')['checks']['unit']['status'], 'stale')

    def test_aligned_contract_with_conflicting_evidence_requires_observed_rerun(self):
        self.checks([('unit', 'import pathlib,sys; sys.exit(7 if pathlib.Path(".workflow/local/fault").exists() else 0)', 20)])
        self.git('commit', '-qam', 'pin conditional offline check')
        self.prepare(session='owner')
        self.commit_task()
        base = self.git('rev-parse', 'HEAD')
        self.git('switch', '-qc', 'failure')
        self.prepare(session='peer', rebind=True)
        marker = self.root / '.workflow/local/fault'
        marker.write_text('simulate failure')
        failed = self.verify(session='peer')
        self.assertEqual(failed['status'], 'failed')
        self.commit_task()
        marker.unlink()
        self.git('switch', '-qc', 'success', base)
        self.prepare(session='owner', rebind=True)
        passed = self.verify(session='owner')
        self.assertEqual(passed['status'], 'passed')
        self.cli('handoff', '--draft', '--done', 'Test passed', '--next', 'Review the result')
        self.commit_task()
        self.git('merge', '--no-ff', '--no-edit', 'failure')
        view = self.cli('resume', '--card', '--adaptive')
        self.assertEqual(view['status'], 'ok')
        self.assertEqual(view['checks']['unit']['status'], 'incomplete')
        self.assertEqual(view['evidence_causes']['unit'], ['evidence_order_unresolved'])
        self.assertIsNone(view['resume_cursor'])
        self.assertFalse(self.cli('check', '--gate', '--require-task')['gate']['passed'])
        renewal = self.verify(session='owner')
        self.assertEqual(len(renewal['checks'][0]['supersedes']), 2)
        self.assertEqual(self.cli('resume')['checks']['unit']['status'], 'passed')
        self.cli('handoff', '--draft', '--done', 'Rechecked both observations', '--next', 'Review the merge')
        self.commit_task()
        self.assertTrue(self.cli('check', '--gate', '--require-task')['gate']['passed'])
