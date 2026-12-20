"""An incremental choice may save work, never promote, copy or invent evidence."""
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import actors, evidence, incremental, records
from twc_lib.models import WorkflowError


def forbid_execution():
    return patch.object(evidence, 'execute', side_effect=AssertionError('unapproved execution'))


class PendingTests(TaskFixture):
    def setup_checks(self, *, second='pass'):
        self.checks([('unit', 'print("ok")', 20), ('other', second, 20)])
        path = self.root / '.workflow/config.toml'
        path.write_text(path.read_text().replace('[checks.unit]', '[checks.unit]\nhermetic = true\ntier = "fast"'))
        self.git('commit', '-qam', 'pin independent commands')
        self.prepare()

    def plan(self, **kwargs):
        return evidence.verify(self.root, *self.configuration(), pending=True, **kwargs)

    def cli(self, *args, expected=0):
        proc = subprocess.run([sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(self.root),
                               'verify', *args], capture_output=True, timeout=60)
        self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        return json.loads(proc.stdout)

    def test_cli_preview_and_only_actual_commands_are_recorded(self):
        self.setup_checks()
        first = self.verify()
        before = self.git('status', '--porcelain', '-uall')
        preview = self.cli('--pending')
        self.assertEqual(self.git('status', '--porcelain', '-uall'), before)
        self.assertEqual(list(preview['checks']), ['other'])
        self.assertIn('argv', preview['checks']['other'])
        self.assertIn('side_effects', preview)
        self.assertEqual(preview['pending_reasons'], {'other': 'not_declared_hermetic'})
        self.assertEqual(list(preview['retained']), ['unit'])
        args = ['--pending', '--execute', '--approved-policy', preview['policy_sha256']]
        self.cli(*args, expected=2)
        self.cli('--execute', '--approved-plan', preview['plan_sha256'], '--approved-policy', preview['policy_sha256'],
                 expected=2)
        result = self.cli(*args, '--approved-plan', preview['plan_sha256'], '--summary')
        self.assertEqual(result['retained'], preview['retained'])
        self.assertEqual(result['plan_sha256'], preview['plan_sha256'])
        self.assertNotEqual(result['run_id'], first['run_id'])
        for row in [result, *(json.loads((self.root / result[k]).read_bytes()) for k in ('task_evidence', 'evidence'))]:
            self.assertEqual([c['check'] for c in row['checks']], ['other'])
        attempts = self.resume()['verification_attempts']
        self.assertEqual([attempts[name]['attempts'] for name in ('unit', 'other')], [1, 2])
        self.assertEqual(set(self.cli()['checks']), {'unit', 'other'})

    def test_empty_plan_does_not_synthesize_a_pass(self):
        self.setup_checks()
        self.verify(selected=['unit'])
        preview = self.plan(tier='fast')
        self.assertEqual(preview['checks'], {})
        self.assertEqual(preview['status'], 'not_run')
        self.assertIsNone(preview['approval'])
        with forbid_execution() as execute, self.assertRaisesRegex(WorkflowError, 'No pending'):
            self.verify(tier='fast', pending=True, approved_plan=preview['plan_sha256'])
        execute.assert_not_called()
        self.assertEqual(self.resume()['checks']['other']['status'], 'missing')

    def test_preview_race_and_selection_change_are_rejected_before_execution(self):
        self.setup_checks()
        plan = self.plan()
        self.assertEqual(plan['pending_reasons']['unit'], 'no_current_result')
        with forbid_execution() as execute:
            for change in (dict(selected=['other', 'unit']), dict(online=True), dict(selected=['other'])):
                with self.assertRaisesRegex(WorkflowError, 'preview --pending'):
                    self.verify(pending=True, approved_plan=plan['plan_sha256'], **change)
            (self.root / 'a.txt').write_text('parallel edit')
            with self.assertRaisesRegex(WorkflowError, 'preview --pending'):
                self.verify(pending=True, approved_plan=plan['plan_sha256'])
            execute.assert_not_called()
        updated = self.plan()
        self.verify(selected=['unit'])
        with forbid_execution() as execute, self.assertRaisesRegex(WorkflowError, 'preview --pending'):
            self.verify(pending=True, approved_plan=updated['plan_sha256'])
        execute.assert_not_called()

    def test_parallel_evidence_and_changed_command(self):
        self.setup_checks()
        path = self.root / self.verify(selected=['unit'])['task_evidence']
        plan = self.plan()
        row = json.loads(path.read_bytes())
        row['run_id'] = '0' * 32
        path.with_name('parallel.json').write_text(json.dumps(row))
        self.assertEqual(self.plan()['pending_reasons'].get('unit'), 'concurrent_results')
        with forbid_execution() as execute, self.assertRaisesRegex(WorkflowError, 'preview --pending'):
            self.verify(pending=True, approved_plan=plan['plan_sha256'])
        execute.assert_not_called()
        renewed = self.verify(selected=['unit'])
        path = self.root / renewed['task_evidence']
        row = json.loads(path.read_bytes())
        row['checks'][0]['cwd'] = 'another/path'
        path.write_text(json.dumps(row))
        self.assertEqual(self.plan()['pending_reasons'].get('unit'), 'command_changed')
        self.assertEqual(self.resume()['checks']['unit']['status'], 'incomplete')
        row['checks'][0]['cwd'] = '.'
        row['checks'][0]['command_sha256'] = 'a' * 64
        path.write_text(json.dumps(row))
        self.assertEqual(self.plan()['pending_reasons'].get('unit'), 'command_changed')

    def test_inline_plan_matches_fresh_preview_and_only_runs_fast(self):
        self.setup_checks()
        sha = self.configuration()[1]
        args = ['--tier', 'fast', '--execute', '--approved-policy', sha, '--next-pending']
        self.cli('--next-pending', expected=2)
        self.cli('--execute', '--approved-policy', sha, '--next-pending', expected=2)
        self.cli(*args, '--pending', expected=2)
        self.cli(*args, '--summary', expected=2)
        first = self.cli(*args)
        self.assertEqual([c['check'] for c in first['checks']], ['unit'])
        for key in ('evidence', 'task_evidence'):
            self.assertNotIn('next_pending', json.loads((self.root / first[key]).read_bytes()))
        preview = first['next_pending']
        self.assertEqual(preview, self.cli('--pending'))
        self.assertEqual(list(preview['retained']), ['unit'])
        self.assertEqual(list(preview['checks']), ['other'])
        self.assertEqual(preview['status'], 'not_run')
        self.assertIn('argv', preview['checks']['other'])
        self.assertIn('side_effects', preview)
        with patch.object(evidence, 'inspect', wraps=evidence.inspect) as inspect:
            last = self.verify(pending=True, approved_plan=preview['plan_sha256'])
            self.assertEqual(inspect.call_count, 2)  # Once before execution, once after the one check.
        self.assertEqual([c['check'] for c in last['checks']], ['other'])
        self.assertEqual(last['retained'], preview['retained'])

    def test_inline_preview_failure_does_not_mask_execution(self):
        self.setup_checks()
        with patch.object(incremental, 'select', side_effect=WorkflowError('plan unavailable')):
            result = self.verify(tier='fast', next_pending=True)
        self.assertEqual(result['status'], 'passed')
        self.assertIn('next_pending_error', result)
        self.assertNotIn('next_pending', result)
        with patch.object(evidence, 'execute', wraps=evidence.execute) as execute:
            with self.assertRaisesRegex(WorkflowError, 'review|approval'):
                evidence.verify(self.root, *self.configuration(), tier='fast', next_pending=True,
                                execute_commands=True, approved_policy='wrong')
            execute.assert_not_called()
        config = self.root / '.workflow/config.toml'
        config.write_text(config.read_text().replace('print(', 'raise SystemExit('))
        failed = self.verify(tier='fast', next_pending=True)
        self.assertEqual(failed['status'], 'failed')
        self.assertNotIn('next_pending', failed)

    def test_preflight_race_blocks_first_command(self):
        self.setup_checks()
        plan = self.plan()
        original = evidence.local_target

        def edit(*args):
            target = original(*args)
            (self.root / 'a.txt').write_text('parallel edit during destination probes')
            return target

        with patch.object(evidence, 'local_target', side_effect=edit), forbid_execution() as execute:
            with self.assertRaisesRegex(WorkflowError, 'preview --pending'):
                self.verify(pending=True, approved_plan=plan['plan_sha256'])
            execute.assert_not_called()

    def test_inline_preview_rereads_task_metadata(self):
        self.setup_checks()
        original = evidence.execute

        def edit(*args):
            path = self.root / '.workflow/tasks/pr-3/task.json'
            task = json.loads(path.read_bytes())
            task['recorded_at'] = '2001-01-01T00:00:00Z'
            path.write_text(json.dumps(task))
            return original(*args)

        with patch.object(evidence, 'execute', side_effect=edit), patch.object(
                evidence, 'inspect', wraps=evidence.inspect) as inspect:
            result = self.verify(tier='fast', next_pending=True)
            self.assertEqual(inspect.call_count, 2)
        self.assertEqual(result['status'], 'passed')
        self.assertEqual(result['next_pending'], self.plan())

    def test_stale_online_plan_is_rejected_before_identity_request(self):
        self.setup_checks()
        plan = self.plan(online=True)
        (self.root / 'a.txt').write_text('changed before approval')
        with patch.object(actors, 'snapshot') as lookup, self.assertRaisesRegex(WorkflowError, 'preview --pending'):
            self.verify(pending=True, online=True, approved_plan=plan['plan_sha256'])
        lookup.assert_not_called()

    def test_identity_lookup_race_blocks_first_command(self):
        self.setup_checks()
        original = actors.snapshot
        def delayed(root, config, online):
            (root / 'a.txt').write_text('changed during account lookup ' + str(online))
            return original(root, config, False)
        with patch.object(actors, 'snapshot', side_effect=delayed), forbid_execution() as execute:
            for online in (False, True):
                plan = self.plan(online=online)
                with self.assertRaisesRegex(WorkflowError, 'preview --pending'):
                    self.verify(pending=True, online=online, approved_plan=plan['plan_sha256'])
            execute.assert_not_called()

    def test_unbound_task_and_incomplete_tree(self):
        a = self.plan(task='pr:11')
        b = self.plan(task='pr:12')
        self.assertNotEqual(a['task_ref'], b['task_ref'])
        self.assertNotEqual(a['plan_sha256'], b['plan_sha256'])
        actual = evidence.inspect
        def incomplete(*args):
            return dict(actual(*args), fingerprint_complete=False, tree_sha256=None)
        with forbid_execution() as execute, patch.object(evidence, 'inspect', side_effect=incomplete):
            view = self.plan()
            self.assertIsNone(view['approval'])
            self.assertIsNone(view['plan_sha256'])
            self.assertEqual(view['pending_reasons']['unit'], 'incomplete_fingerprint')
            with self.assertRaisesRegex(WorkflowError, 'fingerprint'):
                self.verify(pending=True, approved_plan=a['plan_sha256'])
            execute.assert_not_called()

    def test_replacing_retained_record_during_execution_prevents_pass(self):
        self.setup_checks()
        path = self.root / self.verify(selected=['unit'])['task_evidence']
        plan = self.plan()
        original = evidence.execute
        def concurrent(*args):
            row = json.loads(path.read_bytes())
            row['run_id'] = '1' * 32
            path.write_text(json.dumps(row))
            return original(*args)
        with patch.object(evidence, 'execute', side_effect=concurrent):
            result = self.verify(pending=True, approved_plan=plan['plan_sha256'])
        self.assertEqual(result['checks'][0]['status'], 'passed')
        self.assertEqual(result['status'], 'incomplete')
        self.assertIn('retained_evidence_changed_during_execution', result['drift'])
        self.assertEqual(self.resume()['checks']['other']['status'], 'incomplete')

    def test_code_and_requirement_reversal(self):
        self.setup_checks()
        self.verify(selected=['unit'])
        code = self.root / 'a.txt'
        original = code.read_bytes()
        code.write_text('uncommitted')
        self.assertEqual(self.plan()['retained'], {})
        code.write_bytes(original)
        self.assertIn('unit', self.plan()['retained'])
        path = self.root / 'contract.json'
        for goal in ('New requirement', self.contract['goal']):
            path.write_text(json.dumps(dict(self.contract, goal=goal)))
            self.prepare(update_contract=True)
            self.assertEqual(self.plan()['retained'], {})
        self.assertEqual(self.resume()['revision'], 3)


class ReuseRulesTests(unittest.TestCase):
    def test_uncertain_signals_force_execution(self):
        config = dict(hermetic=True, argv=['test'])
        row = dict(drift=[], run_id='x')
        check = dict(status='passed', exit_code=0, hermetic=True, command_sha256=records.command_hash(['test']))
        for expected, record, observed, reason in [
            (config, row, check, None),
            (dict(config, hermetic=False), row, check, 'not_declared_hermetic'),
            (config, dict(row, drift=['changed']), check, 'not_passed'),
            (config, row, dict(check, status='failed', exit_code=1), 'not_passed'),
            (config, row, dict(check, hermetic=None), 'missing_provenance'),
            (config, dict(row, run_id=None), check, 'missing_provenance'),
            (dict(config, cwd='src'), row, check, 'command_changed'),
        ]:
            self.assertEqual(incremental._reason(expected, {'a': ('file', record, observed)}), reason)
        snapshot = dict(fingerprint_complete=True, tree_sha256='a' * 64, base_is_ancestor=True)
        self.assertEqual(incremental._fallback(None, None, snapshot), 'no_task_evidence')
        task = dict(contract=dict(dependencies=['pr:2']))
        self.assertEqual(incremental._fallback(None, task, snapshot), 'external_task_dependencies')
        self.assertEqual(incremental._fallback(None, task, dict(snapshot, fingerprint_complete=False)),
                         'incomplete_fingerprint')
