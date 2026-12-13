#!/usr/bin/env python3
"""Document hygiene checker for write-craft: Han budget, defensive density, repeats, and local links."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

from md_structure import (
    KIND_HEADING,
    KIND_VERBATIM,
    collect_markdown_files,
    scan_markdown,
)

__all__ = [
    "DEFAULT_WINDOW",
    "check_document_links",
    "document_metrics",
    "extract_heading_slugs",
    "github_heading_slug",
]

DEFAULT_WINDOW = 12
HAN_RE = re.compile(r"[\u4e00-\u9fff]")
CONTRAST_RE = re.compile(r"不是|不代表|不能证明|不等于|并非|不作为|不要求|不阻塞|不影响|仅用于")
INLINE_CODE_RE = re.compile(r"(`+)(.*?)\1")
MD_LINK_RE = re.compile(r"(!?)\[([^\]]*)\]\(([^)\n]+)\)")
EXTERNAL_SCHEME_RE = re.compile(r"^(?:https?://|mailto:|tel:|data:|javascript:)", re.I)
STRIP_INLINE_MD_RE = re.compile(r"`([^`]*)`|\*\*([^*]+)\*\*|\*([^*]+)\*|__([^_]+)__|_([^_]+)_")
SLUG_DROP_RE = re.compile(r"[^\w\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff -]", re.UNICODE)


def _repeated_passages(text: str, window: int) -> list[str]:
    han = "".join(HAN_RE.findall(text))
    if len(han) < window * 2:
        return []
    starts = range(len(han) - window + 1)
    counts = Counter(han[i : i + window] for i in starts)
    found: list[str] = []
    idx = 0
    while idx < len(starts):
        if counts[han[idx : idx + window]] < 2:
            idx += 1
            continue
        end = idx
        while end + 1 < len(starts) and counts[han[end + 1 : end + 1 + window]] >= 2:
            end += 1
        passage = han[idx : end + window]
        if not any(passage in seen for seen in found):
            found.append(passage)
        idx = end + 1
    return found


def document_metrics(text: str, window: int = DEFAULT_WINDOW) -> dict[str, object]:
    """Compute exact character counts, defensive contrast density, and repeated Han passages."""
    han_count = len(HAN_RE.findall(text))
    contrasts = CONTRAST_RE.findall(text)
    repeats = _repeated_passages(text, window)
    non_ws = len(re.sub(r"\s+", "", text))
    return {
        "han_characters": han_count,
        "total_characters": len(text),
        "non_whitespace_characters": non_ws,
        "lines": len(text.splitlines()),
        "contrast_phrases": len(contrasts),
        "contrast_per_1000_han": round(len(contrasts) * 1000 / han_count, 1) if han_count else 0.0,
        "contrast_breakdown": dict(Counter(contrasts).most_common()),
        "repeated_passages": len(repeats),
        "repeated_examples": repeats[:10],
    }


def _strip_inline_heading_syntax(raw_heading: str) -> str:
    cleaned = re.sub(r"\s+#+\s*$", "", raw_heading.strip())
    cleaned = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", cleaned)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
    cleaned = STRIP_INLINE_MD_RE.sub(lambda m: next(g for g in m.groups() if g is not None), cleaned)
    return cleaned.strip()


def github_heading_slug(raw_heading: str) -> str:
    """Convert a Markdown heading into its GitHub-style anchor slug."""
    plain = _strip_inline_heading_syntax(raw_heading).lower()
    cleaned = SLUG_DROP_RE.sub("", plain)
    return cleaned.replace(" ", "-")


def extract_heading_slugs(text: str) -> set[str]:
    """Extract all unique GitHub-style heading anchors from Markdown text."""
    seen: Counter[str] = Counter()
    slugs: set[str] = set()
    for row in scan_markdown(text):
        if row.kind != KIND_HEADING:
            continue
        base = github_heading_slug(row.body)
        if not base:
            continue
        count = seen[base]
        seen[base] += 1
        slugs.add(base if count == 0 else f"{base}-{count}")
    return slugs


def _split_link_target(raw_target: str) -> str:
    target = raw_target.strip()
    if target.startswith("<") and ">" in target:
        return target[1 : target.index(">")].strip()
    return target.split()[0] if target else ""


def _validate_target(
    source_path: Path,
    lineno: int,
    raw_target: str,
    self_slugs: set[str],
    slug_cache: dict[Path, set[str]],
) -> dict[str, object] | None:
    target = _split_link_target(raw_target)
    if not target or EXTERNAL_SCHEME_RE.match(target):
        return None
    file_part, _, fragment = target.partition("#")
    file_part = unquote(file_part.split("?", 1)[0])
    anchor = unquote(fragment).lower() if fragment else ""

    if not file_part:
        if anchor and anchor not in self_slugs:
            return {"line": lineno, "target": target, "reason": f"missing in-page anchor #{anchor}"}
        return None

    resolved = (source_path.parent / file_part).resolve()
    if not resolved.exists():
        return {"line": lineno, "target": target, "reason": "target file does not exist"}
    if anchor and resolved.is_file() and resolved.suffix.lower() == ".md":
        if resolved not in slug_cache:
            slug_cache[resolved] = extract_heading_slugs(resolved.read_text(encoding="utf-8"))
        if anchor not in slug_cache[resolved]:
            return {"line": lineno, "target": target, "reason": f"missing anchor #{anchor} in {file_part}"}
    return None


def check_document_links(path: Path, text: str) -> list[dict[str, object]]:
    """Verify local relative file/image targets and Markdown heading anchors."""
    self_slugs = extract_heading_slugs(text)
    slug_cache: dict[Path, set[str]] = {path.resolve(): self_slugs}
    broken: list[dict[str, object]] = []
    for row in scan_markdown(text):
        if row.kind == KIND_VERBATIM:
            continue
        without_code = INLINE_CODE_RE.sub(lambda m: " " * len(m.group(0)), row.raw)
        for match in MD_LINK_RE.finditer(without_code):
            issue = _validate_target(path, row.lineno, match.group(3), self_slugs, slug_cache)
            if issue is not None:
                broken.append(issue)
    return broken


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check Han budget, defensive phrasing, repeats, and local links.")
    parser.add_argument("targets", nargs="+", help="Markdown files or directories.")
    parser.add_argument("--max-han", type=int, default=None, help="Fail if Han character count exceeds N.")
    parser.add_argument("--window", type=int, default=DEFAULT_WINDOW, help="Minimum repeated Han passage length.")
    parser.add_argument("--check-links", action="store_true", help="Verify local relative links, images, and anchors.")
    parser.add_argument("--json", action="store_true", help="Emit JSON report.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.window < 4:
        print("ERROR: --window must be at least 4", file=sys.stderr)
        return 1
    if args.max_han is not None and args.max_han < 1:
        print("ERROR: --max-han must be at least 1", file=sys.stderr)
        return 1
    try:
        targets = collect_markdown_files(args.targets)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    report: dict[str, dict[str, object]] = {}
    failed = False
    for path in targets:
        text = path.read_text(encoding="utf-8")
        entry = document_metrics(text, window=args.window)
        if args.max_han is not None:
            over = int(entry["han_characters"]) > args.max_han
            entry["max_han_limit"] = args.max_han
            entry["within_max_han"] = not over
            failed = failed or over
        if args.check_links:
            broken = check_document_links(path, text)
            entry["broken_links"] = broken
            failed = failed or bool(broken)
        report[str(path)] = entry

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for file_path, entry in report.items():
            status = "PASS"
            if entry.get("within_max_han") is False or entry.get("broken_links"):
                status = "FAIL"
            print(
                f"{status} {file_path}: han={entry['han_characters']} "
                f"contrasts={entry['contrast_phrases']} ({entry['contrast_per_1000_han']}/1k) "
                f"repeats={entry['repeated_passages']}"
            )
            for broken_item in entry.get("broken_links", []):  # type: ignore[union-attr]
                print(f"  BROKEN line {broken_item['line']}: {broken_item['target']} ({broken_item['reason']})")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
