"""Do not mistake three similar counterexamples for the full failure surface."""
import json
import sys
import unittest
from unittest.mock import patch

import test_round_history
from test_tasks import TaskFixture
from twc_lib import edge_scan, preservation, repair_progress


SCRIPT = r'''import json, os
from pathlib import Path
mode = Path('a.txt').read_text().strip()
failures = {"first": ["ab!", "c!"], "second": ["a!", "b!", "?a", "?c"]}
for text in json.loads(os.environ['WC_EXAMPLE_INPUTS']):
    print("private-change" if text in failures.get(mode, []) else "private-old")
'''


class PatternResumeTests(TaskFixture):
    def test_report_across_retries_uses_public_inputs_without_persisting_them(self):
        (self.root / 'adapter.py').write_text(SCRIPT)
        (self.root / 'unit.py').write_text('pass\n')
        cfg = self.root / '.workflow/config.toml'
        cfg.write_text(cfg.read_text().split('[checks.')[0] + f"""
[checks.unit]
layer = "unit"
hermetic = true
argv = {json.dumps([sys.executable, '-I', '-B', 'unit.py'])}
input_paths = ["unit.py"]
[checks.keep]
layer = "eval"
hermetic = true
argv = {json.dumps([sys.executable, '-I', '-B', 'adapter.py'])}
input_paths = ["adapter.py", "a.txt"]
preserve = {{ commit = "{self.base}", paths = ["a.txt"], inputs = ["a", "b", "c", "ab"], variants = ["?{{input}}", "{{input}}!"], shrink = "edges" }}
""")
        self.git('add', '--', '.workflow/config.toml', 'adapter.py', 'unit.py')
        self.git('commit', '-qm', 'preserve')
        self.contract_file('contract.json', locked_paths=['unit.py', 'adapter.py'],
                           acceptance=[dict(checks=['unit', 'keep'], text='Check old behavior')])
        self.prepare()
        source = self.root / 'a.txt'
        source.write_text('first')
        self.verify()
        self.assertNotIn('edge_patterns', json.dumps(self.resume()))
        source.write_text('second')
        self.verify()
        result = self.verify()
        self.assertEqual(result['status'], 'incomplete')
        saved = (self.root / result['task_evidence']).read_text()
        self.assertNotIn('edge_patterns', saved)
        self.assertNotIn('private-', saved)
        card = self.resume()
        report, = card['repair_progress']
        self.assertEqual(report.get('edge_patterns'), [
            dict(check='keep', prefix_chars=0, suffix_chars=1, tested=4, changed=2,
                 fixed=2, regressed=2, repair='a!', keep='c!'),
            dict(check='keep', prefix_chars=1, suffix_chars=0, tested=4, changed=2,
                 fixed=0, regressed=2, repair='?a', keep='?b')])
        self.assertNotIn('private-', json.dumps(card))
        self.assertEqual(card['checks']['keep']['status'], 'incomplete')
        (self.root / 'unit.py').write_text('pass # changed')
        self.assertNotIn('repair_progress', self.resume())


class EdgePatternTests(unittest.TestCase):
    def patterns(self, spec, previous, current):
        values = preservation.expand(dict(preserve=spec))
        def positions(items):
            return {values.index(v) + 1 for v in items}
        return list(edge_scan.patterns(spec, values, positions(previous), positions(current)))

    def test_interior_two_sided_trims_are_deduplicated_and_count_unicode_codepoints(self):
        spec = dict(inputs=['a', 'b', 'c'], variants=['x🌱{input}。y', 'z🌱{input}。x'], shrink='edges')
        patterns = self.patterns(spec, ['🌱c。'], ['🌱a。', '🌱b。'])
        self.assertEqual(len(patterns), 1)
        pattern = patterns[0]
        self.assertEqual(pattern, dict(prefix_chars=1, suffix_chars=1, tested=3, changed=2,
                                       fixed=1, regressed=2, repair='🌱a。', keep='🌱c。'))

    def test_no_inference_from_unrelated_occurrences_or_singletons(self):
        spec = dict(inputs=['a', 'b', 'c'], variants=['x{input}', '{input}x'], shrink='edges')
        for current in (['a', 'b'], ['xa', 'bx'], ['xa'], ['xa', 'xb', 'xc'], []):
            self.assertEqual(self.patterns(spec, [], current), [])
        self.assertEqual(self.patterns(dict(spec, inputs=['a']), [], ['xa']), [])
        self.assertEqual(self.patterns(dict(inputs=['a', 'b', 'c'], variants=['x{input}']), [], ['xa', 'xb']), [])

    def test_prefer_new_regression_and_just_repaired_control(self):
        spec = dict(inputs=['a', 'b', 'c', 'd'], variants=['{input}!'], shrink='edges')
        pattern, = self.patterns(spec, ['a!', 'd!'], ['a!', 'c!'])
        self.assertEqual(pattern, dict(prefix_chars=0, suffix_chars=1, tested=4, changed=2,
                                       fixed=1, regressed=1, repair='c!', keep='d!'))
        trades = self.patterns(spec, ['b!'], ['a!'])
        self.assertEqual(len(trades), 1)
        trade = trades[0]
        self.assertEqual((trade['repair'], trade['keep']), ('a!', 'b!'))
        self.assertEqual(self.patterns(spec, ['a!', 'b!'], ['a!']), [])

    def test_any_ineligible_input_suppresses_the_whole_pattern(self):
        for other in ('a\nx', 'a' * 128):
            spec = dict(inputs=['a', 'b', other], variants=['{input}!'], shrink='edges')
            self.assertEqual(self.patterns(spec, [], ['a!', 'b!']), [])
            self.assertEqual(self.patterns(spec, [], ['a!', other+'!']), [])

    def test_preview_and_budget(self):
        plan = dict(checks={'x': dict(preserve=dict(inputs=['a', 'b', 'c'], variants=['{input}!'], shrink='edges'))})
        self.assertEqual(preservation.preview(plan, 0), 2)
        protocol = plan['preservation_protocol']
        self.assertIn('a differing and a passing input from distinct seeds', protocol['disclosure'])
        self.assertEqual(protocol['max_invocations'], 2)

    def setUp(self):
        spec = dict(inputs=list('abcd'), variants=['{input}' + x for x in '!?#*'], shrink='edges')
        self.check = dict(preserve=spec)
        values = preservation.expand(self.check)
        states = [['a!', 'b!', 'a?', 'c*'], ['a!', 'b!', 'a?', 'b?', 'a#', 'b#', 'a*', 'b*']]
        indices = [sorted(values.index(v)+1 for v in state) for state in states]
        rows = test_round_history.HistoryProjectionTests().rows(indices)
        for row in rows.values():
            row['output_bytes'] = 40
            row['preservation']['baseline'] = dict(output_sha256='base-output', output_bytes=40)
        self.rows = list(rows.values())

    def test_rank_by_new_losses_then_fixes_then_total_differences_and_limit_to_three(self):
        result, = repair_progress.summarize({'one': self.check}, {'one': self.rows})
        patterns = result.get('edge_patterns', [])
        self.assertEqual([p['repair'] for p in patterns], ['a*', 'a#', 'b?'])
        self.assertEqual([p['regressed'] for p in patterns], [2, 2, 1])
        self.assertEqual([p['fixed'] for p in patterns], [1, 0, 0])
        with patch.dict(self.rows[1]['comparison'], indices=sorted(self.rows[1]['comparison']['indices'] + [12])):
            result, = repair_progress.summarize({'one': self.check}, {'one': self.rows})
            self.assertEqual([p['repair'] for p in result['edge_patterns']], ['a*', 'a#', 'c!'])

    def test_ambiguous_or_incomplete_groups_cannot_direct_repairs(self):
        checks = {'one': self.check, 'two': self.check}
        self.assertEqual(repair_progress.summarize(checks, {'one': self.rows}), [])
        other = [self.rows[0], dict(self.rows[1], output_sha256='unstable')]
        self.assertEqual(repair_progress.summarize(checks, {'one': self.rows, 'two': other}), [])

    def test_repaired_controls_win_ties_before_the_three_pattern_cutoff(self):
        check = dict(preserve=dict(inputs=list('abc'), variants=[s+'{input}' for s in '1234'], shrink='edges'))
        values = preservation.expand(check)
        rows = self.rows
        for row, variants in zip(rows, (['1a', '2a', '3a', '4a'], ['1a', '1b', '2a', '2b', '3a', '3b', '4b']), strict=True):
            row['comparison']['indices'] = sorted(values.index(v) + 1 for v in variants)
        report, = repair_progress.summarize({'one': check}, {'one': rows})
        self.assertEqual([p['keep'] for p in report['edge_patterns']], ['4a', '1c', '2c'])
