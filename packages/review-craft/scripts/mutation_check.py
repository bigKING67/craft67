#!/usr/bin/env python3
"""Zero-dependency targeted mutation gate for Review Craft security & integrity invariants.

Mutates an isolated temporary copy of the package in parallel (never touching the
working tree) and requires every high-consequence security, trust-boundary, and
evidence-integrity mutant to be killed by a real test assertion (tests_run >= 1,
zero import/syntax setup errors).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SANDBOX_DIRS = ("skills", "tests", "contracts", "scripts")
SANDBOX_FILES = ("VERSION", "package.json", ".review-craft.json")
RAN_TESTS_RE = re.compile(r"Ran\s+(\d+)\s+test")
SETUP_ERROR_MARKERS = (
    "ModuleNotFoundError:",
    "ImportError:",
    "SyntaxError:",
    "IndentationError:",
    "AttributeError: module ",
)
SEC_TESTS = "tests.unit.test_security_invariants.SecurityInvariantTests"
CONTRACT_TESTS = "tests.contract.test_contracts.ContractTests"
CLI_TESTS = "tests.unit.test_cli.CliTests"
ANCHOR_TESTS = "tests.unit.test_source_anchor.SourceAnchorTests"
REGISTRY_TESTS = "tests.unit.test_evidence_registry.EvidenceRegistryTests"
HOSTILE_TESTS = "tests.adversarial.test_hostile_data.HostileDataTests"
ASSURANCE_TESTS = "tests.unit.test_assurance.AssuranceTests"
VERIFY_BIND_TESTS = "tests.unit.test_verification_binding.VerificationBindingTests"
WORKFLOW_PROOF_TESTS = "tests.unit.test_workflow_proof.WorkflowProofTests"
REVIEW_POLICY_TESTS = "tests.unit.test_review_policy.ReviewPolicyTests"


@dataclass(frozen=True)
class Mutant:
    id: str
    path: str
    old: str
    new: str
    test: str
    reason: str


MUTANTS: tuple[Mutant, ...] = (
    Mutant(
        id="contract_core_allow_path_traversal",
        path="skills/review-craft/lib/review_craft/contract_core.py",
        old='    return not path.is_absolute() and ".." not in path.parts and not any(',
        new="    return not path.is_absolute() and not any(",
        test=(
            f"{SEC_TESTS}."
            "test_safe_relative_rejects_traversal_absolute_backslash_nul_and_colon"
        ),
        reason="Path traversal '..' segments must always be rejected by safe_relative.",
    ),
    Mutant(
        id="contract_core_allow_symlink_artifact",
        path="skills/review-craft/lib/review_craft/contract_core.py",
        old=(
            "    if path.is_symlink():\n"
            '        raise ContractError([f"run artifact must not be a symlink: {relative}"])'
        ),
        new="    if False and path.is_symlink():\n        raise ContractError([])",
        test=f"{CONTRACT_TESTS}.test_canonical_artifact_symlink_is_rejected",
        reason="Canonical run artifacts must reject symlinks.",
    ),
    Mutant(
        id="contracts_skip_source_fingerprint_check",
        path="skills/review-craft/lib/review_craft/contracts.py",
        old=(
            '    if current_source != target.get("sourceFingerprint"):\n'
            '        errors.append("run-state.targetRoot: source fingerprint changed '
            'after preflight")'
        ),
        new=(
            '    if False and current_source != target.get("sourceFingerprint"):\n'
            '        errors.append("disabled")'
        ),
        test=f"{CONTRACT_TESTS}.test_source_change_after_preflight_blocks_finalization",
        reason="Post-preflight target source drift must block finalization.",
    ),
    Mutant(
        id="contracts_skip_diff_scope_drift_check",
        path="skills/review-craft/lib/review_craft/contracts.py",
        old='            errors.append("run-state.targetRoot: diff scope changed after preflight")',
        new="            pass",
        test=f"{CLI_TESTS}.test_diff_scope_drift_blocks_draft_validation",
        reason="Diff scope drift after preflight must fail validation.",
    ),
    Mutant(
        id="contracts_skip_config_fingerprint_check",
        path="skills/review-craft/lib/review_craft/contracts.py",
        old=(
            '    if manifest.get("configFingerprint") != sha256_json(configuration):\n'
            '        errors.append("review-manifest.configFingerprint: does not match '
            'configuration")'
        ),
        new=(
            '    if False and manifest.get("configFingerprint") != sha256_json(configuration):\n'
            '        errors.append("disabled")'
        ),
        test=f"{SEC_TESTS}.test_manifest_config_fingerprint_tampering_fails_validation",
        reason="Manifest configFingerprint tampering must fail contract validation.",
    ),
    Mutant(
        id="score_allow_unresolved_p0_p1_final",
        path="skills/review-craft/lib/review_craft/score_validation.py",
        old=(
            '        errors.append("scorecard.status: unresolved P0/P1 finding prevents '
            'final status")'
        ),
        new="        pass",
        test=f"{SEC_TESTS}.test_unresolved_p0_or_p1_finding_blocks_final_scorecard",
        reason="Unresolved P0/P1 findings must never permit a final scorecard.",
    ),
    Mutant(
        id="score_allow_e2_without_receipt",
        path="skills/review-craft/lib/review_craft/score_validation.py",
        old='    if EVIDENCE_LEVELS[level] >= EVIDENCE_LEVELS["E2"] and not successful:',
        new='    if False and EVIDENCE_LEVELS[level] >= EVIDENCE_LEVELS["E2"] and not successful:',
        test=f"{CONTRACT_TESTS}.test_e2_requires_successful_canonical_command_evidence",
        reason="E2+ evidence levels require a successful canonical command receipt.",
    ),
    Mutant(
        id="score_allow_mutated_receipt_as_successful",
        path="skills/review-craft/lib/review_craft/score_validation.py",
        old='        and row.get("repositoryMutationDetected") is False',
        new="        and True",
        test=f"{SEC_TESTS}.test_mutated_command_receipt_cannot_grant_e2_evidence",
        reason="Command receipts that mutated the target repository must not grant E2+ evidence.",
    ),
    Mutant(
        id="score_allow_95_without_e3",
        path="skills/review-craft/lib/review_craft/score_validation.py",
        old="    if total >= 95 and EVIDENCE_LEVELS[level] < 3:",
        new="    if False and total >= 95 and EVIDENCE_LEVELS[level] < 3:",
        test=f"{CONTRACT_TESTS}.test_score_95_requires_e3",
        reason="Scores >= 95 must require evidence level E3.",
    ),
    Mutant(
        id="score_allow_deduction_mismatch",
        path="skills/review-craft/lib/review_craft/score_validation.py",
        old="        if maximum - awarded != points:",
        new="        if False and maximum - awarded != points:",
        test=f"{SEC_TESTS}.test_scorecard_deduction_arithmetic_mismatch_is_rejected",
        reason="Dimension deductions must equal maximum minus awarded points.",
    ),
    Mutant(
        id="review_allow_unanchored_v5_location",
        path="skills/review-craft/lib/review_craft/review_validation.py",
        old=(
            "    if not isinstance(anchor, dict):\n"
            '        errors.append(f"{prefix}.anchor: required for {SCHEMA_VERSION}")\n'
            "        return"
        ),
        new="    if not isinstance(anchor, dict):\n        return",
        test=f"{ANCHOR_TESTS}.test_run_v5_rejects_missing_or_tampered_candidate_anchor",
        reason="run.v5 locations must require a canonical source anchor.",
    ),
    Mutant(
        id="review_allow_unmeasured_perf_finding",
        path="skills/review-craft/lib/review_craft/review_validation.py",
        old='    if performance in {"LIKELY_HOT_PATH", "UNVERIFIED_SUSPICION"}:',
        new='    if False and performance in {"LIKELY_HOT_PATH", "UNVERIFIED_SUSPICION"}:',
        test=f"{CONTRACT_TESTS}.test_unmeasured_performance_suspicion_is_not_a_finding",
        reason="Unmeasured performance suspicions must not be promoted to findings.",
    ),
    Mutant(
        id="review_allow_destructive_without_rollback",
        path="skills/review-craft/lib/review_craft/review_validation.py",
        old='    if row.get("decision") not in {"DELETE", "REWRITE"}:',
        new="    if True:",
        test=f"{CONTRACT_TESTS}.test_delete_requires_migration_and_rollback",
        reason="DELETE and REWRITE decisions must satisfy migration/rollback gates.",
    ),
    Mutant(
        id="review_allow_pending_coverage_final",
        path="skills/review-craft/lib/review_craft/review_validation.py",
        old="        if final and disposition not in FINAL_COVERAGE_DISPOSITIONS:",
        new="        if False and final and disposition not in FINAL_COVERAGE_DISPOSITIONS:",
        test=f"{SEC_TESTS}.test_pending_coverage_disposition_is_rejected_on_final_coverage_check",
        reason="Unresolved PENDING coverage dispositions must block finalization.",
    ),
    Mutant(
        id="evidence_skip_registry_sha256_check",
        path="skills/review-craft/lib/review_craft/run_evidence_validation.py",
        old='        if entry.get("sha256") != sha256_bytes(content):',
        new='        if False and entry.get("sha256") != sha256_bytes(content):',
        test=(
            f"{REGISTRY_TESTS}."
            "test_sealed_run_rejects_missing_modified_and_rebound_registered_artifacts"
        ),
        reason="Registered manual evidence artifacts must fail on SHA-256 drift.",
    ),
    Mutant(
        id="evidence_skip_receipt_hash_check",
        path="skills/review-craft/lib/review_craft/run_evidence_validation.py",
        old="    if receipt.get(hash_field) != sha256_bytes(content):",
        new="    if False and receipt.get(hash_field) != sha256_bytes(content):",
        test=f"{CLI_TESTS}.test_repeated_evidence_is_unique_and_output_hashes_are_validated",
        reason="Command receipt stdout/stderr SHA-256 tampering must fail validation.",
    ),
    Mutant(
        id="evidence_allow_cwd_escape",
        path="skills/review-craft/lib/review_craft/evidence.py",
        old=(
            "    try:\n"
            "        resolved.relative_to(root)\n"
            "    except ValueError as error:\n"
            '        raise ValueError(f"{field}: escapes the repository root") from error'
        ),
        new="    _ = resolved",
        test=f"{HOSTILE_TESTS}.test_command_cwd_cannot_escape_target",
        reason="Configured command cwd must never escape the target repository root.",
    ),
    Mutant(
        id="assurance_allow_fast_final_status",
        path="skills/review-craft/lib/review_craft/assurance.py",
        old='        if data["scorecard"].get("status") != "provisional":',
        new='        if False and data["scorecard"].get("status") != "provisional":',
        test=f"{ASSURANCE_TESTS}.test_fast_assurance_is_budgeted_and_never_final_score",
        reason="Fast assurance reviews must remain provisional and never emit final scores.",
    ),
    Mutant(
        id="assurance_allow_stale_v2_verifier",
        path="skills/review-craft/lib/review_craft/assurance.py",
        old=(
            "    return [entry for entry in artifacts if historical or "
            'entry[1].get("findingsSha256") == digest]'
        ),
        new="    return list(artifacts)",
        test=f"{VERIFY_BIND_TESTS}.test_empty_document_and_stale_replacement",
        reason="Stale v2 verification artifacts whose findingsSha256 drifted must be rejected.",
    ),
    Mutant(
        id="workflow_proof_allow_symlink_handoff",
        path="skills/review-craft/lib/review_craft/workflow_proof.py",
        old=(
            "    if _has_symlink_component(root, path):\n"
            '        return None, [f"{relative}: symlink_rejected"]'
        ),
        new=(
            "    if False and _has_symlink_component(root, path):\n"
            '        return None, [f"{relative}: symlink_rejected"]'
        ),
        test=(
            f"{WORKFLOW_PROOF_TESTS}."
            "test_symlinks_in_workflow_handoff_or_proof_artifact_are_rejected"
        ),
        reason="Symlinked .workflow handoff files must be rejected without following them.",
    ),
    Mutant(
        id="workflow_proof_skip_artifact_sha256_verify",
        path="skills/review-craft/lib/review_craft/workflow_proof.py",
        old='    status = "MATCHED" if actual_sha == claimed_sha else "HASH_MISMATCH"',
        new='    status = "MATCHED"',
        test=(
            f"{WORKFLOW_PROOF_TESTS}."
            "test_tampered_artifact_hostile_claims_and_dirty_worktree_emit_warnings"
        ),
        reason="Proof artifact SHA-256 mismatches must never be reported as MATCHED.",
    ),
    Mutant(
        id="workflow_proof_allow_authoritative_trust",
        path="skills/review-craft/lib/review_craft/workflow_proof.py",
        old='        "authoritative": False,',
        new='        "authoritative": True,',
        test=(
            f"{WORKFLOW_PROOF_TESTS}."
            "test_clean_handoff_verifies_head_and_artifact_sha256_as_untrusted_advisory"
        ),
        reason="Workflow proof packets from target repos must remain non-authoritative.",
    ),
    Mutant(
        id="workflow_proof_reject_v2_kind_handoff",
        path="skills/review-craft/lib/review_craft/workflow_proof.py",
        old=(
            '    return payload.get("kind") == "Handoff" '
            'or payload.get("record_type") == "Handoff"'
        ),
        new='    return payload.get("record_type") == "Handoff"',
        test=(
            f"{WORKFLOW_PROOF_TESTS}."
            "test_clean_handoff_verifies_head_and_artifact_sha256_as_untrusted_advisory"
        ),
        reason="Canonical workflow-craft v2 handoff envelopes using kind='Handoff' must be parsed.",
    ),
    Mutant(
        id="workflow_proof_allow_non_task_advance_as_fresh",
        path="skills/review-craft/lib/review_craft/workflow_proof.py",
        old=(
            "    return bool(changed) and all("
            "path.startswith(TASK_RECORD_PREFIXES) for path in changed)"
        ),
        new="    return True",
        test=(
            f"{WORKFLOW_PROOF_TESTS}."
            "test_clean_handoff_verifies_head_and_artifact_sha256_as_untrusted_advisory"
        ),
        reason="Post-handoff commits touching non-task files must be classified as STALE_HEAD.",
    ),
    Mutant(
        id="review_policy_trust_diff_modified_worktree",
        path="skills/review-craft/lib/review_craft/review_policy.py",
        old='            "BASE_COMMIT",\n            base_sha,\n            base_text,',
        new='            "WORKTREE",\n            wt_sha,\n            base_text,',
        test=(
            f"{REVIEW_POLICY_TESTS}."
            "test_diff_mode_enforces_immutable_base_when_pr_modifies_review_md"
        ),
        reason="A PR modifying REVIEW.md must never override the immutable base commit policy.",
    ),
    Mutant(
        id="review_policy_trust_unmerged_added_review_md",
        path="skills/review-craft/lib/review_craft/review_policy.py",
        old='            "UNTRUSTED_ADDED_IN_DIFF",\n            None,',
        new='            "TRUSTED_WORKTREE_CONTEXT",\n            "WORKTREE",',
        test=(
            f"{REVIEW_POLICY_TESTS}."
            "test_diff_mode_quarantines_unmerged_review_md_added_in_diff"
        ),
        reason="An unmerged REVIEW.md added inside a diff must remain quarantined.",
    ),
    Mutant(
        id="review_policy_allow_nit_cap_above_five",
        path="skills/review-craft/lib/review_craft/review_policy.py",
        old="            if parsed > DEFAULT_NIT_CAP:",
        new="            if False and parsed > DEFAULT_NIT_CAP:",
        test=(
            f"{REVIEW_POLICY_TESTS}."
            "test_asymmetric_guardrails_flag_hostile_directives_and_clamp_nit_cap"
        ),
        reason="Declared nit caps above 5 must be clamped to prevent multi-round nit storms.",
    ),
)


def _ignore_junk(_directory: str, names: list[str]) -> set[str]:
    skip = {"__pycache__", ".pytest_cache", ".ruff_cache"}
    return {name for name in names if name in skip or name.endswith(".pyc")}


def _stage_sandbox(sandbox: Path) -> None:
    for dirname in SANDBOX_DIRS:
        src = ROOT / dirname
        if src.is_dir():
            shutil.copytree(src, sandbox / dirname, ignore=_ignore_junk)
    for filename in SANDBOX_FILES:
        src = ROOT / filename
        if src.is_file():
            shutil.copy2(src, sandbox / filename)


def _classify_result(completed: subprocess.CompletedProcess[str]) -> tuple[str, int]:
    combined = (completed.stdout or "") + "\n" + (completed.stderr or "")
    match = RAN_TESTS_RE.search(combined)
    tests_run = int(match.group(1)) if match else 0
    if completed.returncode == 0:
        return ("survived" if tests_run >= 1 else "setup_error"), tests_run
    if tests_run < 1 or any(marker in combined for marker in SETUP_ERROR_MARKERS):
        return "setup_error", tests_run
    return "killed", tests_run


def _run_one(mutant: Mutant, timeout: int) -> dict[str, object]:
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f"rc-mut-{mutant.id}-") as td:
        sandbox = Path(td)
        _stage_sandbox(sandbox)
        target = sandbox / mutant.path
        source = target.read_text(encoding="utf-8")
        occurrences = source.count(mutant.old)
        if occurrences != 1:
            return {
                "id": mutant.id,
                "path": mutant.path,
                "test": mutant.test,
                "status": "patch_error",
                "detail": f"expected 1 match for snippet, found {occurrences}",
                "duration_seconds": round(time.monotonic() - started, 3),
            }
        target.write_text(source.replace(mutant.old, mutant.new, 1), encoding="utf-8")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        try:
            completed = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", mutant.test],
                cwd=sandbox,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {
                "id": mutant.id,
                "path": mutant.path,
                "test": mutant.test,
                "status": "timeout",
                "duration_seconds": round(time.monotonic() - started, 3),
            }
        status, tests_run = _classify_result(completed)
        row: dict[str, object] = {
            "id": mutant.id,
            "path": mutant.path,
            "test": mutant.test,
            "status": status,
            "returncode": completed.returncode,
            "tests_run": tests_run,
            "duration_seconds": round(time.monotonic() - started, 3),
        }
        if status != "killed":
            row["reason"] = mutant.reason
            row["stderr_tail"] = (completed.stderr or "")[-400:]
        return row


def _verify_one_baseline(test: str, timeout: int, env: dict[str, str]) -> dict[str, object] | None:
    completed = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", test],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    combined = (completed.stdout or "") + "\n" + (completed.stderr or "")
    match = RAN_TESTS_RE.search(combined)
    tests_run = int(match.group(1)) if match else 0
    if completed.returncode != 0 or tests_run < 1:
        return {
            "status": "baseline_failed",
            "test": test,
            "returncode": completed.returncode,
            "tests_run": tests_run,
            "expected_tests": 1,
            "stderr_tail": (completed.stderr or "")[-600:],
        }
    return None


def _verify_baseline(tests: list[str], timeout: int, jobs: int = 1) -> list[dict[str, object]]:
    """Run every targeted test once on unmutated code so broken tests never count as kills."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    worker_count = max(1, min(jobs, len(tests)))
    if worker_count == 1:
        rows = [_verify_one_baseline(test, timeout, env) for test in tests]
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as pool:
            rows = list(pool.map(lambda test: _verify_one_baseline(test, timeout, env), tests))
    return [row for row in rows if row is not None]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=min(12, os.cpu_count() or 4))
    parser.add_argument("--timeout", type=int, default=45)
    parser.add_argument("--id", action="append", default=[], help="Run only specific mutant id(s)")
    args = parser.parse_args(argv)
    selected = [m for m in MUTANTS if not args.id or m.id in set(args.id)]
    if not selected:
        print(json.dumps({"ok": False, "error": "no matching mutants"}, indent=2), file=sys.stderr)
        return 2
    started = time.monotonic()
    unique_tests = list(dict.fromkeys(m.test for m in selected))
    baseline_failures = _verify_baseline(unique_tests, args.timeout, jobs=max(1, args.jobs))
    if baseline_failures:
        print(
            json.dumps(
                {
                    "schema": "review-craft.mutation-check.v1",
                    "ok": False,
                    "baseline_failures": baseline_failures,
                    "duration_seconds": round(time.monotonic() - started, 3),
                },
                indent=2,
            )
        )
        return 1
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = list(pool.map(lambda m: _run_one(m, args.timeout), selected))
    killed = sum(1 for row in results if row["status"] == "killed")
    survived = [row["id"] for row in results if row["status"] == "survived"]
    errors = [row["id"] for row in results if row["status"] not in {"killed", "survived"}]
    report = {
        "schema": "review-craft.mutation-check.v1",
        "ok": killed == len(results) and not survived and not errors,
        "baseline_tests_passed": len(unique_tests),
        "total": len(results),
        "killed": killed,
        "survived": survived,
        "errors": errors,
        "duration_seconds": round(time.monotonic() - started, 3),
        "results": results,
    }
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
