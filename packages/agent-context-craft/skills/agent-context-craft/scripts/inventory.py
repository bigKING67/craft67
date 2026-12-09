#!/usr/bin/env python3
"""Deterministic read-only inventory of agent-facing text in a repository."""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT_INSTRUCTION_NAMES = {
    "AGENTS.md",
    "AGENTS.override.md",
    "CLAUDE.md",
    "CLAUDE.local.md",
    "GEMINI.md",
    "PLANS.md",
    "copilot-instructions.md",
}

RULE_NAMES = {".cursorrules", ".windsurfrules", ".clinerules"}

CODE_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".mjs", ".cjs",
    ".rs", ".go", ".sh", ".bash", ".zsh", ".rb", ".java", ".kt",
}

GENERIC_DOC_BASENAMES = {
    "README.md", "AGENTS.md", "CLAUDE.md", "GEMINI.md",
    "SKILL.md", "CHANGELOG.md", "LICENSE.md", "CONTRIBUTING.md",
}

HISTORICAL_GLOBS = (
    ".workflow/tasks/**",
    ".workflow/contracts/**",
    ".trellis/**",
    "archive/**",
    "**/archive/**",
    "CHANGELOG*",
    "**/CHANGELOG*",
    "HISTORY*",
    "RELEASES*",
    "LICENSE*",
    "COPYING*",
)

VENDOR_GLOBS = (
    "upstreams/**",
    "**/upstreams/**",
    "vendor/**",
    "**/vendor/**",
    "third_party/**",
    "**/third_party/**",
    "node_modules/**",
    "**/node_modules/**",
)

SKIP_WALK_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
MAX_CODE_SCAN_BYTES = 512 * 1024
MD_REF_RE = re.compile(r"[A-Za-z0-9_./-]+\.(?:md|mdx|txt)")

GUARDRAIL_CATEGORY_ORDER = (
    "typecheck",
    "lint_and_format",
    "architecture_boundaries",
    "dead_code",
    "testing_and_verification",
    "ci_gates",
)

GUARDRAIL_FILE_GLOBS: dict[str, tuple[str, ...]] = {
    "typecheck": (
        "tsconfig.json",
        "**/tsconfig.json",
        "tsconfig.*.json",
        "**/tsconfig.*.json",
        "mypy.ini",
        "**/.mypy.ini",
        ".mypy.ini",
        "pyrightconfig.json",
        "**/pyrightconfig.json",
        "Cargo.toml",
        "**/Cargo.toml",
        "go.mod",
        "**/go.mod",
    ),
    "lint_and_format": (
        "ruff.toml",
        "**/ruff.toml",
        ".ruff.toml",
        "**/.ruff.toml",
        "eslint.config.*",
        "**/eslint.config.*",
        ".eslintrc*",
        "**/.eslintrc*",
        "biome.json",
        "**/biome.json",
        "biome.jsonc",
        "**/biome.jsonc",
        ".golangci.yml",
        ".golangci.yaml",
        "clippy.toml",
        ".clippy.toml",
        "**/complexity-budget.json",
        "complexity-budget.json",
    ),
    "architecture_boundaries": (
        ".dependency-cruiser.*",
        "**/.dependency-cruiser.*",
        "dependency-cruiser.*",
        "**/dependency-cruiser.*",
        ".importlinter",
        "**/.importlinter",
        "importlinter.ini",
        "**/importlinter.ini",
        "tach.toml",
        "**/tach.toml",
        "nx.json",
    ),
    "dead_code": (
        "knip.json",
        "**/knip.json",
        "knip.jsonc",
        "**/knip.jsonc",
        "knip.ts",
        "**/knip.ts",
        "knip.config.*",
        "**/knip.config.*",
        ".ts-prunerc*",
        "vulture*",
    ),
    "testing_and_verification": (
        "pytest.ini",
        "**/pytest.ini",
        "vitest.config.*",
        "**/vitest.config.*",
        "jest.config.*",
        "**/jest.config.*",
        "playwright.config.*",
        "**/playwright.config.*",
        "cypress.config.*",
        "**/cypress.config.*",
        "stryker.conf.*",
        "stryker.config.*",
        ".workflow/config.toml",
        "scripts/check.py",
        "**/scripts/check.py",
        "**/scripts/release_gate.py",
        "Makefile",
        "**/Makefile",
    ),
    "ci_gates": (
        ".github/workflows/*.yml",
        ".github/workflows/*.yaml",
        ".gitlab-ci.yml",
        ".cnb.yml",
        ".circleci/config.yml",
        "buildkite.yml",
    ),
}

PYPROJECT_TOOL_MARKERS: dict[str, tuple[str, ...]] = {
    "typecheck": ("[tool.mypy", "[tool.pyright", "[tool.ty"),
    "lint_and_format": ("[tool.ruff", "[tool.flake8", "[tool.pylint", "[tool.black"),
    "architecture_boundaries": ("[tool.importlinter", "[tool.tach"),
    "dead_code": ("[tool.vulture",),
    "testing_and_verification": ("[tool.pytest", "[tool.mutmut", "[tool.coverage", "[tool.hypothesis"),
}

PACKAGE_JSON_SCRIPT_MARKERS: dict[str, tuple[str, ...]] = {
    "typecheck": ("typecheck", "type-check", "tsc"),
    "lint_and_format": ("lint", "format", "eslint", "biome"),
    "architecture_boundaries": ("depcruise", "dep-cruise", "boundaries", "arch:check"),
    "dead_code": ("knip", "unused", "dead-code", "ts-prune"),
    "testing_and_verification": ("test", "e2e", "check", "validate", "mutate", "mutation"),
}


def glob_match(rel_path: str, pattern: str) -> bool:
    """Match a POSIX relative path against a glob supporting **."""
    rel = rel_path.strip("/")
    pat = pattern.strip("/")
    if not pat:
        return False
    # Convert glob with ** to anchored regex
    parts: list[str] = []
    i = 0
    n = len(pat)
    while i < n:
        if pat[i : i + 3] == "**/":
            parts.append("(?:.*/)?")
            i += 3
        elif pat[i : i + 2] == "**":
            parts.append(".*")
            i += 2
        elif pat[i] == "*":
            parts.append("[^/]*")
            i += 1
        elif pat[i] == "?":
            parts.append("[^/]")
            i += 1
        else:
            parts.append(re.escape(pat[i]))
            i += 1
    return re.fullmatch("".join(parts), rel) is not None


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def classify_surface(rel_path: str) -> str | None:
    p = Path(rel_path)
    name = p.name
    parts = p.parts

    if name in ROOT_INSTRUCTION_NAMES or rel_path == ".github/copilot-instructions.md":
        return "root_instructions"
    if name in RULE_NAMES:
        return "rules"
    for prefix in (".cursor/rules/", ".agents/rules/", ".claude/rules/", ".pi/rules/", ".codex/rules/"):
        if rel_path.startswith(prefix) or f"/{prefix}" in rel_path:
            return "rules"
    if name == "SKILL.md":
        return "skills"
    if any(
        seg in rel_path
        for seg in (".agents/skills/", ".claude/skills/", ".codex/skills/", ".cursor/skills/")
    ) and p.suffix.lower() in {".md", ".mdx", ".txt"}:
        return "skills"
    if len(parts) >= 2 and parts[0] == "skills" and p.suffix.lower() in {".md", ".mdx"}:
        return "skills"
    if name == "hooks.json" or rel_path in {".codex/config.toml", ".claude/settings.json", ".claude/settings.local.json"}:
        return "hooks_config"
    if p.suffix.lower() in {".md", ".mdx"}:
        return "docs_markdown"
    return None


def _is_test_path(rel_path: str) -> bool:
    low = rel_path.lower()
    parts = Path(low).parts
    if any(seg in {"test", "tests", "__tests__", "fixtures", "evals"} for seg in parts):
        return True
    name = Path(low).name
    return name.startswith("test_") or ".test." in name or ".spec." in name or "_test." in name


def find_runtime_code_references(
    root: Path,
    tracked_files: list[str],
    candidate_paths: list[str],
) -> dict[str, list[str]]:
    """Detect code files that appear to load/reference candidate markdown files at runtime."""
    code_files = [
        f for f in tracked_files
        if Path(f).suffix.lower() in CODE_EXTENSIONS and not _is_test_path(f)
    ]
    if not code_files or not candidate_paths:
        return {}

    md_candidates = [
        rel for rel in candidate_paths
        if Path(rel).suffix.lower() in {".md", ".mdx", ".txt"}
    ]
    basename_counts: dict[str, int] = {}
    for rel in md_candidates:
        name = Path(rel).name
        basename_counts[name] = basename_counts.get(name, 0) + 1

    # Inverted index: token -> list of candidate relative paths (O(code_bytes) linear scan)
    index: dict[str, list[str]] = {}
    for rel in md_candidates:
        p = Path(rel)
        toks = [rel]
        if len(p.parts) >= 2:
            toks.append("/".join(p.parts[-2:]))
        if (
            p.name not in GENERIC_DOC_BASENAMES
            and basename_counts.get(p.name, 0) == 1
            and len(p.name) >= 6
        ):
            toks.append(p.name)
        for tok in set(toks):
            index.setdefault(tok, []).append(rel)

    refs: dict[str, list[str]] = {}
    for code_rel in code_files:
        full = root / code_rel
        try:
            if not full.is_file() or full.is_symlink() or full.stat().st_size > MAX_CODE_SCAN_BYTES:
                continue
            text = full.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        matched_cands: set[str] = set()
        for raw_hit in set(MD_REF_RE.findall(text)):
            hit = raw_hit.lstrip("./")
            if hit in index:
                matched_cands.update(index[hit])
            parts = hit.split("/")
            if len(parts) >= 2:
                suffix2 = "/".join(parts[-2:])
                if suffix2 in index:
                    matched_cands.update(index[suffix2])
            base = parts[-1]
            if base in index:
                matched_cands.update(index[base])
        for cand_rel in sorted(matched_cands):
            refs.setdefault(cand_rel, []).append(code_rel)
    return refs


def _probe_json_guardrails(rel: str, name: str, data: dict[str, Any], record: Any) -> None:
    if name == "package.json":
        scripts = data.get("scripts")
        if not isinstance(scripts, dict):
            return
        script_names = [str(k).lower() for k in scripts.keys()]
        for cat, tokens in PACKAGE_JSON_SCRIPT_MARKERS.items():
            matched = [k for k in script_names if any(tok in k for tok in tokens)]
            if matched:
                record(cat, f"{rel} (scripts: {', '.join(sorted(matched)[:3])})")
    elif name == "guardrails.json":
        scopes = data.get("scopes")
        if not isinstance(scopes, list):
            return
        if any(isinstance(s, dict) and s.get("importBoundaries") for s in scopes):
            record("architecture_boundaries", f"{rel} (importBoundaries)")
        if any(isinstance(s, dict) and s.get("deadCode") for s in scopes):
            record("dead_code", f"{rel} (deadCode)")
        if any(isinstance(s, dict) and s.get("complexity") for s in scopes):
            record("lint_and_format", f"{rel} (complexity)")


def _probe_manifest_guardrails(rel: str, full: Path, record: Any) -> None:
    name = Path(rel).name
    if name not in {"pyproject.toml", "package.json", "guardrails.json"}:
        return
    try:
        if not full.is_file() or full.is_symlink() or full.stat().st_size > MAX_CODE_SCAN_BYTES:
            return
        text = full.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return

    if name == "pyproject.toml":
        for cat, markers in PYPROJECT_TOOL_MARKERS.items():
            if any(marker in text for marker in markers):
                hit = next(marker for marker in markers if marker in text)
                record(cat, f"{rel} ({hit.strip('[')})")
        return

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return
    if isinstance(data, dict):
        _probe_json_guardrails(rel, name, data, record)


def probe_guardrails(root: Path, tracked_files: list[str]) -> dict[str, Any]:
    """Read-only probe of existing deterministic L1/L2/L3/L6 guardrails in the repository."""
    hits: dict[str, list[str]] = {cat: [] for cat in GUARDRAIL_CATEGORY_ORDER}
    seen: dict[str, set[str]] = {cat: set() for cat in GUARDRAIL_CATEGORY_ORDER}

    def _record(cat: str, evidence: str) -> None:
        if evidence not in seen[cat]:
            seen[cat].add(evidence)
            hits[cat].append(evidence)

    for rel in sorted(set(tracked_files)):
        if any(glob_match(rel, g) for g in VENDOR_GLOBS):
            continue
        for cat, globs in GUARDRAIL_FILE_GLOBS.items():
            if any(glob_match(rel, g) for g in globs):
                _record(cat, rel)
        _probe_manifest_guardrails(rel, root / rel, _record)

    categories: dict[str, dict[str, Any]] = {}
    present: list[str] = []
    missing: list[str] = []
    for cat in GUARDRAIL_CATEGORY_ORDER:
        entries = sorted(hits[cat])
        categories[cat] = {
            "count": len(entries),
            "sample": entries[:10],
        }
        if entries:
            present.append(cat)
        else:
            missing.append(cat)

    return {
        "categories": categories,
        "present_categories": present,
        "missing_categories": missing,
    }


def _parse_git_status_z(stdout: str) -> tuple[list[str], list[str]]:
    dirty_files: list[str] = []
    untracked_agent_text: list[str] = []
    entries = [e for e in stdout.split("\0") if e]
    i = 0
    while i < len(entries):
        entry = entries[i]
        code = entry[:2]
        path = entry[3:]
        if code.startswith("R") or code.startswith("C"):
            i += 1  # skip original path in rename record
        if code == "??":
            if classify_surface(path) is not None:
                untracked_agent_text.append(path)
        else:
            dirty_files.append(path)
        i += 1
    return dirty_files, untracked_agent_text


def _discover_repository_files(project: Path) -> dict[str, Any]:
    git_top = _git(project, "rev-parse", "--show-toplevel")
    in_git = git_top.returncode == 0
    root = Path(git_top.stdout.strip()).resolve() if in_git else project

    head_sha: str | None = None
    branch: str | None = None
    dirty_files: list[str] = []
    untracked_agent_text: list[str] = []
    tracked_files: list[str] = []

    if in_git:
        head_res = _git(root, "rev-parse", "HEAD")
        if head_res.returncode == 0:
            head_sha = head_res.stdout.strip()
        br_res = _git(root, "rev-parse", "--abbrev-ref", "HEAD")
        if br_res.returncode == 0:
            branch = br_res.stdout.strip()
        ls_res = _git(root, "ls-files", "-z")
        if ls_res.returncode == 0:
            tracked_files = [p for p in ls_res.stdout.split("\0") if p]
        st_res = _git(root, "status", "--porcelain", "-z")
        if st_res.returncode == 0:
            dirty_files, untracked_agent_text = _parse_git_status_z(st_res.stdout)
    else:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in sorted(dirnames) if d not in SKIP_WALK_DIRS]
            for fn in sorted(filenames):
                full = Path(dirpath) / fn
                tracked_files.append(full.relative_to(root).as_posix())

    return {
        "root": root,
        "in_git": in_git,
        "head_sha": head_sha,
        "branch": branch,
        "dirty_files": dirty_files,
        "untracked_agent_text": untracked_agent_text,
        "tracked_files": tracked_files,
    }


def _protection_reasons(rel: str, extra: list[str], refs: list[str]) -> list[str]:
    reasons: list[str] = []
    if any(glob_match(rel, g) for g in HISTORICAL_GLOBS):
        reasons.append("historical_record")
    if any(glob_match(rel, g) for g in VENDOR_GLOBS):
        reasons.append("vendored_or_upstream")
    if any(glob_match(rel, g) or fnmatch.fnmatch(rel, g) for g in extra):
        reasons.append("user_protected")
    if refs:
        reasons.append("runtime_prompt_candidate")
    return reasons


def _build_inventory_items(
    root: Path,
    candidates: list[tuple[str, str]],
    code_refs: dict[str, list[str]],
    dirty_files: list[str],
    extra: list[str],
) -> tuple[list[dict[str, Any]], dict[str, int], dict[str, int], int, int, int]:
    items: list[dict[str, Any]] = []
    category_bytes: dict[str, int] = {}
    category_counts: dict[str, int] = {}
    total_bytes = 0
    auditable_bytes = 0
    protected_bytes = 0
    dirty_set = set(dirty_files)

    for rel, cat in candidates:
        full = root / rel
        if not full.exists() or full.is_dir():
            continue
        try:
            raw = full.read_bytes()
        except OSError:
            continue
        size = len(raw)
        lines = raw.count(b"\n") + (1 if raw and not raw.endswith(b"\n") else 0)
        refs = code_refs.get(rel, [])
        reasons = _protection_reasons(rel, extra, refs)

        is_protected = bool(reasons)
        total_bytes += size
        if is_protected:
            protected_bytes += size
        else:
            auditable_bytes += size
        category_bytes[cat] = category_bytes.get(cat, 0) + size
        category_counts[cat] = category_counts.get(cat, 0) + 1

        items.append({
            "path": rel,
            "category": cat,
            "bytes": size,
            "lines": lines,
            "protected": is_protected,
            "protected_reasons": reasons,
            "referenced_by_code": refs[:5],
            "dirty": rel in dirty_set,
        })

    items.sort(key=lambda x: (-x["bytes"], x["path"]))
    return items, category_bytes, category_counts, total_bytes, auditable_bytes, protected_bytes


def collect_inventory(project_dir: Path, extra_protected: list[str] | None = None) -> dict[str, Any]:
    project = project_dir.resolve()
    extra = extra_protected or []

    repo_state = _discover_repository_files(project)
    root = repo_state["root"]
    tracked_files = repo_state["tracked_files"]
    dirty_files = repo_state["dirty_files"]

    candidates: list[tuple[str, str]] = []
    for rel in sorted(set(tracked_files)):
        cat = classify_surface(rel)
        if cat is not None:
            candidates.append((rel, cat))

    code_refs = find_runtime_code_references(root, tracked_files, [c[0] for c in candidates])
    guardrails = probe_guardrails(root, tracked_files)
    items, category_bytes, category_counts, total_bytes, auditable_bytes, protected_bytes = (
        _build_inventory_items(root, candidates, code_refs, dirty_files, extra)
    )

    return {
        "schema_version": 2,
        "tool": "agent-context-craft/inventory",
        "baseline": {
            "root": str(root),
            "in_git": repo_state["in_git"],
            "branch": repo_state["branch"],
            "head_sha": repo_state["head_sha"],
            "dirty_tracked_count": len(dirty_files),
            "dirty_tracked_sample": dirty_files[:20],
            "untracked_agent_text": repo_state["untracked_agent_text"][:50],
        },
        "summary": {
            "total_files": len(items),
            "total_bytes": total_bytes,
            "auditable_files": sum(1 for x in items if not x["protected"]),
            "auditable_bytes": auditable_bytes,
            "protected_files": sum(1 for x in items if x["protected"]),
            "protected_bytes": protected_bytes,
            "by_category": {
                k: {"files": category_counts[k], "bytes": category_bytes[k]}
                for k in sorted(category_counts)
            },
        },
        "guardrails": guardrails,
        "files": items,
    }


def render_markdown(data: dict[str, Any]) -> str:
    b = data["baseline"]
    s = data["summary"]
    out = [
        "# Agent Context Inventory",
        "",
        f"- **Baseline**: `{b['head_sha'] or 'non-git'}` (branch: `{b['branch'] or 'n/a'}`)",
        f"- **Dirty tracked files**: `{b['dirty_tracked_count']}` | **Untracked agent text**: `{len(b['untracked_agent_text'])}`",
        f"- **Total agent-facing text**: `{s['total_files']}` files (`{s['total_bytes']:,}` bytes) — auditable: `{s['auditable_files']}` (`{s['auditable_bytes']:,}` B), protected: `{s['protected_files']}` (`{s['protected_bytes']:,}` B)",
        "",
        "## By Category",
        "",
        "| Category | Files | Bytes |",
        "| --- | ---: | ---: |",
    ]
    for cat, stats in s["by_category"].items():
        out.append(f"| `{cat}` | {stats['files']} | {stats['bytes']:,} |")

    guardrails = data.get("guardrails") or {}
    g_cats = guardrails.get("categories") or {}
    if g_cats:
        out += [
            "",
            "## Existing Deterministic Guardrails (L2/L3/L6)",
            "",
            "| Layer Surface | Count | Sample Signals |",
            "| --- | ---: | --- |",
        ]
        for cat in GUARDRAIL_CATEGORY_ORDER:
            info = g_cats.get(cat) or {"count": 0, "sample": []}
            sample = ", ".join(f"`{x}`" for x in info.get("sample", [])[:3]) or "_none detected_"
            out.append(f"| `{cat}` | {info.get('count', 0)} | {sample} |")
        missing = guardrails.get("missing_categories") or []
        if missing:
            out.append("")
            out.append(f"- **Unprobed / missing guardrail surfaces**: {', '.join(f'`{m}`' for m in missing)}")

    out += [
        "",
        "## Files (sorted by size)",
        "",
        "| Path | Category | Bytes | Lines | Status | Notes |",
        "| --- | --- | ---: | ---: | --- | --- |",
    ]
    for item in data["files"]:
        status = "PROTECTED" if item["protected"] else "auditable"
        notes: list[str] = []
        if item["protected_reasons"]:
            notes.append(", ".join(item["protected_reasons"]))
        if item["referenced_by_code"]:
            notes.append("refs: " + ", ".join(item["referenced_by_code"][:2]))
        if item["dirty"]:
            notes.append("dirty")
        out.append(
            f"| `{item['path']}` | `{item['category']}` | {item['bytes']:,} | {item['lines']} | {status} | {'; '.join(notes)} |"
        )
    if b["untracked_agent_text"]:
        out += ["", "## Untracked Agent Text (excluded from tracked baseline)", ""]
        for u in b["untracked_agent_text"]:
            out.append(f"- `{u}`")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only inventory of agent-facing text in a repo.")
    parser.add_argument("--project", default=".", help="Repository or directory path (default: .)")
    parser.add_argument("--format", choices=("json", "md"), default="json", help="Output format")
    parser.add_argument("--extra-protected", action="append", default=[], help="Additional glob to protect")
    parser.add_argument("--out", default=None, help="Optional output file path (writes only when given)")
    args = parser.parse_args(argv)

    project = Path(args.project)
    if not project.exists():
        print(json.dumps({"status": "error", "message": f"Path not found: {project}"}), file=sys.stderr)
        return 2

    data = collect_inventory(project, extra_protected=args.extra_protected)
    rendered = json.dumps(data, ensure_ascii=False, indent=2) + "\n" if args.format == "json" else render_markdown(data)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
    else:
        try:
            sys.stdout.write(rendered)
            sys.stdout.flush()
        except BrokenPipeError:
            return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
