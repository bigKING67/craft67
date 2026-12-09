#!/usr/bin/env python3
"""Generate a unified Review-Proof summary across all craft67 packages (L1-L4)."""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import guardrails  # noqa: E402
import versions  # noqa: E402

SCHEMA = "craft67.proof-report.v1"
JS_MUTANT_ID_RE = re.compile(r'\bid:\s*"([a-z0-9_]+)"')
BASELINE_MARKERS = ("_verify_baseline", "verifyBaseline")
MUTATION_SCRIPT_CANDIDATES = (
    "scripts/mutation_check.py",
    "scripts/mutation-check.mjs",
)


def _run_git(root: Path, args: list[str]) -> tuple[int, str]:
    completed = subprocess.run(
        ["git", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    return completed.returncode, completed.stdout.strip()


def _git_metadata(root: Path) -> dict[str, Any]:
    rc_head, head = _run_git(root, ["rev-parse", "HEAD"])
    rc_status, status = _run_git(root, ["status", "--porcelain"])
    rc_shallow, shallow = _run_git(root, ["rev-parse", "--is-shallow-repository"])
    rc_tags, raw_tags = _run_git(root, ["tag", "--list"])
    tags = set(raw_tags.splitlines()) if rc_tags == 0 and raw_tags else set()
    return {
        "available": rc_head == 0 and bool(head),
        "head": head if rc_head == 0 else "",
        "dirty": bool(status) if rc_status == 0 else None,
        "shallow": shallow == "true" if rc_shallow == 0 else False,
        "tags": tags,
    }


def _semver_sort_key(raw: str) -> tuple[int, int, int, int, tuple[tuple[int, int | str], ...], str]:
    core_and_pre = raw.split("+", 1)[0]
    if "-" in core_and_pre:
        core, pre_str = core_and_pre.split("-", 1)
        is_release = 0
        pre_parts: list[tuple[int, int | str]] = []
        for ident in pre_str.split("."):
            if ident.isdigit():
                pre_parts.append((0, int(ident)))
            else:
                pre_parts.append((1, ident))
        pre_key = tuple(pre_parts)
    else:
        core = core_and_pre
        is_release = 1
        pre_key = ()
    parts = core.split(".")
    nums = [int(part) if part.isdigit() else 0 for part in parts[:3]]
    while len(nums) < 3:
        nums.append(0)
    return (nums[0], nums[1], nums[2], is_release, pre_key, raw)


def _latest_package_tag(tags: set[str], package_name: str) -> str | None:
    prefix = f"{package_name}/v"
    matching = [tag for tag in tags if tag.startswith(prefix)]
    if not matching:
        return None
    return max(matching, key=lambda tag: _semver_sort_key(tag[len(prefix) :]))


def _ast_python_mutant_count(script_path: Path) -> int | None:
    tree = ast.parse(script_path.read_text(encoding="utf-8"))
    for node in tree.body:
        value = None
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "MUTANTS":
            value = node.value
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "MUTANTS" for t in node.targets):
            value = node.value
        if isinstance(value, (ast.List, ast.Tuple)):
            if any(isinstance(elt, ast.Starred) for elt in value.elts):
                return None
            return len(value.elts)
    return None


def _discover_mutation_count(package_dir: Path, rel_script: str) -> int:
    script_path = package_dir / rel_script
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    if rel_script.endswith(".py"):
        ast_count = _ast_python_mutant_count(script_path)
        if ast_count is not None:
            return ast_count
        completed = subprocess.run(
            [sys.executable, "-B", str(script_path), "--list"],
            cwd=package_dir,
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if completed.returncode == 0:
            payload = json.loads(completed.stdout)
            if isinstance(payload, list):
                return len(payload)
            if isinstance(payload, dict) and isinstance(payload.get("mutants"), list):
                return len(payload["mutants"])
    elif rel_script.endswith(".mjs"):
        node = shutil.which("node")
        if node:
            completed = subprocess.run(
                [node, str(script_path), "--list"],
                cwd=package_dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if completed.returncode == 0:
                payload = json.loads(completed.stdout)
                if isinstance(payload, list):
                    return len(payload)
        return len(JS_MUTANT_ID_RE.findall(script_path.read_text(encoding="utf-8")))
    return 0


def _mutation_wired_in_checks(package_dir: Path, package_entry: dict[str, Any], rel_script: str) -> bool:
    for command in package_entry.get("checks", []):
        joined = " ".join(command)
        if rel_script in joined or "mutation" in joined:
            return True
    for candidate in (
        package_dir / "scripts" / "check.py",
        package_dir / "scripts" / "release_gate.py",
        package_dir / "scripts" / "validate.py",
        package_dir / "scripts" / "validate.sh",
        package_dir / "scripts" / "verification" / "manifest.mjs",
        package_dir / "tooling" / "validation" / "validate_repo.py",
        package_dir / "Makefile",
        package_dir / "package.json",
    ):
        if candidate.is_file():
            text = candidate.read_text(encoding="utf-8", errors="ignore")
            if "mutation_check" in text or "mutation-check" in text:
                return True
    return False


def _inspect_l3_mutation(package_dir: Path, package_entry: dict[str, Any]) -> dict[str, Any]:
    for rel_script in MUTATION_SCRIPT_CANDIDATES:
        script_path = package_dir / rel_script
        if script_path.is_file():
            source = script_path.read_text(encoding="utf-8")
            return {
                "configured": True,
                "script": rel_script,
                "mutant_count": _discover_mutation_count(package_dir, rel_script),
                "baseline_gated": any(marker in source for marker in BASELINE_MARKERS),
                "wired_in_checks": _mutation_wired_in_checks(package_dir, package_entry, rel_script),
            }
    return {
        "configured": False,
        "script": None,
        "mutant_count": 0,
        "baseline_gated": False,
        "wired_in_checks": False,
    }


def _inspect_l4_dst(package_dir: Path) -> dict[str, Any]:
    files: list[str] = []
    for test_dir_name in ("tests", "test"):
        test_dir = package_dir / test_dir_name
        if not test_dir.is_dir():
            continue
        for path in sorted(test_dir.rglob("*")):
            if path.is_file() and path.suffix in {".py", ".mjs", ".ts"} and "dst" in path.name.lower():
                files.append(path.relative_to(package_dir).as_posix())
    return {
        "configured": bool(files),
        "files": files,
    }


def _run_layout_check(root: Path) -> dict[str, Any]:
    completed = subprocess.run(
        [sys.executable, "-B", str(root / "scripts" / "verify-layout.py")],
        cwd=root,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        payload = {"ok": False, "errors": [completed.stderr.strip() or "verify-layout failed"]}
    payload["ok"] = completed.returncode == 0 and bool(payload.get("ok"))
    return payload


def _guardrail_results(root: Path) -> dict[str, Any]:
    contract = json.loads((root / "contracts" / "guardrails.json").read_text(encoding="utf-8"))
    scopes = [guardrails.evaluate_scope(root, scope) for scope in contract["scopes"]]
    return {
        "ok": all(scope["ok"] for scope in scopes),
        "scopes": scopes,
        "by_name": {scope["name"]: scope for scope in scopes},
    }


def _build_package_row(
    root: Path,
    package_entry: dict[str, Any],
    guardrail_by_name: dict[str, dict[str, Any]],
    git_info: dict[str, Any],
) -> dict[str, Any]:
    name = package_entry["name"]
    package_dir = root / package_entry["path"]
    version, version_errors = versions.inspect_package(root, package_entry)
    expected_tag = f"{name}/v{version}"
    tags = git_info["tags"]
    tag_present: bool | None = (
        None if git_info["shallow"] and not tags else (expected_tag in tags)
    )
    scope = guardrail_by_name.get(name)
    comp_status = scope.get("complexity", {}).get("status") if scope else None
    l2_info = {
        "configured": scope is not None,
        "ok": bool(scope and scope["ok"]),
        "scanned_files": scope["scannedFiles"] if scope else 0,
        "complexity_mode": (
            "none"
            if scope is None
            else comp_status if comp_status in ("delegated", "disabled") else "ast"
        ),
    }
    return {
        "name": name,
        "path": package_entry["path"],
        "version": version,
        "version_ok": not version_errors,
        "version_errors": version_errors,
        "skills_count": len(package_entry.get("skills", [])),
        "expected_tag": expected_tag,
        "tag_present": tag_present,
        "latest_tag": _latest_package_tag(tags, name),
        "offline_checks_count": len(package_entry.get("checks", [])),
        "l2_guardrails": l2_info,
        "l3_mutation": _inspect_l3_mutation(package_dir, package_entry),
        "l4_dst": _inspect_l4_dst(package_dir),
    }


def build_proof_report(root: Path = ROOT) -> dict[str, Any]:
    catalog = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
    git_info = _git_metadata(root)
    layout = _run_layout_check(root)
    l2 = _guardrail_results(root)
    rows = [
        _build_package_row(root, entry, l2["by_name"], git_info)
        for entry in catalog["packages"]
    ]
    version_ok = all(row["version_ok"] for row in rows)
    l2_files = sum(scope["scannedFiles"] for scope in l2["scopes"])
    l3_packages = [row for row in rows if row["l3_mutation"]["configured"]]
    l3_mutants = sum(row["l3_mutation"]["mutant_count"] for row in l3_packages)
    l3_baseline_all = all(row["l3_mutation"]["baseline_gated"] for row in l3_packages)
    l4_packages = [row for row in rows if row["l4_dst"]["configured"]]
    tagged_count = sum(1 for row in rows if row["tag_present"] is True)
    return {
        "schema": SCHEMA,
        "ok": bool(layout["ok"] and l2["ok"] and version_ok),
        "git": {
            "head": git_info["head"],
            "dirty": git_info["dirty"],
            "shallow": git_info["shallow"],
        },
        "summary": {
            "packages": len(rows),
            "skills": sum(row["skills_count"] for row in rows),
            "layout_ok": bool(layout["ok"]),
            "version_parity_ok": version_ok,
            "l2_guardrail_scopes": len(l2["scopes"]),
            "l2_scanned_files": l2_files,
            "l2_ok": l2["ok"],
            "l3_mutation_packages": len(l3_packages),
            "l3_mutants_configured": l3_mutants,
            "l3_all_baseline_gated": l3_baseline_all,
            "l4_dst_packages": len(l4_packages),
            "packages_tagged_at_current_version": tagged_count,
        },
        "root_guardrail_scope": l2["by_name"].get("root-scripts"),
        "packages": rows,
        "boundaries": [
            "Proof inventory summarizes static/offline contract coverage and live L1/L2 verification.",
            "Running proof_report.py does not execute package unit tests, mutations, live browser/host checks, or npm publication.",
        ],
    }


def _tag_cell(row: dict[str, Any]) -> str:
    if row["tag_present"] is True:
        return f"`{row['expected_tag']}`"
    if row["tag_present"] is None:
        return "uninspected (shallow)"
    latest = row["latest_tag"]
    return f"untagged (latest `{latest}`)" if latest else "untagged"


def render_markdown(report: dict[str, Any]) -> str:
    s = report["summary"]
    head_short = report["git"]["head"][:12] if report["git"]["head"] else "unknown"
    status_icon = "PASS" if report["ok"] else "FAIL"
    lines = [
        f"## craft67 Review Proof Matrix ({status_icon})",
        "",
        f"- **HEAD**: `{head_short}` (`dirty={report['git']['dirty']}`)",
        f"- **L1/L2 Static Guardrails**: `{s['l2_guardrail_scopes']}` scopes / `{s['l2_scanned_files']}` files (`ok={s['l2_ok']}`)",
        f"- **L3 Targeted Security Mutation Gates**: `{s['l3_mutation_packages']}` packages / `{s['l3_mutants_configured']}` mutants (`all_baseline_gated={s['l3_all_baseline_gated']}`)",
        f"- **L4 Seeded State-Machine DST**: `{s['l4_dst_packages']}` packages",
        f"- **Catalog & Versions**: `{s['packages']}` packages / `{s['skills']}` skills (`layout_ok={s['layout_ok']}`, `version_parity_ok={s['version_parity_ok']}`)",
        "",
        "| Package | Version | Release Tag | L2 Files | L3 Mutation Gate | L4 DST | Offline Checks |",
        "| --- | --- | --- | ---: | --- | --- | ---: |",
    ]
    for row in report["packages"]:
        l2 = row["l2_guardrails"]
        l2_cell = f"{l2['scanned_files']} ({'ok' if l2['ok'] else 'FAIL'})"
        l3 = row["l3_mutation"]
        if l3["configured"]:
            wired = "wired" if l3["wired_in_checks"] else "manual"
            l3_cell = f"{l3['mutant_count']} mutants ({wired})"
        else:
            l3_cell = "-"
        l4 = row["l4_dst"]
        l4_cell = f"{len(l4['files'])} suite(s)" if l4["configured"] else "-"
        lines.append(
            f"| `{row['name']}` | `{row['version']}` | {_tag_cell(row)} | "
            f"{l2_cell} | {l3_cell} | {l4_cell} | {row['offline_checks_count']} |"
        )
    lines.extend([
        "",
        "> **Scope boundary**: This matrix reports live L1/L2 verification plus configured L3/L4 proof surfaces. "
        "It does not replace per-package test execution, live browser/host verification, or release publication.",
        "",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("json", "markdown"), default="json")
    parser.add_argument("--output", help="Write rendered output to this path.")
    parser.add_argument("--append", action="store_true", help="Append to --output instead of overwriting.")
    parser.add_argument("--check", action="store_true", help="Exit non-zero if layout, versions, or L2 guardrails fail.")
    args = parser.parse_args(argv)
    report = build_proof_report(ROOT)
    rendered = (
        render_markdown(report)
        if args.format == "markdown"
        else json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    if args.output:
        mode = "a" if args.append else "w"
        with Path(args.output).open(mode, encoding="utf-8") as handle:
            handle.write(rendered)
    else:
        sys.stdout.write(rendered)
    if args.check and not report["ok"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
