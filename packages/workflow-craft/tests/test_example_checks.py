"""Task examples are data. Only the policy's adapter runs, under ordinary approval."""
import json
import sys

from test_tasks import TaskFixture
from twc_lib import ci_checks, context, evidence, policy, records
from twc_lib.models import WorkflowError

SCRIPT = r"""import json, os, sys
from pathlib import Path
inputs = json.loads(os.environ['WC_EXAMPLE_INPUTS'])
assert inputs == ['a b', '中文\n$HOME']
flag = (Path('.workflow/local')/'mode')
mode = flag.read_text() if flag.exists() else ''
lines = [s.upper().replace('\n', ' ') for s in inputs]
if mode == 'wrong': lines[-1] = 'private-output'
if mode == 'short': lines.pop()
if mode == 'extra': lines.append('unexpected')
if mode == 'noise': sys.stderr.write('noise\n')
sep = b'\r\n' if mode == 'windows' else b'\n'
sys.stdout.buffer.write(sep.join(s.encode() for s in lines) + sep)
if mode == 'fail': sys.exit(9)
"""
CASES = [['a b', 'A B'], ['中文\n$HOME', '中文 $HOME']]


class ExampleChecks(TaskFixture):
    def configure(self):
        path = self.root / '.workflow/config.toml'
        header = path.read_text().split('[checks.')[0]
        (self.root / 'public.py').write_text('pass\n')
        (self.root / 'adapter.py').write_text(SCRIPT)
        cmd = [sys.executable, '-I', '-B']
        path.write_text(header + f"""
[checks.unit]
argv = {json.dumps(cmd + ['public.py'])}
layer = "unit"
hermetic = true
[checks.behavior]
argv = {json.dumps(cmd + ['adapter.py'])}
layer = "eval"
hermetic = true
example_adapter = true
""")
        self.git('add', '--', 'public.py', 'adapter.py', '.workflow/config.toml')
        self.git('commit', '-qm', 'checks')
        self.config, self.sha = self.configuration()

    def draft_examples(self, cases=CASES, **kwargs):
        return context.init_contract(self.root, self.config, 'new.json', 'Normalize', ['a.txt'],
                                     integrator='maintainer', locked_paths=['public.py', 'adapter.py'],
                                     checked_acceptance=['unit,behavior:normalize'],
                                     examples=[('AC-1', *p) for p in cases], **kwargs)

    def ready(self):
        self.configure()
        draft = self.draft_examples()
        self.assertEqual(draft['contract']['acceptance'][0]['examples'], dict(check='behavior', cases=CASES))
        self.assertIn('Example "a b" -> "A B"', draft['acceptance'][0]['text'])
        self.contract_file('contract.json', **draft['contract'])
        self.prepare()

    def mode(self, value):
        (self.root / '.workflow/local/mode').write_text(value)

    def test_exit_zero_is_insufficient(self):
        self.ready()
        for mode, index in [('wrong', 2), ('short', 2), ('extra', None), ('noise', None)]:
            self.mode(mode)
            run = self.verify()
            self.assertEqual(run['status'], 'incomplete', mode)
            row = evidence.execution_summary(run)['checks'][-1]
            self.assertEqual((row['reason'], row['exit_code']), ('example_output_mismatch', 0))
            self.assertEqual(row['example_result']['count'], 2)
            if index:
                self.assertEqual(row['example_result']['first_mismatch'], index)
            self.assertNotIn('private-output', json.dumps(run))
            view = self.resume()
            self.assertEqual(view['checks']['behavior']['status'], 'incomplete')
            self.assertEqual(view['failure_guidance']['behavior'], 'compare_public_example_outputs')
            self.assertEqual(view['repair_focus']['AC-1']['failed_eval'], ['behavior'])
            if index:
                self.assertEqual(view['checks']['behavior']['example_index'], index)
        self.mode('fail')
        self.assertEqual(self.verify()['status'], 'failed')

    def test_matching_output_binds_current_task_and_pending(self):
        self.ready()
        for mode in ('', 'windows'):
            self.mode(mode)
            run = self.verify()
            self.assertEqual(run['status'], 'passed')
            self.assertEqual(self.resume()['acceptance'][0]['status'], 'verified')
            plan = evidence.verify(self.root, self.config, self.sha, pending=True)
            self.assertFalse(plan['checks'])
        path = self.root / run['task_evidence']
        data = json.loads(path.read_bytes())
        self.assertNotIn('A B', path.read_text())
        for key in ('output_sha256', 'output_bytes', 'example_result', 'cases_sha256'):
            altered = json.loads(json.dumps(data))
            row = altered['checks'][-1]
            if key == 'example_result':
                del row[key]
            elif key == 'cases_sha256':
                row['example_result'][key] = '0' * 64
            else:
                row[key] = 0 if key == 'output_bytes' else '0' * 64
            path.write_text(json.dumps(altered))
            self.assertEqual(self.resume()['checks']['behavior']['status'], 'incomplete', key)
            plan = evidence.verify(self.root, self.config, self.sha, pending=True)
            self.assertEqual(list(plan['checks']), ['behavior'], key)
        data['checks'][-1]['example_result']['count'] = True
        with self.assertRaises(WorkflowError):
            records.validate(data, data['task_ref'], 'VerificationRecord')

    def test_missing_or_ambiguous_binding_never_executes(self):
        self.configure()
        self.assertIn('clarification_needed', self.draft_examples([]))
        with self.assertRaises(WorkflowError):
            self.draft_examples([], apply=True)
        self.assertFalse((self.root / 'new.json').exists())
        with self.assertRaises(WorkflowError):
            self.verify()
        entry = self.draft_examples()['contract']['acceptance'][0]
        for rows in ([entry, entry], [dict(entry, checks=['unit'])],
                     [dict(entry, examples=dict(check='unit', cases=CASES))],
                     [dict(entry, examples=dict(check='behavior', cases=[CASES[0], CASES[0]]))]):
            (self.root / 'contract.json').write_text(json.dumps(dict(self.contract, acceptance=rows)))
            with self.assertRaises(WorkflowError):
                self.prepare()
        for cases in ([['x', 'multi\nline']], [['x' * 8192, 'y']], [['a', 'b' * 32768]]):
            with self.assertRaises(WorkflowError):
                self.draft_examples(cases)

    def test_policy_and_ci_cannot_bypass_adapter(self):
        self.configure()
        check = self.config['checks']['behavior']
        with self.assertRaises(WorkflowError):
            ci_checks._step(self.root, 'behavior', check)
        for changes in [dict(example_adapter=1), dict(layer='unit'), dict(env={'wc_example_inputs': 'x'}),
                        dict(negative_controls=['invalid']), dict(unittest_min_passed=1)]:
            with self.assertRaises(WorkflowError):
                policy._validate_single_check('behavior', dict(check, **changes))

    def test_repeated_output_changes_the_advice_but_cannot_pass(self):
        self.ready()
        self.mode('wrong')
        for _ in range(3):
            last = self.verify()
        self.assertTrue(last['circuit_breaker']['triggered'])
        view = self.resume()
        self.assertIn('behavior', view.get('repeated_failures', {}))
        self.assertEqual(view['repeated_failures']['behavior']['reason'], 'same_example_mismatch')
        self.assertEqual(view['failure_guidance']['behavior'], 'isolate_example_and_recheck_previous_behavior')
        self.assertEqual(view['checks']['behavior']['example_index'], 2)
        self.mode('short')
        self.verify()
        self.assertNotIn('repeated_failures', self.resume())
        self.mode('')
        plan = evidence.verify(self.root, self.config, self.sha, pending=True)
        self.assertEqual(list(plan['checks']), ['behavior'])
        granted = self.verify(pending=True, approved_plan=plan['plan_sha256'])
        self.assertEqual(granted['status'], 'passed')
        self.assertNotIn('failure_guidance', self.resume())

    def test_changed_expected_invalidates_approval_and_evidence(self):
        self.ready()
        self.mode('wrong')
        self.verify()
        plan = evidence.verify(self.root, self.config, self.sha, pending=True)
        self.assertEqual(list(plan['checks']), ['behavior'])
        revised = self.draft_examples([CASES[0], [CASES[1][0], 'other expectation']])
        self.contract_file('contract.json', **revised['contract'])
        self.prepare(update_contract=True)
        with self.assertRaisesRegex(WorkflowError, 'preview --pending'):
            self.verify(pending=True, approved_plan=plan['plan_sha256'])
        self.assertNotIn('failure_guidance', self.resume())
        self.mode('')
        self.assertEqual(self.verify()['status'], 'incomplete')

    def test_invalid_raw_cases_cannot_hide_behind_missing_projection(self):
        from unittest.mock import patch
        from twc_lib import tasks
        self.ready()
        record = self.root / '.workflow/tasks/pr-3/task.json'
        data = json.loads(record.read_bytes())
        data['contract']['acceptance'][0]['examples']['cases'] = [['a\nb', 'A\nB']]
        data['contract_sha256'] = tasks.contract_hash(data['contract'], data['sources'], data['locked'])
        for projection in ({'acceptance': None}, {}):
            data.pop('acceptance', None)
            data.update(projection)
            record.write_text(json.dumps(data))
            with patch.object(evidence, 'execute', side_effect=AssertionError('must not run')):
                with self.assertRaisesRegex(WorkflowError, 'edited outside prepare'):
                    self.verify(task='pr:3', session='fresh')

    def test_changed_sources_and_locks_reject_before_execution(self):
        from unittest.mock import patch
        self.ready()
        self.assertEqual(self.verify()['status'], 'passed')
        for name in ('contract.json', 'adapter.py'):
            path = self.root / name
            original = path.read_bytes()
            self.git('update-index', '--assume-unchanged', '--', name)
            path.write_bytes(original + b' \n')
            with patch.object(evidence, 'execute', side_effect=AssertionError('must not run')):
                with self.assertRaisesRegex(WorkflowError, 'example sources'):
                    self.verify()
            view = self.resume()
            self.assertEqual(view['checks']['behavior']['status'], 'stale')
            self.assertNotIn('AC-1', view['acceptance_coverage']['pairs'])
            path.write_bytes(original)
            self.git('update-index', '--no-assume-unchanged', '--', name)

    def test_contradictory_evidence_cannot_direct_or_skip_work(self):
        self.ready()
        run = self.verify()
        path = self.root / run['task_evidence']
        data = json.loads(path.read_bytes())
        row = data['checks'][-1]
        row['reason'] = 'example_output_mismatch'
        path.write_text(json.dumps(data))
        plan = evidence.verify(self.root, self.config, self.sha, pending=True)
        self.assertIn('behavior', plan['checks'])
        self.mode('wrong')
        path = self.root / self.verify()['task_evidence']
        data = json.loads(path.read_bytes())
        data['checks'][-1]['example_result'] = dict(count=128, cases_sha256='0' * 64, first_mismatch=128)
        path.write_text(json.dumps(data))
        view = self.resume()
        self.assertEqual(view['checks']['behavior']['reason'], 'example_evidence_inconsistent')
        self.assertNotIn('example_index', view['checks']['behavior'])
        self.assertNotIn('repair_focus', view)
        self.assertNotIn('failure_guidance', view)

    def test_legacy_contract_gets_binding_action(self):
        self.configure()
        self.prepare()
        view = self.resume()
        self.assertEqual(view['checks']['behavior']['reason'], 'example_binding_required')
        self.assertIn('review_example_bindings_then_prepare_--update-contract: behavior', view['next_actions'])
        self.assertFalse(any(a.startswith('verify:') and 'behavior' in a for a in view['next_actions']))
        self.assertEqual(self.verify(selected=('unit',))['status'], 'passed')
