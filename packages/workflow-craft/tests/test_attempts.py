"""Attempts survive a handoff, but never manufacture new or current passing evidence."""
import json
import shutil
from unittest.mock import patch

from test_tasks import TaskFixture
from twc_lib import evidence, policy, tasks
from twc_lib.models import WorkflowError, canonical, digest


class AttemptTests(TaskFixture):
    def setup_failure(self):
        self.checks([('unit', 'import sys; print("not for the handoff"); sys.exit(17)', 15),
                     ('later', 'print("not reached")', 15)])
        self.git('commit', '-qam', 'failing public regression')
        self.prepare()
        first = self.verify()
        self.assertEqual(first['status'], 'failed')
        return self.root / first['task_evidence']

    def brief(self):
        config, sha = self.configuration()
        return tasks.resume(self.root, config, sha, policy.runtime_identity(), None, 'pr:3', brief=True)

    def test_copy_is_one_attempt_and_never_trips_early(self):
        first = self.setup_failure()
        shutil.copyfile(first, first.with_name('copy.json'))
        self.assertNotIn('circuit_breaker', self.verify())
        view = self.brief()
        self.assertEqual(view['verification_attempts'], {'unit': dict(attempts=2, failed=2, incomplete=0, current=2)})
        self.assertEqual(view['checks']['unit'], dict(status='failed', exit_code=17))
        self.assertNotIn('not for the handoff', json.dumps(view))
        self.assertEqual(self.verify()['circuit_breaker']['consecutive_failures'], 3)
        for recovery in (self.brief(), self.resume()):
            self.assertEqual(recovery['repeated_failures'], {'unit': dict(count=3, exit_code=17,
                                                                         reason='same_exit_and_output')})
            self.assertIn('diagnose_same_failure_before_retry: unit', recovery['next_actions'])
            self.assertIn('verify: later', recovery['next_actions'])
            self.assertNotIn('not for the handoff', json.dumps(recovery))
        (self.root / 'a.txt').write_text('new input')
        self.assertNotIn('repeated_failures', self.brief())

    def test_conflicting_id_blocks_check_and_verification_before_execution(self):
        first = self.setup_failure()
        row = json.loads(first.read_bytes())
        row['checks'][0]['exit_code'] = 19
        first.with_name('collision.json').write_text(json.dumps(row))
        self.assertIn('Conflicting evidence', str(self.lint()['tasks'][0]['problems']))
        with patch.object(evidence, 'execute') as command, self.assertRaisesRegex(WorkflowError, 'same verification run ID'):
            self.verify()
        command.assert_not_called()

    def test_changed_code_is_history_and_changed_contract_is_separate(self):
        self.setup_failure()
        (self.root / 'a.txt').write_text('second version')
        stale = self.brief()
        self.assertEqual(stale['verification_attempts']['unit']['current'], 0)
        self.assertEqual(stale['checks']['unit'], dict(status='stale'))
        self.verify()
        self.assertEqual(self.resume()['verification_attempts']['unit'],
                         dict(attempts=2, current=1, failed=2, incomplete=0))
        (self.root / 'contract.json').write_text(json.dumps(dict(self.contract, goal='different feature')))
        self.prepare(update_contract=True)
        self.assertEqual(self.resume()['verification_attempts'], {})

    def test_incomparable_failures_do_not_invent_a_single_exit_code(self):
        first = self.setup_failure()
        row = json.loads(first.read_bytes())
        row['run_id'] = 'f' * 32
        row['checks'][0]['exit_code'] = 9
        first.with_name('other.json').write_text(json.dumps(row))
        self.assertEqual(self.brief()['checks']['unit'], dict(status='failed'))

    def test_drift_and_toolchain_isolation(self):
        first = self.setup_failure()
        row = json.loads(first.read_bytes())
        row['drift'] = ['code_changed_during_execution']
        row['status'] = 'incomplete'
        row.pop('code')
        first.write_text(json.dumps(row))
        self.assertEqual(self.brief()['verification_attempts']['unit'],
                         dict(attempts=1, current=0, failed=0, incomplete=1))
        old = dict(row, toolchain=dict(version='older'), checks=[dict(c) for c in row['checks']])
        first.write_text(json.dumps(old))
        self.assertNotIn('verification_attempts', self.brief())
        row['checks'][0]['supersedes'] = [digest(canonical(old))]
        graph = {'unit': {digest(canonical(old)): ('old', old, old['checks'][0])}}
        self.assertEqual(evidence._consecutive_failure_streak(graph, row), (1, []))

    def test_legacy_without_an_id_and_invalid_id(self):
        self.assertEqual(tasks._unique_runs([('a', {'v': 1}), ('b', {'v': 1})]), [('a', {'v': 1})])
        for invalid in ('', [], True):
            with self.assertRaises(WorkflowError):
                tasks._unique_runs([('a', dict(run_id=invalid))])

    def test_only_exact_current_automatic_suffix_is_shortened(self):
        label = 'A (failed)'
        text = 'Preserve error and context'
        line = label + ': ' + text
        criteria = [dict(id='A', text=text, status='failed')]
        last = dict(freshness='current', remaining=[line, 'manual note', line])
        self.assertEqual(tasks._brief_handoff(last, criteria)['remaining'], [line, 'manual note', label])
        self.assertEqual(last['remaining'][-1], line)
        stale = dict(last, freshness='stale')
        self.assertEqual(tasks._brief_handoff(stale, criteria), stale)
        changed = dict(last, remaining=[line + '!'])
        self.assertEqual(tasks._brief_handoff(changed, criteria), changed)
