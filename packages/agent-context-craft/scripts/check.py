#!/usr/bin/env python3
"""Offline package gate for agent-context-craft."""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/agent-context-craft"
ABSOLUTE_PATH_PATTERNS = (
    re.compile(r"/Users/[A-Za-z0-9._-]+/"),
    re.compile(r"/home/[A-Za-z0-9._-]+/"),
    re.compile(r"[A-Za-z]:\\\\Users\\\\[^\\\\]+\\\\"),
)
FORBIDDEN_PARTS = {"__pycache__", ".pytest_cache", ".venv"}


def _check_versions() -> None:
    root_ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    skill_ver = (SKILL / "VERSION").read_text(encoding="utf-8").strip()
    if root_ver != skill_ver:
        raise ValueError(f"VERSION mismatch: root={root_ver!r} vs skill={skill_ver!r}")
    skill_md = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    match = re.search(r'^\s*version:\s*"([^"]+)"\s*$', skill_md, re.MULTILINE)
    if not match or match.group(1) != root_ver:
        raise ValueError(f"SKILL.md metadata.version does not match VERSION {root_ver!r}")


def _check_skill_and_links() -> None:
    skill_md = SKILL / "SKILL.md"
    entry = skill_md.read_text(encoding="utf-8")
    if not entry.startswith("---\nname: agent-context-craft\ndescription: "):
        raise ValueError("Invalid Skill identity/frontmatter in SKILL.md")
    if len(entry.splitlines()) > 140:
        raise ValueError(f"SKILL.md exceeds 140-line budget ({len(entry.splitlines())} lines)")
    docs = [skill_md, *sorted(SKILL.glob("references/*.md")), ROOT / "README.md"]
    for doc in docs:
        text = doc.read_text(encoding="utf-8")
        for link in re.findall(r"\]\(([^)]+)\)", text):
            if "://" in link or link.startswith("#"):
                continue
            target = (doc.parent / link.split("#", 1)[0]).resolve()
            if not target.is_file() or not target.is_relative_to(ROOT.resolve()):
                raise ValueError(f"Broken or escaping link in {doc.relative_to(ROOT)}: {link}")


def _check_python_and_hygiene() -> None:
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if any(part in FORBIDDEN_PARTS for part in rel.parts):
            raise ValueError(f"Forbidden generated directory/file in source tree: {rel}")
        if not path.is_file():
            continue
        if path.suffix == ".py":
            ast.parse(path.read_text(encoding="utf-8"), filename=str(rel))
        if path.suffix in {".md", ".py", ".json", ".txt"} and path.name != "check.py":
            text = path.read_text(encoding="utf-8", errors="replace")
            if path.name != "test_agent_context_craft.py":
                for pattern in ABSOLUTE_PATH_PATTERNS:
                    if pattern.search(text):
                        raise ValueError(f"Absolute local user path leaked into {rel}")


def main() -> int:
    _check_versions()
    _check_skill_and_links()
    _check_python_and_hygiene()
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    command = [
        sys.executable,
        "-B",
        "-m",
        "unittest",
        "discover",
        "-s",
        str(SKILL / "scripts"),
        "-p",
        "test_*.py",
    ]
    rc = subprocess.run(command, cwd=ROOT, env=env).returncode
    if rc != 0:
        return rc
    dst_cmd = [
        sys.executable,
        "-B",
        "-m",
        "unittest",
        "discover",
        "-s",
        str(ROOT / "tests"),
        "-p",
        "test_*.py",
    ]
    rc = subprocess.run(dst_cmd, cwd=ROOT, env=env).returncode
    if rc != 0:
        return rc
    return subprocess.run(
        [sys.executable, "-B", str(ROOT / "scripts/mutation_check.py")],
        cwd=ROOT,
        env=env,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
