"""Cross-candidate diagnostics must never supply a current pass."""
import json
import os
import unittest
from unittest.mock import patch

import test_preservation
from test_tasks import TaskFixture
from twc_lib import evidence, preservation, round_history
from twc_lib.models import WorkflowError


SCRIPT = r'''import os, json
from pathlib import Path
mode = Path('a.txt').read_text().strip()
for i, item in enumerate(json.loads(os.environ['WC_EXAMPLE_INPUTS']), 1):
    print('private-changed' if str(i) in mode else 'private-baseline')
'''


class RoundTests(TaskFixture):
    def setup_rounds(self, scan=False):
        test_preservation.ComparisonTests.configure(self, SCRIPT, scan=scan)

    def run_round(self, name):
        self.source.write_text(name+'\n')
        return self.verify()

    def pending(self):
        return evidence.verify(self.root, *self.configuration(), pending=True)

    def test_mixed_repair_compares_positions_and_replays(self):
        self.setup_rounds()
        first = self.run_round('123')
        self.assertNotIn('behavior_changes', first)
        second = self.run_round('34')
        self.assertEqual(second['status'], 'incomplete')
        self.assertIn('behavior_changes', second)
        expected = dict(fixed=2, regressed=1, remaining=1, preserved=0, first_regression=4,
                        signal='mixed')
        self.assertEqual(second['behavior_changes'], {'keep':expected})
        self.assertEqual(evidence.execution_summary(second)['behavior_changes'], {'keep':expected})
        self.assertEqual(self.resume().get('behavior_changes'), {'keep':expected})
        self.assertEqual(list(self.pending()['checks']), ['keep'])
        self.assertNotIn('private-', json.dumps(second))
        saved = (self.root / second['task_evidence']).read_text()
        self.assertNotIn('private-', saved)
        self.assertNotIn('behavior_changes', saved)
        self.assertIn('comparison', json.loads(saved)['checks'][1])
        self.assertEqual(json.loads(saved)['checks'][1]['supersedes'], [])
        self.assertEqual(self.verify()['behavior_changes']['keep'], expected)
        third = self.run_round('clean')
        self.assertEqual(third['status'], 'passed')
        self.assertEqual(self.resume()['behavior_changes']['keep'],
                         dict(fixed=2,regressed=0,remaining=0,preserved=2,signal='improved'))
        self.assertFalse(self.pending()['checks'])
        self.assertNotIn('behavior_changes', self.run_round('clean-again'))
        self.assertNotIn('behavior_changes', self.resume())

    def test_repaired_case_regresses_on_third_round_and_exposes_only_approved_inputs(self):
        self.setup_rounds(scan=True)
        self.run_round('12')
        self.run_round('2')
        result = self.run_round('13')
        self.assertIn('behavior_changes', result)
        change = self.resume()['behavior_changes']['keep']
        self.assertEqual((change['fixed'],change['regressed'],change['remaining'],change['preserved']),(1,2,0,3))
        self.assertEqual(change['first_regression'],1)
        self.assertEqual(change['regressed_input'],'core')
        self.assertNotIn('private-',json.dumps(change))
        self.assertEqual(self.resume()['checks']['keep']['status'],'incomplete')
        self.source.write_text('new edit\n')
        self.assertNotIn('behavior_changes', self.resume())

    def test_recurring_failures_and_repaired_cases_are_separate_on_handoff(self):
        self.setup_rounds(scan=True)
        self.run_round('123')
        self.run_round('24')
        self.verify()  # Retry a candidate without adding a round.
        result = self.run_round('13')
        self.assertEqual(result['status'], 'incomplete')
        change = result['behavior_changes']['keep']
        history = dict(rounds=3, reopened=2, reopened_indices=[1, 3],
                       keep_passing=2, keep_passing_indices=[4, 2])
        self.assertEqual(change.get('repair_history'), history)
        self.assertEqual(evidence.execution_summary(result)['behavior_changes']['keep'], change)
        self.assertNotIn('reopened_inputs', change)
        card = self.resume()['behavior_changes']['keep']
        self.assertEqual(card, dict(change, regressed_input='core', reopened_inputs=['core', 'BCDEcore'],
                                    keep_passing_inputs=['CDEcore', 'ABCDEcore']))
        self.assertEqual(self.resume()['checks']['keep']['status'], 'incomplete')
        self.assertNotIn('repair_history', (self.root / result['task_evidence']).read_text())
        self.assertEqual(list(self.pending()['checks']), ['keep'])
        still = self.run_round('123')['behavior_changes']['keep']
        self.assertEqual(still['regressed'], 1)
        self.assertEqual(still['repair_history']['reopened'], 3)
        self.assertNotIn('repair_history', self.run_round('fixed')['behavior_changes']['keep'])
        self.assertFalse(self.pending()['checks'])

    def test_plain_checks_and_changed_sources_cannot_show_history_examples(self):
        self.setup_rounds()
        self.run_round('1')
        self.run_round('4')
        self.run_round('1')
        change = self.resume()['behavior_changes']['keep']
        self.assertEqual(change.get('repair_history'),
                         dict(rounds=3, reopened=1, reopened_indices=[1], keep_passing=1, keep_passing_indices=[4]))
        self.assertFalse(any(k.endswith('_inputs') for k in change))
        self.assertNotIn('private-', json.dumps(change))
        self.source.write_text('unverified\n')
        self.assertNotIn('behavior_changes', self.resume())

    def test_history_stops_before_missing_ancestor_but_keeps_verified_pair(self):
        self.setup_rounds()
        first = self.run_round('1')
        second = self.run_round('2')
        self.run_round('13')
        self.run_round('4')
        self.assertIn('repair_history', self.resume()['behavior_changes']['keep'])
        (self.root / first['task_evidence']).unlink()
        self.assertNotIn('repair_history', self.resume()['behavior_changes']['keep'])
        (self.root / second['task_evidence']).unlink()
        self.assertNotIn('behavior_changes', self.resume())


    def test_missing_or_ambiguous_prior_never_guesses_order(self):
        self.setup_rounds()
        first = self.run_round('1')
        path = self.root / first['task_evidence']
        original = path.read_bytes()
        path.unlink()
        other = self.run_round('2')
        self.assertNotIn('behavior_changes', other)
        path.write_bytes(original)
        concurrent = self.run_round('3')
        self.assertNotIn('behavior_changes', concurrent)
        self.assertNotIn('behavior_changes', self.resume())
        self.assertEqual(self.run_round('4')['status'], 'incomplete')
        self.assertIn('behavior_changes', self.resume())
        (self.root / concurrent['task_evidence']).unlink()
        self.assertNotIn('behavior_changes', self.resume())
        self.assertEqual(self.resume()['checks']['keep']['status'], 'incomplete')

    def test_changed_history_invalidates_approved_plan_across_trees(self):
        self.setup_rounds()
        first = self.run_round('1')
        self.source.write_text('2\n')
        pending = self.pending()
        self.assertIn('comparison_heads', pending)
        (self.root / first['task_evidence']).unlink()
        with patch.object(evidence,'execute',side_effect=AssertionError('must not run')):
            with self.assertRaisesRegex(WorkflowError, 'preview --pending'):
                self.verify(pending=True, approved_plan=pending['plan_sha256'])

    def test_only_complete_bound_results_can_be_reused(self):
        self.setup_rounds()
        self.run_round('12')
        result = self.run_round('fixed')
        saved = self.root / result['task_evidence']
        raw = saved.read_bytes()
        self.assertIn('comparison',json.loads(raw)['checks'][1])
        for change in ('sha256','parents','missing'):
            data = json.loads(raw)
            row = data['checks'][1]
            if change == 'missing':
                del row['comparison']
            elif change == 'parents':
                row['comparison']['parents'] = []
            else:
                row['comparison']['sha256'] = '0'*64
            saved.write_text(json.dumps(data))
            self.assertEqual(self.resume()['checks']['keep']['status'],'incomplete')
            self.assertNotIn('behavior_changes',self.resume())
            self.assertEqual(list(self.pending()['checks']),['keep'])

    def test_flaky_output_and_baseline_drift_suppress_deltas(self):
        script = SCRIPT.replace('for i, item', """if mode == 'initial':
    mode = os.getenv('ROUND_REFERENCE', mode)
else:
    mode = os.getenv('ROUND_CANDIDATE', mode)
for i, item""")
        test_preservation.ComparisonTests.configure(self, script)
        self.run_round('12')
        with patch.dict(os.environ, ROUND_CANDIDATE='3'):
            self.assertNotIn('behavior_changes', self.verify())
            self.assertNotIn('behavior_changes', self.resume())
        self.assertNotIn('behavior_changes', self.run_round('2'))
        self.assertNotIn('behavior_changes', self.resume())
        with patch.dict(os.environ, ROUND_REFERENCE='4'):
            self.assertNotIn('behavior_changes', self.run_round('4'))
            self.assertNotIn('behavior_changes', self.resume())

    def test_unchanged_count_is_not_evidence_of_no_regressions(self):
        self.setup_rounds()
        self.run_round('1')
        result = self.run_round('2')
        self.assertIn('behavior_changes', result)
        self.assertEqual(result['behavior_changes']['keep'],
                         dict(fixed=1,regressed=1,remaining=0,preserved=2,first_regression=2,signal='mixed'))
        self.assertNotIn('regressed_input',self.resume()['behavior_changes']['keep'])
        self.run_round('23')
        self.assertEqual(self.resume()['behavior_changes']['keep']['signal'],'regression')

    def test_broken_history_indices_do_not_redirect_repairs(self):
        self.setup_rounds()
        self.run_round('13')
        result = self.run_round('23')
        path = self.root / result['task_evidence']
        raw = path.read_bytes()
        for positions in ([False, 3], [2, 2], [3, 2], [2, 129], ['2', 3]):
            data = json.loads(raw)
            data['checks'][1]['comparison']['indices'] = positions
            path.write_text(json.dumps(data))
            with self.subTest(positions=positions), self.assertRaises(WorkflowError):
                self.resume()
        data = json.loads(raw)
        data['checks'][1]['comparison']['indices'] = [2, 4]
        path.write_text(json.dumps(data))
        view = self.resume()
        self.assertNotIn('behavior_changes', view)
        self.assertNotIn('repair_focus', view)

    def test_stale_unrelated_task_lock_cannot_enter_history(self):
        self.setup_rounds()
        self.run_round('12')
        unit = self.root / 'unit.py'
        original = unit.read_bytes()
        unit.write_text('pass # changed\n')
        self.source.write_text('34\n')
        with patch.object(evidence,'execute',side_effect=AssertionError('must not run')):
            with self.assertRaisesRegex(WorkflowError, 'sources or locks changed'):
                self.verify(selected=['keep'])
        self.assertNotIn('behavior_changes', self.resume())
        unit.write_bytes(original)
        fixed = self.run_round('1')
        self.assertEqual(fixed['behavior_changes']['keep']['signal'],'improved')

    def test_concurrent_failed_execution_is_not_erased_by_successful_comparison(self):
        from twc_lib import tasks
        self.setup_rounds()
        self.run_round('12')
        save = tasks.save_evidence

        def concurrent(root, ref, task, record):
            path = save(root, ref, task, record)
            data = json.loads((root / path).read_bytes())
            data['run_id'] = 'b' * 32
            data['status'] = 'failed'
            check = data['checks'][1]
            del check['preservation'], check['comparison']
            check.update(status='failed', exit_code=1, reason=None)
            (root / path).with_name('parallel.json').write_text(json.dumps(data))
            return path

        with patch.object(tasks,'save_evidence',side_effect=concurrent):
            result = self.run_round('fixed')
        self.assertNotIn('behavior_changes',result)
        self.assertNotIn('behavior_changes',self.resume())
        self.assertEqual(self.resume()['checks']['keep']['reason'],'evidence_order_unresolved')


class HistoryProjectionTests(unittest.TestCase):
    def rows(self, states):
        rows = {}
        parents = []
        for i, values in enumerate(states):
            receipt = dict(inputs_sha256='cases', baseline='stable', count=12,
                           snapshot=dict(current_sha256=str(i), historical_sha256='base'))
            rows[str(i)] = dict(preservation=receipt, output_sha256=str(values),
                                comparison=dict(parents=parents, indices=values))
            parents = [str(i)]
        return rows

    def history(self, nodes):
        key = str(len(nodes) - 1)
        return round_history.project({'keep':nodes}, {'keep':[key]})['keep'].get('repair_history')

    def test_persistent_differences_are_not_reopened(self):
        rows = self.rows([[1, 2], [1], [1, 6]])
        self.assertEqual(self.history(rows), dict(rounds=3, reopened=0, reopened_indices=[],
                                                 keep_passing=1, keep_passing_indices=[2]))
        rows = self.rows([[1], [1, 2], [1, 2, 3]])
        self.assertIsNone(self.history(rows))

    def test_preview_discloses_nonadjacent_repaired_examples(self):
        spec = dict(inputs=['core'], variants=['ABCDE{input}'], shrink='edges')
        checks = {'keep':dict(preserve=spec)}
        plan = dict(checks=checks)
        preservation.preview(plan, 0)
        self.assertIn('previously repaired inputs', plan['preservation_protocol']['disclosure'])
        rows = self.rows([[2], [], [6]])
        changes = dict(keep=dict(repair_history=self.history(rows)))
        preservation.show_regressions(checks, changes)
        self.assertEqual(changes['keep']['keep_passing_inputs'], ['ABCDEcore'])
        self.assertNotIn('reopened_inputs', changes['keep'])

    def test_prioritize_flips_and_cap_examples_per_group(self):
        rows = self.rows([[1,2,3,4,5,6,7,8], [], [4,8], [], [1,2,3,4,8], [1,2,3,4]])
        self.assertEqual(self.history(rows), dict(rounds=6, reopened=4, reopened_indices=[4,1,2],
                                                 keep_passing=4, keep_passing_indices=[8,5,6]))

    def test_bounded_window_excludes_older_repairs_and_unstable_revisits(self):
        rows = self.rows([[1], [], [2], [2], [2], [], [1]])
        self.assertEqual(self.history(rows), dict(rounds=6, reopened=0, reopened_indices=[],
                                                 keep_passing=1, keep_passing_indices=[2]))
        rows['3']['preservation']['snapshot']['current_sha256'] = '6'
        self.assertIsNone(self.history(rows))

    def test_no_guess_across_changed_baseline_or_parallel_predecessors(self):
        rows = self.rows([[1], [2], [1]])
        self.assertEqual(self.history(rows)['reopened'], 1)
        rows['0']['preservation']['baseline'] = 'drifted'
        self.assertIsNone(self.history(rows))
        rows['0']['preservation']['baseline'] = 'stable'
        rows['1']['comparison']['parents'] = ['0', 'sibling']
        self.assertIsNone(self.history(rows))

    def test_only_printable_short_inputs_of_opted_in_scans_can_be_displayed(self):
        spec = dict(inputs=['a', 'b\nc', 'z'*129], variants=['!{input}'], shrink='edges')
        delta = dict(repair_history=dict(reopened_indices=[1, 3, 5], keep_passing_indices=[2, 4, 6]))
        preservation.show_regressions({'keep':dict(preserve=spec)}, {'keep':delta})
        self.assertEqual(delta['reopened_inputs'], ['a'])
        self.assertEqual(delta['keep_passing_inputs'], ['!a'])
