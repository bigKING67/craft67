#!/usr/bin/env python3
"""Targeted security & invariant mutation gate for 3d-craft (L3)."""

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
        id="route_reject_blender_runtime",
        file="skills/3d-craft/scripts/3d_craft.py",
        original='    if args.target == "blender" and args.evidence_level == "runtime":',
        mutated='    if False and args.target == "blender" and args.evidence_level == "runtime":',
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_route_rejects_invalid_target_evidence_pairs",
        description="Allow unsupported runtime evidence on blender route",
    ),
    Mutant(
        id="route_reject_web3d_rendered",
        file="skills/3d-craft/scripts/3d_craft.py",
        original='    if args.target == "web3d" and args.evidence_level == "rendered":',
        mutated='    if False and args.target == "web3d" and args.evidence_level == "rendered":',
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_route_rejects_invalid_target_evidence_pairs",
        description="Allow unsupported rendered-only evidence on web3d route",
    ),
    Mutant(
        id="init_run_reject_symlink_dir",
        file="skills/3d-craft/scripts/3d_craft.py",
        original="        if raw_run_dir.is_symlink():",
        mutated="        if False and raw_run_dir.is_symlink():",
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_init_run_rejects_symlink_and_nonempty_dir",
        description="Allow init_run to follow symlinked --run-dir",
    ),
    Mutant(
        id="init_run_reject_nonempty_dir",
        file="skills/3d-craft/scripts/3d_craft.py",
        original="        if not run_dir.is_dir() or any(run_dir.iterdir()):",
        mutated="        if False and (not run_dir.is_dir() or any(run_dir.iterdir())):",
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_init_run_rejects_symlink_and_nonempty_dir",
        description="Allow init_run to mix files into a non-empty run directory",
    ),
    Mutant(
        id="load_json_reject_duplicate_keys",
        file="skills/3d-craft/scripts/3d_craft.py",
        original='        if key in payload:\n            raise ValueError(f"duplicate JSON key: {key}")',
        mutated='        if False and key in payload:\n            raise ValueError(f"duplicate JSON key: {key}")',
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_load_json_verified_file_and_is_number_invariants",
        description="Allow duplicate JSON keys in 3d_craft.load_json",
    ),
    Mutant(
        id="verified_file_reject_bool_bytes",
        file="skills/3d-craft/scripts/3d_craft.py",
        original="        if isinstance(declared_bytes, bool) or declared_bytes != path.stat().st_size:",
        mutated="        if declared_bytes != path.stat().st_size:",
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_load_json_verified_file_and_is_number_invariants",
        description="Allow boolean True to match 1-byte file size in verified_file_entry",
    ),
    Mutant(
        id="verified_file_enforce_root_boundary",
        file="skills/3d-craft/scripts/3d_craft.py",
        original="    if root is not None and not path_is_within(path, root.expanduser().resolve()):",
        mutated="    if False and root is not None and not path_is_within(path, root.expanduser().resolve()):",
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_load_json_verified_file_and_is_number_invariants",
        description="Disable root boundary check in verified_file_entry",
    ),
    Mutant(
        id="verified_file_enforce_sha256",
        file="skills/3d-craft/scripts/3d_craft.py",
        original="    return sha256_file(path) == claimed_hash",
        mutated="    return True",
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_load_json_verified_file_and_is_number_invariants",
        description="Disable SHA-256 verification in verified_file_entry",
    ),
    Mutant(
        id="is_number_reject_bool_and_nan",
        file="skills/3d-craft/scripts/3d_craft.py",
        original="    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)",
        mutated="    return isinstance(value, (int, float))",
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_load_json_verified_file_and_is_number_invariants",
        description="Allow bool/NaN/Infinity through is_number guard",
    ),
    Mutant(
        id="package_reject_symlink_output",
        file="scripts/package_skill.py",
        original="    if output.is_symlink():",
        mutated="    if False and output.is_symlink():",
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_package_skill_and_validate_source_and_gltf_validate_guards",
        description="Allow package_skill to overwrite a symlink target",
    ),
    Mutant(
        id="package_reject_output_inside_repo",
        file="scripts/package_skill.py",
        original="    if output == ROOT or ROOT in output.parents:",
        mutated="    if False and (output == ROOT or ROOT in output.parents):",
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_package_skill_and_validate_source_and_gltf_validate_guards",
        description="Allow package_skill to write ZIP inside the source repository",
    ),
    Mutant(
        id="validate_reject_skill_symlinks",
        file="scripts/validate_source.py",
        original='        if path.is_symlink():\n            fail(errors, f"installable Skill must not contain symlinks: {path}")',
        mutated='        if False and path.is_symlink():\n            fail(errors, f"installable Skill must not contain symlinks: {path}")',
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_package_skill_and_validate_source_and_gltf_validate_guards",
        description="Allow symlinks inside installable 3d-craft Skill tree",
    ),
    Mutant(
        id="validate_enforce_vendored_gltf_hash",
        file="scripts/validate_source.py",
        original="        elif sha256(path) != expected_hash:",
        mutated="        elif False and sha256(path) != expected_hash:",
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_package_skill_and_validate_source_and_gltf_validate_guards",
        description="Disable SHA-256 audit of vendored Khronos glTF Validator files",
    ),
    Mutant(
        id="gltf_reject_broken_symlink_output",
        file="skills/3d-craft/scripts/gltf_validate.mjs",
        original="    await lstat(output);\n    throw new Error('validation output already exists; create a new run for a new candidate');",
        mutated="    if (false) await lstat(output);",
        test_target="tests.test_security_invariants.ThreeDCraftSecurityInvariantsTests.test_package_skill_and_validate_source_and_gltf_validate_guards",
        description="Disable broken-symlink / existing-file overwrite check in gltf_validate.mjs",
    ),
)

SANDBOX_ENTRIES = (
    "VERSION",
    "package.json",
    "skills/3d-craft",
    "scripts/package_skill.py",
    "scripts/validate_source.py",
    "tests/test_security_invariants.py",
)


def _prepare_sandbox(sandbox: Path) -> None:
    for rel in SANDBOX_ENTRIES:
        source = ROOT / rel
        target = sandbox / rel
        if source.is_dir():
            shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "node_modules", "dist"))
        elif source.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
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
    with tempfile.TemporaryDirectory(prefix="3dc-mut-base-") as raw:
        sandbox = Path(raw)
        _prepare_sandbox(sandbox)
        result = _run_unittest(sandbox, targets)
        if result.returncode != 0:
            detail = (result.stdout + "\n" + result.stderr).strip()
            raise RuntimeError(f"Baseline tests failed before mutation:\n{detail}")


def _run_mutant(mutant: Mutant) -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix=f"3dc-mut-{mutant.id}-") as raw:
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
        "schema": "3d-craft.mutation-gate.v1",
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
