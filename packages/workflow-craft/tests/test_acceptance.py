"""The optional second check is derived from policy and task locks, not from a handoff claim."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/workflow-craft/scripts'))
from twc_lib import acceptance, tasks


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.checks = {
            'public': dict(argv=['python3', '-I', '-B', './tests/public.py']),
            'boundary': dict(layer='eval', cwd='tests', argv=['/usr/bin/python3.12', './boundary.py']),
        }
        self.task = dict(contract=dict(locked_paths=['tests']),
                         locked=[dict(path='tests/public.py', sha256='a' * 64),
                                 dict(path='tests/boundary.py', sha256='b' * 64)],
                         acceptance=[dict(id='A', checks=['public', 'boundary'])])

    def report(self, status='passed', stale=()):
        states = dict(public=dict(status='passed'), boundary=dict(status=status))
        criteria = tasks.acceptance_states(self.task, states)
        return acceptance.coverage(dict(checks=self.checks), self.task, criteria, stale)

    def test_current_pair_and_current_evidence_are_both_needed(self):
        self.assertEqual(self.report(), dict(pairs={'A': dict(primary=['public'], evaluation=['boundary'])},
                                             manual=[], gaps={}))
        for state in ('stale', 'missing', 'not_run', 'failed', 'incomplete'):
            self.assertEqual(self.report(state)['gaps'], {'evidence_not_current': ['A']})
        self.assertEqual(self.report(stale=['tests/boundary.py'])['gaps'], {'stale_lock': ['A']})
        self.task['locked'].pop()
        self.assertEqual(self.report()['gaps'], {'unlocked_script': ['A']})

    def test_same_path_or_renamed_copy_cannot_count_twice(self):
        script = self.checks['boundary']
        script['argv'] = ['python.exe', '-B', '--', 'public.py', 'alternate-mode']
        self.assertEqual(self.report()['gaps'], {'same_script': ['A']})
        script['argv'] = ['python', 'boundary.py']
        self.task['locked'][1]['sha256'] = 'a' * 64
        self.assertEqual(self.report()['gaps'], {'same_script': ['A']})

    def test_empty_or_undeclared_input_is_not_an_independent_script(self):
        self.task['locked'][1]['sha256'] = acceptance.EMPTY_SCRIPT
        self.assertEqual(self.report()['gaps'], {'empty_script': ['A']})
        self.task['contract']['locked_paths'] = []
        self.assertEqual(self.report()['gaps'], {'unlocked_script': ['A']})

    def test_unmapped_or_unknown_checks_cannot_borrow_from_another_criterion(self):
        self.task['acceptance'].extend([dict(id='B', checks=['public']), dict(id='C', checks=['boundary']),
                                        dict(id='D', checks=['removed']), dict(id='E', checks=[])])
        report = self.report()
        self.assertEqual(list(report['pairs']), ['A'])
        self.assertEqual(report['manual'], ['E'])
        self.assertEqual(report['gaps'], {'missing_eval': ['B'], 'missing_primary': ['C'], 'unknown_check': ['D']})

    def test_flags_arbitrary_commands_and_escaping_paths_are_not_inputs(self):
        for argv in (['python', '-c', 'secret.py'], ['python3', '-m', 'test', 'boundary.py'],
                     ['sh', 'boundary.py'], ['node', '-e', 'boundary.mjs'], ['node', '--version', 'boundary.js'],
                     ['python', '../tests/boundary.py'], ['python', '/tmp/boundary.py'],
                     ['python', r'C:\x.py'], ['echo', 'boundary.py'], ['python', '-I']):
            self.checks['boundary']['argv'] = argv
            with self.subTest(argv=argv):
                self.assertEqual(self.report()['gaps'], {'unsupported_runner': ['A']})
                self.assertNotIn('secret', str(self.report()))
        self.assertEqual(acceptance._script(dict(argv=[r'C:\node\node.exe', './check.mjs'])), 'check.mjs')
