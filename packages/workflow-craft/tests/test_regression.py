"""The pinned old implementation must fail the very same locked check."""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from test_tasks import TaskFixture
from twc_lib import ci_checks, evidence, negative_controls, policy, regression, workspace
from twc_lib.models import WorkflowError, digest


def check(commit, **fields):
    cfg = dict(layer='eval', hermetic=True, argv=[sys.executable, '-I', '-B', 'test.py'],
               input_paths=['test.py', 'a.txt'], regression=dict(commit=commit, paths=['a.txt']))
    return dict(cfg, **fields)


class PolicyTests(unittest.TestCase):
    def test_require_literal_source_and_a_separate_direct_script(self):
        sha = '1' * 40
        cfg = check(sha)
        policy._validate_single_check('x', cfg)
        with self.assertRaisesRegex(WorkflowError, 'regression'):
            ci_checks._step(Path.cwd(), 'x', cfg)
        for change in (dict(regression={}), dict(regression=dict(commit='main', paths=['a.txt'])),
                       dict(regression=dict(commit=sha, paths=['test.py'])), dict(input_paths=['test.py']),
                       dict(input_paths=['a.txt']), dict(hermetic=False), dict(layer='unit'),
                       dict(negative_controls=['other']), dict(argv=['python', '-c', 'pass']),
                       dict(env={'WC_NEGATIVE_CONTROL': 'ignore'})):
            with self.subTest(change=change), self.assertRaises(WorkflowError):
                policy._validate_single_check('x', dict(cfg, **change))
        for name in ('../out', '/abc', 'a\\b', 'x:y', '.git/config', '.WORKFLOW/local/x', 'abc//d',
                     '.', 'dir/./test', 'TEST.py', 'x/**', 'test.py/', 'bad\nname'):
            bad = check(sha, input_paths=['test.py', 'a.txt', name])
            with self.subTest(name=name), self.assertRaises(WorkflowError):
                policy._validate_single_check('x', bad)

    def test_historical_receipt_cannot_be_replaced_by_named_control(self):
        sha = 'a' * 40
        row = dict(case='historical', status='failed', exit_code=17, output_bytes=21,
                   output_sha256=digest(b'wc-reject historical\n'))
        expected = check(sha)
        saved = dict(negative_controls=[row])
        named = dict(negative_controls=['historical'])
        self.assertTrue(negative_controls.satisfied(named, saved))
        self.assertFalse(negative_controls.satisfied(expected, saved))
        row['regression'] = dict(commit=sha, current_sha256='1' * 64, historical_sha256='2' * 64)
        self.assertTrue(negative_controls.satisfied(expected, saved))
        self.assertFalse(negative_controls.satisfied(named, saved))
        self.assertFalse(negative_controls.satisfied(check('b' * 40), saved))
        row['regression']['current_sha256'] = '2' * 64
        self.assertFalse(negative_controls.valid([row]))


SCRIPT = """import os
from pathlib import Path
assert 'WC_NEGATIVE_CONTROL' not in os.environ
assert not Path('.git').exists() and not Path('contract.json').exists()
assert not Path('scratch').exists()
Path('scratch').write_text('separate temporary directories')
value = Path('a.txt').read_text().strip()
if value == 'initial':
    print('wc-reject historical')
    raise SystemExit(17)
assert value == 'fixed'
"""


class RegressionTests(TaskFixture):
    def configure(self, script=SCRIPT, *, locked=True, script_newline=None, prepare=True):
        (self.root / 'test.py').write_text(script, newline=script_newline)
        cfg = self.root / '.workflow/config.toml'
        context = cfg.read_text().split('[checks.')[0]
        command = json.dumps(check(self.base)['argv'])
        cfg.write_text(context + f"""
[checks.unit]
layer = "eval"
hermetic = true
argv = {command}
input_paths = ["test.py", "a.txt"]
regression = {{ commit = "{self.base}", paths = ["a.txt"] }}
""")
        self.git('add', 'test.py')
        self.git('commit', '-qam', 'pin regression')
        if locked:
            self.contract_file('contract.json', locked_paths=['test.py'])
        if prepare:
            self.prepare()
            (self.root / 'a.txt').write_text('fixed\n')

    def pending(self):
        return evidence.verify(self.root, *self.configuration(), pending=True)

    def test_identical_runner_observes_only_the_selected_inputs_and_survives_resume(self):
        self.configure()
        with patch.dict(os.environ, WC_NEGATIVE_CONTROL='ambient'):
            plan = self.pending()
            self.assertEqual(plan['negative_control_protocol']['max_invocations'], 2)
            self.assertIn('without a sandbox', plan['negative_control_protocol']['execution'])
            run = self.verify(pending=True, approved_plan=plan['plan_sha256'])
        self.assertEqual(run['status'], 'passed')
        self.assertEqual(evidence.execution_summary(run)['checks'][0]['negative_controls'],
                         dict(executed=1, matched=1))
        self.assertFalse((self.root / 'scratch').exists())
        self.assertEqual((self.root / 'a.txt').read_text(), 'fixed\n')
        self.assertEqual(self.resume()['checks']['unit']['status'], 'passed')
        self.assertIn('unit', self.pending()['retained'])
        saved = self.root / run['task_evidence']
        self.assertNotIn(str(self.root), saved.read_text())
        record = json.loads(saved.read_bytes())
        row = record['checks'][0]['negative_controls'][0]
        self.assertEqual(row['regression']['commit'], self.base)
        self.assertNotEqual(row['regression']['current_sha256'], row['regression']['historical_sha256'])
        for altered in (dict(row['regression'], commit='a' * 40),
                        dict(row['regression'], historical_sha256='b' * 64), None):
            if altered:
                row['regression'] = altered
            else:
                del row['regression']
            saved.write_text(json.dumps(record))
            self.assertEqual(self.resume()['checks']['unit']['status'], 'incomplete')
            self.assertNotIn('unit', self.pending()['retained'])

    def test_env_shortcut_cannot_prove_historical_rejection(self):
        self.configure("""import os
if os.environ.get('WC_NEGATIVE_CONTROL'):
    print('wc-reject historical')
    raise SystemExit(17)
""")
        run = self.verify()
        self.assertEqual(run['status'], 'incomplete')
        self.assertEqual(run['checks'][0]['reason'], 'negative_control_accepted')
        self.assertNotIn('unit', self.pending()['retained'])

    def test_no_execution_with_unlocked_script(self):
        self.configure(locked=False)
        with patch.object(evidence, 'execute', side_effect=AssertionError('execution before lock')) as execute:
            with self.assertRaisesRegex(WorkflowError, 'locked evaluation script'):
                self.verify()
            execute.assert_not_called()

    def test_do_not_replace_a_locked_helper(self):
        self.configure()
        locks = [dict(path=name, sha256=digest((self.root / name).read_bytes().replace(b'\r\n', b'\n')))
                 for name in ('a.txt', 'test.py')]
        self.git('config', 'core.autocrlf', 'true')
        with self.assertRaisesRegex(WorkflowError, 'locked acceptance input'):
            regression.capture(self.root, check(self.base), dict(locked=locks))

    def test_stale_script_and_mutating_script_are_rejected(self):
        self.configure(SCRIPT + """
if os.getenv('WC_TEST_WRITE') == 'yes':
    Path('a.txt').write_text('other')
    raise SystemExit(1)
""")
        self.assertEqual(self.verify()['status'], 'passed')
        with patch.dict(os.environ, WC_TEST_WRITE='yes'):
            attempt = self.verify()
        self.assertEqual(attempt['status'], 'incomplete')
        self.assertEqual(attempt['checks'][0]['reason'], 'regression_input_or_cleanup_failed')
        self.assertEqual(attempt['checks'][0]['exit_code'], 1)
        self.assertEqual(attempt['failure_guidance']['unit'], 'inspect_regression_inputs_and_cleanup')
        self.assertEqual(self.resume()['checks']['unit']['status'], 'incomplete')
        self.assertNotIn('unit', self.pending()['retained'])
        self.assertEqual((self.root / 'a.txt').read_text(), 'fixed\n')
        (self.root / 'test.py').write_text('pass')
        with self.assertRaisesRegex(WorkflowError, 'locked evaluation script'):
            self.verify()

    def test_non_ancestor_and_untracked_inputs_are_rejected(self):
        self.configure()
        tree = self.git('rev-parse', 'HEAD^{tree}')
        other = self.git('commit-tree', tree, '-m', 'unrelated')
        with self.assertRaisesRegex(WorkflowError, 'ancestor'):
            regression._pinned_commit(self.root, other)
        cfg = check(self.base)
        (self.root / 'extra').touch()
        cfg['input_paths'].append('extra')
        with self.assertRaisesRegex(WorkflowError, 'tracked regular files'):
            regression.capture(self.root, cfg)
        cfg['input_paths'].pop()
        (self.root / 'a.txt').write_bytes(self.git('show', self.base + ':a.txt').encode() + b'\n')
        with self.assertRaisesRegex(WorkflowError, 'change from'):
            regression.capture(self.root, cfg)

    def test_hex_branch_name_is_not_a_commit_id(self):
        self.configure()
        name = 'a' * (64 if len(self.base) == 40 else 40)
        self.git('branch', name, self.base)
        with self.assertRaisesRegex(WorkflowError, 'ancestor'):
            regression._pinned_commit(self.root, name)

    def test_crlf_uses_git_canonical_bytes_for_both_runs(self):
        self.git('config', 'core.autocrlf', 'true')
        # Isolate the source-byte mutation from the independent script lock on Windows.
        script = SCRIPT + "assert Path('a.txt').read_bytes() == b'fixed\\n'\n"
        self.configure(script, script_newline='\n')
        (self.root / 'a.txt').write_bytes(b'fixed\r\n')
        self.assertEqual(self.verify()['status'], 'passed')
        # A CRLF checkout of the locked script must still bind to the same script.
        (self.root / 'test.py').write_text(script, newline='\r\n')
        self.assertEqual(self.verify()['status'], 'passed')
        (self.root / 'a.txt').write_bytes(b'fixed\n')
        self.assertIn('unit', self.pending()['retained'])
        (self.root / 'a.txt').write_bytes(b'initial\r\n')
        with self.assertRaisesRegex(WorkflowError, 'change from'):
            self.verify()

    def test_hidden_script_change_stops_before_second_check(self):
        self.configure()
        cfg = self.root / '.workflow/config.toml'
        code = "from pathlib import Path; Path('test.py').write_text('pass')"
        cfg.write_text(cfg.read_text().replace('[checks.unit]', '[checks.first]\nargv = ' +
                                              json.dumps([sys.executable, '-c', code]) + '\n[checks.unit]'))
        self.git('update-index', '--assume-unchanged', 'test.py')
        run = self.verify()
        self.assertIn('regression_inputs_changed_during_execution', run['drift'])
        self.assertEqual(run['checks'][1]['status'], 'not_run')
        self.assertEqual(run['status'], 'incomplete')

    def test_incremental_approval_binds_captured_bytes_even_when_git_hides_them(self):
        self.configure()
        self.git('update-index', '--assume-unchanged', 'a.txt')
        plan = self.pending()
        (self.root / 'a.txt').write_text('substituted\n')
        self.assertNotEqual(plan['plan_sha256'], self.pending()['plan_sha256'])
        with self.assertRaisesRegex(WorkflowError, 'preview'):
            self.verify(pending=True, approved_plan=plan['plan_sha256'])

    def test_external_change_during_historical_run_is_drift(self):
        self.configure()
        self.git('update-index', '--assume-unchanged', 'a.txt')
        execute = evidence.execute

        def concurrent_edit(*args, **kwargs):
            result = execute(*args, **kwargs)
            if kwargs.get('control'):
                (self.root / 'a.txt').write_text('concurrent edit\n')
            return result

        with patch.object(evidence, 'execute', side_effect=concurrent_edit):
            result = self.verify()
        self.assertIn('regression_inputs_changed_during_execution', result['drift'])
        self.assertEqual(result['status'], 'incomplete')

    def test_unmodified_regression_is_deferred_only_for_unrelated_changes(self):
        self.configure(prepare=False)
        cfg = self.root / '.workflow/config.toml'
        cfg.write_text(cfg.read_text().replace(self.base, 'main', 1) + f"""
[checks.other]
hermetic = true
input_paths = ["other"]
argv = {json.dumps([sys.executable, '-c', 'pass'])}
""")
        self.git('commit', '-qm', 'second check', '--', '.workflow/config.toml')
        self.git('checkout', '-qb', 'feature')
        self.prepare()
        (self.root / 'a.txt').write_text('initial\n')
        (self.root / 'other').write_text('independent')
        with patch.object(regression, 'capture', wraps=regression.capture) as capture:
            plan = evidence.verify(self.root, *self.configuration(), affected=True)
            self.assertEqual(list(plan['checks']), ['other'])
            self.assertEqual(plan['impact']['deferred'], ['unit'])
            self.assertNotIn('regression_inputs', plan)
            run = self.verify(affected=True, approved_plan=plan['plan_sha256'])
            self.assertEqual(run['status'], 'passed')
            capture.assert_not_called()
        for strict in (self.verify, self.pending):
            with self.assertRaisesRegex(WorkflowError, 'requires a change'):
                strict()
        (self.root / 'a.txt').write_text('fixed\n')
        plan = evidence.verify(self.root, *self.configuration(), affected=True)
        self.assertEqual(plan['regression_inputs']['unit']['commit'], self.base)
        self.assertEqual(self.verify(affected=True, approved_plan=plan['plan_sha256'])['status'], 'passed')

    def test_batched_history_preserves_binary_names_order_and_duplicates(self):
        files = {'z': b'same', 'a b': b'\0one\n\ntwo', 'copy': b'same', 'empty': b''}
        for name, value in files.items():
            (self.root / name).write_bytes(value)
        self.git('add', '--', *files)
        self.git('commit', '-qm', 'binary fixtures')
        sha = self.git('rev-parse', 'HEAD')
        fmt = self.git('rev-parse', '--show-object-format')
        limit = sum(map(len, files.values()))
        args = (self.root, sha, list(files))
        with patch.object(workspace, 'git', wraps=workspace.git) as git:
            self.assertEqual(regression._historical(*args, limit, fmt), files)
            self.assertEqual(git.call_count, 2)
        with patch.object(regression, '_BATCH', 4), patch.object(workspace, 'git', wraps=workspace.git) as git:
            self.assertEqual(regression._historical(*args, limit, fmt), files)
            # One tree lookup, one oversized blob, two 4-byte batches.
            self.assertEqual(git.call_count, 4)
        with patch.object(workspace, 'git', wraps=workspace.git) as git:
            with self.assertRaisesRegex(WorkflowError, '32 MiB'):
                regression._historical(*args, limit - 1, fmt)
            self.assertEqual(git.call_count, 1)
        with self.assertRaisesRegex(WorkflowError, 'pinned commit'):
            regression._historical(self.root, sha, ['z', 'missing'], limit, fmt)

    def test_invalid_batch_is_never_evidence(self):
        def corrupt(*args, **kwargs):
            data = git(*args, **kwargs)
            return mutate(data) if '--batch' in args else data

        git = workspace.git
        fmt = self.git('rev-parse', '--show-object-format')
        for mutate in (lambda b: b[:-1], lambda b: b + b'x', lambda b: b.replace(b'initial', b'altered'),
                       lambda b: b.replace(b' blob ', b' tree ')):
            with patch.object(workspace, 'git', side_effect=corrupt), self.assertRaises(WorkflowError):
                regression._historical(self.root, self.base, ['a.txt'], 100, fmt)
