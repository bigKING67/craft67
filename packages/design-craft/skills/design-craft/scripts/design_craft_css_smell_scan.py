#!/usr/bin/env python3
"""Scan frontend files for static CSS/UI implementation smell signals."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
LIB_DIR = SCRIPT_DIR.parent / "lib"
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from design_craft.detector_policy import (
    FRONTEND_MARKUP_SUFFIXES,
    FRONTEND_SCRIPT_SUFFIXES,
    extract_style_blocks,
    is_token_declaration_line,
    is_token_definition_path,
    iter_frontend_files,
    iter_markup_tags,
    strip_comments_preserving_lines,
)

SEVERITY_ORDER = {"info": 1, "medium": 2, "high": 3}

BOOLEAN_USE_STATE_RE = re.compile(
    r"\buseState\s*(?:<\s*boolean\s*>)?\s*\(\s*(?:true|false)\s*\)"
)
MOTION_DECL_RE = re.compile(
    r"(?:@keyframes\b|(?<![\w-])(?:transition|animation)\s*:\s*(?!none\b))",
    re.I,
)
JSX_MOTION_COMPONENT_RE = re.compile(r"<motion\.[A-Za-z0-9_]+\b")
HEX_COLOR_RE = re.compile(r"(?<![A-Za-z0-9_-])#[0-9A-Fa-f]{3,8}\b")
ODD_PX_RE = re.compile(
    r"(?<![\w-])(?:margin|padding|gap|top|right|bottom|left|width|height|min-width|max-width|min-height|max-height|border-radius)\s*:\s*[^;\n]*\b(?:[3579]|1[13579]|2[13579]|3[13579])px"
)
FIXED_WIDTH_RE = re.compile(
    r"(?<![\w-])(?:width|min-width)\s*:\s*(?:[4-9]\d{2,}|1\d{3,})px"
)


def rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def add(
    findings: list[dict],
    root: Path,
    path: Path,
    line: int,
    rule: str,
    severity: str,
    message: str,
    text: str,
) -> None:
    findings.append(
        {
            "source": "design-craft.css-smell",
            "rule": rule,
            "severity": severity,
            "path": rel(path, root),
            "line": line,
            "message": message,
            "snippet": text.strip()[:180],
        }
    )


def _has_reserved_img_dimensions(attrs: str) -> bool:
    if re.search(r"\b(?:width|:width)\s*=", attrs, re.I) and re.search(
        r"\b(?:height|:height)\s*=", attrs, re.I
    ):
        return True
    if re.search(r"\baspect[-:]|\baspectRatio\b|\bfill\b", attrs, re.I):
        return True
    if re.search(r"\bsize-(?:\d|\[)", attrs):
        return True
    return bool(re.search(r"\bw-(?:\d|\[)", attrs) and re.search(r"\bh-(?:\d|\[)", attrs))


def _scan_img_dimensions(
    root: Path, path: Path, text: str, lines: list[str], findings: list[dict]
) -> None:
    if path.suffix.lower() not in FRONTEND_MARKUP_SUFFIXES:
        return
    for tag in iter_markup_tags(text):
        if tag.closing or tag.name.lower() != "img":
            continue
        if _has_reserved_img_dimensions(tag.attrs):
            continue
        line_text = lines[tag.line - 1] if 0 < tag.line <= len(lines) else "<img ...>"
        add(
            findings,
            root,
            path,
            tag.line,
            "img-missing-dimensions",
            "medium",
            "<img> lacks explicit width/height or aspect-ratio reservation; verify it cannot cause layout shift (CLS).",
            line_text,
        )


def _scan_boolean_state_cluster(
    root: Path, path: Path, cleaned: str, lines: list[str], findings: list[dict]
) -> None:
    if path.suffix.lower() not in FRONTEND_SCRIPT_SUFFIXES:
        return
    matches = list(BOOLEAN_USE_STATE_RE.finditer(cleaned))
    if len(matches) < 4:
        return
    line_no = cleaned.count("\n", 0, matches[0].start()) + 1
    line_text = lines[line_no - 1] if 0 < line_no <= len(lines) else matches[0].group(0)
    add(
        findings,
        root,
        path,
        line_no,
        "implicit-boolean-state-cluster",
        "info",
        f"{len(matches)} boolean useState hooks detected in one file; audit for implicit state machines and impossible state combinations.",
        line_text,
    )


def _scan_reduced_motion(
    root: Path,
    path: Path,
    cleaned: str,
    lines: list[str],
    findings: list[dict],
    project_has_reduced_motion: bool,
) -> None:
    for base_line, block in extract_style_blocks(path, cleaned):
        if "prefers-reduced-motion" in block.lower():
            continue
        match = MOTION_DECL_RE.search(block)
        if match is None:
            continue
        line_no = base_line + block.count("\n", 0, match.start())
        line_text = lines[line_no - 1] if 0 < line_no <= len(lines) else match.group(0)
        add(
            findings,
            root,
            path,
            line_no,
            "motion-without-reduced-motion",
            "medium",
            "Stylesheet declares transition/animation without a @media (prefers-reduced-motion) guard.",
            line_text,
        )
        return

    if path.suffix.lower() not in FRONTEND_SCRIPT_SUFFIXES or project_has_reduced_motion:
        return
    lower = cleaned.lower()
    if "usereducedmotion" in lower or "motion-reduce:" in lower or "reducedmotion" in lower:
        return
    jsx_match = JSX_MOTION_COMPONENT_RE.search(cleaned)
    if jsx_match is not None:
        line_no = cleaned.count("\n", 0, jsx_match.start()) + 1
        line_text = lines[line_no - 1] if 0 < line_no <= len(lines) else jsx_match.group(0)
        add(
            findings,
            root,
            path,
            line_no,
            "motion-without-reduced-motion",
            "medium",
            "Motion component detected without an obvious useReducedMotion or MotionConfig reducedMotion guard.",
            line_text,
        )


def _scan_line_smells(
    root: Path,
    path: Path,
    cleaned_lines: list[str],
    raw_lines: list[str],
    findings: list[dict],
    token_def_file: bool,
) -> tuple[int, int]:
    hex_count = 0
    shadow_count = 0
    for index, clean_line in enumerate(cleaned_lines, start=1):
        raw_line = raw_lines[index - 1] if index - 1 < len(raw_lines) else clean_line
        lower = clean_line.lower()
        is_decl = token_def_file or is_token_declaration_line(clean_line)
        is_prose_line = (
            path.suffix.lower() in FRONTEND_MARKUP_SUFFIXES
            and ":" not in clean_line
            and "=" not in clean_line
        )
        carrier_line = (
            re.sub(r">[^<{]*<", "><", clean_line)
            if path.suffix.lower() in FRONTEND_MARKUP_SUFFIXES
            else clean_line
        )
        if not is_decl and not is_prose_line:
            hex_count += len(HEX_COLOR_RE.findall(carrier_line))
            if re.search(r"\bbox-shadow\s*:", lower):
                shadow_count += 1
                add(
                    findings,
                    root,
                    path,
                    index,
                    "shadow-review",
                    "info",
                    "Box shadow detected; verify elevation carries structure rather than decoration.",
                    raw_line,
                )
        if re.search(r"\btransition\s*:\s*all\b|\btransition-all\b", lower):
            add(
                findings,
                root,
                path,
                index,
                "transition-all",
                "medium",
                "Broad transition-all detected; prefer explicit transform/opacity/color properties.",
                raw_line,
            )
        if re.search(r"\bposition\s*:\s*(absolute|fixed)\b", lower) and not re.search(
            r"popover|modal|toast|tooltip|overlay|dropdown|sr-only|visually-hidden",
            lower,
        ):
            add(
                findings,
                root,
                path,
                index,
                "absolute-normal-layout",
                "info",
                "Absolute/fixed positioning may be normal layout; verify it is not a fragile placement hack.",
                raw_line,
            )
        if not lower.lstrip().startswith(("@media", "@container", "@supports")) and FIXED_WIDTH_RE.search(lower):
            add(
                findings,
                root,
                path,
                index,
                "fixed-responsive-width",
                "medium",
                "Large fixed width detected; verify responsive behavior and overflow.",
                raw_line,
            )
        if not is_decl and ODD_PX_RE.search(lower):
            add(
                findings,
                root,
                path,
                index,
                "magic-spacing",
                "info",
                "Odd pixel value in spacing or sizing; prefer the project spacing scale unless justified.",
                raw_line,
            )
    return hex_count, shadow_count


def scan_file(
    root: Path,
    path: Path,
    *,
    project_has_reduced_motion: bool = False,
) -> list[dict]:
    findings: list[dict] = []
    text = path.read_text(encoding="utf-8", errors="ignore")
    raw_lines = text.splitlines()
    cleaned = strip_comments_preserving_lines(text)
    cleaned_lines = cleaned.splitlines()
    token_def_file = is_token_definition_path(path)

    file_hex_count, file_shadow_count = _scan_line_smells(
        root, path, cleaned_lines, raw_lines, findings, token_def_file
    )
    _scan_img_dimensions(root, path, text, raw_lines, findings)
    _scan_boolean_state_cluster(root, path, cleaned, raw_lines, findings)
    _scan_reduced_motion(
        root, path, cleaned, raw_lines, findings, project_has_reduced_motion
    )

    first_line = raw_lines[0] if raw_lines else ""
    if file_hex_count >= 8:
        add(
            findings,
            root,
            path,
            1,
            "hardcoded-color-cluster",
            "medium",
            f"{file_hex_count} hardcoded hex colors detected outside token declarations; prefer semantic tokens.",
            first_line,
        )
    elif file_hex_count > 0:
        add(
            findings,
            root,
            path,
            1,
            "hardcoded-color",
            "info",
            f"{file_hex_count} hardcoded hex color(s) detected; verify tokens are unavailable or intentionally evolved.",
            first_line,
        )

    if file_shadow_count >= 6:
        add(
            findings,
            root,
            path,
            1,
            "shadow-overuse",
            "medium",
            f"{file_shadow_count} box-shadow declarations detected; verify surface hierarchy is not overdecorated.",
            first_line,
        )

    return findings


def _detect_project_reduced_motion_config(files: list[Path]) -> bool:
    for candidate in files:
        if candidate.suffix.lower() not in FRONTEND_SCRIPT_SUFFIXES:
            continue
        text = candidate.read_text(encoding="utf-8", errors="ignore").lower()
        if "motionconfig" in text and "reducedmotion" in text:
            return True
    return False


def should_fail(findings: list[dict], threshold: str) -> bool:
    if threshold == "never":
        return False
    want = SEVERITY_ORDER[threshold]
    return any(SEVERITY_ORDER.get(item["severity"], 0) >= want for item in findings)


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan CSS/UI files for design-craft smell signals.")
    parser.add_argument("--target", default=".", help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON.")
    parser.add_argument("--fail-on", choices=["high", "medium", "info", "never"], default="never")
    args = parser.parse_args()

    root = Path(args.target).expanduser().resolve()
    scan_root = root if root.is_dir() else root.parent
    files = iter_frontend_files(root)
    has_motion_config = _detect_project_reduced_motion_config(files)
    findings: list[dict] = []
    for path in files:
        findings.extend(
            scan_file(scan_root, path, project_has_reduced_motion=has_motion_config)
        )

    payload = {"target": str(root), "finding_count": len(findings), "findings": findings}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"design-craft css smell scan target: {root}")
        print(f"findings: {len(findings)}")
        for item in findings[:80]:
            print(f"- {item['severity']} {item['rule']} {item['path']}:{item['line']} {item['message']}")
        if len(findings) > 80:
            print(f"... {len(findings) - 80} more findings omitted")

    return 1 if should_fail(findings, args.fail_on) else 0


if __name__ == "__main__":
    sys.exit(main())
