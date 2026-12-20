"""Discriminating checks must pass normally, then reject each signed-off negative case."""
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from test_tasks import TaskFixture
from twc_lib import ci_checks, evidence, negative_controls, policy, records
from twc_lib.models import WorkflowError, digest


class ProtocolTests(unittest.TestCase):
    def test_controls_are_explicit_unique_and_cannot_be_claimed_by_ci(self):
        for names in (None, False, [], 'wrong', [''], ['same', 'same'], ['bad name'], ['a' * 65],
                      ['case', {}], ['../test'], ['ok\n']):
            with self.subTest(names=names), self.assertRaisesRegex(WorkflowError, 'negative_controls'):
                policy._validate_single_check('unit', dict(argv=['python'], negative_controls=names))
        cfg = dict(argv=['python'], negative_controls=['wrong_total', 'wrong_type'])
        policy._validate_single_check('unit', cfg)
        for key in ('WC_NEGATIVE_CONTROL', 'wc_negative_control'):
            with self.assertRaisesRegex(WorkflowError, 'reserved'):
                policy._validate_single_check('unit', dict(cfg, env={key: 'wrong_total'}))
        with self.assertRaisesRegex(WorkflowError, 'negative_controls'):
            ci_checks._step(Path.cwd(), 'unit', cfg)

    def test_only_exact_case_exit_and_output_count(self):
        def row(output, **overrides):
            return dict(dict(case='wrong', status='failed', exit_code=17, output_sha256=digest(output),
                             output_bytes=len(output)), **overrides)
        marker = b'wc-reject wrong\n'
        for output in (marker, b'wc-reject wrong\r\n'):
            self.assertIsNone(negative_controls.reason(row(output)))
        for attempt in (row(marker, exit_code=1), row(marker, output_bytes=1), row(marker, case='another'),
                        row(marker[:-1]), row(b'wc-reject other\n'), row(marker + marker), row(b'error\n' + marker), row(b'')):
            self.assertEqual(negative_controls.reason(attempt), 'negative_control_mismatch')
        self.assertEqual(negative_controls.reason(row(marker, status='incomplete')), 'negative_control_incomplete')
        for invalid in (row(marker, exit_code=True), row(marker, raw='no'), row(marker, output_bytes=-1),
                        row(marker, status='passed'), row(marker, case=3), row(marker, output_sha256='bad')):
            self.assertFalse(negative_controls.valid([invalid]))

    def test_windows_credentials_stripped_regardless_of_case(self):
        check = dict(env={'Org_Access': 'inline', 'org_whoami': 'inline', 'app_mode': 'isolated'})
        with (patch.dict(os.environ, ORG_ACCESS='inherited', ORG_WHOAMI='inherited', APP_MODE='inherited'),
              patch.object(evidence.os, 'name', 'nt')):
            env = evidence._build_check_env(check, 'org_access', 'Org_WhoAmI')
        self.assertFalse({'ORG_ACCESS', 'ORG_WHOAMI'} & {key.upper() for key in env})
        self.assertEqual([v for k, v in env.items() if k.upper() == 'APP_MODE'], ['isolated'])

    def test_control_must_settle_even_after_expected_nonzero_exit(self):
        for alive in (True, None):
            with (self.subTest(alive=alive), patch.object(evidence, '_group_alive', return_value=alive),
                  patch.object(evidence, '_stop'), patch('subprocess.Popen') as proc,
                  patch('threading.Thread') as reader):
                proc.wait.return_value = 17
                reader.is_alive.return_value = False
                result = {}
                evidence._await_process_tree(proc, None, reader, 10, result, control=True)
                self.assertEqual(result['status'], 'incomplete')


PROGRAM = """import os, sys
from pathlib import Path
case = os.environ.get('WC_NEGATIVE_CONTROL')
if not case:
    print('normal')
    sys.exit(0)
if 'TWC_GITEA_TOKEN' in os.environ or os.environ.get('APP_MODE') != 'isolated':
    sys.exit(3)
if case == 'weak':
    sys.exit(0)
if case == 'crash':
    raise ValueError('unexpected')
if case == 'changes_code':
    Path('a.txt').write_text('modified')
if case == 'wrong':
    print('wc-reject another')
else:
    print('wc-reject ' + case)
sys.exit(17)
"""


class ControlExecutionTests(TaskFixture):
    def configure(self, cases):
        self.checks([('unit', PROGRAM, 30), ('other', 'pass', 30)])
        cfg = self.root / '.workflow/config.toml'
        text = cfg.read_text().replace('[checks.unit]', '[checks.unit]\nhermetic = true\ntier = "fast"\n'
                                       'env = { APP_MODE = "isolated" }\nnegative_controls = ' + json.dumps(cases))
        cfg.write_text(text)
        self.git('commit', '-qam', 'pin explicit negative controls')
        self.prepare()

    def plan(self):
        return evidence.verify(self.root, *self.configuration(), pending=True)

    def test_approved_checks_run_once_per_case_and_bind_portable_results(self):
        self.configure(['wrong_total', 'wrong_type'])
        with patch.object(evidence, 'execute') as execute:
            plan = evidence.verify(self.root, *self.configuration(), tier='fast')
            self.assertEqual(plan['negative_control_protocol']['max_invocations'], 3)
            self.assertEqual(plan['negative_control_protocol']['expected_exit'], 17)
            with self.assertRaisesRegex(WorkflowError, 'approval'):
                evidence.verify(self.root, *self.configuration(), execute_commands=True, approved_policy='old')
            execute.assert_not_called()
        with (patch.dict(os.environ, WC_NEGATIVE_CONTROL='ambient', TWC_GITEA_TOKEN='fixture-only'),
              patch.object(evidence, 'execute', wraps=evidence.execute) as execute):
            run = self.verify(tier='fast', next_pending=True)
        self.assertEqual(execute.call_count, 3)
        self.assertEqual(run['status'], 'passed')
        self.assertNotIn('ephemeral_failure_tails', run)
        self.assertNotIn('negative_control_protocol', run['next_pending'])
        self.assertIn('unit', run['next_pending']['retained'])
        self.assertEqual(run['next_pending'], self.plan())
        self.assertEqual(self.resume()['checks']['unit']['status'], 'passed')
        self.assertEqual(evidence.execution_summary(run)['checks'][0]['negative_controls'],
                         dict(executed=2, matched=2))
        path = self.root / run['task_evidence']
        saved = json.loads(path.read_bytes())
        row = saved['checks'][0]
        self.assertNotIn('argv', row)
        self.assertNotIn('fixture-only', path.read_text())
        receipts = row['negative_controls']
        self.assertEqual(receipts, run['checks'][0]['negative_controls'])
        self.assertEqual([r['case'] for r in receipts], ['wrong_total', 'wrong_type'])
        self.assertTrue(all(r['exit_code'] == 17 for r in receipts))
        for changed in (receipts[:1], receipts[::-1], None):
            if changed:
                row['negative_controls'] = changed
            else:
                del row['negative_controls']
            path.write_text(json.dumps(saved))
            self.assertEqual(self.resume()['checks']['unit']['status'], 'incomplete')
            self.assertEqual(self.plan()['pending_reasons'].get('unit'), 'negative_controls_missing_or_inconsistent')
        for bad in ([receipts[0], receipts[0]], [dict(receipts[0], output_sha256='0' * 64)]):
            with self.assertRaisesRegex(WorkflowError, 'negative_controls'):
                records._check(dict(row, negative_controls=bad), portable=True)

    def test_accepted_bad_input_blocks_later_controls_and_checks(self):
        self.configure(['first', 'weak', 'never'])
        run = self.verify()
        row, later = run['checks']
        self.assertEqual((run['status'], row['status'], row['exit_code'], row['reason'], later['status']),
                         ('incomplete', 'incomplete', 0, 'negative_control_accepted', 'not_run'))
        self.assertEqual(evidence.execution_summary(run)['checks'][0]['negative_controls'],
                         dict(executed=2, matched=1, unexpected_case='weak'))
        self.assertEqual(self.resume()['failure_guidance']['unit'], 'review_assertions_and_test_target')
        self.assertNotIn('unit', self.plan()['retained'])

    def test_unrelated_exception_is_not_a_rejection(self):
        self.configure(['crash'])
        run = self.verify()
        self.assertEqual(run['status'], 'incomplete')
        self.assertEqual(run['checks'][0]['reason'], 'negative_control_mismatch')
        self.assertEqual(run['checks'][0]['negative_controls'][0]['exit_code'], 1)
        self.assertNotIn('ValueError', (self.root / run['task_evidence']).read_text())
        self.assertNotIn('ephemeral_failure_tails', run)
        self.assertNotIn('ValueError', json.dumps(evidence.execution_summary(run)))

    def test_wrong_marker_is_not_a_rejection(self):
        self.configure(['wrong'])
        result = self.verify(tier='fast', next_pending=True)
        self.assertEqual(result['status'], 'incomplete')
        self.assertNotIn('next_pending', result)
        self.assertEqual(result['checks'][0]['reason'], 'negative_control_mismatch')
        self.assertEqual(result['failure_guidance']['unit'], 'inspect_negative_control_execution')
        self.assertNotIn('ephemeral_failure_tails', result)

    def test_workspace_checked_after_each_control(self):
        self.configure(['changes_code', 'never'])
        run = self.verify()
        self.assertIn('code_changed_during_execution', run['drift'])
        self.assertEqual(run['status'], 'incomplete')
        self.assertEqual(len(run['checks'][0]['negative_controls']), 1)
        self.assertEqual(run['checks'][1]['status'], 'not_run')
