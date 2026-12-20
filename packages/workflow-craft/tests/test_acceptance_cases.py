"""Negative controls must fail closed if the source anchor drifts."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from acceptance_cases import _replace_once, candidates, checkpoint_candidates
from eval_acceptance import MISSED, validate_checks
from eval_efficiency import grade


class AcceptanceCasesTests(unittest.TestCase):
    def test_only_the_expected_scored_failure_counts(self):
        public = dict(check='public', exit_code=0)
        boundary = dict(check='independent', exit_code=17, output_sha256=hashlib.sha256(b'8 14\n').hexdigest())
        validate_checks([public, boundary], True, 8, 14)
        for incorrect in ([public], [boundary, public], [public, boundary, boundary],
                          [dict(public, exit_code=17), boundary], [public, dict(boundary, exit_code=1)]):
            with self.assertRaisesRegex(RuntimeError, 'wrong_failure_mode'):
                validate_checks(incorrect, True, 8, 14)
        for output in (b'8 13\n', b'7 14\n', b'', b'RuntimeError\n'):
            with self.assertRaisesRegex(RuntimeError, 'score_mismatch'):
                validate_checks([public, dict(boundary, output_sha256=hashlib.sha256(output).hexdigest())], True, 8, 14)

    def test_compound_candidates_fail_for_the_exact_expected_reasons(self):
        case, variants = checkpoint_candidates()
        self.assertEqual(set(variants), set(MISSED))
        for label, source in variants.items():
            with self.subTest(label=label):
                changed = {path for path, content in source.items() if content != case['fixed'][path]}
                self.assertEqual(len(changed), 0 if label == 'fixed' else 2)
                result = grade(case, {path: blob.decode() for path, blob in source.items()})
                self.assertEqual(result, dict(public=True, accepted=label == 'fixed', missed=MISSED[label]))
        # Two candidates can get 10/14 by failing entirely different requirements.
        body = json.dumps(dict(passed=10, total=14, missed=MISSED['cursor_and_ties'])) + '\n'
        checks = [dict(check='public', exit_code=0),
                  dict(check='independent', exit_code=17, output_sha256=hashlib.sha256(body.encode()).hexdigest())]
        with self.assertRaisesRegex(RuntimeError, 'score_mismatch'):
            validate_checks(checks, True, 10, 14, missed=MISSED['ties_and_deletion'])

    def test_exactly_one_anchor_required(self):
        self.assertEqual(_replace_once(b'abc', b'b', b'x'), b'axc')
        for source in (b'abc', b'aba'):
            with self.assertRaises(ValueError):
                _replace_once(source, b'a' if source == b'aba' else b'z', b'x')

    def test_unknown_case_rejected(self):
        with self.assertRaises(ValueError):
            candidates('unknown', b'')

    def test_each_case_rejects_drift(self):
        for name in ('clip', 'headings', 'models', 'workspace'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                candidates(name, b'not a pinned source')
