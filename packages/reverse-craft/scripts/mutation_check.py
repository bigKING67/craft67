#!/usr/bin/env python3
"""Targeted mutation gate for reverse-craft security and forensic integrity invariants.

Mutates an isolated temporary copy of the package, verifies every targeted test
passes on unmutated code first, and confirms each security or evidence-chain
mutation is killed. Never mutates the working tree.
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
        id="setup_skip_yes_flag",
        path="skills/reverse-craft/lib/reverse_craft/setup_ops.py",
        target="    if not yes:\n",
        replacement="    if False:\n",
        test="test_setup_and_provenance.SetupAndProvenanceTests.test_setup_requires_yes",
        reason="setup apply must refuse to execute without explicit --yes confirmation",
    ),
    Mutant(
        id="setup_skip_plan_sha256_check",
        path="skills/reverse-craft/lib/reverse_craft/setup_ops.py",
        target='    if plan.get("plan_sha256") != actual or expected_sha256 != actual:\n',
        replacement="    if False:\n",
        test=(
            "test_setup_and_provenance.SetupAndProvenanceTests"
            ".test_setup_plan_tampering_is_rejected"
        ),
        reason="setup apply must reject plans whose SHA-256 does not match",
    ),
    Mutant(
        id="setup_allow_expired_plan",
        path="skills/reverse-craft/lib/reverse_craft/setup_ops.py",
        target='    if parse_utc(plan["expires_at"]) < parse_utc(utc_now()):\n',
        replacement="    if False:\n",
        test="test_security_invariants.SecurityInvariantTests.test_setup_rejects_expired_plan",
        reason="setup apply must reject expired plans",
    ),
    Mutant(
        id="setup_allow_arbitrary_argv",
        path="skills/reverse-craft/lib/reverse_craft/setup_ops.py",
        target='    if action.get("argv") != expected:\n',
        replacement="    if False:\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_setup_rejects_tampered_argv_even_with_matching_sha256"
        ),
        reason="setup action validation must reject non-template command argv",
    ),
    Mutant(
        id="setup_allow_non_privileged_apt",
        path="skills/reverse-craft/lib/reverse_craft/setup_ops.py",
        target='    if shutil.which("apt-get") and _has_root_privileges():\n',
        replacement='    if shutil.which("apt-get"):\n',
        test=(
            "test_setup_and_provenance.SetupAndProvenanceTests"
            ".test_non_privileged_apt_is_plan_only"
        ),
        reason="apt-get must remain plan-only without root privileges",
    ),
    Mutant(
        id="setup_allow_reapply_completed_plan",
        path="skills/reverse-craft/lib/reverse_craft/setup_ops.py",
        target="        fd = os.open(journal_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)\n",
        replacement="        fd = os.open(journal_path, os.O_WRONLY | os.O_CREAT, 0o600)\n",
        test=(
            "test_setup_and_provenance.SetupAndProvenanceTests"
            ".test_empty_setup_plan_requires_hash_and_is_single_use"
        ),
        reason="completed setup plans must remain single-use via exclusive journal creation",
    ),
    Mutant(
        id="common_skip_secret_redaction",
        path="skills/reverse-craft/lib/reverse_craft/common.py",
        target=(
            '    redacted = SENSITIVE_ASSIGNMENT_RE.sub(r"\\1\\2[REDACTED]", redacted)\n'
        ),
        replacement="    pass\n",
        test=(
            "test_setup_and_provenance.SetupAndProvenanceTests"
            ".test_setup_output_redacts_prefixed_secret_names"
        ),
        reason="redact_sensitive_text must scrub secret assignments",
    ),
    Mutant(
        id="common_allow_path_traversal_id",
        path="skills/reverse-craft/lib/reverse_craft/common.py",
        target="    if not ID_RE.fullmatch(value):\n",
        replacement="    if False:\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_safe_component_rejects_traversal_hidden_and_metacharacters"
        ),
        reason="safe_component must reject path traversal and unsafe identifiers",
    ),
    Mutant(
        id="case_skip_event_prev_hash_chain",
        path="skills/reverse-craft/lib/reverse_craft/case_validation.py",
        target='        if event.get("prev_hash") != previous:\n',
        replacement="        if False:\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_event_stream_rejects_broken_prev_hash_even_with_valid_event_hash"
        ),
        reason="event stream validation must verify prev_hash linkage",
    ),
    Mutant(
        id="case_skip_event_hash_verify",
        path="skills/reverse-craft/lib/reverse_craft/case_validation.py",
        target=(
            '        if not _is_sha256(event.get("event_hash"))'
            ' or event.get("event_hash") != expected_hash:\n'
        ),
        replacement="        if False:\n",
        test="test_case_store.CaseStoreTests.test_tampered_event_chain_is_detected",
        reason="event stream validation must verify event_hash integrity",
    ),
    Mutant(
        id="case_allow_evidence_path_escape",
        path="skills/reverse-craft/lib/reverse_craft/case_validation.py",
        target='                errors.append(f"evidence path escapes case: {evidence_id}")\n',
        replacement="                pass\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_case_validation_rejects_evidence_stored_path_escape"
        ),
        reason="case validation must reject evidence stored_path escaping artifacts/",
    ),
    Mutant(
        id="case_skip_evidence_hash_mismatch",
        path="skills/reverse-craft/lib/reverse_craft/case_validation.py",
        target="            elif _is_sha256(digest) and sha256_file(artifact_path) != digest:\n",
        replacement="            elif False:\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_case_validation_rejects_same_length_artifact_tampering"
        ),
        reason="case validation must detect same-length evidence content hash drift",
    ),
    Mutant(
        id="case_allow_finding_missing_evidence",
        path="skills/reverse-craft/lib/reverse_craft/case_validation.py",
        target='        if status_value in {"supported", "confirmed"} and not refs:\n',
        replacement="        if False:\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_case_validation_rejects_tampered_confirmed_finding_without_evidence"
        ),
        reason="case validation must reject supported/confirmed findings with no evidence",
    ),
    Mutant(
        id="case_allow_path_with_refuted_finding",
        path="skills/reverse-craft/lib/reverse_craft/case_validation.py",
        target=(
            "            if refuted:\n"
            '                errors.append(f"path {path_id} includes refuted findings:'
            " {', '.join(refuted)}\")\n"
        ),
        replacement="            if False:\n                pass\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_case_validation_rejects_tampered_path_citing_refuted_finding"
        ),
        reason="case validation must reject non-refuted paths citing refuted findings",
    ),
    Mutant(
        id="case_skip_seal_manifest_mismatch",
        path="skills/reverse-craft/lib/reverse_craft/case_validation.py",
        target='                    errors.append("seal manifest mismatch")\n',
        replacement="                    pass\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_case_validation_rejects_sealed_case_manifest_tampering"
        ),
        reason="sealed case validation must reject tampered manifest or files",
    ),
    Mutant(
        id="case_allow_open_case_with_seal",
        path="skills/reverse-craft/lib/reverse_craft/case_validation.py",
        target=(
            '    elif (directory / "seal.json").exists():\n'
            '        errors.append("open case unexpectedly has seal.json")\n'
        ),
        replacement="    elif False:\n        pass\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_case_validation_rejects_open_case_with_stray_seal_file"
        ),
        reason="open cases must fail closed if a stray seal.json exists",
    ),
    Mutant(
        id="case_allow_explicit_report_overwrite",
        path="skills/reverse-craft/lib/reverse_craft/case_store.py",
        target="            if raw_destination.is_symlink() or destination.exists():\n",
        replacement="            if False:\n",
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_render_report_preserves_prior_reports_and_blocks_overwrite"
        ),
        reason="render_report must refuse to overwrite an existing hashed report artifact",
    ),
    Mutant(
        id="case_overwrite_default_report",
        path="skills/reverse-craft/lib/reverse_craft/case_store.py",
        target="            destination = _next_report_path(reports_root)\n",
        replacement='            destination = reports_root / "report.md"\n',
        test=(
            "test_security_invariants.SecurityInvariantTests"
            ".test_render_report_preserves_prior_reports_and_blocks_overwrite"
        ),
        reason="repeated default render_report calls must allocate unique filenames instead of clobbering report.md",
    ),
)


def _ignore_copy(_directory: str, names: list[str]) -> set[str]:
    return {
        name
        for name in names
        if name in {"__pycache__", ".git", ".pytest_cache", ".ruff_cache", "node_modules"}
        or name.endswith(".pyc")
    }


def _copy_package(package_root: Path, destination: Path) -> None:
    shutil.copytree(package_root, destination, ignore=_ignore_copy)


def _sandbox_env(sandbox: Path) -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join(
        [
            str(sandbox / "tests"),
            str(sandbox / "skills" / "reverse-craft" / "lib"),
        ]
    )
    return env


def _parse_tests_run(output: str) -> int:
    match = RAN_TESTS_RE.search(output)
    return int(match.group(1)) if match else 0


def _verify_baseline(
    package_root: Path,
    tests: list[str],
    timeout_seconds: int = 60,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="rc-mutation-baseline-") as tmp_dir:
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
    timeout_seconds: int = 30,
) -> dict[str, Any]:
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f"rc-mutation-{mutant.id}-") as tmp_dir:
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
            "schema": "reverse-craft.mutation-check.v1",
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
        "schema": "reverse-craft.mutation-check.v1",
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
        description="Targeted mutation gate for reverse-craft security invariants."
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
