"""Run the PR gate from check.yml against a disposable base and candidate."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from textwrap import dedent
import unittest

ROOT = Path(__file__).resolve().parents[1]


class WorkflowGateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / 'checkout'
        self.repo.mkdir()
        workflow = (ROOT / '.github/workflows/check.yml').read_text()
        step = workflow.split('      - name: Enforce Workflow Craft PR delivery gate\n', 1)[1]
        settings, script = step.split('\n      - ', 1)[0].split('        run: |\n', 1)
        self.assertIn('BASE_SHA: ${{ github.event.pull_request.base.sha }}', settings)
        self.assertIn("if: github.event_name == 'pull_request'\n", settings)
        self.script = dedent(script)
        package = Path('packages/workflow-craft')
        skill = package / 'skills/workflow-craft'
        shutil.copytree(ROOT / skill, self.repo / skill, ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copyfile(ROOT / package / 'VERSION', self.repo / package / 'VERSION')
        self.candidate = self.repo / skill / 'scripts/twc.py'
        (self.repo / '.workflow').mkdir()
        shutil.copyfile(ROOT / '.workflow/config.toml', self.repo / '.workflow/config.toml')
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.name', 'Fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.git('config', 'core.hooksPath', str(self.repo / 'no-hooks'))
        self.git('add', '--', str(package), '.workflow/config.toml')
        self.git('commit', '-qm', 'trusted runtime')
        self.base = self.git('rev-parse', 'HEAD')
        self.git('update-ref', 'refs/remotes/origin/main', self.base)
        self.git('checkout', '-qb', 'candidate')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo, text=True, stderr=subprocess.PIPE).strip()

    def run_gate(self, expected, allow='false'):
        result = subprocess.run(
            ['bash', '-c', self.script], cwd=self.repo, capture_output=True, text=True,
            env=dict(os.environ, RUNNER_TEMP=str(self.repo.parent), BASE_SHA=self.base, ALLOW_PROTECTED=allow),
        )
        self.assertEqual(result.returncode, expected, result.stderr or result.stdout)
        return json.loads(result.stdout)['gate']

    def test_pr_without_task_uses_base_runtime_and_enforces_protections(self):
        (self.repo / 'notes.md').write_text('ordinary change\n')
        self.git('add', '--', 'notes.md')
        self.git('commit', '-qm', 'no task needed')
        self.assertTrue(self.run_gate(0)['passed'])
        self.candidate.write_text('raise SystemExit(42)\n')
        self.git('commit', '-qam', 'candidate CLI must not run')
        (self.repo / 'REVIEW.md').write_text('weaker review rules\n')
        self.git('add', '--', 'REVIEW.md')
        self.git('commit', '-qm', 'protected L0 change')
        blocked = self.run_gate(1)
        self.assertEqual(blocked['evaluated_tasks'], [])
        self.assertEqual(blocked['base_ref'], self.base)
        self.assertEqual(blocked['protected_changes'], ['REVIEW.md', self.candidate.relative_to(self.repo).as_posix()])
        self.assertTrue(self.run_gate(0, allow='true')['passed'])
        (self.repo / 'uncommitted').touch()
        self.assertFalse(self.run_gate(1, allow='true')['passed'])
