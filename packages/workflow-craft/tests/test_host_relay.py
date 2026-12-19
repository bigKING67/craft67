"""Offline cross-host relay regression and evaluator failure reporting."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_host_relay


class HostRelayTests(unittest.TestCase):
    def test_cross_host_evidence_and_drifted_pin_rejection(self):
        report = eval_host_relay.evaluate()
        self.assertEqual((report['status'], report['hosts'], report['verdicts']), ('passed', 2, 12))
        for row in report['results']:
            self.assertTrue(row['selected_pin'])
            self.assertTrue(row['fresh_evidence'])
            self.assertTrue(row['stale_handoff_blocked'])
            self.assertTrue(row['tampered_pin_refused'])
        report['results'][0]['tampered_pin_refused'] = False
        failed = eval_host_relay.summarize(report['results'])
        self.assertEqual((failed['status'], failed['failed']), ('failed', 1))

    def test_error_path_does_not_expose_exception(self):
        with patch.object(eval_host_relay, 'evaluate', side_effect=RuntimeError('private synthetic detail')):
            with contextlib.redirect_stdout(io.StringIO()) as captured:
                self.assertEqual(eval_host_relay.main(), 1)
        output = captured.getvalue()
        self.assertEqual(json.loads(output)['status'], 'error')
        self.assertNotIn('private synthetic detail', output)
