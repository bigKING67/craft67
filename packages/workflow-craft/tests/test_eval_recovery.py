"""Verify recovery evaluation accounting and fail-closed behavior."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_recovery


class RecoveryEvalTests(unittest.TestCase):
    def test_summary_reports_blocked_and_failed_verdicts(self):
        cases = [dict(name='one', resume_bytes=123, compact_bytes=98, resume_pairs=1, verdicts=[
            dict(check='guard', passed=False, false_acceptance=True),
            dict(check='recovery', passed=True, false_acceptance=False),
        ])]
        result = eval_recovery.summarize(cases)
        self.assertEqual((result['status'], result['verdict_count'], result['failures']), ('failed', 2, 1))
        self.assertEqual((result['false_acceptances'], result['recovered'], result['resume_output_bytes']), (1, 0, 123))
        self.assertEqual((result['resume_pairs'], result['compact_output_bytes']), (1, 98))
        cases[0]['verdicts'][0]['passed'] = True
        inconsistent = eval_recovery.summarize(cases)
        self.assertEqual((inconsistent['status'], inconsistent['recovered']), ('failed', 0))
        for invalid in ([], [dict(name='empty', verdicts=[], resume_bytes=0, compact_bytes=0, resume_pairs=0)]):
            with self.assertRaises(RuntimeError):
                eval_recovery.summarize(invalid)

    def test_main_fails_on_evaluation_failure_and_exception(self):
        for result in (dict(status='failed'), RuntimeError('controlled error')):
            with self.subTest(result=result), contextlib.redirect_stdout(io.StringIO()) as out:
                with patch.object(eval_recovery, 'evaluate', side_effect=result if isinstance(result, Exception) else None,
                                  return_value=result):
                    self.assertEqual(eval_recovery.main(), 1)
                self.assertIn(json.loads(out.getvalue())['status'], ('failed', 'error'))
