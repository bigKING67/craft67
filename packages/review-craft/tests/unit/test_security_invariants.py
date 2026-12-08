from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from review_craft.contract_core import ContractError, safe_relative
from review_craft.contracts import validate_run
from review_craft.jsonio import read_json, write_json
from review_craft.review_validation import _validate_coverage
from review_craft.score_validation import validate_scorecard

from tests.support import create_run, make_target, populate_valid_run


class SecurityInvariantTests(unittest.TestCase):
    def test_safe_relative_rejects_traversal_absolute_backslash_nul_and_colon(self) -> None:
        for bad in (
            "",
            "   ",
            "../secret.txt",
            "a/../b.py",
            "/etc/passwd",
            "a\\b.py",
            "a\x00b.py",
            "C:foo.py",
        ):
            with self.subTest(bad=bad):
                self.assertFalse(safe_relative(bad))
        self.assertTrue(safe_relative("src/app.py"))

    def test_manifest_config_fingerprint_tampering_fails_validation(self) -> None:
        temporary, target = make_target(commit=True)
        self.addCleanup(temporary.cleanup)
        with tempfile.TemporaryDirectory() as out_td:
            run_dir = create_run(target, Path(out_td))
            populate_valid_run(run_dir)

            manifest_path = run_dir / "review-manifest.json"
            manifest = read_json(manifest_path)
            manifest["configFingerprint"] = "0" * 64
            write_json(manifest_path, manifest)

            with self.assertRaises(ContractError) as caught:
                validate_run(run_dir, final=True)
            self.assertTrue(
                any("configFingerprint" in err for err in caught.exception.errors),
                caught.exception.errors,
            )

    def test_unresolved_p0_or_p1_finding_blocks_final_scorecard(self) -> None:
        temporary, target = make_target(commit=True)
        self.addCleanup(temporary.cleanup)
        with tempfile.TemporaryDirectory() as out_td:
            run_dir = create_run(target, Path(out_td))
            populate_valid_run(run_dir)

            scorecard = read_json(run_dir / "scorecard.json")
            coverage = read_json(run_dir / "coverage.json")
            errors: list[str] = []
            findings = {
                "F-P0-001": {
                    "id": "F-P0-001",
                    "priority": "P0",
                    "validationStatus": "LIKELY",
                }
            }
            validate_scorecard(
                scorecard,
                findings,
                [],
                coverage,
                [],
                errors,
                schema_version=scorecard["schemaVersion"],
                final=True,
            )
            self.assertTrue(
                any("unresolved P0/P1 finding prevents final status" in err for err in errors),
                errors,
            )

    def test_mutated_command_receipt_cannot_grant_e2_evidence(self) -> None:
        temporary, target = make_target(commit=True)
        self.addCleanup(temporary.cleanup)
        with tempfile.TemporaryDirectory() as out_td:
            run_dir = create_run(target, Path(out_td))
            populate_valid_run(run_dir)

            scorecard = read_json(run_dir / "scorecard.json")
            scorecard["evidenceLevel"] = "E2"
            coverage = read_json(run_dir / "coverage.json")
            mutated_receipt = {
                "id": "0" * 16,
                "sequence": 0,
                "name": "test",
                "exitCode": 0,
                "timedOut": False,
                "repositoryMutationDetected": True,
            }
            errors: list[str] = []
            validate_scorecard(
                scorecard,
                {},
                [],
                coverage,
                [mutated_receipt],
                errors,
                schema_version=scorecard["schemaVersion"],
                final=True,
            )
            self.assertTrue(
                any("E2+ requires a successful canonical command receipt" in err for err in errors),
                errors,
            )

    def test_scorecard_deduction_arithmetic_mismatch_is_rejected(self) -> None:
        temporary, target = make_target(commit=True)
        self.addCleanup(temporary.cleanup)
        with tempfile.TemporaryDirectory() as out_td:
            run_dir = create_run(target, Path(out_td))
            populate_valid_run(run_dir)

            scorecard = read_json(run_dir / "scorecard.json")
            coverage = read_json(run_dir / "coverage.json")
            # Subtract 2 from awarded without adding a matching deduction.
            scorecard["dimensions"][0]["awarded"] -= 2
            scorecard["total"] -= 2
            errors: list[str] = []
            validate_scorecard(
                scorecard,
                {},
                [],
                coverage,
                [],
                errors,
                schema_version=scorecard["schemaVersion"],
                final=True,
            )
            self.assertTrue(
                any("deductions" in err and "do not equal" in err for err in errors),
                errors,
            )

    def test_pending_coverage_disposition_is_rejected_on_final_coverage_check(self) -> None:
        coverage = {
            "files": [
                {
                    "path": "app.py",
                    "disposition": "PENDING",
                    "reason": "awaiting review",
                    "evidenceRefs": [],
                }
            ],
            "summary": {"total": 1, "reviewed": 0, "deferred": 1},
        }
        errors: list[str] = []
        _validate_coverage(coverage, errors, final=True)
        self.assertTrue(
            any("unresolved disposition 'PENDING'" in err for err in errors),
            errors,
        )


if __name__ == "__main__":
    unittest.main()
