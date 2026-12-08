from __future__ import annotations

import copy
import random
import tempfile
import unittest
from pathlib import Path
from typing import Any

from review_craft.constants import ARTIFACT_PATHS, SCHEMA_VERSION, SCORE_DIMENSIONS
from review_craft.contract_core import ContractError
from review_craft.contracts import validate_run
from review_craft.jsonio import read_json, write_json
from review_craft.review_validation import _validate_coverage, _validate_decisions
from review_craft.score_validation import validate_scorecard

from tests.support import create_run, make_target, populate_valid_run


def _make_clean_scorecard(rng: random.Random, coverage: dict[str, Any]) -> dict[str, Any]:
    dimensions = []
    total = 0
    for identifier, label, maximum in SCORE_DIMENSIONS:
        deduct = rng.randint(1, min(3, maximum))
        awarded = maximum - deduct
        total += awarded
        deductions = (
            [{"points": deduct, "reason": "verified deduction", "evidenceRefs": ["F-001"]}]
            if deduct
            else []
        )
        dimensions.append(
            {
                "id": identifier,
                "label": label,
                "maximum": maximum,
                "awarded": awarded,
                "deductions": deductions,
            }
        )
    summary = coverage["summary"]
    file_total = summary["total"]
    reviewed_pct = round(summary["reviewed"] / file_total * 100.0, 2)
    accounted_pct = round((summary["reviewed"] + summary["deferred"]) / file_total * 100.0, 2)
    return {
        "documentType": "review-craft.scorecard",
        "schemaVersion": SCHEMA_VERSION,
        "status": "final",
        "evidenceLevel": "E1",
        "confidence": "HIGH",
        "coveragePercent": accounted_pct,
        "accountedPercent": accounted_pct,
        "reviewedPercent": reviewed_pct,
        "unresolvedCandidates": 0,
        "total": total,
        "dimensions": dimensions,
    }


def _make_clean_coverage(rng: random.Random) -> dict[str, Any]:
    count = rng.randint(1, 5)
    files = [
        {
            "path": f"src/mod_{idx}.py",
            "disposition": "REVIEWED",
            "reason": "verified disposition",
            "evidenceRefs": [f"source:src/mod_{idx}.py"],
        }
        for idx in range(count)
    ]
    return {
        "files": files,
        "summary": {"total": count, "reviewed": count, "deferred": 0},
    }


def _make_clean_decisions(
    findings: dict[str, dict[str, Any]], rng: random.Random
) -> dict[str, Any]:
    finding_ids = sorted(findings)
    kind = rng.choice(["CLEAN_UP", "DELETE", "REWRITE"]) if finding_ids else "KEEP"
    destructive = kind in {"DELETE", "REWRITE"}
    row: dict[str, Any] = {
        "id": "DEC-001",
        "subject": "fixture subject",
        "findingRefs": finding_ids,
        "decision": kind,
        "rationale": "evidence-backed rationale",
        "alternatives": ["keep as-is"] if destructive else [],
        "migration": "stepwise migration plan" if destructive else "",
        "compatibilityRisks": ["caller compatibility checked"] if destructive else [],
        "rollback": "revert single commit" if destructive else "",
        "verification": ["run unit suite"],
    }
    return {"decisions": [row]}


def _inject_contract_fault(
    rng: random.Random,
    scorecard: dict[str, Any],
    findings: dict[str, dict[str, Any]],
    coverage: dict[str, Any],
    receipts: list[dict[str, Any]],
    decisions_doc: dict[str, Any],
) -> str:
    fault = rng.choice([
        "score_deduction_mismatch",
        "unresolved_p0",
        "e2_mutated_receipt",
        "e2_nonzero_receipt",
        "pending_coverage",
        "deferred_coverage_final",
        "delete_without_rollback",
    ])
    if fault == "score_deduction_mismatch":
        dim = scorecard["dimensions"][0]
        if dim["awarded"] > 0:
            dim["awarded"] -= 1
            scorecard["total"] -= 1
        else:
            dim["awarded"] += 1
            scorecard["total"] += 1
    elif fault == "unresolved_p0":
        findings["F-P0-999"] = {
            "id": "F-P0-999",
            "priority": rng.choice(["P0", "P1"]),
            "validationStatus": "LIKELY",
            "decisionId": "DEC-001",
        }
        decisions_doc["decisions"][0]["findingRefs"].append("F-P0-999")
    elif fault == "e2_mutated_receipt":
        scorecard["evidenceLevel"] = "E2"
        receipts[:] = [
            {
                "id": "0" * 16,
                "sequence": 0,
                "name": "test",
                "exitCode": 0,
                "timedOut": False,
                "repositoryMutationDetected": True,
            }
        ]
    elif fault == "e2_nonzero_receipt":
        scorecard["evidenceLevel"] = "E2"
        receipts[:] = [
            {
                "id": "1" * 16,
                "sequence": 0,
                "name": "test",
                "exitCode": 1,
                "timedOut": False,
                "repositoryMutationDetected": False,
            }
        ]
    elif fault == "pending_coverage":
        coverage["files"][0]["disposition"] = "PENDING"
        coverage["summary"]["reviewed"] = max(0, coverage["summary"]["reviewed"] - 1)
    elif fault == "deferred_coverage_final":
        coverage["files"][0]["disposition"] = "DEFERRED"
        coverage["summary"]["reviewed"] = max(0, coverage["summary"]["reviewed"] - 1)
        coverage["summary"]["deferred"] += 1
    else:
        row = decisions_doc["decisions"][0]
        row["decision"] = rng.choice(["DELETE", "REWRITE"])
        row["rollback"] = ""
        row["migration"] = "migration exists"
        row["alternatives"] = ["alt"]
        row["compatibilityRisks"] = ["risk"]
    return fault


def _tamper_on_disk_run(rng: random.Random, target: Path, run_dir: Path, external: Path) -> str:
    kind = rng.choice([
        "source_drift",
        "config_fingerprint_tamper",
        "artifact_symlink_swap",
        "coverage_pending_final",
        "scorecard_total_mismatch",
        "delete_without_rollback",
    ])
    if kind == "source_drift":
        (target / "app.py").write_text("def answer():\n    return 42\n", encoding="utf-8")
    elif kind == "config_fingerprint_tamper":
        manifest_path = run_dir / "review-manifest.json"
        manifest = read_json(manifest_path)
        manifest["configFingerprint"] = "0" * 64
        write_json(manifest_path, manifest)
    elif kind == "artifact_symlink_swap":
        scorecard_path = run_dir / ARTIFACT_PATHS["scorecard"]
        outside = external / "outside-scorecard.json"
        outside.write_bytes(scorecard_path.read_bytes())
        scorecard_path.unlink()
        scorecard_path.symlink_to(outside)
    elif kind == "coverage_pending_final":
        cov_path = run_dir / ARTIFACT_PATHS["coverage"]
        cov = read_json(cov_path)
        cov["files"][0]["disposition"] = "PENDING"
        cov["summary"]["reviewed"] = 0
        cov["summary"]["deferred"] = 0
        write_json(cov_path, cov)
    elif kind == "scorecard_total_mismatch":
        sc_path = run_dir / ARTIFACT_PATHS["scorecard"]
        sc = read_json(sc_path)
        sc["total"] -= 1
        write_json(sc_path, sc)
    else:
        dec_path = run_dir / ARTIFACT_PATHS["decisions"]
        dec = read_json(dec_path)
        dec["decisions"][0]["decision"] = "DELETE"
        dec["decisions"][0]["rollback"] = ""
        write_json(dec_path, dec)
    return kind


class ReviewCraftDSTTests(unittest.TestCase):
    def test_l4_dst_100_seed_scorecard_coverage_and_decision_oracle(self) -> None:
        for seed in range(1, 101):
            rng = random.Random(seed * 65537)
            for step in range(10):
                coverage = _make_clean_coverage(rng)
                scorecard = _make_clean_scorecard(rng, coverage)
                findings: dict[str, dict[str, Any]] = {
                    "F-001": {
                        "id": "F-001",
                        "priority": "P2",
                        "validationStatus": "CONFIRMED",
                        "decisionId": "DEC-001",
                    }
                }
                decisions_doc = _make_clean_decisions(findings, rng)
                receipts: list[dict[str, Any]] = []
                if rng.random() < 0.4:
                    scorecard["evidenceLevel"] = "E2"
                    receipts.append(
                        {
                            "id": "a" * 16,
                            "sequence": 0,
                            "name": "pytest",
                            "exitCode": 0,
                            "timedOut": False,
                            "repositoryMutationDetected": False,
                        }
                    )

                clean_errors: list[str] = []
                _validate_coverage(coverage, clean_errors, final=True)
                _validate_decisions(decisions_doc, findings, clean_errors)
                validate_scorecard(
                    scorecard,
                    findings,
                    list(decisions_doc["decisions"]),
                    coverage,
                    receipts,
                    clean_errors,
                    schema_version=SCHEMA_VERSION,
                    final=True,
                )
                self.assertEqual(clean_errors, [], f"seed={seed} step={step} clean failed")

                mut_sc = copy.deepcopy(scorecard)
                mut_findings = copy.deepcopy(findings)
                mut_cov = copy.deepcopy(coverage)
                mut_receipts = copy.deepcopy(receipts)
                mut_dec = copy.deepcopy(decisions_doc)
                fault = _inject_contract_fault(
                    rng, mut_sc, mut_findings, mut_cov, mut_receipts, mut_dec
                )
                fault_errors: list[str] = []
                _validate_coverage(mut_cov, fault_errors, final=True)
                _validate_decisions(mut_dec, mut_findings, fault_errors)
                validate_scorecard(
                    mut_sc,
                    mut_findings,
                    list(mut_dec["decisions"]),
                    mut_cov,
                    mut_receipts,
                    fault_errors,
                    schema_version=SCHEMA_VERSION,
                    final=True,
                )
                self.assertTrue(
                    fault_errors,
                    f"seed={seed} step={step}: fault {fault} must fail validation",
                )

    def test_l4_dst_seeded_on_disk_run_validation_and_tamper_detection(self) -> None:
        for seed in range(1, 21):
            rng = random.Random(seed * 104729)
            temporary, target = make_target(commit=True)
            try:
                with tempfile.TemporaryDirectory() as out_td:
                    out_root = Path(out_td)
                    run_dir = create_run(target, out_root)
                    populate_valid_run(run_dir)
                    validate_run(run_dir, final=True)

                    tamper_kind = _tamper_on_disk_run(rng, target, run_dir, out_root)
                    with self.assertRaises(
                        ContractError,
                        msg=f"seed={seed}: tamper {tamper_kind} must raise ContractError",
                    ):
                        validate_run(run_dir, final=True)
            finally:
                temporary.cleanup()


if __name__ == "__main__":
    unittest.main()
