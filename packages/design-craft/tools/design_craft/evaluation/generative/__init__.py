"""Deterministic and live-browser evaluation for generative UI implementation benchmarks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

from ...repo import REPO_ROOT

SCHEMA = "design-craft.generative-eval-report.v1"
CASE_SCHEMA = "design-craft.generative-case.v1"
REQUIRED_CASE_FILES = (
    "PRODUCT.md",
    "DESIGN.md",
    "prompt.md",
    "contract.json",
    "baseline-slop/index.html",
    "reference-solution/index.html",
)


def _run_static_review(repo_root: Path, target: Path) -> dict[str, Any]:
    script = repo_root / "skills/design-craft/scripts/design_craft_static_review.py"
    result = subprocess.run(
        [sys.executable, "-B", str(script), "--target", str(target), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)


def _run_browser_evidence_audit(repo_root: Path, evidence_path: Path) -> list[str]:
    script = repo_root / "skills/design-craft/scripts/design_craft_browser_evidence.py"
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(script),
            "--validate-evidence-json",
            str(evidence_path),
            "--audit-physical-defects",
            str(evidence_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return []
    return [line for line in result.stderr.splitlines() if line.strip()]


def _contract_pattern_errors(html_text: str, contract: dict[str, Any], label: str) -> list[str]:
    errors: list[str] = []
    for token in contract.get("required_tokens", []):
        if token not in html_text:
            errors.append(f"{label}: missing required token/primitive {token!r}")
    for marker in contract.get("required_markup_patterns", []):
        if marker not in html_text:
            errors.append(f"{label}: missing required markup/state pattern {marker!r}")
    for forbidden in contract.get("forbidden_patterns", []):
        if forbidden in html_text:
            errors.append(f"{label}: contains forbidden pattern {forbidden!r}")
    return errors


def evaluate_case(repo_root: Path, case_dir: Path, *, require_browser_evidence: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    for rel in REQUIRED_CASE_FILES:
        if not (case_dir / rel).is_file():
            errors.append(f"{case_dir.name}: missing required file {rel}")
    if errors:
        return {"case_id": case_dir.name, "ok": False, "errors": errors}

    contract = json.loads((case_dir / "contract.json").read_text(encoding="utf-8"))
    if contract.get("schema") != CASE_SCHEMA:
        errors.append(f"{case_dir.name}: invalid contract schema {contract.get('schema')!r}")
    if contract.get("case_id") != case_dir.name:
        errors.append(f"{case_dir.name}: contract case_id mismatch")

    baseline_path = case_dir / "baseline-slop/index.html"
    reference_path = case_dir / "reference-solution/index.html"

    baseline_review = _run_static_review(repo_root, baseline_path)
    baseline_rules = {
        str(item.get("rule", "")) for item in baseline_review.get("top_findings", [])
    }
    for expected_rule in contract.get("expected_baseline_failures", []):
        if expected_rule not in baseline_rules:
            errors.append(
                f"{case_dir.name}: baseline-slop did not trigger expected red-test rule {expected_rule!r}"
            )
    if (
        baseline_review["summary"]["high"] + baseline_review["summary"]["medium"]
    ) == 0:
        errors.append(f"{case_dir.name}: baseline-slop unexpectedly passed static high/medium gates")

    ref_text = reference_path.read_text(encoding="utf-8")
    errors.extend(_contract_pattern_errors(ref_text, contract, f"{case_dir.name}/reference-solution"))

    reference_review = _run_static_review(repo_root, reference_path)
    if reference_review["summary"]["high"] > 0 or reference_review["summary"]["medium"] > 0:
        errors.append(
            f"{case_dir.name}: reference-solution has high/medium static findings: {reference_review['top_findings']}"
        )

    browser_checked: list[str] = []
    for viewport in ("desktop", "mobile"):
        ev_file = case_dir / f"dom-evidence.{viewport}.json"
        if ev_file.is_file():
            browser_checked.append(viewport)
            errors.extend(_run_browser_evidence_audit(repo_root, ev_file))
        elif require_browser_evidence:
            errors.append(f"{case_dir.name}: missing live browser evidence {ev_file.name}")

    return {
        "case_id": case_dir.name,
        "ok": not errors,
        "baseline_high_medium": baseline_review["summary"]["high"] + baseline_review["summary"]["medium"],
        "reference_high_medium": reference_review["summary"]["high"] + reference_review["summary"]["medium"],
        "browser_viewports_verified": browser_checked,
        "errors": errors,
    }


def evaluate_suite(
    repo_root: Path = REPO_ROOT,
    *,
    generative_root: Path | None = None,
    require_browser_evidence: bool = False,
) -> dict[str, Any]:
    suite_root = generative_root or (repo_root / "evals/generative")
    case_dirs = sorted(
        path for path in suite_root.iterdir()
        if path.is_dir() and not path.name.startswith(("_", "."))
    ) if suite_root.is_dir() else []

    results = [
        evaluate_case(repo_root, case_dir, require_browser_evidence=require_browser_evidence)
        for case_dir in case_dirs
    ]
    errors: list[str] = []
    if len(case_dirs) < 3:
        errors.append(f"expected at least 3 generative benchmark cases under {suite_root}, found {len(case_dirs)}")
    for item in results:
        errors.extend(item["errors"])

    return {
        "schema": SCHEMA,
        "ok": not errors,
        "case_count": len(results),
        "cases": results,
        "errors": errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate generative UI implementation benchmarks.")
    parser.add_argument("--root", default=str(REPO_ROOT / "evals/generative"))
    parser.add_argument("--check", action="store_true", help="Run suite red/green contract verification.")
    parser.add_argument("--require-browser-evidence", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    payload = evaluate_suite(
        REPO_ROOT,
        generative_root=Path(args.root).expanduser().resolve(),
        require_browser_evidence=args.require_browser_evidence,
    )
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif payload["ok"]:
        print(f"generative UI benchmarks verified: {payload['case_count']} cases")
    else:
        print("\n".join(payload["errors"]), file=sys.stderr)
    return 0 if payload["ok"] else 1
