#!/usr/bin/env python3
"""Scan frontend files for token bypass and one-off visual values."""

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
    is_token_declaration_line,
    is_token_definition_path,
    iter_frontend_files,
    strip_comments_preserving_lines,
)

SEVERITY_ORDER = {"info": 1, "medium": 2, "high": 3}
TOKEN_HINT_RE = re.compile(r"var\(|theme\(|@theme\b|token|--[a-z0-9-]+|className=|class=", re.I)
LITERAL_COLOR_RE = re.compile(
    r"(?<![A-Za-z0-9_-])#[0-9A-Fa-f]{3,8}\b|\b(?:rgba?|hsla?|oklch)\s*\(",
    re.I,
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
            "source": "design-craft.token-audit",
            "rule": rule,
            "severity": severity,
            "path": rel(path, root),
            "line": line,
            "message": message,
            "snippet": text.strip()[:180],
        }
    )


def _is_style_carrier_line(path: Path, clean_line: str) -> bool:
    if path.suffix.lower() in {".css", ".scss", ".sass", ".less"}:
        return True
    return bool(
        re.search(
            r"(?:style\s*=|class(?:Name)?\s*=|\b(?:color|background|border|fill|stroke|shadow|radius|margin|padding|gap)\s*:)",
            clean_line,
            re.I,
        )
    )


def _collect_non_token_literals(
    path: Path, cleaned_lines: list[str], raw_lines: list[str]
) -> tuple[
    list[tuple[int, str]],
    list[tuple[int, str]],
    list[tuple[int, str]],
    list[tuple[int, str]],
    list[str],
]:
    colors: list[tuple[int, str]] = []
    radii: list[tuple[int, str]] = []
    shadows: list[tuple[int, str]] = []
    spacings: list[tuple[int, str]] = []
    non_decl_hex: list[str] = []

    for index, clean_line in enumerate(cleaned_lines, start=1):
        if is_token_declaration_line(clean_line) or not _is_style_carrier_line(path, clean_line):
            continue
        carrier_line = (
            re.sub(r">[^<{]*<", "><", clean_line)
            if path.suffix.lower() not in {".css", ".scss", ".sass", ".less"}
            else clean_line
        )
        raw_line = raw_lines[index - 1] if index - 1 < len(raw_lines) else clean_line
        line_lower = carrier_line.lower()
        if LITERAL_COLOR_RE.search(carrier_line):
            colors.append((index, raw_line))
            non_decl_hex.extend(
                re.findall(r"(?<![A-Za-z0-9_-])#[0-9A-Fa-f]{6}\b", carrier_line)
            )
        if re.search(r"\bborder-radius\s*:\s*\d+px", line_lower):
            radii.append((index, raw_line))
        if re.search(r"\bbox-shadow\s*:\s*(?!none\b|var\()", line_lower):
            shadows.append((index, raw_line))
        if re.search(r"\b(?:margin|padding|gap)\s*:\s*[^;\n]*\d+px", line_lower):
            spacings.append((index, raw_line))

    return colors, radii, shadows, spacings, non_decl_hex


def scan_file(root: Path, path: Path) -> list[dict]:
    if is_token_definition_path(path):
        return []

    findings: list[dict] = []
    text = path.read_text(encoding="utf-8", errors="ignore")
    raw_lines = text.splitlines()
    cleaned = strip_comments_preserving_lines(text)
    cleaned_lines = cleaned.splitlines()
    lower = cleaned.lower()
    has_token_hints = bool(TOKEN_HINT_RE.search(cleaned))

    (
        literal_color_lines,
        literal_radius_lines,
        literal_shadow_lines,
        literal_spacing_lines,
        non_decl_hex,
    ) = _collect_non_token_literals(path, cleaned_lines, raw_lines)

    first_line = raw_lines[0] if raw_lines else ""
    if has_token_hints:
        for index, line_text in literal_color_lines[:8]:
            add(
                findings,
                root,
                path,
                index,
                "literal-color-with-token-system",
                "medium",
                "Literal color appears outside token declarations in a file using token/class conventions.",
                line_text,
            )
        for index, line_text in literal_radius_lines[:8]:
            add(
                findings,
                root,
                path,
                index,
                "literal-radius-with-token-system",
                "info",
                "Literal radius appears near token/class conventions; verify it belongs to the system scale.",
                line_text,
            )
        for index, line_text in literal_shadow_lines[:8]:
            add(
                findings,
                root,
                path,
                index,
                "literal-shadow-with-token-system",
                "info",
                "Literal shadow appears near token/class conventions; verify it is a reusable elevation token.",
                line_text,
            )
        for index, line_text in literal_spacing_lines[:8]:
            add(
                findings,
                root,
                path,
                index,
                "literal-spacing-with-token-system",
                "info",
                "Literal spacing appears near token/class conventions; verify it follows the project scale.",
                line_text,
            )
    elif len(literal_color_lines) >= 6:
        add(
            findings,
            root,
            path,
            1,
            "unstructured-color-scale",
            "medium",
            "Multiple literal colors and no token hints detected; consider defining semantic color tokens.",
            first_line,
        )

    unique_hex = sorted(set(non_decl_hex))
    if len(unique_hex) >= 10:
        add(
            findings,
            root,
            path,
            1,
            "many-one-off-colors",
            "medium",
            f"{len(unique_hex)} unique hex colors detected outside token declarations; verify against palette drift.",
            first_line,
        )

    if (
        re.search(r"\bprimary\b", lower)
        and re.search(r"\bsecondary\b", lower)
        and len(literal_color_lines) >= 4
    ):
        add(
            findings,
            root,
            path,
            1,
            "semantic-names-plus-literals",
            "medium",
            "Semantic visual names and literal colors coexist; consolidate around role tokens.",
            first_line,
        )

    return findings


def should_fail(findings: list[dict], threshold: str) -> bool:
    if threshold == "never":
        return False
    want = SEVERITY_ORDER[threshold]
    return any(SEVERITY_ORDER.get(item["severity"], 0) >= want for item in findings)


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan frontend files for token bypass signals.")
    parser.add_argument("--target", default=".", help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON.")
    parser.add_argument("--fail-on", choices=["high", "medium", "info", "never"], default="never")
    args = parser.parse_args()

    root = Path(args.target).expanduser().resolve()
    scan_root = root if root.is_dir() else root.parent
    findings: list[dict] = []
    for path in iter_frontend_files(root):
        findings.extend(scan_file(scan_root, path))

    payload = {"target": str(root), "finding_count": len(findings), "findings": findings}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"design-craft token audit target: {root}")
        print(f"findings: {len(findings)}")
        for item in findings[:80]:
            print(f"- {item['severity']} {item['rule']} {item['path']}:{item['line']} {item['message']}")
        if len(findings) > 80:
            print(f"... {len(findings) - 80} more findings omitted")

    return 1 if should_fail(findings, args.fail_on) else 0


if __name__ == "__main__":
    sys.exit(main())
