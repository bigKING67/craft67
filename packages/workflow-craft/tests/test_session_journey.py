"""Cross-process recovery using only disposable Git repositories."""
import json
import os
from pathlib import Path
import subprocess
import sys

from test_tasks import TaskFixture
from test_workflow import RUNTIME


class SessionJourneyTests(TaskFixture):
    def cli(self, root, *args, expected=0):
        env = dict(os.environ, JOURNEY_PASSWORD='synthetic-secret-value')
        proc = subprocess.run(
            [sys.executable, '-B', str(RUNTIME / 'twc.py'), '--project', str(root), *args],
            capture_output=True, text=True, env=env, timeout=45, check=False,
        )
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def git_at(self, root, *args):
        return subprocess.check_output(['git', '-C', str(root), *args], text=True, stderr=subprocess.PIPE).strip()

    def test_failed_evidence_survives_clone_then_reverification_and_handoff(self):
        self.checks([('unit', 'import os, pathlib, sys; '
                      'print("password=" + os.environ["JOURNEY_PASSWORD"]); '
                      'sys.exit(0 if pathlib.Path("a.txt").read_text().strip() == "fixed" else 1)', 10)])
        config_path = self.root / '.workflow/config.toml'
        config_path.write_text(config_path.read_text().replace(self.base, 'main'), encoding='utf-8')
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'configure checks')
        self.git('checkout', '-qb', 'task/journey')
        self.cli(self.root, '--session', 'laptop', 'task', 'create', '--task', 'pr:3',
                 '--contract', 'contract.json', '--offline')
        self.cli(self.root, '--session', 'laptop', 'task', 'start', '--task', 'pr:3')
        preview = self.cli(self.root, '--session', 'laptop', 'verify')
        failed = self.cli(self.root, '--session', 'laptop', 'verify', '--execute',
                          '--approved-policy', preview['policy_sha256'], expected=1)
        self.assertEqual(failed['status'], 'failed')
        self.assertNotIn('synthetic-secret-value', json.dumps(failed['ephemeral_failure_tails']))
        evidence = (self.root / failed['task_evidence']).read_text(encoding='utf-8')
        self.assertNotIn('synthetic-secret-value', evidence)
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'retain failure evidence')

        clone = Path(self.temp.name).resolve() / 'fresh-clone'
        subprocess.run(['git', 'clone', '-q', '-b', 'task/journey', str(self.root), str(clone)],
                       check=True, capture_output=True, timeout=45)
        self.git_at(clone, 'config', 'user.name', 'SecondSession')
        self.git_at(clone, 'config', 'user.email', 'second@example.invalid')
        view = self.cli(clone, '--session', 'cloud', 'resume', '--task', 'pr:3')
        self.assertEqual(view, self.cli(clone, '--session', 'cloud', 'resume', '--task', 'pr:3', '--compact'))
        self.assertEqual(view['checks']['unit']['status'], 'failed')
        self.assertEqual(view['next_actions'][0], 'task start --session cloud --task pr:3')
        self.cli(clone, '--session', 'cloud', 'task', 'start', '--task', 'pr:3')
        (clone / 'a.txt').write_text('fixed\n', encoding='utf-8')
        stale = self.cli(clone, '--session', 'cloud', 'resume')
        self.assertEqual(stale['checks']['unit']['status'], 'stale')
        self.git_at(clone, 'add', 'a.txt')
        self.git_at(clone, 'commit', '-qm', 'repair feature')
        preview = self.cli(clone, '--session', 'cloud', 'verify')
        passed = self.cli(clone, '--session', 'cloud', 'verify', '--execute',
                          '--approved-policy', preview['policy_sha256'])
        self.assertEqual(passed['status'], 'passed')
        handoff = self.cli(clone, '--session', 'cloud', 'handoff', '--draft',
                           '--done', 'Repair complete', '--next', 'Review and integrate')
        self.assertFalse(handoff['merge_authorized'])
        self.assertFalse(handoff['blockers'])
        self.git_at(clone, 'add', '.workflow/tasks/pr-3')
        self.git_at(clone, 'commit', '-qm', 'share verified handoff')
        gate = self.cli(clone, 'check', '--gate', '--require-task')
        self.assertTrue(gate['gate']['passed'])
