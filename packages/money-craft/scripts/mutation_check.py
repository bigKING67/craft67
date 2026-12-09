#!/usr/bin/env python3
"""Targeted mutation gate for money-craft security and financial-integrity invariants.

Mutates an isolated temporary copy of the package, verifies every targeted test
passes on unmutated code first, and confirms each security, credential, receipt,
and financial-audit mutation is killed. Never mutates the working tree.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
SETUP_ERROR_MARKERS = (
    "ModuleNotFoundError",
    "ImportError",
    "SyntaxError",
    "IndentationError",
    "AttributeError: module",
)
RAN_TESTS_RE = re.compile(r"Ran (\d+) tests? in ")


@dataclass(frozen=True)
class Mutant:
    id: str
    path: str
    target: str
    replacement: str
    test: str
    reason: str


MUTANTS: tuple[Mutant, ...] = (
    Mutant(
        id="paths_allow_world_readable_secret",
        path="skills/money-craft/scripts/runtime_paths.py",
        target="    if stat.S_IMODE(metadata.st_mode) & 0o077:\n",
        replacement="    if False:\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_read_private_text_rejects_world_readable_before_open"
        ),
        reason="read_private_text must reject secret files with group/other permissions before open",
    ),
    Mutant(
        id="paths_skip_inode_toctou_check",
        path="skills/money-craft/scripts/runtime_paths.py",
        target=(
            "            if ((opened.st_dev, opened.st_ino)"
            " != (metadata.st_dev, metadata.st_ino)\n"
        ),
        replacement="            if (False\n",
        test=(
            "test_fuyao_credentials.FuyaoCredentialTests"
            ".test_changed_file_is_rejected_before_read"
        ),
        reason="read_private_text must verify opened fd matches inspected inode",
    ),
    Mutant(
        id="paths_allow_symlink_secret",
        path="skills/money-craft/scripts/runtime_paths.py",
        target="    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):\n",
        replacement="    if False:\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_read_private_text_rejects_symlink_before_open"
        ),
        reason="read_private_text must reject symlink secret files before open",
    ),
    Mutant(
        id="fuyao_allow_cross_host_or_downgrade_redirect",
        path="skills/money-craft/scripts/fuyao_client.py",
        target=(
            '        if (original.scheme not in ("https", "http")'
            " or target.scheme != original.scheme\n"
            "                or original.netloc.lower() != target.netloc.lower()\n"
            "                or target.username is not None"
            " or target.password is not None):\n"
        ),
        replacement="        if False:\n",
        test="test_fuyao_transport.FuyaoTransportTests.test_redirect_rejects_https_downgrade",
        reason="SameHostRedirectHandler must reject cross-host or HTTPS downgrade redirects",
    ),
    Mutant(
        id="fuyao_allow_header_injection_key",
        path="skills/money-craft/scripts/fuyao_client.py",
        target=(
            "    if any(ord(character) < 32 or 127 <= ord(character) <= 159"
            " or ord(character) > 255 for character in value):\n"
        ),
        replacement="    if False:\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_validate_fuyao_key_rejects_header_injection_and_control_chars"
        ),
        reason="validate_fuyao_key must reject control/CRLF characters in API key header",
    ),
    Mutant(
        id="fuyao_allow_duplicate_json_key",
        path="skills/money-craft/scripts/fuyao_client.py",
        target=(
            "            if key in result:\n"
            '                raise ValueError("duplicate JSON object key")\n'
        ),
        replacement="            if False:\n                pass\n",
        test=(
            "test_fuyao_response.FuyaoResponseTests"
            ".test_duplicate_keys_and_null_success_are_rejected"
        ),
        reason="parse_json must reject duplicate JSON object keys",
    ),
    Mutant(
        id="fuyao_skip_content_length_extra_bytes",
        path="skills/money-craft/scripts/fuyao_client.py",
        target="                if declared_length is not None and len(raw) != declared_length:\n",
        replacement="                if False:\n",
        test=(
            "test_fuyao_transport.FuyaoTransportTests"
            ".test_length_contract_keeps_exact_body_and_rejects_extra"
        ),
        reason="FuyaoClient must reject responses contradicting Content-Length",
    ),
    Mutant(
        id="research_allow_secret_in_json_write",
        path="skills/money-craft/scripts/research_run.py",
        target=(
            "    if SECRET_RE.search(data):\n"
            '        raise ResearchRunError("secret_material",'
            ' "secret-like material rejected from research workspace")\n'
        ),
        replacement="    if False:\n        pass\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_research_json_read_and_write_reject_secret_tokens"
        ),
        reason="encoded_json must reject secret-like tokens before writing workspace JSON",
    ),
    Mutant(
        id="research_skip_receipt_binding_hash_check",
        path="skills/money-craft/scripts/research_run.py",
        target=(
            "        if not bound.is_file() or bound.is_symlink()"
            " or sha256_file(bound) != expected_hash:\n"
        ),
        replacement="        if False:\n",
        test=(
            "test_research_run.ResearchRunTests"
            ".test_finalize_binds_manifest_audits_and_receipt"
        ),
        reason="receipt_status must detect stale or modified bound research artifacts",
    ),
    Mutant(
        id="research_skip_manifest_evidence_hash_check",
        path="skills/money-craft/scripts/research_run.py",
        target='                if not bound.is_file() or sha256_file(bound) != item["sha256"]:\n',
        replacement="                if False:\n",
        test=(
            "test_research_run.ResearchRunTests"
            ".test_completed_status_rechecks_manifest_evidence_contents"
        ),
        reason="receipt_status must detect modified evidence files referenced by manifest",
    ),
    Mutant(
        id="research_allow_nonterminal_finalized_event",
        path="skills/money-craft/scripts/research_run.py",
        target="    if len(finalized) != 1 or finalized[0] is not events[-1]:\n",
        replacement="    if False:\n",
        test=(
            "test_research_finalization_binding.FinalizationBindingTests"
            ".test_wrong_duplicate_or_nonterminal_event_cannot_complete"
        ),
        reason="finalization_event_status must require a unique terminal finalized event",
    ),
    Mutant(
        id="research_allow_automatic_trading_receipt",
        path="skills/money-craft/scripts/research_run.py",
        target=(
            '    if receipt["valid"] is not True'
            ' or receipt["automatic_trading"] is not False:\n'
        ),
        replacement='    if receipt["valid"] is not True:\n',
        test=(
            "test_research_run.ResearchRunTests"
            ".test_completion_receipt_metadata_must_match_workspace"
        ),
        reason="receipt_status must fail closed if automatic_trading is not False",
    ),
    Mutant(
        id="rigor_allow_nonfinite_decimal",
        path="skills/money-craft/scripts/financial_rigor.py",
        target=(
            "    if not result.is_finite():\n"
            '        raise CalculationError(f"decimal value must be finite: {value!r}")\n'
        ),
        replacement="    if False:\n        pass\n",
        test="test_audits.FinancialAuditTests.test_nonfinite_decimal_values_are_rejected",
        reason="decimal_value must reject NaN and Infinity",
    ),
    Mutant(
        id="rigor_skip_expected_mismatch_error",
        path="skills/money-craft/scripts/financial_rigor.py",
        target=(
            "            if not passed:\n"
            '                errors.append(f"{receipt_id}:'
            ' calculation differs from expected value")\n'
        ),
        replacement="            if False:\n                pass\n",
        test="test_audits.FinancialAuditTests.test_wrong_expected_value_fails",
        reason="financial_rigor.audit_text must fail when calculation mismatches expected",
    ),
    Mutant(
        id="rigor_allow_duplicate_json_key",
        path="skills/money-craft/scripts/financial_rigor.py",
        target=(
            "        if key in result:\n"
            '            raise ValueError(f"duplicate JSON object key: {key}")\n'
        ),
        replacement="        if False:\n            pass\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_property_financial_audits_reject_duplicate_json_keys_and_nonstandard_constants"
        ),
        reason="financial_rigor.parse_strict_json must reject duplicate JSON object keys",
    ),
    Mutant(
        id="recon_skip_strict_json_parse",
        path="skills/money-craft/scripts/financial_reconciliation.py",
        target='        payload = parse_strict_json(raw.decode("utf-8"))\n',
        replacement='        payload = json.loads(raw.decode("utf-8"), parse_float=Decimal)\n',
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_property_financial_audits_reject_duplicate_json_keys_and_nonstandard_constants"
        ),
        reason="financial_reconciliation.audit_file must parse JSON strictly without duplicate keys",
    ),
    Mutant(
        id="recon_skip_unreconciled_error",
        path="skills/money-craft/scripts/financial_reconciliation.py",
        target=(
            "            if not passed:\n"
            '                errors.append(f"{check_id}: {kind} does not reconcile")\n'
        ),
        replacement="            if False:\n                pass\n",
        test=(
            "test_audits.FinancialReconciliationTests"
            ".test_mixed_basis_and_failed_cash_tie_are_visible"
        ),
        reason="financial_reconciliation must fail when statement tie does not reconcile",
    ),
    Mutant(
        id="recon_allow_secret_in_artifact",
        path="skills/money-craft/scripts/financial_reconciliation.py",
        target=(
            "        if SECRET_RE.search(raw):\n"
            '            raise ReconciliationError("secret-like material is not allowed")\n'
        ),
        replacement="        if False:\n            pass\n",
        test=(
            "test_audits.FinancialReconciliationTests"
            ".test_reconciliation_artifact_rejects_secret_like_material"
        ),
        reason="financial_reconciliation.audit_file must reject secret-like material",
    ),
    Mutant(
        id="report_allow_unresolved_citation",
        path="skills/money-craft/scripts/report_audit.py",
        target=(
            "    for source_id in sorted(citations - definitions.keys()):\n"
            '        errors.append(f"unresolved source citation: {source_id}")\n'
        ),
        replacement=(
            "    for source_id in ():\n"
            '        errors.append(f"unresolved source citation: {source_id}")\n'
        ),
        test="test_audits.ReportAuditTests.test_unresolved_source_fails",
        reason="report_audit must reject citations missing from the source index",
    ),
    Mutant(
        id="report_allow_template_placeholder",
        path="skills/money-craft/scripts/report_audit.py",
        target=(
            "    if placeholders:\n"
            '        errors.append(f"unresolved template placeholders: {len(placeholders)}")\n'
        ),
        replacement="    if False:\n        pass\n",
        test="test_audits.ReportAuditTests.test_template_placeholder_fails",
        reason="report_audit must reject unresolved template placeholders",
    ),
    Mutant(
        id="tracking_allow_broken_predecessor_chain",
        path="skills/money-craft/scripts/tracking_workflow.py",
        target=(
            '            if diff.get("previous", {}).get("sha256")'
            ' != sha256_file(previous / "thesis.md"):\n'
        ),
        replacement="            if False:\n",
        test=(
            "test_tracking_workflow.TrackingWorkflowTests"
            ".test_verify_rejects_self_consistent_revision_with_wrong_predecessor"
        ),
        reason="verify_tracking must reject revisions whose predecessor thesis hash disagrees",
    ),
    Mutant(
        id="tracking_allow_unverified_numeric_health",
        path="skills/money-craft/scripts/tracking_workflow.py",
        target=(
            "    if not legacy and unverified:\n"
            "        score = None\n"
        ),
        replacement="    if False:\n        score = None\n",
        test=(
            "test_tracking_workflow.TrackingWorkflowTests"
            ".test_unknown_evidence_never_receives_supported_or_numeric_health"
        ),
        reason="health_contract must withhold numeric health score when evidence is UNVERIFIED",
    ),
)


def _ignore_copy(_directory: str, names: list[str]) -> set[str]:
    return {
        name
        for name in names
        if name
        in {
            "__pycache__",
            ".git",
            ".pytest_cache",
            ".ruff_cache",
            "node_modules",
            "upstreams",
            "local",
            "docs",
            "openspec",
            "acceptance",
            "artifacts",
            "adapters",
            "LICENSES",
        }
        or name.endswith(".pyc")
    }


def _copy_package(package_root: Path, destination: Path) -> None:
    shutil.copytree(package_root, destination, ignore=_ignore_copy)


def _sandbox_env(sandbox: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    env["MONEY_CRAFT_DATA_RUNTIME_ACTIVE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join(
        [
            str(sandbox / "tests"),
            str(sandbox / "skills" / "money-craft" / "scripts"),
        ]
    )
    return env


def _parse_tests_run(output: str) -> int:
    match = RAN_TESTS_RE.search(output)
    return int(match.group(1)) if match else 0


def _verify_baseline(
    package_root: Path,
    tests: list[str],
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="mc-mutation-baseline-") as tmp_dir:
        sandbox = Path(tmp_dir) / "pkg"
        _copy_package(package_root, sandbox)
        completed = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", *tests],
            cwd=sandbox / "tests",
            env=_sandbox_env(sandbox),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        combined = f"{completed.stdout}\n{completed.stderr}"
        tests_run = _parse_tests_run(combined)
        ok = completed.returncode == 0 and tests_run >= len(tests)
        return {
            "ok": ok,
            "returncode": completed.returncode,
            "tests_expected": len(tests),
            "tests_run": tests_run,
            "output_tail": combined.strip()[-500:],
        }


def _run_mutant(
    package_root: Path,
    mutant: Mutant,
    timeout_seconds: int = 60,
) -> dict[str, Any]:
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f"mc-mutation-{mutant.id}-") as tmp_dir:
        sandbox = Path(tmp_dir) / "pkg"
        _copy_package(package_root, sandbox)
        target_file = sandbox / mutant.path
        if not target_file.is_file():
            return {
                "id": mutant.id,
                "path": mutant.path,
                "test": mutant.test,
                "status": "invalid",
                "error": f"target file missing: {mutant.path}",
            }
        source = target_file.read_text(encoding="utf-8")
        occurrences = source.count(mutant.target)
        if occurrences != 1:
            return {
                "id": mutant.id,
                "path": mutant.path,
                "test": mutant.test,
                "status": "invalid",
                "error": (
                    f"expected exactly 1 occurrence of target snippet, found {occurrences}"
                ),
            }
        target_file.write_text(
            source.replace(mutant.target, mutant.replacement, 1),
            encoding="utf-8",
        )
        completed = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", mutant.test],
            cwd=sandbox / "tests",
            env=_sandbox_env(sandbox),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
        combined = f"{completed.stdout}\n{completed.stderr}"
        duration = round(time.monotonic() - started, 3)
        tests_run = _parse_tests_run(combined)
        has_setup_error = any(marker in combined for marker in SETUP_ERROR_MARKERS)
        if has_setup_error or tests_run < 1:
            return {
                "id": mutant.id,
                "path": mutant.path,
                "test": mutant.test,
                "status": "invalid",
                "returncode": completed.returncode,
                "tests_run": tests_run,
                "duration_seconds": duration,
                "error": "test harness failed to execute mutant cleanly",
                "output_tail": combined.strip()[-400:],
            }
        if completed.returncode != 0:
            return {
                "id": mutant.id,
                "path": mutant.path,
                "test": mutant.test,
                "status": "killed",
                "returncode": completed.returncode,
                "tests_run": tests_run,
                "duration_seconds": duration,
            }
        return {
            "id": mutant.id,
            "path": mutant.path,
            "test": mutant.test,
            "status": "survived",
            "returncode": completed.returncode,
            "tests_run": tests_run,
            "duration_seconds": duration,
            "reason": mutant.reason,
        }


def evaluate_mutants(
    package_root: Path = PACKAGE_ROOT,
    selected: list[str] | None = None,
    workers: int | None = None,
) -> dict[str, Any]:
    started = time.monotonic()
    mutants = [m for m in MUTANTS if not selected or m.id in selected]
    unique_tests = list(dict.fromkeys(m.test for m in mutants))
    baseline = _verify_baseline(package_root, unique_tests)
    if not baseline["ok"]:
        return {
            "schema": "money-craft.mutation-check.v1",
            "ok": False,
            "error": "baseline tests failed on unmutated code",
            "baseline": baseline,
            "total": len(mutants),
            "killed": 0,
            "survived": [],
            "invalid": [m.id for m in mutants],
            "kill_rate": 0.0,
            "duration_seconds": round(time.monotonic() - started, 3),
            "results": [],
        }
    worker_count = max(1, min(workers or (os.cpu_count() or 4), 8, len(mutants) or 1))
    if worker_count == 1:
        results = [_run_mutant(package_root, mutant) for mutant in mutants]
    else:
        with ThreadPoolExecutor(max_workers=worker_count) as pool:
            results = list(pool.map(lambda m: _run_mutant(package_root, m), mutants))
    killed = [item for item in results if item["status"] == "killed"]
    survived = [item["id"] for item in results if item["status"] == "survived"]
    invalid = [item["id"] for item in results if item["status"] == "invalid"]
    total = len(results)
    return {
        "schema": "money-craft.mutation-check.v1",
        "ok": total > 0 and not survived and not invalid,
        "baseline_tests_passed": baseline["tests_run"],
        "total": total,
        "killed": len(killed),
        "survived": survived,
        "invalid": invalid,
        "kill_rate": round(len(killed) / total, 4) if total else 0.0,
        "duration_seconds": round(time.monotonic() - started, 3),
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Targeted mutation gate for money-craft security invariants."
    )
    parser.add_argument(
        "--mutant",
        action="append",
        help="Run only the specified mutant id(s).",
    )
    parser.add_argument("--list", action="store_true", help="List configured mutants.")
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Parallel worker count (defaults to min(8, cpu_count)).",
    )
    args = parser.parse_args(argv)
    if args.list:
        print(
            json.dumps(
                [
                    {"id": m.id, "path": m.path, "test": m.test, "reason": m.reason}
                    for m in MUTANTS
                ],
                indent=2,
            )
        )
        return 0
    report = evaluate_mutants(selected=args.mutant, workers=args.workers)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
