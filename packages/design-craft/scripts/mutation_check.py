#!/usr/bin/env python3
"""Targeted security & invariant mutation gate for design-craft (L3)."""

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
        id="authority_reject_symlink_implicit",
        file="skills/design-craft/lib/design_craft/authority.py",
        original='    if not _is_plain_file(candidate):\n        return None, "implicit authority must be a non-symlink regular file"',
        mutated='    if False and not _is_plain_file(candidate):\n        return None, "implicit authority must be a non-symlink regular file"',
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_sealed_authority_same_length_hash_tamper_and_unexpected_file_and_metadata_bound",
        description="Disable non-symlink regular file guard in _implicit_authority",
    ),
    Mutant(
        id="authority_enforce_max_bytes",
        file="skills/design-craft/lib/design_craft/authority.py",
        original="MAX_PROJECT_METADATA_BYTES = 1024 * 1024",
        mutated="MAX_PROJECT_METADATA_BYTES = 1024 * 1024 * 100",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_sealed_authority_same_length_hash_tamper_and_unexpected_file_and_metadata_bound",
        description="Weaken MAX_PROJECT_METADATA_BYTES size bound",
    ),
    Mutant(
        id="authority_preserve_dot_dir_patterns",
        file="skills/design-craft/lib/design_craft/authority.py",
        original=(
            "    normalized = pattern\n"
            "    while normalized.startswith(\"./\"):\n"
            "        normalized = normalized[2:]\n"
            "    normalized = normalized.lstrip(\"/\")"
        ),
        mutated="    normalized = pattern.lstrip(\"./\")",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_dst_100_seeds_authority_workspace_dot_dirs_and_exclusions",
        description="Re-introduce lstrip('./') bug corrupting dot-directory patterns",
    ),
    Mutant(
        id="authority_enforce_exclusion_patterns",
        file="skills/design-craft/lib/design_craft/authority.py",
        original="    if any(_pattern_matches(candidate, pattern) for candidate in candidates for pattern in excluded):\n        return False",
        mutated="    if False and any(_pattern_matches(candidate, pattern) for candidate in candidates for pattern in excluded):\n        return False",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_dst_100_seeds_authority_workspace_dot_dirs_and_exclusions",
        description="Disable negated workspace exclusion patterns",
    ),
    Mutant(
        id="peekpaper_reject_duplicate_json_keys",
        file="skills/design-craft/lib/design_craft/peekpaper.py",
        original='        if key in payload:\n            raise PeekpaperError(f"duplicate JSON key: {key}")',
        mutated='        if False and key in payload:\n            raise PeekpaperError(f"duplicate JSON key: {key}")',
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_peekpaper_adapter_rejects_malformed_and_duplicate_inputs",
        description="Disable duplicate JSON key rejection in Peekpaper adapter",
    ),
    Mutant(
        id="peekpaper_enforce_post_limit",
        file="skills/design-craft/lib/design_craft/peekpaper.py",
        original="    if len(posts) > MAX_POSTS_PER_ISSUE:",
        mutated="    if len(posts) > MAX_POSTS_PER_ISSUE * 100:",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_peekpaper_adapter_rejects_malformed_and_duplicate_inputs",
        description="Weaken MAX_POSTS_PER_ISSUE upper bound",
    ),
    Mutant(
        id="peekpaper_enforce_count_parity",
        file="skills/design-craft/lib/design_craft/peekpaper.py",
        original="    if not isinstance(count, int) or isinstance(count, bool) or count != len(posts):",
        mutated="    if not isinstance(count, int) or isinstance(count, bool):",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_peekpaper_adapter_rejects_malformed_and_duplicate_inputs",
        description="Skip count == len(posts) parity check in Peekpaper decoder",
    ),
    Mutant(
        id="peekpaper_reject_duplicate_positions",
        file="skills/design-craft/lib/design_craft/peekpaper.py",
        original="        if position in positions:",
        mutated="        if False and position in positions:",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_peekpaper_adapter_rejects_malformed_and_duplicate_inputs",
        description="Allow duplicate post positions in Peekpaper issue",
    ),
    Mutant(
        id="sealed_reject_dot_relative_path",
        file="skills/design-craft/lib/design_craft/sealed_rendition.py",
        original='        or not path.parts\n        or any(segment in {"", ".", ".."} for segment in raw_segments)',
        mutated="        or False",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_dst_100_seeds_path_policy_and_sealed_relative_paths",
        description="Re-introduce PurePosixPath('.') bypass in _safe_relative",
    ),
    Mutant(
        id="sealed_reject_symlink_traversal",
        file="skills/design-craft/lib/design_craft/sealed_rendition.py",
        original='        if current.is_symlink():\n            raise SealedRenditionError(f"{label} must not traverse a symlink")',
        mutated='        if False and current.is_symlink():\n            raise SealedRenditionError(f"{label} must not traverse a symlink")',
        test_target="tests.unit.test_sealed_rendition",
        description="Disable symlink traversal guard in sealed_rendition._contained_file",
    ),
    Mutant(
        id="sealed_enforce_inventory_hash",
        file="skills/design-craft/lib/design_craft/sealed_rendition.py",
        original="    if snapshot.sha256 != expected_sha:",
        mutated="    if False and snapshot.sha256 != expected_sha:",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_sealed_authority_same_length_hash_tamper_and_unexpected_file_and_metadata_bound",
        description="Disable SHA-256 verification on sealed authority files",
    ),
    Mutant(
        id="sealed_enforce_inventory_membership",
        file="skills/design-craft/lib/design_craft/sealed_rendition.py",
        original="    if actual_paths != expected_paths:",
        mutated="    if False and actual_paths != expected_paths:",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_sealed_authority_same_length_hash_tamper_and_unexpected_file_and_metadata_bound",
        description="Disable exact sealed inventory membership verification",
    ),
    Mutant(
        id="path_policy_reject_dot_manifest_path",
        file="tools/design_craft/routing/path_policy.py",
        original='        or not posix_path.parts\n        or any(part in {"", ".", ".."} for part in raw_segments)',
        mutated="        or False",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_dst_100_seeds_path_policy_and_sealed_relative_paths",
        description="Re-introduce PurePosixPath('.') bypass in normalize_manifest_path",
    ),
    Mutant(
        id="path_policy_reject_symlink_component",
        file="tools/design_craft/routing/path_policy.py",
        original='        if candidate.is_symlink():\n            raise ValueError(f"{label} must not use symlinks: {rel_path!r}")',
        mutated='        if False and candidate.is_symlink():\n            raise ValueError(f"{label} must not use symlinks: {rel_path!r}")',
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_dst_100_seeds_path_policy_and_sealed_relative_paths",
        description="Disable symlink component check in route-pack path policy",
    ),
    Mutant(
        id="integrity_validate_asset_filename",
        file="tools/design_craft/release/integrity.py",
        original="        _validate_asset_name(name)",
        mutated="        pass",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_dst_100_seeds_atomic_publish_rollback_and_asset_name_containment",
        description="Disable safe filename check in publish_asset_set",
    ),
    Mutant(
        id="integrity_refuse_overwrite_without_force",
        file="tools/design_craft/release/integrity.py",
        original="        if existing and not force:",
        mutated="        if False and existing and not force:",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_dst_100_seeds_atomic_publish_rollback_and_asset_name_containment",
        description="Allow overwriting published release assets without force=True",
    ),
    Mutant(
        id="evidence_graph_reject_cycles",
        file="tools/design_craft/evaluation/evidence_graph.py",
        original='            if domain in visiting:\n                errors.append(f"evidence domain cycle includes {domain}")',
        mutated='            if False and domain in visiting:\n                errors.append(f"evidence domain cycle includes {domain}")',
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_dst_100_seeds_evidence_graph_dag_cycles_and_tamper_sensitivity",
        description="Disable cycle detection in evidence_graph.graph_errors",
    ),
    Mutant(
        id="evidence_graph_reject_duplicate_json_keys",
        file="tools/design_craft/evaluation/evidence_graph.py",
        original='        if key in payload:\n            raise ValueError(f"duplicate JSON key: {key}")',
        mutated='        if False and key in payload:\n            raise ValueError(f"duplicate JSON key: {key}")',
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_dst_100_seeds_evidence_graph_dag_cycles_and_tamper_sensitivity",
        description="Disable duplicate JSON key check in evidence_graph.load_graph",
    ),
    Mutant(
        id="evidence_graph_reject_broken_symlink_dest",
        file="tools/design_craft/evaluation/evidence_graph.py",
        original="    if raw_destination.is_symlink():",
        mutated="    if False and raw_destination.is_symlink():",
        test_target="tests.unit.test_dst_invariants.DesignCraftDSTInvariantsTests.test_dst_100_seeds_evidence_graph_dag_cycles_and_tamper_sensitivity",
        description="Allow symlink/broken-symlink destination in project_skill_domain",
    ),
)

SANDBOX_ENTRIES = (
    "skills/design-craft/lib",
    "skills/design-craft/scripts",
    "tools",
    "scripts/design_craft_evidence_common.py",
    "tests/unit/__init__.py",
    "tests/unit/test_authority.py",
    "tests/unit/test_dst_invariants.py",
    "tests/unit/test_sealed_rendition.py",
    "contracts/evaluation/evidence-graph.json",
)


def _prepare_sandbox(sandbox: Path) -> None:
    for rel in SANDBOX_ENTRIES:
        source = ROOT / rel
        target = sandbox / rel
        if source.is_dir():
            shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        elif source.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)


def _run_unittest(sandbox: Path, targets: list[str]) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    lib_dir = str(sandbox / "skills/design-craft/lib")
    scripts_dir = str(sandbox / "skills/design-craft/scripts")
    env["PYTHONPATH"] = os.pathsep.join([str(sandbox), lib_dir, scripts_dir])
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
    with tempfile.TemporaryDirectory(prefix="design-craft-mut-base-") as raw:
        sandbox = Path(raw)
        _prepare_sandbox(sandbox)
        result = _run_unittest(sandbox, targets)
        if result.returncode != 0:
            detail = (result.stdout + "\n" + result.stderr).strip()
            raise RuntimeError(f"Baseline tests failed before mutation:\n{detail}")


def _run_mutant(mutant: Mutant) -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix=f"design-craft-mut-{mutant.id}-") as raw:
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
        "schema": "design-craft.mutation-gate.v1",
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
