"""A failed candidate and a historical control are different observations."""
import json
import sys
import unittest

from test_tasks import TaskFixture, tasks
from twc_lib import evidence, failure_signals, records
from twc_lib.models import WorkflowError, digest

SCRIPT = """from pathlib import Path
value = Path('a.txt').read_text().strip()
if value in ('initial', 'partial'):
    print('wc-reject historical')
    raise SystemExit(17)
if value != 'fixed':
    print('private-output-do-not-copy')
    raise SystemExit(17)
"""


class RepairTests(TaskFixture):
    def setup_pair(self, script=SCRIPT):
        cfg = self.root / '.workflow/config.toml'
        header = cfg.read_text().split('[checks.')[0]
        (self.root / 'public.py').write_text('pass\n')
        (self.root / 'boundary.py').write_text(script)
        cmd = [sys.executable, '-I', '-B']
        cfg.write_text(header + f"""
[checks.unit]
layer = "unit"
hermetic = true
argv = {json.dumps(cmd + ['public.py'])}
[checks.boundary]
layer = "eval"
hermetic = true
argv = {json.dumps(cmd + ['boundary.py'])}
input_paths = ["a.txt", "boundary.py"]
regression = {{ commit = "{self.base}", paths = ["a.txt"] }}
""")
        self.git('add', '--', 'public.py', 'boundary.py', '.workflow/config.toml')
        self.git('commit', '-qm', 'pair')
        self.contract_file('contract.json', locked_paths=['public.py', 'boundary.py'],
                           acceptance=[dict(id='format', text='public examples', checks=['unit', 'boundary']),
                                       dict(text='unrelated', checks=['unit']), 'manual review'])
        self.prepare()
        (self.root / 'a.txt').write_text('partial\n')

    def test_same_exit_has_two_different_meanings(self):
        self.setup_pair()
        for source, expected in [('partial', 'review_historical_rejection_marker'),
                                 ('other', 'investigate_unexpected_regression_failure')]:
            (self.root / 'a.txt').write_text(source + '\n')
            run = self.verify()
            self.assertEqual(run['status'], 'failed')
            brief = evidence.execution_summary(run)
            self.assertEqual(brief['failure_guidance'], {'boundary': expected})
            saved = (self.root / run['task_evidence']).read_bytes()
            self.assertNotIn(b'private-output-do-not-copy', saved)
            row = json.loads(saved)['checks'][1]
            self.assertNotIn('negative_controls', row)
            self.assertEqual(row['candidate_regression']['commit'], self.base)
            config, sha = self.configuration()
            for flags in ({}, dict(brief=True), dict(focus=True, track_card=True)):
                view = tasks.resume(self.root, config, sha, run['toolchain'], None, 'pr:3', **flags)
                self.assertEqual(view['repair_focus'], {'format': dict(passed=['unit'], failed_eval=['boundary'])})
                self.assertEqual(view['failure_guidance'], brief['failure_guidance'])
                self.assertNotIn('private-output-do-not-copy', json.dumps(view))
        (self.root / 'a.txt').write_text('fixed\n')
        self.assertEqual(self.verify()['status'], 'passed')
        self.assertNotIn('repair_focus', self.resume())

    def test_invisible_edits_invalidate_failure_and_retry_chain(self):
        self.setup_pair()
        self.git('commit', '-qm', 'partial', '--', 'a.txt')
        self.git('update-index', '--assume-unchanged', 'a.txt')
        for _ in range(3):
            run = self.verify()
        self.assertIn('boundary', self.resume()['repeated_failures'])
        (self.root / 'a.txt').write_text('partial \n')
        view = self.resume()
        self.assertEqual(view['checks']['boundary']['status'], 'incomplete')
        self.assertEqual(view['evidence_causes']['boundary'], ['regression_inputs_changed'])
        attempts = view['verification_attempts']['boundary']
        self.assertEqual((attempts['current'], attempts['failed']), (0, 3))
        for key in ('repair_focus', 'repeated_failures', 'failure_guidance'):
            self.assertNotIn(key, view)
        self.assertNotIn('circuit_breaker', self.verify())
        self.assertNotIn('repeated_failures', self.resume())

    def test_incomplete_controls_cannot_cross_hidden_edits(self):
        self.setup_pair('print(1)\n')
        self.git('update-index', '--assume-unchanged', 'a.txt')
        for i in range(3):
            (self.root / 'a.txt').write_text(str(i))
            run = self.verify()
            self.assertEqual(run['checks'][1]['reason'], 'negative_control_accepted')
            self.assertNotIn('circuit_breaker', run)
            self.assertEqual(self.resume()['failure_guidance']['boundary'], 'review_assertions_and_test_target')
        (self.root / 'a.txt').write_text('4')
        view = self.resume()
        self.assertNotIn('failure_guidance', view)
        self.assertEqual(view['evidence_causes']['boundary'], ['regression_inputs_changed'])

    def test_conflicting_reasons_are_not_selected_by_file_order(self):
        self.setup_pair()
        run = self.verify()
        cfg, policy_sha = self.configuration()
        rows = tasks.evidence(self.root, run['task_ref'])
        task = tasks.load(self.root, run['task_ref'])
        _, data = rows[0]
        first = data['checks'][1]
        current = first['candidate_regression']
        old = dict(first, candidate_regression=dict(current, current_sha256='1' * 64))
        incomplete = dict(first, status='incomplete', reason='timeout')
        options = [('old', data, old), ('incomplete', data, incomplete)]
        for values in (options, list(reversed(options))):
            heads = {'boundary': {v[0]: v for v in values}}
            state = tasks.check_states(cfg, run['task_ref'], task, rows, run['after'], policy_sha,
                                       run['toolchain'], heads=heads, live_inputs={'boundary': current})
            self.assertEqual(state['boundary'].get('reason'), 'evidence_order_unresolved')
        first['command_sha256'] = '0' * 64
        state = tasks.check_states(cfg, run['task_ref'], task, rows, run['after'], policy_sha,
                                   run['toolchain'], live_inputs={'boundary': current})
        self.assertEqual(state['boundary']['status'], 'incomplete')
        self.assertEqual(state['boundary']['reason'], 'command_changed')

    def test_malformed_or_missing_receipt_cannot_direct_a_repair(self):
        self.setup_pair()
        run = self.verify()
        path = self.root / run['task_evidence']
        saved = json.loads(path.read_bytes())
        row = saved['checks'][1]
        row['candidate_regression'] = {'commit': 'main'}
        with self.assertRaisesRegex(WorkflowError, 'candidate_regression'):
            records.validate(saved, run['task_ref'], 'VerificationRecord')
        del row['candidate_regression']
        path.write_text(json.dumps(saved))
        view = self.resume()
        self.assertNotIn('repair_focus', view)
        self.assertNotIn('failure_guidance', view)
        self.assertEqual(view['checks']['boundary']['status'], 'incomplete')


class Signals(unittest.TestCase):
    def test_rejection_requires_a_complete_marker_and_agreement(self):
        cfg = dict(layer='eval', argv=['test'], regression={'commit': 'a'*40})
        rows = {}
        for i, data in enumerate((b'wc-reject historical\n', b'wc-reject historical\r\n',
                                  b'wc-reject historical\nextra')):
            row = dict(status='failed', command_sha256=records.command_hash(cfg['argv']), exit_code=17,
                       output_bytes=len(data), output_sha256=digest(data))
            rows[str(i)] = (None, dict(drift=[]), row)
            hints = failure_signals.current_guidance({'checks': {'x': cfg}}, {'x': rows})
            self.assertEqual(hints, {'x': 'review_historical_rejection_marker'} if i < 2 else {})
        row = rows['0'][2]
        for change in (dict(output_bytes=1), dict(exit_code=1), dict(output_sha256=None)):
            self.assertEqual(failure_signals.guidance(dict(row, **change), cfg, []),
                             'investigate_unexpected_regression_failure')
        self.assertEqual(failure_signals.guidance(row, cfg, ['drift']), 'review_input_drift')
