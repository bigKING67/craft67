"""Read-only post-CI gate against disposable repositories and synthetic API snapshots."""
import json
from unittest.mock import Mock, patch

from test_tasks import TaskFixture
from test_workflow import wc
from twc_lib import actions
from twc_lib.models import WorkflowError
from twc_lib.providers import ProviderError


class GitHubFixture(TaskFixture):
    def setUp(self):
        super().setUp()
        path = self.root / '.workflow/config.toml'
        path.write_text(path.read_text().replace('https://gitea.example.invalid', 'https://github.com')
                        .replace('"gitea"', '"github"').replace('TWC_GITEA_TOKEN', 'TWC_GITHUB_TOKEN')
                        .replace(self.base, 'main'))
        self.git('remote', 'set-url', 'origin', 'https://github.com/team/product.git')
        self.git('commit', '-qam', 'GitHub baseline')
        self.head = self.git('rev-parse', 'HEAD')
        self.repo = dict(full_name='team/product')
        self.run_row = dict(id=123, workflow_id=8, run_number=4, run_attempt=2, repository=self.repo,
                            head_repository=self.repo, event='push', head_sha=self.head, head_branch='main',
                            path='.github/workflows/ci.yml', status='completed', conclusion='success')
        self.job = dict(id=63, run_id=123, run_attempt=2, head_sha=self.head, name='private job name',
                        status='completed', conclusion='success')
        self.api = Mock()
        self.api.get_branch_head.return_value = self.head
        self.api.get_workflow_runs.return_value = [self.run_row]
        self.api.get_workflow_jobs.return_value = [self.job]
        self.push = ['--github-push', 'team/product@main']
        self.flags = ['--gate', '--online', '--require-workflow', 'ci.yml']
        self.target = actions.Target('team/product', 'main', None, (self.run_row['path'],), True)
        self.gate = dict(head=self.head, base=self.head, base_ref='main', passed=True)

    def cli(self, *options):
        args = wc.parser().parse_args(['--project', str(self.root), 'check', *options])
        with patch.object(actions.providers, 'from_config', return_value=self.api):
            return wc.run(args)

    def observation(self):
        return actions._workflows(self.api, self.target, self.gate, ('main', None))


class ActionsTests(GitHubFixture):
    def test_gate_observes_exact_head_twice_and_requires_every_workflow(self):
        report = self.cli(*self.flags, *self.push, '--public')
        gate = report['gate']
        self.assertTrue(gate['passed'])
        self.assertEqual(gate['head'], self.head)
        observed = gate['github_actions']
        self.assertEqual(observed['status'], 'passed')
        self.assertFalse(observed['merge_authorized'])
        self.assertNotIn('private job name', json.dumps(report))
        self.assertEqual(observed['workflows'], [dict(path=self.run_row['path'], workflow_id=8, run_id=123,
                                                       run_number=4, run_attempt=2, successful_jobs=1)])
        self.assertEqual(self.api.get_branch_head.call_count, 2)
        self.assertEqual(self.api.get_workflow_runs.call_count, 2)
        self.api.get_workflow_jobs.assert_called_once_with(123, anonymous=True)
        result = self.cli(*self.flags, *self.push, '--require-workflow', 'missing.yml', '--allow-protected')
        self.assertEqual(result['status'], 'attention_required')
        self.assertFalse(result['gate']['passed'])
        self.assertEqual(result['gate']['github_actions']['reason'], 'workflow_missing')
        self.assertEqual(result['gate']['github_actions']['failed_workflow'], '.github/workflows/missing.yml')

    def test_offline_and_local_failure_do_not_probe(self):
        self.assertNotIn('github_actions', self.cli('--gate')['gate'])
        for flags in (['--online'], ['--public'], self.flags, self.flags[1:] + self.push,
                      ['--gate', *self.push, '--require-workflow', 'ci.yml'],
                      self.flags + ['--github-push', 'other/product@main'],
                      self.flags + ['--github-push', 'team/product@../heads'],
                      self.flags + ['--github-pr', 'team/product#3'],
                      self.flags + ['--github-pr', 'team/product#3', '--base-ref', self.head, '--task', 'pr:4'],
                      self.flags + self.push + ['--require-workflow', 'ci.yml'],
                      self.flags + self.push + ['--require-workflow', '../file.yml']):
            with self.subTest(flags=flags), self.assertRaises(WorkflowError):
                self.cli(*flags)
        self.git('remote', 'set-url', 'origin', 'https://github.com/other/product.git')
        gate = self.cli(*self.flags, *self.push)['gate']
        self.assertEqual(gate['github_actions']['reason'], 'repository_mismatch')
        (self.root / 'a.txt').write_text('dirty')
        gate = self.cli(*self.flags, *self.push)['gate']
        self.assertEqual(gate['github_actions']['status'], 'not_run')
        self.assertFalse(gate['passed'])
        self.assertEqual(self.api.method_calls, [])

    def test_newer_failed_pending_or_ambiguous_run_never_reuses_green(self):
        for changes in (dict(run_number=5, conclusion='failure'), dict(run_number=5, status='queued'),
                        dict(run_number=1, workflow_id=6), dict(run_number=True), dict(run_number=4)):
            self.api.get_workflow_runs.return_value = [self.run_row, dict(self.run_row, id=124, **changes)]
            with self.subTest(changes=changes), self.assertRaises(ProviderError):
                self.observation()
        older = dict(self.run_row, run_number=3, id=122, conclusion='cancelled')
        self.api.get_workflow_runs.return_value = [self.run_row, older]
        try:
            current = self.observation()
        except ProviderError as exc:
            self.fail(f'Older cancellation overrode a current green run: {exc}')
        self.assertEqual(current[0]['run_id'], 123)

    def test_reject_wrong_event_sha_branch_repository_or_workflow_path(self):
        for changes in (dict(event='workflow_dispatch'), dict(head_sha='b'*40), dict(head_branch='other'),
                        dict(head_repository={'full_name': 'fork/product'}), dict(repository=None),
                        dict(path='.github/workflows/other.yml'), dict(run_attempt=True)):
            self.api.get_workflow_runs.return_value = [dict(self.run_row, **changes)]
            with self.subTest(changes=changes), self.assertRaises(ProviderError):
                self.observation()

    def test_reject_skipped_empty_and_mixed_attempt_jobs(self):
        run = self.observation()[0]
        for changes in (None, dict(status='waiting'), dict(conclusion='skipped'), dict(conclusion='failure'),
                        dict(run_attempt=1), dict(run_id=124), dict(head_sha='d'*40), dict(run_attempt=None)):
            self.api.get_workflow_jobs.return_value = [] if changes is None else [self.job, dict(self.job, **changes)]
            with self.subTest(changes=changes), self.assertRaises(ProviderError):
                actions._jobs(self.api, self.target, self.gate, run)

    def test_provider_failure_attempt_change_and_branch_advance_fail_closed(self):
        self.api.get_workflow_runs.side_effect = [ProviderError('unavailable', 'private body'),
                                                  [self.run_row], [dict(self.run_row, run_attempt=3)],
                                                  [self.run_row], [self.run_row]]
        self.api.get_branch_head.side_effect = [self.head, self.head, self.head, self.base]
        for reason in ('unavailable', 'runs_changed', 'branch_head_mismatch'):
            result = self.cli(*self.flags, *self.push)
            self.assertFalse(result['gate']['passed'])
            self.assertEqual(result['gate']['github_actions']['reason'], reason)
            self.assertNotIn('private body', json.dumps(result))

    def test_local_change_during_observation_fails_closed(self):
        def jobs(*args, **kwargs):
            (self.root / 'a.txt').write_text('new change')
            return [self.job]
        self.api.get_workflow_jobs.side_effect = jobs
        result = self.cli(*self.flags, *self.push)
        self.assertEqual(result['gate']['github_actions']['reason'], 'workspace_changed')
        self.assertFalse(result['gate']['passed'])

    def test_pull_request_requires_same_repo_open_exact_base_head_and_association(self):
        self.git('checkout', '-qb', 'feature')
        self.git('commit', '--allow-empty', '-qm', 'feature')
        tip = self.git('rev-parse', 'HEAD')
        pr = dict(number=3, state='open', base=dict(sha=self.head, repo=self.repo, ref='main'),
                  head=dict(sha=tip, ref='feature', repo=self.repo))
        self.api.get_change.return_value = pr
        self.run_row.update(event='pull_request', head_sha=tip, head_branch='feature', pull_requests=[pr])
        self.job.update(head_sha=tip)
        flags = [*self.flags, '--github-pr', 'team/product#3', '--base-ref', self.head]
        stale = dict(pr, base=dict(pr['base'], sha=self.base))
        old = dict(self.run_row, id=121, run_number=3, pull_requests=[stale])
        self.api.get_workflow_runs.return_value = [old, self.run_row]
        self.assertTrue(self.cli(*flags)['gate']['passed'])
        self.api.get_branch_head.assert_not_called()
        retargeted = dict(pr, base=dict(pr['base'], ref='release'))
        self.api.get_change.side_effect = [pr, retargeted]
        self.assertEqual(self.cli(*flags)['gate']['github_actions']['reason'], 'target_changed')
        self.api.get_change.side_effect = None
        for changes in (dict(base=stale['base']), dict(state='closed'),
                        dict(head=dict(sha=tip, ref='feature', repo={'full_name': 'fork/product'}))):
            self.api.get_change.return_value = dict(pr, **changes)
            with self.subTest(changes=changes):
                self.assertFalse(self.cli(*flags)['gate']['passed'])
        self.api.get_change.return_value = pr
        for refs in ([], [dict(pr, number=5)], [stale], [retargeted], [dict(pr, head=dict(pr['head'], ref='other'))]):
            self.run_row['pull_requests'] = refs
            with self.subTest(refs=refs):
                self.assertFalse(self.cli(*flags)['gate']['passed'])

    def test_pr_cannot_replace_workflow_even_with_allow_protected(self):
        self.git('checkout', '-qb', 'feature')
        path = self.root / self.run_row['path']
        path.parent.mkdir(parents=True)
        path.write_text('changed')
        self.git('add', '.github')
        self.git('commit', '-qm', 'changed workflow')
        result = self.cli(*self.flags, '--github-pr', 'team/product#3', '--base-ref', self.head, '--allow-protected')
        self.assertEqual(result['gate']['github_actions']['reason'], 'workflow_definition_changed')
        self.assertEqual(self.api.method_calls, [])

    def test_record_cannot_claim_platform_provenance(self):
        self.prepare()
        path = self.root / self.verify()['task_evidence']
        record = json.loads(path.read_text())
        self.assertEqual(self.lint()['status'], 'ok')
        for claim in ('github_actions', None):
            record['provenance'] = claim
            path.write_text(json.dumps(record))
            report = self.lint()
            self.assertEqual(report['status'], 'attention_required')
            self.assertIn('provenance', json.dumps(report))
