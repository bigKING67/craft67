"""Contract scaffolding validation, safety boundaries, and lifecycle handoff tests."""
import errno
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import context, policy


class ContractInitTests(TaskFixture):
    def run_cli(self, *args, expected=0):
        run = subprocess.run(
            [sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(self.root), *args],
            capture_output=True, text=True,
        )
        self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
        return json.loads(run.stdout)

    def test_preview_apply_and_register_in_personal_mode(self):
        # Switch fixture to personal mode so integrator is optional
        preview_mode = self.run_cli('mode', '--set', 'personal')
        self.run_cli('mode', '--set', 'personal', '--apply', '--approved-policy', preview_mode['policy_sha256'])

        args = [
            'contract', 'init',
            '--output', '.workflow/plans/order-filter.json',
            '--goal', '按状态筛选订单列表',
            '--scope', 'a.txt',
            '--non-goal', '不改导出格式',
            '--checked-acceptance', 'unit:现有单测保持通过',
            '--acceptance', '人工核对 paid 与 unknown 样例输出',
        ]
        preview = self.run_cli(*args)
        self.assertEqual(preview['action'], 'init_contract')
        self.assertFalse(preview['applied'])
        self.assertFalse((self.root / '.workflow/plans').exists())
        self.assertEqual([item['checks'] for item in preview['acceptance']], [['unit'], []])

        applied = self.run_cli(*args, '--apply')
        self.assertTrue(applied['applied'])
        dest = self.root / '.workflow/plans/order-filter.json'
        self.assertTrue(dest.is_file())
        self.assertNotIn(b'\r\n', dest.read_bytes())
        self.assertNotIn('integrator', json.loads(dest.read_text(encoding='utf-8')))

        created = self.run_cli('--session', 's1', 'task', 'create',
                               '--task', 'local:order-filter', '--contract', '.workflow/plans/order-filter.json')
        self.assertEqual(created['execution_state'], 'planning')
        self.assertEqual(self.run_cli('check')['status'], 'ok')

        # Never overwrite an existing contract file
        overwrite = self.run_cli(*args, '--apply', expected=2)
        self.assertIn('already exists', overwrite['message'])

    def test_rejects_bad_paths_unknown_checks_placeholders_and_missing_team_integrator(self):
        # Fixture is in team mode by default -> requires --integrator
        missing_int = self.run_cli(
            'contract', 'init', '--output', 'docs/team.json',
            '--goal', '团队功能', '--scope', 'a.txt', '--acceptance', '人工复核', expected=2,
        )
        self.assertIn('integrator', missing_int['message'])

        # Rejects destination inside .workflow/tasks/ or .workflow/local/
        for bad_out in ('.workflow/tasks/local-x/plan.json', '.workflow/local/plan.json', 'docs/plan.txt'):
            err = self.run_cli(
                'contract', 'init', '--output', bad_out, '--integrator', 'lead',
                '--goal', '有效目标', '--scope', 'a.txt', '--acceptance', '人工复核', expected=2,
            )
            self.assertEqual(err['error'], 'workflow_error')

        # Rejects unknown check name and lists configured checks
        bad_check = self.run_cli(
            'contract', 'init', '--output', 'docs/bad-check.json', '--integrator', 'lead',
            '--goal', '有效目标', '--scope', 'a.txt', '--checked-acceptance', 'ghost:假检查', expected=2,
        )
        self.assertIn('ghost', bad_check['message'])
        self.assertIn('unit', bad_check['message'])

        # Rejects placeholder goal or acceptance
        for flag, val in (('--goal', 'TBD'), ('--acceptance', '待补充')):
            args = ['contract', 'init', '--output', 'docs/ph.json', '--integrator', 'lead',
                    '--scope', 'a.txt']
            if flag == '--goal':
                args += ['--goal', val, '--acceptance', '真实行为']
            else:
                args += ['--goal', '真实目标', '--acceptance', val]
            err = self.run_cli(*args, expected=2)
            self.assertIn('placeholder', err['message'])

        # Rejects Git-ignored output path
        (self.root / '.gitignore').write_text('ignored-plans/\n')
        ignored = self.run_cli(
            'contract', 'init', '--output', 'ignored-plans/p.json', '--integrator', 'lead',
            '--goal', '真实目标', '--scope', 'a.txt', '--acceptance', '真实行为', expected=2,
        )
        self.assertIn('Git-ignored', ignored['message'])

        # Rejects outside symlink (escapes repo) and inside-repo symlink
        outside = self.root.parent / 'outside-dir'
        outside.mkdir()
        (self.root / 'linked-outside').symlink_to(outside, target_is_directory=True)
        escaped = self.run_cli(
            'contract', 'init', '--output', 'linked-outside/p.json', '--integrator', 'lead',
            '--goal', '真实目标', '--scope', 'a.txt', '--acceptance', '真实行为', expected=2,
        )
        self.assertIn('escapes repository', escaped['message'])
        (self.root / 'real-plans').mkdir()
        (self.root / 'linked-inside').symlink_to(self.root / 'real-plans', target_is_directory=True)
        linked = self.run_cli(
            'contract', 'init', '--output', 'linked-inside/p.json', '--integrator', 'lead',
            '--goal', '真实目标', '--scope', 'a.txt', '--acceptance', '真实行为', expected=2,
        )
        self.assertIn('symlink', linked['message'])

    def test_public_examples_preview_apply_and_handoff(self):
        args = ['contract', 'init', '--output', 'docs/examples.json', '--integrator', 'lead',
                '--goal', 'Verify filtering', '--scope', 'a.txt',
                '--checked-acceptance', 'unit:Filter works', '--acceptance', 'Human review']
        example = ['--example', 'AC-1', 'a \n"b"', 'yes \nno',
                   '--example', 'AC-1', 'a \n"b"', 'yes \nno',
                   '--example', 'AC-2', 'a \n"b"', 'different']
        preview = self.run_cli(*args, *example)
        line = 'Example ' + json.dumps('a \n"b"', ensure_ascii=False) + ' -> ' + json.dumps('yes \nno', ensure_ascii=False)
        self.assertEqual(preview['acceptance'][0]['text'], 'Filter works\n' + line)
        self.assertEqual(preview['acceptance'][1]['checks'], [])
        applied = self.run_cli(*args, *example, '--apply')
        self.assertEqual(applied['contract'], preview['contract'])
        self.run_cli('--session', 'example', 'prepare', '--task', 'local:examples',
                     '--contract', 'docs/examples.json', '--offline')
        card = self.run_cli('--session', 'example', 'resume', '--card')
        self.assertEqual(card['acceptance'][0]['items'][0][1], 'Filter works\n' + line)

    def test_examples_reject_invalid_before_write(self):
        args = ['contract', 'init', '--output', 'docs/examples.json', '--integrator', 'lead',
                '--goal', 'Verify filtering', '--scope', 'a.txt', '--acceptance', 'Human review']
        for examples in (['--example', 'AC-2', 'x', 'y'],
                         ['--example', 'AC-1', ' ', 'y'],
                         ['--example', 'AC-1', 'x', 'TBD'],
                         ['--example', 'AC-1', 'x', 'a', '--example', 'AC-1', 'x', 'b']):
            self.run_cli(*args, *examples, '--apply', expected=2)
            self.assertFalse((self.root / 'docs/examples.json').exists())

    def test_eval_clarification_is_advisory(self):
        path = self.root / '.workflow/config.toml'
        path.write_text(path.read_text() + 'layer = "eval"\n')
        args = ['contract', 'init', '--output', 'docs/eval.json', '--integrator', 'lead',
                '--goal', 'Verify filtering', '--scope', 'a.txt', '--checked-acceptance', 'unit:Filter works']
        result = self.run_cli(*args)
        self.assertEqual(result['clarification_needed'][0]['id'], 'AC-1')
        self.assertNotIn('clarification_needed', result['contract'])
        confirmed = self.run_cli(*args, '--example', 'AC-1', 'unavailable', 'null')
        self.assertNotIn('clarification_needed', confirmed)
        self.assertIn('"null"', confirmed['acceptance'][0]['text'])
        # Depending on Python, argparse rejects a missing operand or takes the flag as data.
        invalid = subprocess.run([sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(self.root),
                                  *args, '--example', 'AC-1', 'input', '--apply'], capture_output=True)
        self.assertEqual(invalid.returncode, 2)
        self.assertFalse((self.root / 'docs/eval.json').exists())
        applied = self.run_cli(*args, '--apply')
        self.assertEqual(applied['clarification_needed'], result['clarification_needed'])
        self.assertNotIn('clarification_needed', json.loads((self.root / 'docs/eval.json').read_text()))

    def test_contract_init_apply_works_when_git_metadata_is_unwritable(self):
        git_mutex = self.root / self.git('rev-parse', '--git-path', 'workflow-craft-mutation.lock')
        original_open = Path.open

        def deny_git_mutex(path, *args, **kwargs):
            if path == git_mutex:
                raise PermissionError(errno.EPERM, 'git read-only', str(path))
            return original_open(path, *args, **kwargs)

        config, _ = policy.load(self.root)
        with patch.object(Path, 'open', deny_git_mutex):
            result = context.init_contract(
                self.root, config, '.workflow/plans/sandbox.json',
                '沙箱契约生成', ['a.txt'], checked_acceptance=['unit:单测通过'],
                integrator='lead', apply=True,
            )
        self.assertTrue(result['applied'])
        self.assertFalse(git_mutex.exists())
        self.assertTrue((self.root / '.workflow/plans/sandbox.json').is_file())
