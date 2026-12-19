"""The optional historical replay fails closed without a full Git history."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_resumption as replay


class ResumptionTests(unittest.TestCase):
    def test_missing_history_is_an_error_not_a_pass(self):
        output = io.StringIO()
        with patch.object(replay, 'run', side_effect=RuntimeError('source_mismatch')):
            with contextlib.redirect_stdout(output):
                self.assertEqual(replay.main(), 1)
        self.assertEqual(json.loads(output.getvalue()),
                         {'status': 'error', 'error': 'RuntimeError', 'stage': 'source_mismatch'})

    def test_result_is_emitted_without_extra_output(self):
        result = {'status': 'passed', 'interruptions': 2, 'false_acceptances': 0}
        output = io.StringIO()
        with patch.object(replay, 'run', return_value=result):
            with contextlib.redirect_stdout(output):
                self.assertEqual(replay.main(), 0)
        self.assertEqual(json.loads(output.getvalue()), result)
