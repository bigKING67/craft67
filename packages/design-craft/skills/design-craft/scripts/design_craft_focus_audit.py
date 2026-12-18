#!/usr/bin/env python3
"""Scan frontend files for static focus and interactive-state risks."""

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
    FRONTEND_STYLE_SUFFIXES,
    iter_frontend_files,
    iter_paired_elements,
    strip_comments_preserving_lines,
)

SEVERITY_ORDER = {"info": 1, "medium": 2, "high": 3}

NON_INTERACTIVE_TAGS = frozenset({"div", "span", "li", "p", "section", "article"})
CLICK_ATTR_RE = re.compile(r"(?:\bonclick|\bon:click|\bv-on:click|@click)\s*=", re.I)
SEMANTIC_ROLE_RE = re.compile(
    r"""\brole\s*=\s*["'](?:button|link|menuitem|option|tab|treeitem|switch|checkbox)["']""",
    re.I,
)
KEYBOARD_HANDLER_RE = re.compile(
    r"(?:\bonkey(?:down|up|press)|\bon:key(?:down|up|press)|\bv-on:key(?:down|up|press)|@key(?:down|up|press))\s*=",
    re.I,
)
STOP_PROPAGATION_ONLY_RE = re.compile(
    r"stopPropagation\s*\(\s*\)",
    re.I,
)
NESTED_INTERACTIVE_RE = re.compile(
    r"<(?:button|a|input|select|textarea)\b",
    re.I,
)
POSITIVE_TABINDEX_RE = re.compile(
    r"""\btabindex\s*=\s*(?:["']\s*[1-9]\d*\s*["']|\{\s*[1-9]\d*\s*\})""",
    re.I,
)
ACCESSIBLE_NAME_ATTR_RE = re.compile(
    r"\b(?::?aria-label|:?aria-labelledby|:?title)\s*=",
    re.I,
)
ICON_MARKUP_RE = re.compile(r"<(?:svg|icon|[a-z0-9_.-]*icon)\b", re.I)
TAG_STRIP_RE = re.compile(r"<[^>]+>")
SR_ONLY_RE = re.compile(r"\b(?:sr-only|visually-hidden)\b", re.I)
FOCUS_STYLE_TOKEN_RE = re.compile(r"focus-visible|:focus\b|focus:|focusring", re.I)
SHARED_FOCUS_PRIMITIVE_RE = re.compile(
    r"(?:^|/)(?:globals?|app|index|base|theme|tokens)\.(?:css|scss|sass|less)$|"
    r"(?:^|/)(?:ui|primitives|components)/(?:button|icon-button|input|select|focus)[A-Za-z0-9_.-]*$",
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
            "source": "design-craft.focus-audit",
            "rule": rule,
            "severity": severity,
            "path": rel(path, root),
            "line": line,
            "message": message,
            "snippet": text.strip()[:180],
        }
    )


def _is_event_boundary_wrapper(attrs: str, body: str) -> bool:
    if STOP_PROPAGATION_ONLY_RE.search(attrs):
        return True
    return bool(
        re.search(r"""\brole\s*=\s*["'](?:dialog|alertdialog|presentation|none)["']""", attrs, re.I)
        and NESTED_INTERACTIVE_RE.search(body)
    )


def _scan_clickable_non_interactive(
    root: Path, path: Path, text: str, lines: list[str], findings: list[dict]
) -> None:
    for tag, body in iter_paired_elements(text, NON_INTERACTIVE_TAGS):
        if not CLICK_ATTR_RE.search(tag.attrs):
            continue
        if SEMANTIC_ROLE_RE.search(tag.attrs) and KEYBOARD_HANDLER_RE.search(tag.attrs):
            continue
        if _is_event_boundary_wrapper(tag.attrs, body):
            continue
        line_text = lines[tag.line - 1] if 0 < tag.line <= len(lines) else tag.attrs
        add(
            findings,
            root,
            path,
            tag.line,
            "clickable-non-interactive",
            "high",
            "Non-interactive element uses click handler without semantic role and keyboard handler; prefer native <button> or <a>.",
            line_text,
        )


def _scan_positive_tabindex(
    root: Path, path: Path, cleaned_lines: list[str], raw_lines: list[str], findings: list[dict]
) -> None:
    for index, clean_line in enumerate(cleaned_lines, start=1):
        if POSITIVE_TABINDEX_RE.search(clean_line):
            raw_line = raw_lines[index - 1] if index - 1 < len(raw_lines) else clean_line
            add(
                findings,
                root,
                path,
                index,
                "positive-tabindex",
                "medium",
                "Positive tabindex overrides natural DOM focus order; use native controls or tabindex=0/-1.",
                raw_line,
            )


def _scan_unlabeled_icon_buttons(
    root: Path, path: Path, text: str, lines: list[str], findings: list[dict]
) -> None:
    for tag, body in iter_paired_elements(text, frozenset({"button"})):
        if ACCESSIBLE_NAME_ATTR_RE.search(tag.attrs) or SR_ONLY_RE.search(body):
            continue
        if not ICON_MARKUP_RE.search(body):
            continue
        if "<title" in body.lower() or "aria-label" in body.lower():
            continue
        visible_copy = re.sub(r"\{[^{}]*\}", "text", TAG_STRIP_RE.sub("", body)).strip()
        if visible_copy:
            continue
        line_text = lines[tag.line - 1] if 0 < tag.line <= len(lines) else "<button>"
        add(
            findings,
            root,
            path,
            tag.line,
            "icon-button-missing-label",
            "medium",
            "Icon-only <button> lacks aria-label, aria-labelledby, title, or visually-hidden text.",
            line_text,
        )


def _detect_project_focus_contract(root: Path, files: list[Path]) -> bool:
    if len(files) <= 1:
        return False
    for candidate in files:
        rel_posix = rel(candidate, root).replace("\\", "/")
        is_shared = (
            candidate.suffix.lower() in FRONTEND_STYLE_SUFFIXES
            or bool(SHARED_FOCUS_PRIMITIVE_RE.search(rel_posix))
        )
        if not is_shared:
            continue
        text = candidate.read_text(encoding="utf-8", errors="ignore")
        if FOCUS_STYLE_TOKEN_RE.search(strip_comments_preserving_lines(text)):
            return True
    return False


def _has_interactive_surface(lower: str) -> bool:
    return bool(
        re.search(r"<(?:button|a|input|select|textarea)\b", lower)
        or re.search(r"\brole=[\"'](?:button|link|tab|menuitem|switch|checkbox)[\"']", lower)
        or re.search(r"(?:\bonclick|\bon:click|@click|\bonkeydown|\bonpointerdown|\bonmousedown)=", lower)
        or re.search(r"\b(?:button|input|select|textarea|a):", lower)
    )


def scan_file(
    root: Path,
    path: Path,
    *,
    project_has_focus_contract: bool = False,
) -> list[dict]:
    findings: list[dict] = []
    text = path.read_text(encoding="utf-8", errors="ignore")
    raw_lines = text.splitlines()
    cleaned = strip_comments_preserving_lines(text)
    cleaned_lines = cleaned.splitlines()
    lower = cleaned.lower()

    for index, clean_line in enumerate(cleaned_lines, start=1):
        line_lower = clean_line.lower()
        raw_line = raw_lines[index - 1] if index - 1 < len(raw_lines) else clean_line
        if re.search(r"\boutline\s*:\s*[\"']?(?:0|none)\b|\boutline-none\b", line_lower):
            surrounding = "\n".join(
                cleaned_lines[max(0, index - 4) : min(len(cleaned_lines), index + 3)]
            ).lower()
            has_focus_replacement = bool(
                re.search(r"focus-visible|outline-offset|ring-|focus:", surrounding)
                or (
                    "box-shadow" in line_lower
                    or (":focus" in surrounding and "box-shadow" in surrounding)
                )
            )
            if not has_focus_replacement:
                add(
                    findings,
                    root,
                    path,
                    index,
                    "outline-none-without-replacement",
                    "high",
                    "outline is removed without an obvious nearby visible focus replacement.",
                    raw_line,
                )
            else:
                add(
                    findings,
                    root,
                    path,
                    index,
                    "outline-none-review",
                    "info",
                    "outline is removed; verify replacement focus style is visible in all themes.",
                    raw_line,
                )

        if (
            re.search(r"\bdisabled\b", line_lower)
            and "opacity" in line_lower
            and not re.search(r"cursor|aria-disabled|not-allowed|data-disabled", line_lower)
        ):
            add(
                findings,
                root,
                path,
                index,
                "disabled-opacity-only",
                "medium",
                "Disabled styling appears opacity-only; verify semantics and non-color state treatment.",
                raw_line,
            )

    if path.suffix.lower() in FRONTEND_MARKUP_SUFFIXES:
        _scan_clickable_non_interactive(root, path, text, raw_lines, findings)
        _scan_positive_tabindex(root, path, cleaned_lines, raw_lines, findings)
        _scan_unlabeled_icon_buttons(root, path, text, raw_lines, findings)

    first_line = raw_lines[0] if raw_lines else ""
    has_local_focus = bool(FOCUS_STYLE_TOKEN_RE.search(lower))
    if _has_interactive_surface(lower) and not has_local_focus and not project_has_focus_contract:
        add(
            findings,
            root,
            path,
            1,
            "interactive-without-focus-style",
            "medium",
            "Interactive markup/selectors detected without an obvious focus-visible or focus style in scope.",
            first_line,
        )

    if "hover" in lower and not has_local_focus and not project_has_focus_contract:
        add(
            findings,
            root,
            path,
            1,
            "hover-without-focus-peer",
            "info",
            "Hover styling appears without a focus peer; verify keyboard users receive equivalent feedback.",
            first_line,
        )

    return findings


def should_fail(findings: list[dict], threshold: str) -> bool:
    if threshold == "never":
        return False
    want = SEVERITY_ORDER[threshold]
    return any(SEVERITY_ORDER.get(item["severity"], 0) >= want for item in findings)


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan frontend files for focus/state risks.")
    parser.add_argument("--target", default=".", help="File or directory to scan.")
    parser.add_argument("--json", action="store_true", help="Emit JSON.")
    parser.add_argument("--fail-on", choices=["high", "medium", "info", "never"], default="never")
    args = parser.parse_args()

    root = Path(args.target).expanduser().resolve()
    scan_root = root if root.is_dir() else root.parent
    files = iter_frontend_files(root)
    has_focus_contract = _detect_project_focus_contract(scan_root, files)
    findings: list[dict] = []
    for path in files:
        findings.extend(
            scan_file(scan_root, path, project_has_focus_contract=has_focus_contract)
        )

    payload = {"target": str(root), "finding_count": len(findings), "findings": findings}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"design-craft focus audit target: {root}")
        print(f"findings: {len(findings)}")
        for item in findings[:80]:
            print(f"- {item['severity']} {item['rule']} {item['path']}:{item['line']} {item['message']}")
        if len(findings) > 80:
            print(f"... {len(findings) - 80} more findings omitted")

    return 1 if should_fail(findings, args.fail_on) else 0


if __name__ == "__main__":
    sys.exit(main())
