#!/usr/bin/env python3
"""Unwrap hard-wrapped Chinese Markdown paragraphs into one line per paragraph.

Preserves front matter, fenced/indented code blocks, tables, headings, blockquotes,
HTML blocks, reference definitions, and explicit line breaks.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

from md_structure import (
    KIND_LIST_ITEM,
    KIND_TEXT,
    atomic_write_text,
    collect_markdown_files,
    has_explicit_break,
    has_standalone_marker,
    scan_markdown,
)

__all__ = [
    "FILE_IGNORE_MARKER",
    "join_lines",
    "unwrap_markdown",
]

FILE_IGNORE_MARKER = "<!-- unwrap-disable-file -->"
HAN_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
FULLWIDTH_PUNCT = frozenset("，。！？；：、（）「」『』《》【】“”‘’……——·")
ASCII_WORD_RE = re.compile(r"[A-Za-z0-9`]")


def _is_han(ch: str) -> bool:
    return bool(HAN_RE.match(ch))


def _visible_edge(text: str, from_end: bool) -> str:
    s = text.rstrip() if from_end else text.lstrip()
    if not s:
        return ""
    if from_end:
        if s.endswith("`"):
            return "`"
        s = s.rstrip("*_~")
        return s[-1] if s else ""
    if s.startswith("`"):
        return "`"
    s = s.lstrip("*_~")
    return s[0] if s else ""


def join_lines(left: str, right: str) -> str:
    """Join two wrapped Chinese/bilingual lines with accurate CJK-Latin spacing."""
    left_clean = left.rstrip()
    right_clean = right.lstrip()
    if not left_clean:
        return right_clean
    if not right_clean:
        return left_clean
    tail = _visible_edge(left_clean, from_end=True)
    head = _visible_edge(right_clean, from_end=False)
    if tail in FULLWIDTH_PUNCT or head in FULLWIDTH_PUNCT:
        return left_clean + right_clean
    if _is_han(tail) and _is_han(head):
        return left_clean + right_clean
    if (_is_han(tail) and ASCII_WORD_RE.match(head)) or (ASCII_WORD_RE.match(tail) and _is_han(head)):
        return left_clean + " " + right_clean
    return left_clean + " " + right_clean


def unwrap_markdown(text: str) -> str:
    """Unwrap hard-wrapped paragraphs and list items while keeping blocks intact."""
    if not text or has_standalone_marker(text, FILE_IGNORE_MARKER):
        return text
    trailing_newline = text.endswith("\n")
    scanned = scan_markdown(text)

    out: list[str] = []
    buffer_prefix = ""
    buffer_body: str | None = None

    def flush() -> None:
        nonlocal buffer_prefix, buffer_body
        if buffer_body is not None:
            out.append(buffer_prefix + buffer_body)
            buffer_prefix = ""
            buffer_body = None

    for row in scanned:
        if row.kind == KIND_LIST_ITEM:
            flush()
            buffer_prefix = row.prefix
            buffer_body = row.body
            if has_explicit_break(row.raw):
                flush()
        elif row.kind == KIND_TEXT:
            if buffer_body is None:
                buffer_prefix = ""
                buffer_body = row.body
            else:
                buffer_body = join_lines(buffer_body, row.body)
            if has_explicit_break(row.raw):
                flush()
        else:
            flush()
            out.append(row.raw)

    flush()
    rebuilt = "\n".join(out)
    return rebuilt + ("\n" if trailing_newline else "")


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Unwrap hard-wrapped Chinese Markdown paragraphs.")
    parser.add_argument("targets", nargs="+", help="Markdown files or directories.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Exit 1 if any file has hard-wrapped paragraphs.")
    mode.add_argument("--stdout", action="store_true", help="Print unwrapped result to stdout (single file).")
    mode.add_argument("--diff", action="store_true", help="Show unified diff without modifying files.")
    return parser.parse_args(argv)


def _process_file(path: Path, args: argparse.Namespace) -> bool:
    original = path.read_text(encoding="utf-8")
    updated = unwrap_markdown(original)
    changed = updated != original
    if args.stdout:
        sys.stdout.write(updated)
    elif args.diff and changed:
        diff = difflib.unified_diff(
            original.splitlines(keepends=True),
            updated.splitlines(keepends=True),
            fromfile=f"a/{path}",
            tofile=f"b/{path}",
        )
        sys.stdout.writelines(diff)
    elif args.check:
        if changed:
            print(f"HARD-WRAP {path}")
    elif changed:
        atomic_write_text(path, updated)
        print(f"UPDATED {path}")
    return changed


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    try:
        targets = collect_markdown_files(args.targets)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.stdout and len(targets) != 1:
        print("ERROR: --stdout requires exactly one Markdown file", file=sys.stderr)
        return 1

    changed_count = sum(1 for path in targets if _process_file(path, args))
    if args.check:
        if changed_count:
            print(f"FAIL: {changed_count} file(s) contain hard-wrapped paragraphs")
            return 1
        print(f"PASS: {len(targets)} file(s) checked, no hard-wrapped paragraphs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
