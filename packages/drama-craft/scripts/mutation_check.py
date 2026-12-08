#!/usr/bin/env python3
"""Targeted contract & evidence mutation gate for drama-craft (L3)."""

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
    test_target: str
    description: str


MUTANTS: tuple[Mutant, ...] = (
    Mutant(
        id="evidence_reject_duplicate_json_keys",
        file="scripts/evidence.py",
        original="        if key in payload:\n            raise ValueError(f'duplicate JSON key: {key}')",
        mutated="        if False and key in payload:\n            raise ValueError(f'duplicate JSON key: {key}')",
        test_target="tests.test_evals",
        description="Allow duplicate JSON keys in evidence ledger/levels files",
    ),
    Mutant(
        id="evidence_reject_future_review_date",
        file="scripts/evidence.py",
        original="                fresh = 0 <= (as_of - dt.date.fromisoformat(reviewed)).days <= REVIEW_DAYS",
        mutated="                fresh = (as_of - dt.date.fromisoformat(reviewed)).days <= REVIEW_DAYS",
        test_target="tests.test_evals",
        description="Treat future-dated library review dates as fresh forever",
    ),
    Mutant(
        id="evidence_reject_bool_samples",
        file="scripts/evidence.py",
        original="    if isinstance(raw, bool):",
        mutated="    if False and isinstance(raw, bool):",
        test_target="tests.test_evals",
        description="Allow boolean True to satisfy >= 1 sample count",
    ),
    Mutant(
        id="evidence_reject_overstated_level",
        file="scripts/evidence.py",
        original="        elif ORDER[level] < ORDER[stated]:",
        mutated="        elif False and ORDER[level] < ORDER[stated]:",
        test_target="tests.test_evals",
        description="Allow levels.json to overstate prototype evidence level above ledger",
    ),
    Mutant(
        id="evidence_require_min_rounds_for_level_a",
        file="scripts/evidence.py",
        original="        if len(strong) >= MIN_ROUNDS:",
        mutated="        if len(strong) >= 1:",
        test_target="tests.test_evals",
        description="Grant level A after 1 round instead of MIN_ROUNDS=3",
    ),
    Mutant(
        id="eval_reject_noncontiguous_timecode",
        file="scripts/check_eval.py",
        original="            if previous_end is not None and abs(start - previous_end) > 1e-6:",
        mutated="            if False and previous_end is not None and abs(start - previous_end) > 1e-6:",
        test_target="tests.test_evals",
        description="Allow gaps or overlaps in shot table timecodes",
    ),
    Mutant(
        id="eval_reject_zero_or_overlong_duration",
        file="scripts/check_eval.py",
        original="    return 0.0 < seconds <= MAX_SHOT_SECONDS",
        mutated="    return seconds <= MAX_SHOT_SECONDS",
        test_target="tests.test_evals",
        description="Allow 0.0s shot duration in shot tables",
    ),
    Mutant(
        id="eval_reject_overlong_dialogue",
        file="scripts/check_eval.py",
        original="            if chars > MAX_DIALOGUE_CHARS:",
        mutated="            if chars > MAX_DIALOGUE_CHARS * 10:",
        test_target="tests.test_evals",
        description="Disable 12-character spoken dialogue limit",
    ),
    Mutant(
        id="eval_require_mechanism_number",
        file="scripts/check_eval.py",
        original="    if not re.search(r'\\d', text):",
        mutated="    if False and not re.search(r'\\d', text):",
        test_target="tests.test_evals",
        description="Allow mechanism beat without a concrete figure",
    ),
    Mutant(
        id="eval_enforce_single_variable_matrix",
        file="scripts/check_eval.py",
        original="                if len(changed) != 1:",
        mutated="                if False and len(changed) != 1:",
        test_target="tests.test_evals",
        description="Allow multi-variable rounds in iteration variable matrix",
    ),
    Mutant(
        id="skill_reject_escaping_link",
        file="scripts/check.py",
        original="            if not normalized.is_relative_to(root.resolve()):\n                errors.append(f'{relative} link escapes the skill directory: {target}')",
        mutated="            if False and not normalized.is_relative_to(root.resolve()):\n                errors.append(f'{relative} link escapes the skill directory: {target}')",
        test_target="tests.test_package",
        description="Allow reference markdown links escaping the skill directory",
    ),
    Mutant(
        id="skill_reject_placeholders",
        file="scripts/check.py",
        original="        for marker in PLACEHOLDERS:\n            if marker in text:",
        mutated="        for marker in ():\n            if marker in text:",
        test_target="tests.test_package",
        description="Allow unresolved TODO/TBD placeholders inside Skill markdown",
    ),
)


def _prepare_sandbox(sandbox: Path) -> None:
    for rel in ("VERSION", "README.md", "CHANGELOG.md", "skills", "scripts", "evals", "tests"):
        source = ROOT / rel
        target = sandbox / rel
        if source.is_dir():
            shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        elif source.is_file():
            shutil.copy2(source, target)


def _run_unittest(sandbox: Path, targets: list[str]) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(
        [sys.executable, "-B", "-m", "unittest", *targets],
        cwd=sandbox,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def _verify_baseline(targets: list[str]) -> None:
    with tempfile.TemporaryDirectory(prefix="drama-mut-base-") as raw:
        sandbox = Path(raw)
        _prepare_sandbox(sandbox)
        result = _run_unittest(sandbox, targets)
        if result.returncode != 0:
            detail = (result.stdout + "\n" + result.stderr).strip()
            raise RuntimeError(f"Baseline tests failed before mutation:\n{detail}")


def _run_mutant(mutant: Mutant) -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix=f"drama-mut-{mutant.id}-") as raw:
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
        result = _run_unittest(sandbox, [mutant.test_target])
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

    unique_targets = sorted({m.test_target for m in selected})
    _verify_baseline(unique_targets)

    workers = max(1, min(os.cpu_count() or 2, 6))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        results = list(executor.map(_run_mutant, selected))

    survived = [row for row in results if not row["killed"]]
    summary = {
        "schema": "drama-craft.mutation-gate.v1",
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
