"""An apparent repair may introduce more differences than it resolves."""
import json
import sys
import unittest
from unittest.mock import patch

import test_round_history
from test_tasks import TaskFixture
from twc_lib import repair_progress, round_history, tasks


ADAPTER = r'''import json, os
from pathlib import Path
state = Path('a.txt').read_text().strip()
for value in json.loads(os.environ['WC_EXAMPLE_INPUTS']):
    broken = (state == "first" and value == "core") or (state == "second" and value.startswith("private-"))
    print("private-common" if broken or value == "abcore" else "private-distinct")
'''


class ResumeProgressTests(TaskFixture):
    def configure(self):
        (self.root / 'adapter.py').write_text(ADAPTER)
        (self.root / 'unit.py').write_text('pass\n')
        cfg = self.root / '.workflow/config.toml'
        text = cfg.read_text().split('[checks.')[0] + f"""
[checks.unit]
layer = "unit"
hermetic = true
argv = {json.dumps([sys.executable, '-I', '-B', 'unit.py'])}
input_paths = ["unit.py"]
"""
        for name, spec in [('edge', 'inputs = ["core"], variants = ["ab{input}"], shrink = "edges"'),
                           ('wide', 'inputs = ["private-1", "core", "private-2"]'),
                           ('more', 'inputs = ["private-2", "bcore"]')]:
            text += f"""
[checks.{name}]
layer = "eval"
hermetic = true
argv = {json.dumps([sys.executable, '-I', '-B', 'adapter.py'])}
input_paths = ["adapter.py", "a.txt"]
preserve = {{ commit = "{self.base}", paths = ["a.txt"], {spec} }}
"""
        cfg.write_text(text)
        self.git('add', '--', '.workflow/config.toml', 'adapter.py', 'unit.py')
        self.git('commit', '-qm', 'checks')
        self.contract_file('contract.json', locked_paths=['unit.py', 'adapter.py'],
                           acceptance=[dict(checks=['unit', 'edge', 'wide', 'more'], text='Keep behavior')])
        self.prepare()

    def test_split_runs_rejoin_only_when_complete_and_do_not_affect_readiness(self):
        self.configure()
        source = self.root / 'a.txt'
        source.write_text('first')
        self.verify()
        self.verify(selected=('wide',))
        self.verify(selected=('more',))
        self.assertNotIn('repair_progress', self.resume())
        source.write_text('second')
        self.verify(selected=('unit', 'edge', 'wide'))
        self.assertNotIn('repair_progress', self.resume())
        last = self.verify(selected=('more',))
        self.assertEqual(last['status'], 'incomplete')
        self.assertNotIn('repair_progress', (self.root / last['task_evidence']).read_text())
        view = self.resume()
        expected = [dict(checks=['edge', 'more', 'wide'], inputs=5, before=1, after=2, fixed=1, regressed=2,
                         signal='fixes_outweighed', review_first=['wide', 'more'],
                         previous_pairs=dict(edge=dict(total=1, resolved=1, keep_lost=0)))]
        self.assertEqual(view.get('repair_progress'), expected)
        self.assertEqual(tasks._brief(view)['repair_progress'], expected)
        self.assertEqual(view['checks']['edge']['status'], 'passed')
        self.assertEqual(view['checks']['wide']['status'], 'incomplete')
        self.assertNotIn('private-', json.dumps(view))
        self.assertFalse(tasks._brief(view)['merge_authorized'])
        self.assertEqual(self.resume()['repair_progress'], expected)
        (self.root / 'unit.py').write_text('pass # changed')
        self.assertNotIn('repair_progress', self.resume())


class ProjectionTests(unittest.TestCase):
    def windows(self, states, snapshots=None):
        nodes = test_round_history.HistoryProjectionTests().rows(states)
        for row in nodes.values():
            row['output_bytes'] = 20
            row['preservation']['baseline'] = dict(output_sha256='original', output_bytes=20)
        if snapshots:
            for row, key in zip(nodes.values(), snapshots, strict=True):
                row['preservation']['snapshot']['current_sha256'] = key
        return round_history.analyze({'a': nodes}, {'a': [str(len(nodes) - 1)]})[1]

    def report(self, states, snapshots=None):
        result = repair_progress.summarize({'a': dict(preserve=dict(inputs=list('abcdef')))},
                                           self.windows(states, snapshots))
        return result[0] if result else {}

    def test_two_edits_without_fewer_differences_ignore_retries_and_stop_on_progress(self):
        key = 'non_decreasing_steps'
        states = [[1], [1, 2], [1, 2]]
        self.assertEqual(self.report(states).get(key), {'a': 2})
        self.assertNotIn(key, self.report(states, 'abb'))
        self.assertEqual(self.report(states + [[3, 4]], 'abbc').get(key), {'a': 2})
        self.assertNotIn(key, self.report(states + [[2]]))
        self.assertNotIn(key, self.report([[], [1], [2]]))
        self.assertEqual(self.report([[1]] * 9).get(key), {'a': 5})
        self.assertEqual(self.report(states, 'aba'), {})

    def test_offsets_and_net_improvement_still_identify_new_regressions(self):
        for start, signal in [([1], 'fixes_offset'), ([1, 3], 'fewer_with_regressions')]:
            report = self.report([start, [2]])
            self.assertEqual(report['signal'], signal)
            self.assertEqual(report['review_first'], ['a'])
            self.assertNotIn('previous_pairs', report)
        self.assertEqual(self.report([[1], []]), {})

    def test_pair_endpoints_must_both_match_and_shared_inputs_count_once(self):
        checks = {'a': dict(preserve=dict(inputs=list('abcdef')))}
        for after, resolved, lost in [([1], 0, 0), ([2], 1, 1), ([1, 2], 0, 1), ([], 2, 0)]:
            windows = self.windows([[1], after])
            windows['a'][0]['contrast_pairs'] = dict(indices=[[1, 2], [1, 3]])
            report, = repair_progress.summarize(checks, windows)
            self.assertEqual(report['previous_pairs']['a'], dict(total=2, resolved=resolved, keep_lost=lost))
            self.assertEqual(report['fixed'], int(1 not in after))
            self.assertEqual(report['after'], len(after))

    def setUp(self):
        self.checks = {k: dict(preserve=dict(inputs=list(v))) for k, v in [('b', 'ac'), ('a', 'ab')]}
        self.group = dict(a=self.windows([[2], [1]])['a'], b=self.windows([[], [1]])['a'])

        for row in self.group['b']:
            row['preservation']['inputs_sha256'] = 'different-batch'

    def test_identical_batches_cannot_disagree_even_when_positions_match(self):
        self.checks['b'] = self.checks['a']
        self.group['b'] = self.windows([[2], [1]])['a']
        report, = repair_progress.summarize(self.checks, self.group)
        self.assertEqual(report['inputs'], 2)
        for row in self.group['b']:
            for result in (row, row['preservation']['baseline']):
                with patch.dict(result, output_sha256='different-answer'):
                    self.assertEqual(repair_progress.summarize(self.checks, self.group), [])

    def test_overlaps_use_input_identity_and_order_checks_deterministically(self):
        result, = repair_progress.summarize(self.checks, self.group)
        self.assertEqual(result, dict(checks=['a', 'b'], inputs=3, before=1, after=1, fixed=1, regressed=1,
                                      signal='fixes_offset', review_first=['a', 'b']))
        self.assertEqual(repair_progress.summarize(self.checks, {'a': self.group['a']}), [])

    def test_each_snapshot_and_both_overlap_verdicts_must_agree(self):
        for position in (0, 1):
            row = self.group['b'][position]
            snap = row['preservation']['snapshot']
            for key in ('current_sha256', 'historical_sha256'):
                with patch.dict(snap, {key: 'unrelated'}):
                    self.assertEqual(repair_progress.summarize(self.checks, self.group), [])
            with patch.dict(row['comparison'], indices=[1] if position == 0 else []):
                self.assertEqual(repair_progress.summarize(self.checks, self.group), [])

    def test_distinct_execution_contexts_are_never_joined(self):
        for key, value in [('env', {'MODE': 'x'}), ('cwd', 'src'), ('argv', ['other']), ('input_paths', ['other'])]:
            with patch.dict(self.checks['b'], {key: value}):
                result, = repair_progress.summarize(self.checks, self.group)
                self.assertEqual(result['checks'], ['a'])
        for key, value in [('commit', 'other'), ('paths', ['other'])]:
            with patch.dict(self.checks['b']['preserve'], {key: value}):
                result, = repair_progress.summarize(self.checks, self.group)
                self.assertEqual(result['checks'], ['a'])
