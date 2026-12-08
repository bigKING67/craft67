#!/usr/bin/env python3
"""Targeted boundary & baseline-evidence mutation gate for write-craft (L3)."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Mutant:
    id: str
    file: str
    original: str
    mutated: str
    description: str


MUTANTS: tuple[Mutant, ...] = (
    Mutant(
        id="pack_reject_bool_and_negative_size",
        file="scripts/package_check.py",
        original="    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= MAX_UNPACKED_BYTES",
        mutated="    return isinstance(value, int) and value <= MAX_UNPACKED_BYTES",
        description="Allow bool/negative unpackedSize in npm pack boundary check",
    ),
    Mutant(
        id="pack_reject_dot_and_backslash_paths",
        file="scripts/package_check.py",
        original='    if "\\\\" in raw_path or "\\x00" in raw_path or not path.parts or any(part in {"", ".", ".."} for part in raw_path.split("/")):',
        mutated="    if False:",
        description="Re-introduce PurePosixPath dot/backslash path bypass in package_check",
    ),
    Mutant(
        id="pack_reject_over_max_entries",
        file="scripts/package_check.py",
        original="    if len(paths) > MAX_ENTRIES:",
        mutated="    if len(paths) > MAX_ENTRIES * 10:",
        description="Weaken MAX_ENTRIES ceiling in package_check",
    ),
    Mutant(
        id="pack_reject_missing_required_paths",
        file="scripts/package_check.py",
        original='    if missing:\n        errors.append(f"package is missing required paths: {sorted(missing)}")',
        mutated='    if False and missing:\n        errors.append(f"package is missing required paths: {sorted(missing)}")',
        description="Allow missing required Skill files in public package",
    ),
    Mutant(
        id="pack_reject_cache_leaks",
        file="scripts/package_check.py",
        original='        if any(part in FORBIDDEN_PARTS for part in path.parts) or path.suffix in {".pyc", ".pyo"}:',
        mutated="        if False:",
        description="Allow __pycache__/.pyc artifacts inside public package",
    ),
    Mutant(
        id="pack_reject_out_of_boundary_paths",
        file="scripts/package_check.py",
        original="        if raw_path not in ALLOWED_ROOT_FILES and not raw_path.startswith(ALLOWED_PREFIXES):",
        mutated="        if False:",
        description="Allow internal scripts/tests outside public package boundary",
    ),
    Mutant(
        id="validate_reject_duplicate_json_keys",
        file="scripts/validate.py",
        original='        if key in payload:\n            raise ValueError(f"duplicate JSON key: {key}")',
        mutated='        if False and key in payload:\n            raise ValueError(f"duplicate JSON key: {key}")',
        description="Allow duplicate JSON keys in write-craft contract files",
    ),
    Mutant(
        id="validate_baseline_require_independent_contexts",
        file="scripts/validate.py",
        original='        if provenance.get("independent_contexts") is not True:',
        mutated='        if False and provenance.get("independent_contexts") is not True:',
        description="Allow behavior baseline without independent contexts",
    ),
    Mutant(
        id="validate_baseline_verify_candidate_sha256",
        file="scripts/validate.py",
        original='        elif result.get("candidate_sha256") != sha256_text(candidate):',
        mutated='        elif False and result.get("candidate_sha256") != sha256_text(candidate):',
        description="Disable candidate SHA-256 verification in behavior baseline",
    ),
    Mutant(
        id="contracts_reject_absolute_fixture_path",
        file="scripts/eval_contracts.py",
        original="    if Path(raw_path).is_absolute():",
        mutated="    if False and Path(raw_path).is_absolute():",
        description="Allow absolute source_file path in eval_contracts.resolve_fixture",
    ),
    Mutant(
        id="contracts_reject_escaping_fixture_path",
        file="scripts/eval_contracts.py",
        original="        candidate.relative_to(fixture_root)",
        mutated="        pass",
        description="Allow source_file traversal outside evals/fixtures",
    ),
    Mutant(
        id="contracts_reject_empty_facts",
        file="scripts/eval_contracts.py",
        original="    if isinstance(facts, list) and not facts:",
        mutated="    if False and isinstance(facts, list) and not facts:",
        description="Allow empty facts list in semantic acceptance ledger",
    ),
)

TEST_TARGET = "tests.test_security_invariants"


def _prepare_sandbox(sandbox: Path) -> None:
    for rel in ("VERSION", "scripts", "evals/fixtures", "evals/baselines", "tests/test_security_invariants.py"):
        source = ROOT / rel
        target = sandbox / rel
        if source.is_dir():
            shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        elif source.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)


def _run_suite(sandbox: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(
        [sys.executable, "-B", "-m", "unittest", TEST_TARGET],
        cwd=sandbox,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def _verify_baseline() -> None:
    with tempfile.TemporaryDirectory(prefix="wc-mut-base-") as raw:
        sandbox = Path(raw)
        _prepare_sandbox(sandbox)
        result = _run_suite(sandbox)
        if result.returncode != 0:
            detail = (result.stdout + "\n" + result.stderr).strip()
            raise RuntimeError(f"Baseline tests failed before mutation:\n{detail}")


def _run_mutant(mutant: Mutant) -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix=f"wc-mut-{mutant.id}-") as raw:
        sandbox = Path(raw)
        _prepare_sandbox(sandbox)
        target_path = sandbox / mutant.file
        source = target_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        count = source.count(mutant.original)
        if count != 1:
            return {
                "id": mutant.id,
                "file": mutant.file,
                "killed": False,
                "reason": f"Expected 1 occurrence of snippet, found {count}",
            }
        target_path.write_text(source.replace(mutant.original, mutant.mutated, 1), encoding="utf-8")
        result = _run_suite(sandbox)
        return {
            "id": mutant.id,
            "file": mutant.file,
            "killed": result.returncode != 0,
            "reason": "killed" if result.returncode != 0 else "SURVIVED",
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="List configured mutants as JSON.")
    parser.add_argument("--json", action="store_true", help="Output summary as JSON.")
    parser.add_argument("--only", help="Run a single mutant id.")
    args = parser.parse_args(argv)

    if args.list:
        print(
            json.dumps(
                [{"id": m.id, "file": m.file, "description": m.description} for m in MUTANTS],
                indent=2,
            )
        )
        return 0

    selected = [m for m in MUTANTS if not args.only or m.id == args.only]
    if not selected:
        print(f"Unknown mutant id: {args.only}", file=sys.stderr)
        return 2

    _verify_baseline()
    workers = max(1, min(os.cpu_count() or 2, 6))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        results = list(executor.map(_run_mutant, selected))

    survived = [row for row in results if not row["killed"]]
    summary = {
        "schema": "write-craft.mutation-gate.v1",
        "ok": not survived,
        "total": len(results),
        "killed": len(results) - len(survived),
        "survived": survived,
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        for row in results:
            status = "KILLED  " if row["killed"] else "SURVIVED"
            print(f"{status} {row['id']} ({row['file']})")
        print(f"\nMutation gate: {summary['killed']}/{summary['total']} killed (baseline verified)")
    return 0 if not survived else 1


if __name__ == "__main__":
    raise SystemExit(main())
