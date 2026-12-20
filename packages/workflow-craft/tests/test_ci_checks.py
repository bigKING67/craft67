"""Command-level GitHub contract regressions, with real Git and synthetic jobs."""
import json
import os
import shutil
import subprocess
from textwrap import dedent
import unittest

from test_actions_gate import GitHubFixture
from test_workflow import wc
from twc_lib import ci_checks
from twc_lib.models import WorkflowError
from twc_lib.providers import ProviderError


class BoundCheckTests(GitHubFixture):
    def preview(self):
        return wc.run(wc.parser().parse_args(['--project', str(self.root), 'ci-plan', 'ci.yml:metadata']))

    def setUp(self):
        super().setUp()
        self.checks([('unit', 'print("ok")', 10), ('extra', 'print("second")', 10)])
        self.git('commit', '-qam', 'approved policy')
        self.path = self.root / '.github/workflows/ci.yml'
        self.path.parent.mkdir(parents=True)
        initial = self.preview()
        self.assertEqual(initial['reason'], 'ci_steps_not_committed')
        self.assertIsNone(initial['approval_sha256'])
        header = 'name: Fixture\non: push\njobs:\n  metadata:\n    runs-on: ubuntu-latest\n    steps:\n'
        self.path.write_text(header + initial['steps_yaml'], encoding='utf-8', newline='\n')
        self.git('add', '.github')
        self.git('commit', '-qm', 'approved workflow')
        self.plan = self.preview()
        self.assertEqual(self.plan['status'], 'ok')
        self.args = ['--gate', '--online', '--public', '--require-ci-checks', 'ci.yml:metadata',
                     '--approved-ci', self.plan['approval_sha256']]
        self.job.update(name='metadata', steps=[
            dict(name=row['step'], number=index, status='completed', conclusion='success')
            for index, row in enumerate(self.plan['steps'], 3)
        ])
        self.point_to_head()

    def point_to_head(self):
        self.head = self.git('rev-parse', 'HEAD')
        self.api.get_branch_head.return_value = self.head
        self.run_row.update(head_sha=self.head)
        self.job.update(head_sha=self.head)

    def test_legacy_block_must_be_complete_and_unambiguous(self):
        current = self.plan['steps_yaml']
        self.assertIn('name: wc-unit-', current)
        legacy = current.replace('name: wc-', 'name: twc-').replace('WC_HEAD', 'TWC_HEAD')
        header = self.path.read_text().split(current)[0]
        def replace(block):
            self.path.write_text(header + block, newline='\n')
            self.git('commit', '-qam', 'update reviewed steps')
            return self.preview()
        previous = replace(legacy)
        self.assertEqual(previous['status'], 'ok')
        self.assertEqual(previous['steps_yaml'], legacy)
        self.assertNotEqual(self.plan['approval_sha256'], previous['approval_sha256'])
        self.assertEqual(replace(legacy.replace('name: twc-', 'name: wc-', 1))['reason'], 'ci_steps_not_committed')
        with self.assertRaisesRegex(WorkflowError, 'Ambiguous CI blocks'):
            replace(legacy + current)

    def test_bound_ci_checks_link_automated_criteria_without_promoting_local_evidence(self):
        self.git('checkout', '-qb', 'feature')
        self.prepare()
        evidence = self.root / self.verify()['task_evidence']
        before = evidence.read_bytes()
        self.draft()
        self.commit_task()
        self.point_to_head()
        self.run_row['head_branch'] = 'feature'
        result = self.cli(*self.args, '--github-push', 'team/product@feature', '--require-task')
        self.assertTrue(result['gate']['passed'], result)
        report = result['gate']['github_actions']
        checks = report['workflows'][0]['ci_checks']
        self.assertEqual(checks['automated_criteria'], [dict(task='pr:3', id='AC-1', checks=['unit'])])
        self.assertEqual(checks['head'], self.head)
        self.assertEqual(checks['approval_sha256'], self.plan['approval_sha256'])
        self.assertEqual(checks['job_id'], self.job['id'])
        self.assertEqual([s['check'] for s in checks['steps']], ['extra', 'unit'])
        local = {row['check']: row['command_sha256'] for row in json.loads(before)['checks']}
        self.assertEqual({row['check']: row['command_sha256'] for row in checks['steps']}, local)
        self.assertNotIn('steps_yaml', json.dumps(result))
        self.assertNotIn('print(', json.dumps(result))
        self.assertEqual(before, evidence.read_bytes())
        self.assertEqual(self.git('status', '--short'), '')
        self.assertFalse(report['merge_authorized'])

    def test_unapproved_workflow_change_outside_steps_prevents_network(self):
        self.path.write_text(self.path.read_text().replace('on: push', 'on: pull_request'), newline='\n')
        self.assertEqual(self.preview()['reason'], 'ci_workflow_uncommitted')
        self.git('commit', '-qam', 'replace trigger')
        self.point_to_head()
        self.assertNotEqual(self.preview()['approval_sha256'], self.plan['approval_sha256'])
        result = self.cli(*self.args, *self.push, '--allow-protected')
        self.assertFalse(result['gate']['passed'])
        self.assertEqual(result['gate']['github_actions'].get('reason'), 'ci_approval_mismatch')
        self.assertEqual(self.api.method_calls, [])

    def test_command_replacement_under_original_step_name_is_rejected(self):
        self.path.write_text(self.path.read_text().replace('timeout --kill-after=5s', 'echo'))
        self.git('commit', '-qam', 'replace command')
        self.point_to_head()
        result = self.cli(*self.args, *self.push)
        self.assertFalse(result['gate']['passed'])
        self.assertEqual(result['gate']['github_actions']['reason'], 'ci_steps_not_committed')
        self.assertEqual(self.api.method_calls, [])

    def test_policy_and_job_are_bound_even_when_the_command_does_not_change(self):
        path = self.root / '.workflow/config.toml'
        path.write_text(path.read_text() + '\n# change to reviewed policy\n')
        self.assertEqual(self.preview()['reason'], 'ci_policy_not_committed')
        self.git('commit', '-qam', 'update policy')
        self.point_to_head()
        self.assertNotEqual(self.preview()['approval_sha256'], self.plan['approval_sha256'])
        self.assertEqual(self.cli(*self.args, *self.push)['gate']['github_actions']['reason'], 'ci_approval_mismatch')
        self.assertEqual(self.api.method_calls, [])

    def test_ambiguous_missing_or_unsuccessful_step_blocks_green_job(self):
        first, second = self.job['steps']
        for steps in ([], None, [first], [first, second, dict(second, number=5)], [first, None],
                      [dict(first, number=True), second], [dict(first, number=4), second],
                      [dict(first, number=6), second], [dict(first, conclusion='skipped'), second],
                      [first, dict(second, name='other')], [dict(first, status='queued'), second],
                      [first, dict(second, conclusion='failure')]):
            with self.subTest(steps=steps), self.assertRaises(ProviderError):
                ci_checks.observe(self.plan, [dict(self.job, steps=steps)])
        self.job['steps'][0].update(conclusion='skipped')
        gate = self.cli(*self.args, *self.push)['gate']
        self.assertFalse(gate['passed'])
        self.assertEqual(gate['github_actions']['reason'], 'ci_step_not_successful')

    def test_ambiguous_or_wrong_job_and_unpaired_flags(self):
        for jobs in ([], [dict(self.job, name='other')], [self.job, dict(self.job, id=3)]):
            with self.assertRaises(ProviderError):
                ci_checks.observe(self.plan, jobs)
        for flags in (self.args[:-2], self.args[-2:], self.args[3:],
                      [*self.args[:3], '--require-ci-checks', '../ci.yml:metadata', *self.args[-2:]]):
            with self.assertRaises(WorkflowError):
                self.cli(*flags, *self.push)
        self.assertEqual(self.api.method_calls, [])

    @unittest.skipUnless(os.name == 'posix' and shutil.which('timeout'), 'Ubuntu bash step execution')
    def test_rendered_step_runs_literal_arguments_and_rejects_wrong_head_or_dirty_code(self):
        name = "quoted ' spaced; $(exit 31)"
        script = 'import sys; assert sys.argv[1] == ' + repr(name)
        check = dict(argv=[os.sys.executable, '-B', '-c', script, name], cwd='.github')
        _, snippet = ci_checks._step(self.root, 'unit', check)
        body = dedent(snippet.split('run: |\n')[1])
        def execute(head):
            return subprocess.run(['bash', '-c', body], cwd=self.root, env=dict(os.environ, WC_HEAD=head),
                                  capture_output=True, timeout=15).returncode
        self.assertEqual(execute(self.head), 0)
        self.assertNotEqual(execute(self.base), 0)
        (self.root / 'a.txt').write_text('changed')
        self.assertNotEqual(execute(self.head), 0)

    def test_step_rejects_expressions_environment_overrides_and_multiline(self):
        for config in (dict(argv=['echo', '${{ secrets.any }}']), dict(argv=['bad\nline']),
                       dict(argv=['test'], env={'MODE': 'x'}), dict(argv=['test'], cwd='bad\rdir')):
            with self.assertRaises(WorkflowError):
                ci_checks._step(self.root, 'unit', config)

    def test_cwd_mapping_and_static_job_display_name(self):
        (self.root / '-').mkdir()
        for cwd, canonical in [('-', './-'), ('.team-workflow', './.workflow')]:
            _, snippet = ci_checks._step(self.root, 'check', dict(argv=['pwd'], cwd=cwd))
            self.assertIn('cd -- ' + canonical + '\n', snippet)
        path, name = ci_checks.selector('ci.yml:Linux checks')
        config, policy_hash = self.configuration()
        alternate = ci_checks.plan(self.root, config, policy_hash, path, name, self.head)
        self.assertNotEqual(alternate['approval_sha256'], self.plan['approval_sha256'])
        matched = ci_checks.observe(alternate, [dict(self.job, name=name)])
        self.assertEqual(matched['job'], 'Linux checks')
