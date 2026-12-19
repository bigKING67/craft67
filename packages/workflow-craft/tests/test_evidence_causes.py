import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/workflow-craft/scripts'))
from twc_lib.failure_signals import evidence_causes


class EvidenceCausesTest(unittest.TestCase):
    def setUp(self):
        self.config = {'checks': {'unit': {'argv': ['test']}}}
        self.task = {'contract_sha256': 'contract', 'revision': 2}
        self.code = {'tree_sha256': 'tree', 'base': 'base', 'fingerprint_complete': True}
        self.row = dict(kind='VerificationRecord', schema_version=2, task_ref='ref',
                        contract_sha256='contract', task_revision=2, policy_sha256='policy',
                        toolchain='runtime', code=self.code.copy(), drift=[],
                        checks=[{'check': 'unit', 'status': 'passed', 'argv': ['test']}])

    def call(self, rows=(), heads=None, status='stale', reason=None):
        return evidence_causes(self.config, 'ref', self.task, rows, self.code, 'policy', 'runtime',
                               heads or {}, {'unit': {'status': status, 'reason': reason}})

    def test_stale_differences_and_missing_fingerprint(self):
        row = dict(self.row, task_revision=1, contract_sha256='old', policy_sha256='old', toolchain='old',
                   code={'tree_sha256': 'old', 'base': 'old', 'fingerprint_complete': True})
        self.assertEqual(self.call([('secret', row)])['unit'], sorted(['task_revision_changed',
            'task_contract_changed', 'policy_changed', 'toolchain_changed', 'code_content_changed', 'base_changed']))
        row['code']['fingerprint_complete'] = False
        causes = self.call([('secret', row)])['unit']
        self.assertIn('fingerprint_missing', causes)
        self.assertNotIn('code_content_changed', causes)

    def test_multiple_history_intersection_and_current_exclusion(self):
        a = dict(self.row, policy_sha256='old', toolchain='old')
        b = dict(self.row, policy_sha256='old', task_revision=1)
        self.assertEqual(self.call([('a', a), ('b', b), ('current', self.row)]), {'unit': ['policy_changed']})
        b['policy_sha256'] = 'policy'
        self.assertEqual(self.call([('a', a), ('b', b)]), {'unit': ['multiple_stale_histories']})

    def test_current_consensus_and_failed(self):
        check = {'check': 'unit', 'status': 'passed', 'argv': ['other']}
        head = ('private', dict(self.row, drift=['private']), check)
        heads = {'unit': {'a': head}}
        self.assertEqual(self.call(heads=heads, status='incomplete', reason='evidence_order_unresolved'),
                         {'unit': ['command_changed', 'evidence_order_unresolved', 'input_drift']})
        self.assertEqual(self.call(heads=heads, status='failed'), {})
        heads['unit']['b'] = ('private2', self.row, self.row['checks'][0])
        self.assertEqual(self.call(heads=heads, status='incomplete'), {})


if __name__ == '__main__':
    unittest.main()
