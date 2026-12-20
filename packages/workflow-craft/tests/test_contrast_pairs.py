"""A paired example must come from two measured, distinguishable public inputs."""
import json
import unittest

import test_preservation
from test_tasks import TaskFixture
from twc_lib import edge_scan, preservation, records
from twc_lib.models import WorkflowError

SCRIPT = r'''import os, json
from pathlib import Path
values = json.loads(os.environ['WC_EXAMPLE_INPUTS'])
broken = Path('a.txt').read_text().strip() == 'broken'
for i, value in enumerate(values, 1):
    if i == 1 and not broken:
        print("private-distinct")
    elif i in (1, 2):
        print("private-common")
    else:
        print("private-other")
'''


class PairTests(TaskFixture):
    def setup_pairs(self):
        test_preservation.ComparisonTests.configure(self, SCRIPT, scan=True)
        self.source.write_text('broken\n')

    def test_nonadjacent_pair_survives_resume_without_exposing_adapter_outputs(self):
        self.setup_pairs()
        result = self.verify()
        self.assertEqual(result['status'], 'incomplete')
        path = self.root / result['task_evidence']
        row = json.loads(path.read_bytes())['checks'][1]
        self.assertEqual(row['contrast_pairs']['indices'], [[1, 2]])
        self.assertNotIn('ABCDEcore', path.read_text())
        self.assertNotIn('private-', path.read_text())
        view = self.resume()
        info = view['checks']['keep']['preservation']
        self.assertEqual(info['same_now_must_differ'], [dict(repair='core', keep='ABCDEcore')])
        self.assertNotIn('private-', json.dumps(view))
        self.assertNotIn('same_now_must_differ', json.dumps(result))
        self.assertFalse(edge_scan.pairs_bound(dict(contrast_pairs=row['contrast_pairs'], preservation={}), []))
        self.assertEqual(list(test_preservation.ComparisonTests.pending(self)['checks']), ['keep'])
        self.source.write_text('fixed\n')
        self.assertNotIn('same_now_must_differ', json.dumps(self.resume()))
        self.assertEqual(self.verify()['status'], 'passed')
        self.assertNotIn('same_now_must_differ', json.dumps(self.resume()))

    def test_corruption_or_competing_pairs_cannot_direct_repairs(self):
        self.setup_pairs()
        run = self.verify()
        data = json.loads((self.root / run['task_evidence']).read_bytes())
        row = data['checks'][1]
        scan = row['preservation']['edge_scan']
        self.assertIn('contrast_pairs', row)
        original = dict(row['contrast_pairs'])
        row['contrast_pairs']['indices'] = [[1, 3]]
        with self.assertRaises(WorkflowError):
            records.validate(data, data['task_ref'], 'VerificationRecord')
        row['contrast_pairs'] = original
        other = dict(row)
        del other['contrast_pairs']
        heads = {'keep': {str(i): (None, {}, x) for i, x in enumerate([row, other])}}
        state = dict(preservation=dict(shortest_difference=1))
        config = dict(checks={'keep':dict(preserve=dict(inputs=['core'], variants=['ABCDE{input}'], shrink='edges'))})
        preservation.show_examples(config, {'keep':state}, heads)
        self.assertNotIn('same_now_must_differ', state['preservation'])
        self.assertNotIn('contrast_pairs', scan)
        records.validate(data, data['task_ref'], 'VerificationRecord', portable=True)
        del row['preservation']
        with self.assertRaises(WorkflowError):
            records.validate(data, data['task_ref'], 'VerificationRecord')

    def test_plain_preserve_never_offers_to_expose_inputs(self):
        test_preservation.ComparisonTests.configure(self, SCRIPT)
        self.source.write_text('broken\n')
        protocol = test_preservation.ComparisonTests.pending(self)['preservation_protocol']
        self.assertNotIn('disclosure', protocol)
        result = self.verify()
        self.assertEqual(result['checks'][1]['reason'], 'preservation_changed')
        self.assertNotIn('edge_scan', result['checks'][1]['preservation'])
        self.assertNotIn('same_now_must_differ', json.dumps(self.resume()))

    def test_preview_explains_disclosure_without_increasing_execution_budget(self):
        self.setup_pairs()
        plan = test_preservation.ComparisonTests.pending(self)
        protocol = plan['preservation_protocol']
        self.assertEqual(protocol['max_invocations'], 3)
        self.assertIn('equal now but different historically', protocol['disclosure'])
        self.assertNotIn('ABCDEcore', protocol['disclosure'])


class ContrastTests(unittest.TestCase):
    def test_only_changed_and_passing_inputs_with_equal_current_outputs(self):
        values = ['next', 'ok next', 'next!', 'next?', 'unrelated', 'next day']
        self.assertEqual(edge_scan.contrasts(values, [1, 4], ['x', 'x', 'y', 'x', 'x', 'z']), [[1, 2]])
        self.assertEqual(edge_scan.contrasts(values, [], ['x'] * 6), [])
        self.assertEqual(edge_scan.contrasts(['a', 'ba'], [2], ['x', 'x']), [[2, 1]])

    def test_two_edges_and_multiple_failures_bounded_in_input_order(self):
        values = ['甲', '左甲', '甲右', '再左甲', '乙', '左乙', '乙右', '丙', '丙右']
        self.assertEqual(edge_scan.contrasts(values, [1, 5, 8], ['s']*9), [[1, 2], [1, 3], [5, 6]])

    def test_both_inputs_must_be_public_and_edge_related(self):
        for bad in ('x\n', 'y'*129):
            for args in ([bad, bad + '!'], ['x', 'x'+bad], [bad+'x', 'x']):
                self.assertFalse(edge_scan.contrasts(args, [1], ['s', 's']))
        self.assertEqual(edge_scan.contrasts(['key', 'akeyb'], [1], ['s', 's']), [])

    def test_pair_indices_and_binding_are_validated_even_with_updated_checksum(self):
        values = ['x', 'y', 'ax', 'xb', 'xxb', 'zx']
        row = dict(output_sha256='candidate')
        receipt = dict(inputs_sha256='cases', snapshot={}, baseline=dict(output_sha256='base'),
                       changed=1, count=6, first_difference=1)
        edge_scan.record(row, receipt, values, [1], ['s']*6, ['t']+['s']*5)
        scan = receipt['edge_scan']
        row['preservation'] = receipt
        link = row['contrast_pairs']
        self.assertEqual(link['indices'], [[1, 3], [1, 4]])
        self.assertTrue(edge_scan.valid_pairs(link, scan, 6))
        spec = dict(shrink='edges')
        self.assertTrue(edge_scan.bound(spec, receipt, values))
        for bad in (None, [], 'x', [True], [[1]], [[1, False]], [[True, 3]], [[1, 1]], [[1, 7]],
                    [[0, 3]], [[2, 4]], [[1, 3], [1, 3]], [[1, 4], [1, 3]], [[1, 2], [1, 3], [1, 4], [1, 5]]):
            with self.subTest(bad=bad):
                link.update(indices=bad, sha256=edge_scan._pair_checksum(scan, bad))
                self.assertFalse(edge_scan.valid_pairs(link, scan, 6))
        for pairs in ([[1, 2]], [[1, 3], [1, 6]]):
            link.update(indices=pairs, sha256=edge_scan._pair_checksum(scan, pairs))
            self.assertFalse(edge_scan.pairs_bound(row, values))
        link['indices'] = [[1, 3]]
        scan['relations']['longer_match'] = 'historical'
        self.assertFalse(edge_scan.pairs_bound(row, values))
        scan['relations']['longer_match'] = 'candidate'
        del row['contrast_pairs']
        from twc_lib.models import canonical, digest
        scan['sha256'] = digest(canonical(['cases', {}, 'candidate', 'base', [1], 1, scan['relations']]))
        self.assertTrue(edge_scan.valid(row, receipt))  # Historical receipt.
        self.assertTrue(edge_scan.bound(spec, receipt, values))
