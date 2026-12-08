#!/usr/bin/env python3
"""Fail closed when the GitHub/Pi package boundary grows or leaks build residue."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any

from package_smoke import MAX_ARCHIVE_BYTES

ROOT = Path(__file__).resolve().parents[1]
# Re-measured 2026-10-02: 145,745 bytes packed.
MAX_PACKED_BYTES = 165_000
MAX_UNPACKED_BYTES = MAX_ARCHIVE_BYTES
REQUIRED_PACKAGE_FILES = {
    ".codex-plugin/plugin.json",
    "skills/creative-craft/SKILL.md",
    "skills/creative-craft/schemas/brand-binding.schema.json",
    "skills/creative-craft/schemas/brand-pack.schema.json",
    "skills/creative-craft/schemas/copy-sheet.schema.json",
    "skills/creative-craft/schemas/project-manifest-v2.schema.json",
    "skills/creative-craft/schemas/reference-binding.schema.json",
    "skills/creative-craft/schemas/reference-binding-history.schema.json",
    "skills/creative-craft/schemas/reference-pack.schema.json",
    "skills/creative-craft/references/copy-development.md",
    "skills/creative-craft/references/traceable-project.md",
    "skills/creative-craft/scripts/creative_craft.py",
    "skills/creative-craft/scripts/creative_craft_contracts.py",
    "skills/creative-craft/scripts/creative_craft_entrypoint.py",
    "skills/creative-craft/scripts/creative_craft_evaluation.py",
    "skills/creative-craft/scripts/creative_craft_packs.py",
    "skills/creative-craft/scripts/creative_craft_project.py",
    "skills/creative-craft/scripts/creative_craft_project_ops.py",
    "skills/creative-craft/scripts/creative_craft_runtime.py",
    "skills/creative-craft/scripts/creative_craft_video.py",
    "skills/creative-craft/templates/brand-binding.json",
    "skills/creative-craft/templates/brand-pack.json",
    "skills/creative-craft/templates/copy-sheet.json",
    "skills/creative-craft/templates/reference-binding.json",
    "skills/creative-craft/templates/reference-binding-history.json",
    "skills/creative-craft/templates/reference-pack.json",
    "skills/creative-craft/VERSION",
}


def _valid_byte_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_safe_pack_path(raw: Any) -> bool:
    if not isinstance(raw, str) or not raw or "\\" in raw or "\x00" in raw:
        return False
    if any(part in {"", ".", ".."} for part in raw.split("/")):
        return False
    parsed = PurePosixPath(raw)
    return not parsed.is_absolute() and bool(parsed.parts)


def validate_pack_report(package: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    size = package.get("size")
    unpacked_size = package.get("unpackedSize")
    if not _valid_byte_count(size):
        errors.append(f"invalid packed size: {size!r}")
    elif size > MAX_PACKED_BYTES:
        errors.append(f"packed size {size} exceeds {MAX_PACKED_BYTES}")
    if not _valid_byte_count(unpacked_size):
        errors.append(f"invalid unpacked size: {unpacked_size!r}")
    elif unpacked_size > MAX_UNPACKED_BYTES:
        errors.append(
            f"unpacked size {unpacked_size} exceeds {MAX_UNPACKED_BYTES}"
        )
    files = package.get("files")
    if not isinstance(files, list):
        return [*errors, "invalid files list in npm pack report"]
    paths: list[str] = []
    for item in files:
        path = item.get("path") if isinstance(item, dict) else None
        if not _is_safe_pack_path(path):
            errors.append(f"unsafe package path: {path!r}")
            continue
        paths.append(path)
    forbidden = [
        path
        for path in paths
        if "__pycache__" in path or path.endswith((".pyc", ".pyo", ".DS_Store"))
    ]
    if forbidden:
        errors.append("forbidden package files: " + ", ".join(forbidden))
    missing = sorted(REQUIRED_PACKAGE_FILES.difference(paths))
    if missing:
        errors.append("missing package files: " + ", ".join(missing))
    return errors


def main() -> int:
    completed = subprocess.run(
        ["npm", "pack", "--dry-run", "--json"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        print(completed.stderr, file=sys.stderr)
        return completed.returncode
    try:
        items = json.loads(completed.stdout)
        package = items[0]
        if not isinstance(package, dict):
            raise TypeError("package entry must be an object")
    except (IndexError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"ERROR: invalid npm pack report: {exc}", file=sys.stderr)
        return 1
    errors = validate_pack_report(package)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "valid": True,
                "packed_bytes": package["size"],
                "unpacked_bytes": package["unpackedSize"],
                "entry_count": len(package["files"]),
                "filename": package["filename"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
