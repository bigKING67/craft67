#!/usr/bin/env python3
"""Targeted L3 mutation gate for Creative Craft security and integrity contracts."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SANDBOX_ENTRIES = (
    "skills",
    "scripts",
    "tests",
    "examples",
    "adapters",
    ".codex-plugin",
    "package.json",
    "VERSION",
    "README.md",
    "README.zh-CN.md",
    "LICENSE",
    "sources.lock.json",
)


@dataclass(frozen=True)
class Mutant:
    mutant_id: str
    rel_path: str
    original: str
    replacement: str
    test_target: str = "test_security_invariants.py"


MUTANTS: tuple[Mutant, ...] = (
    Mutant(
        "contracts-duplicate-json-key",
        "skills/creative-craft/scripts/creative_craft_contracts.py",
        '        if key in obj:\n            raise ValueError(f"duplicate JSON key: {key!r}")',
        "        if False:\n            pass",
    ),
    Mutant(
        "contracts-nonfinite-json-constant",
        "skills/creative-craft/scripts/creative_craft_contracts.py",
        "            parse_constant=_reject_non_finite_constant,",
        "            parse_constant=None,",
    ),
    Mutant(
        "contracts-schema-number-isfinite",
        "skills/creative-craft/scripts/creative_craft_contracts.py",
        "            and not isinstance(item, bool)\n            and math.isfinite(item)",
        "            and not isinstance(item, bool)",
    ),
    Mutant(
        "contracts-schema-const-bool-distinction",
        "skills/creative-craft/scripts/creative_craft_contracts.py",
        '    if "const" in schema and not _json_values_equal(value, schema["const"]):',
        '    if "const" in schema and value != schema["const"]:',
    ),
    Mutant(
        "contracts-schema-enum-bool-distinction",
        "skills/creative-craft/scripts/creative_craft_contracts.py",
        '    if "enum" in schema and not _in_json_enum(value, schema["enum"]):',
        '    if "enum" in schema and value not in schema["enum"]:',
    ),
    Mutant(
        "contracts-write-atomic-symlink-guard",
        "skills/creative-craft/scripts/creative_craft_contracts.py",
        '    if path.is_symlink():\n        raise ValueError(f"write destination must not be a symlink: {path}")',
        "    if False:\n        pass",
    ),
    Mutant(
        "project-relative-path-dot-guard",
        "skills/creative-craft/scripts/creative_craft_project.py",
        '        or not relative.parts\n        or ".." in relative.parts',
        '        or ".." in relative.parts',
    ),
    Mutant(
        "project-relative-path-backslash-guard",
        "skills/creative-craft/scripts/creative_craft_project.py",
        '        "\\\\" in value\n        or "\\x00" in value',
        '        "\\x00" in value',
    ),
    Mutant(
        "project-relative-path-symlink-walk",
        "skills/creative-craft/scripts/creative_craft_project.py",
        '        if current.is_symlink():\n            return None, f"{label} must not use a symlink: {value!r}"',
        "        if False:\n            return None, ''",
    ),
    Mutant(
        "project-ops-write-json-symlink-guard",
        "skills/creative-craft/scripts/creative_craft_project_ops.py",
        '    if path.is_symlink():\n        raise ValueError(f"write destination must not be a symlink: {path}")',
        "    if False:\n        pass",
    ),
    Mutant(
        "project-ops-inspect-output-no-resolve",
        "skills/creative-craft/scripts/creative_craft_project_ops.py",
        "    file_path = Path(args.file).resolve()\n    output_path = Path(args.output).expanduser().absolute()",
        "    file_path = Path(args.file).resolve()\n    output_path = Path(args.output).resolve()",
    ),
    Mutant(
        "project-ops-start-revision-no-resolve",
        "skills/creative-craft/scripts/creative_craft_project_ops.py",
        "    inspection_path = Path(args.inspection).resolve()\n    output_path = Path(args.output).expanduser().absolute()",
        "    inspection_path = Path(args.inspection).resolve()\n    output_path = Path(args.output).resolve()",
    ),
    Mutant(
        "runtime-doctor-markdown-link-containment",
        "skills/creative-craft/scripts/creative_craft_runtime.py",
        "    return resolved.is_relative_to(root.resolve()) and resolved.exists()",
        "    return resolved.exists()",
    ),
    Mutant(
        "video-ledger-nonnegative-finite-amount",
        "skills/creative-craft/scripts/creative_craft_video.py",
        "        or not math.isfinite(value)\n        or value < 0",
        "        or False",
    ),
    Mutant(
        "video-export-human-review-gate",
        "skills/creative-craft/scripts/creative_craft_video.py",
        '    if data["policy"].get("export_requires_human_review") and (\n        _stage(data, "inspect")["approval"] is None\n    ):',
        "    if False:",
    ),
    Mutant(
        "installer-symlink-destination-guard",
        "scripts/install_skill.py",
        '    if destination.is_symlink():\n        raise ValueError(f"destination must not be a symlink: {destination}")',
        "    if False:\n        pass",
    ),
    Mutant(
        "check-package-byte-count-guard",
        "scripts/check_package.py",
        "    return isinstance(value, int) and not isinstance(value, bool) and value >= 0",
        "    return isinstance(value, int)",
    ),
    Mutant(
        "check-package-safe-path-guard",
        "scripts/check_package.py",
        '    if any(part in {"", ".", ".."} for part in raw.split("/")):\n        return False',
        "    if False:\n        return False",
    ),
)


def _ignore_junk(_src: str, names: list[str]) -> set[str]:
    return {name for name in names if name in {"__pycache__", ".pytest_cache"} or name.endswith(".pyc")}


def _copy_sandbox(dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for entry in SANDBOX_ENTRIES:
        src = ROOT / entry
        dst = dest / entry
        if src.is_dir():
            shutil.copytree(src, dst, ignore=_ignore_junk)
        elif src.is_file():
            shutil.copy2(src, dst)


def _run_unittest(cwd: Path, test_target: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", test_target],
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def _evaluate_mutant(mutant: Mutant) -> tuple[str, bool, str]:
    with tempfile.TemporaryDirectory(prefix=f"cc-mut-{mutant.mutant_id}-") as tmp:
        sandbox = Path(tmp) / "pkg"
        _copy_sandbox(sandbox)
        target = sandbox / mutant.rel_path
        source = target.read_text(encoding="utf-8")
        occurrences = source.count(mutant.original)
        if occurrences != 1:
            return (
                mutant.mutant_id,
                False,
                f"expected 1 match in {mutant.rel_path}, found {occurrences}",
            )
        target.write_text(source.replace(mutant.original, mutant.replacement, 1), encoding="utf-8")
        completed = _run_unittest(sandbox, mutant.test_target)
        if completed.returncode != 0:
            return mutant.mutant_id, True, "killed"
        return mutant.mutant_id, False, "SURVIVED"


def _verify_baseline() -> None:
    with tempfile.TemporaryDirectory(prefix="cc-mut-baseline-") as tmp:
        baseline_dir = Path(tmp) / "pkg"
        _copy_sandbox(baseline_dir)
        baseline = _run_unittest(baseline_dir, "test_security_invariants.py")
        if baseline.returncode != 0:
            print("ERROR: mutation baseline failed before injecting mutants:", file=sys.stderr)
            print(baseline.stdout, file=sys.stderr)
            print(baseline.stderr, file=sys.stderr)
            raise SystemExit(1)


def main() -> int:
    _verify_baseline()

    workers = min(4, max(1, os.cpu_count() or 1))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(_evaluate_mutant, MUTANTS))

    killed = 0
    survivors: list[tuple[str, str]] = []
    for mutant_id, is_killed, detail in results:
        if is_killed:
            killed += 1
        else:
            survivors.append((mutant_id, detail))

    total = len(MUTANTS)
    print(f"creative-craft mutation check: {killed}/{total} mutants killed (baseline verified)")
    for mutant_id, detail in survivors:
        print(f"  SURVIVOR: {mutant_id}: {detail}", file=sys.stderr)
    return 0 if not survivors else 1


if __name__ == "__main__":
    raise SystemExit(main())
