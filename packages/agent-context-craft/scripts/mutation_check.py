#!/usr/bin/env python3
"""Targeted blinding & scoring security mutation gate for agent-context-craft (L3)."""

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
        id="blinding_reject_forbidden_word",
        file="skills/agent-context-craft/scripts/ablation.py",
        original="    for match in _FORBIDDEN_WORD_RE.finditer(text):",
        mutated="    for match in ():",
        description="Disable observer-effect forbidden word scanner",
    ),
    Mutant(
        id="blinding_reject_condition_tag",
        file="skills/agent-context-craft/scripts/ablation.py",
        original="    for match in _CONDITION_TAG_RE.finditer(text):",
        mutated="    for match in ():",
        description="Disable condition tag leak scanner",
    ),
    Mutant(
        id="blinding_reject_meta_cues",
        file="skills/agent-context-craft/scripts/ablation.py",
        original="    if include_meta_cues:",
        mutated="    if False and include_meta_cues:",
        description="Disable prompt meta-cue leak detection",
    ),
    Mutant(
        id="commits_reject_non_text_drift",
        file="skills/agent-context-craft/scripts/ablation.py",
        original="                if not any(glob_match(path, g) for g in text_globs):",
        mutated="                if False and not any(glob_match(path, g) for g in text_globs):",
        description="Allow non-text code drift between ablation commits",
    ),
    Mutant(
        id="export_reject_keymap_inside_bundle",
        file="skills/agent-context-craft/scripts/ablation.py",
        original="    if keymap == out or out in keymap.parents:",
        mutated="    if False and (keymap == out or out in keymap.parents):",
        description="Allow writing blinding keymap inside judge bundle directory",
    ),
    Mutant(
        id="export_reject_symlink_paths",
        file="skills/agent-context-craft/scripts/ablation.py",
        original="    if out_dir.is_symlink() or keymap_out.is_symlink():",
        mutated="    if False and (out_dir.is_symlink() or keymap_out.is_symlink()):",
        description="Allow blind_export_logic to write through symlink targets",
    ),
    Mutant(
        id="export_scrub_git_index_hashes",
        file="skills/agent-context-craft/scripts/ablation.py",
        original=r'        r"^index [0-9a-f]{7,64}\.\.[0-9a-f]{7,64}( \d+)?$",',
        mutated=r'        r"^NEVER_MATCH_INDEX_LINE$",',
        description="Stop scrubbing git blob hashes from blinded diff patches",
    ),
    Mutant(
        id="score_reject_duplicate_keymap_id",
        file="skills/agent-context-craft/scripts/ablation.py",
        original="        if cid in entries:",
        mutated="        if False and cid in entries:",
        description="Allow duplicate candidate_id entries in sealed keymap",
    ),
    Mutant(
        id="score_reject_duplicate_grade",
        file="skills/agent-context-craft/scripts/ablation.py",
        original='        if cid in grade_map:\n            raise ValueError(f"Duplicate grade for {cid}")',
        mutated='        if False and cid in grade_map:\n            raise ValueError(f"Duplicate grade for {cid}")',
        description="Allow duplicate judge grades for one candidate",
    ),
    Mutant(
        id="score_enforce_criteria_sum_parity",
        file="skills/agent-context-craft/scripts/ablation.py",
        original="        if abs(explicit - criteria_total) > 1e-6:",
        mutated="        if False and abs(explicit - criteria_total) > 1e-6:",
        description="Allow explicit score to disagree with rubric criteria sum",
    ),
    Mutant(
        id="score_enforce_cross_family_judge",
        file="skills/agent-context-craft/scripts/ablation.py",
        original='    if require_cross_family and judge_audit["cross_family_judge"] is not True:',
        mutated='    if False and require_cross_family and judge_audit["cross_family_judge"] is not True:',
        description="Bypass --require-cross-family judge independence gate",
    ),
    Mutant(
        id="score_enforce_min_replicates",
        file="skills/agent-context-craft/scripts/ablation.py",
        original="    if under_replicated:",
        mutated="    if False and under_replicated:",
        description="Bypass minimum replicate gate before pruning verdict",
    ),
)


def _prepare_sandbox(sandbox: Path) -> None:
    src = ROOT / "skills/agent-context-craft"
    dst = sandbox / "skills/agent-context-craft"
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def _run_suite(sandbox: Path) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(
        [
            sys.executable,
            "-B",
            "-m",
            "unittest",
            "discover",
            "-s",
            str(sandbox / "skills/agent-context-craft/scripts"),
            "-p",
            "test_*.py",
        ],
        cwd=sandbox,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def _verify_baseline() -> None:
    with tempfile.TemporaryDirectory(prefix="acc-mut-base-") as raw:
        sandbox = Path(raw)
        _prepare_sandbox(sandbox)
        result = _run_suite(sandbox)
        if result.returncode != 0:
            detail = (result.stdout + "\n" + result.stderr).strip()
            raise RuntimeError(f"Baseline tests failed before mutation:\n{detail}")


def _run_mutant(mutant: Mutant) -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix=f"acc-mut-{mutant.id}-") as raw:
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
        "schema": "agent-context-craft.mutation-gate.v1",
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
