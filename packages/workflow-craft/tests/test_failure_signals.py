"""Repeated failures require a unique, current, explicitly ordered evidence chain."""
import copy
import unittest
from unittest.mock import patch

from test_tasks import tasks
from twc_lib import failure_signals, records
from twc_lib.models import WorkflowError, canonical, digest


class FailureSignalsTests(unittest.TestCase):
    def setUp(self):
        self.config = {'checks': {'unit': {'argv': ['test'], 'cwd': '.'}}}
        self.command = records.command_hash(['test'], '.')
        self.rows = []

    def add(self, **overrides):
        parents = [digest(canonical(self.rows[-1][1]))] if self.rows else []
        check = dict(check='unit', status='failed', exit_code=1, output_sha256='a' * 64,
                     output_bytes=8, command_sha256=self.command, supersedes=parents)
        check.update(overrides)
        row = dict(run_id=str(len(self.rows)), checks=[check], drift=[])
        self.rows.append((str(len(self.rows)), row))
        return row

    def signal(self, rows=None):
        with patch.object(tasks, 'same_context', side_effect=lambda row, *args: row.get('current', True)):
            graph = tasks._observation_graph(self.config, {}, {}, tasks._unique_runs(rows or self.rows), {}, 'p', {})
            return failure_signals.repeated_failures(self.config, graph, tasks._heads(graph))

    def test_unordered_chain_and_duplicate(self):
        for _ in range(3):
            self.add()
        rows = [self.rows[2], self.rows[0], self.rows[1], self.rows[1]]
        self.assertEqual(self.signal(rows), {'unit': dict(count=3, exit_code=1, reason='same_exit_and_output')})

    def test_changed_failure_and_empty_output(self):
        self.add()
        self.add(output_sha256='b' * 64)
        self.add()
        self.assertEqual(self.signal(), {})
        self.rows.clear()
        for _ in range(3):
            self.add(output_bytes=0)
        self.assertEqual(self.signal(), {})

    def test_concurrent_heads_and_drift(self):
        self.add()
        self.add()
        self.add(supersedes=[])
        self.assertEqual(self.signal(), {})
        self.rows.clear()
        self.add()
        self.add()['drift'] = ['code_changed']
        self.add()
        self.assertEqual(self.signal(), {})

    def test_missing_and_wrong_context_or_command(self):
        self.add()
        self.add()['current'] = False
        self.add()
        self.assertEqual(self.signal(), {})
        self.rows.clear()
        for _ in range(3):
            self.add(command_sha256='f' * 64)
        self.assertEqual(self.signal(), {})

    def test_prior_success_breaks_chain(self):
        self.add()
        self.add(status='passed', exit_code=0)
        self.add()
        self.add()
        self.assertEqual(self.signal(), {})

    def test_conflicting_copy_rejected(self):
        self.add()
        conflicting = copy.deepcopy(self.rows[0])
        conflicting[1]['checks'][0]['exit_code'] = 2
        with self.assertRaisesRegex(WorkflowError, 'Conflicting evidence'):
            self.signal(self.rows + [conflicting])


if __name__ == '__main__':
    unittest.main()
