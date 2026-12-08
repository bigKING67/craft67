#!/usr/bin/env python3
"""Targeted security & invariant mutation gate for commerce-growth-os (L3)."""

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
        id="tree_reject_symlink_entry",
        file="tooling/installation/tree_integrity.py",
        original="                metadata = entry.stat(follow_symlinks=False)",
        mutated="                metadata = entry.stat(follow_symlinks=True)",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_installer_journal_and_tree_integrity_security_boundaries",
        description="Follow symlinks during tree traversal instead of lstat",
    ),
    Mutant(
        id="tree_reject_symlink_dir_component",
        file="tooling/installation/tree_integrity.py",
        original="            metadata = current.lstat()\n        except FileNotFoundError as exc:\n            raise TreeIntegrityError(f\"missing path: {current}\") from exc\n        if stat.S_ISLNK(metadata.st_mode):\n            raise TreeIntegrityError(f\"symlink is not allowed: {current}\")\n        if not stat.S_ISDIR(metadata.st_mode):",
        mutated="            metadata = current.stat()\n        except FileNotFoundError as exc:\n            raise TreeIntegrityError(f\"missing path: {current}\") from exc\n        if stat.S_ISLNK(metadata.st_mode):\n            raise TreeIntegrityError(f\"symlink is not allowed: {current}\")\n        if not stat.S_ISDIR(metadata.st_mode):",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_installer_journal_and_tree_integrity_security_boundaries",
        description="Follow symlinks via stat() instead of lstat() in validate_real_directory",
    ),
    Mutant(
        id="tree_enforce_allowed_root_boundary",
        file="tooling/installation/tree_integrity.py",
        original="    if allowed_root is not None:\n        candidate, _ = _validate_boundary(candidate, allowed_root)",
        mutated="    if False and allowed_root is not None:\n        candidate, _ = _validate_boundary(candidate, allowed_root)",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_installer_journal_and_tree_integrity_security_boundaries",
        description="Disable allowed_root boundary containment check in validate_tree",
    ),
    Mutant(
        id="installer_reject_symlink_journal",
        file="tooling/installation/install_skill_pack.py",
        original="    if path.is_symlink() or not path.is_file():",
        mutated="    if False and (path.is_symlink() or not path.is_file()):",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_installer_journal_and_tree_integrity_security_boundaries",
        description="Allow symlinked install transaction journal file",
    ),
    Mutant(
        id="installer_reject_duplicate_journal_json_keys",
        file="tooling/installation/install_skill_pack.py",
        original='        if key in payload:\n            raise ValueError(f"duplicate JSON key: {key}")',
        mutated='        if False and key in payload:\n            raise ValueError(f"duplicate JSON key: {key}")',
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_installer_journal_and_tree_integrity_security_boundaries",
        description="Allow duplicate JSON keys in install transaction journal",
    ),
    Mutant(
        id="installer_reject_unowned_skill_in_journal",
        file="tooling/installation/install_skill_pack.py",
        original="        if name not in owned_names:",
        mutated="        if False and name not in owned_names:",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_installer_journal_and_tree_integrity_security_boundaries",
        description="Allow unowned Skill name inside install transaction journal",
    ),
    Mutant(
        id="installer_refuse_overwrite_unfinished_journal",
        file="tooling/installation/install_skill_pack.py",
        original="        if path_exists(journal) or path_exists(journal_temp):",
        mutated="        if False and (path_exists(journal) or path_exists(journal_temp)):",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_installer_journal_and_tree_integrity_security_boundaries",
        description="Allow new install_bundles while unfinished transaction journal exists",
    ),
    Mutant(
        id="installer_verify_committed_digest_before_cleanup",
        file="tooling/installation/install_skill_pack.py",
        original=(
            '                if actual_digest != entry["tree_sha256"]:\n'
            '                    raise RuntimeError(\n'
            '                        f"committed install target digest differs; backup retained: {target}"\n'
            '                    )'
        ),
        mutated=(
            '                if False and actual_digest != entry["tree_sha256"]:\n'
            '                    raise RuntimeError(\n'
            '                        f"committed install target digest differs; backup retained: {target}"\n'
            '                    )'
        ),
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_installer_journal_and_tree_integrity_security_boundaries",
        description="Skip committed target digest check before deleting backup",
    ),
    Mutant(
        id="release_reject_dot_and_backslash_archive_member",
        file="tooling/build/verify_release.py",
        original='        or any(part in {"", ".", ".."} for part in raw_segments)',
        mutated="        or False",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_dst_100_seeds_release_verifier_and_archive_containment",
        description="Re-introduce PurePosixPath dot-segment normalization bypass in verify_archive",
    ),
    Mutant(
        id="release_reject_duplicate_attestation_keys",
        file="tooling/build/verify_release.py",
        original='        if key in payload:\n            raise ReleaseVerificationError(f"release attestation contains duplicate JSON key: {key}")',
        mutated='        if False and key in payload:\n            raise ReleaseVerificationError(f"release attestation contains duplicate JSON key: {key}")',
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_dst_100_seeds_release_verifier_and_archive_containment",
        description="Allow duplicate JSON keys in release attestation",
    ),
    Mutant(
        id="release_reject_bool_archive_bytes",
        file="tooling/build/verify_release.py",
        original="    return isinstance(value, int) and not isinstance(value, bool) and value > 0 and actual_size == value",
        mutated="    return isinstance(value, int) and value > 0 and actual_size == value",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_dst_100_seeds_release_verifier_and_archive_containment",
        description="Allow boolean True/False as archive_bytes integer",
    ),
    Mutant(
        id="release_reject_non_regular_tar_entry",
        file="tooling/build/verify_release.py",
        original="            if not member.isreg():",
        mutated="            if False and not member.isreg():",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_dst_100_seeds_release_verifier_and_archive_containment",
        description="Allow symlink or special tar member inside release archive",
    ),
    Mutant(
        id="release_verify_bundle_tree_digest",
        file="tooling/build/verify_release.py",
        original="        if tree_digest(hashes) != expected_tree_digests[skill]:",
        mutated="        if False and tree_digest(hashes) != expected_tree_digests[skill]:",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_dst_100_seeds_release_verifier_and_archive_containment",
        description="Disable per-skill tree SHA-256 verification in release archive",
    ),
    Mutant(
        id="release_verify_archive_sha256",
        file="tooling/build/verify_release.py",
        original='    if archive_digest != require_hex64(attestation.get("archive_sha256"), "archive_sha256"):',
        mutated='    if False and archive_digest != require_hex64(attestation.get("archive_sha256"), "archive_sha256"):',
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_dst_100_seeds_release_verifier_and_archive_containment",
        description="Disable archive SHA-256 verification against attestation",
    ),
    Mutant(
        id="manifest_reject_duplicate_json_keys",
        file="tooling/manifest.py",
        original='        if key in payload:\n            raise ManifestError(f"manifest contains duplicate JSON key: {key}")',
        mutated='        if False and key in payload:\n            raise ManifestError(f"manifest contains duplicate JSON key: {key}")',
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_dst_100_seeds_unit_economics_and_manifest_invariants",
        description="Allow duplicate JSON keys in skill-pack.json manifest",
    ),
    Mutant(
        id="manifest_reject_unsafe_resource_target",
        file="tooling/manifest.py",
        original='        _validate_safe_relative_path(target, f"resource target for {name} at index {index}")',
        mutated="        pass",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_dst_100_seeds_unit_economics_and_manifest_invariants",
        description="Disable relative POSIX path containment on manifest resource targets",
    ),
    Mutant(
        id="economics_reject_duplicate_json_keys",
        file="skills/commerce/commerce-commercial-strategy/scripts/unit_economics.py",
        original='        if key in payload:\n            raise ValueError(f"duplicate JSON input key: {key}")',
        mutated='        if False and key in payload:\n            raise ValueError(f"duplicate JSON input key: {key}")',
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_dst_100_seeds_unit_economics_and_manifest_invariants",
        description="Allow duplicate JSON keys in unit_economics.load_input",
    ),
    Mutant(
        id="economics_reject_negative_nonnegative_keys",
        file="skills/commerce/commerce-commercial-strategy/scripts/unit_economics.py",
        original="    if key in NONNEGATIVE_KEYS and value < 0:",
        mutated="    if False and key in NONNEGATIVE_KEYS and value < 0:",
        test_target="tests.test_dst_invariants.CommerceGrowthOSDSTInvariantsTests.test_dst_100_seeds_unit_economics_and_manifest_invariants",
        description="Allow negative values for non-negative unit economics inputs",
    ),
)

SANDBOX_ENTRIES = (
    "skill-pack.json",
    "tooling",
    "skills/commerce/commerce-commercial-strategy/scripts",
    "tests/test_dst_invariants.py",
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
    econ_dir = str(sandbox / "skills/commerce/commerce-commercial-strategy/scripts")
    env["PYTHONPATH"] = os.pathsep.join([str(sandbox), econ_dir])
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
    with tempfile.TemporaryDirectory(prefix="cgo-mut-base-") as raw:
        sandbox = Path(raw)
        _prepare_sandbox(sandbox)
        result = _run_unittest(sandbox, targets)
        if result.returncode != 0:
            detail = (result.stdout + "\n" + result.stderr).strip()
            raise RuntimeError(f"Baseline tests failed before mutation:\n{detail}")


def _run_mutant(mutant: Mutant) -> dict[str, object]:
    with tempfile.TemporaryDirectory(prefix=f"cgo-mut-{mutant.id}-") as raw:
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
        "schema": "commerce-growth-os.mutation-gate.v1",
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
