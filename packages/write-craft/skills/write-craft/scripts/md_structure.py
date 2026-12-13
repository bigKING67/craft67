"""Shared Markdown structure scanner and span masker for write-craft scripts."""

from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "KIND_BLANK",
    "KIND_HEADING",
    "KIND_LIST_ITEM",
    "KIND_TEXT",
    "KIND_VERBATIM",
    "SKIP_DIR_NAMES",
    "ScanLine",
    "atomic_write_text",
    "collect_markdown_files",
    "front_matter_end",
    "has_explicit_break",
    "has_standalone_marker",
    "mask_code_and_urls",
    "mask_protected_spans",
    "scan_markdown",
]

KIND_BLANK = "blank"
KIND_HEADING = "heading"
KIND_LIST_ITEM = "list-item"
KIND_TEXT = "text"
KIND_VERBATIM = "verbatim"

SKIP_DIR_NAMES = frozenset({".git", ".venv", "venv", "node_modules", "vendor", "__pycache__"})

FENCE_OPEN_RE = re.compile(r"^([ \t]*)(?:(?:[-+*]|\d{1,9}[.)])[ \t]+)?(`{3,}|~{3,})(.*)$")
LIST_ITEM_RE = re.compile(r"^([ \t]*(?:[-+*]|\d{1,9}[.)])[ \t]+)(.*)$")
ATX_HEADING_RE = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+|$)(.*)$")
SETEXT_RE = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")
THEMATIC_RE = re.compile(r"^ {0,3}(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$")
LINK_DEF_RE = re.compile(r"^ {0,3}\[[^\]]+\]:[ \t]*\S+")
BLOCKQUOTE_RE = re.compile(r"^ {0,3}>")
HTML_OPEN_TAGS = ("pre", "script", "style", "textarea")
HTML_BLOCK_RE = re.compile(
    r"^ {0,3}</?(?:address|article|aside|base|blockquote|body|caption|col|colgroup|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|h[1-6]|head|header|hr|html|iframe|legend|li|link|main|menu|nav|noframes|ol|optgroup|option|p|param|section|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul)(?:[\s/>]|$)",
    re.I,
)
HTML_INLINE_TAG_RE = re.compile(r"""</?[A-Za-z][A-Za-z0-9:-]*(?:[\s/>](?:[^<>"']|"[^"]*"|'[^']*')*)?>""")
AUTOLINK_RE = re.compile(r"<(?:https?://|mailto:)[^<>\s]+>")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>()]+")
PATH_RE = re.compile(r"(?<![A-Za-z0-9_])(?:\.{1,2}/|~/|/[A-Za-z0-9._-]+/)[A-Za-z0-9._/~-]+")
CLI_FLAG_RE = re.compile(r"(?<![A-Za-z0-9_.-])(?:--[A-Za-z][\w-]*(?:=[^\s]+)?|-[A-Za-z])(?=\s|$|[，。；：、）])")
MD_LINK_TARGET_RE = re.compile(r"\]\([^)\n]+\)")


@dataclass(frozen=True)
class ScanLine:
    lineno: int
    raw: str
    kind: str
    prefix: str
    body: str


def front_matter_end(lines: list[str]) -> int:
    """Return index of first line after YAML/TOML front matter, or 0 if absent."""
    if not lines or lines[0].strip() not in {"---", "+++"}:
        return 0
    fence = lines[0].strip()
    for idx in range(1, len(lines)):
        if lines[idx].strip() == fence:
            return idx + 1
    return 0


def has_explicit_break(line: str) -> bool:
    """Return True when a Markdown line ends with an explicit hard line break."""
    return line.endswith("  ") or (line.endswith("\\") and not line.endswith("\\\\"))


def has_standalone_marker(text: str, marker: str) -> bool:
    """Return True if marker appears on its own line outside front matter, fences, and multi-line HTML blocks."""
    lines = text.splitlines()
    fm_end = front_matter_end(lines)
    fence: tuple[str, int] | None = None
    html_end: str | None = None
    for idx, line in enumerate(lines):
        if idx < fm_end:
            continue
        if fence is not None:
            if _match_fence_close(line, fence[0], fence[1]):
                fence = None
            continue
        if html_end is not None:
            if html_end in line.lower():
                html_end = None
            continue
        fence_match = FENCE_OPEN_RE.match(line)
        if fence_match and not (fence_match.group(2)[0] == "`" and "`" in fence_match.group(3)):
            fence = (fence_match.group(2)[0], len(fence_match.group(2)))
            continue
        if line.strip() == marker:
            return True
        end_marker = _html_multiline_end(line)
        if end_marker is not None and end_marker not in line.lower():
            html_end = end_marker
    return False


def _match_fence_close(line: str, char: str, length: int) -> bool:
    stripped = line.lstrip(" \t")
    if not stripped or stripped[0] != char:
        return False
    run = len(stripped) - len(stripped.lstrip(char))
    return run >= length and stripped[run:].strip() == ""


def _html_multiline_end(line: str) -> str | None:
    stripped = line.lstrip(" ")
    if stripped.startswith("<!--"):
        return "-->"
    lower = stripped.lower()
    for tag in HTML_OPEN_TAGS:
        if re.match(rf"^<{tag}(?:[\s>]|$)", lower):
            return f"</{tag}>"
    return None


def _is_table_line(line: str) -> bool:
    stripped = line.strip()
    return "|" in stripped and (stripped.startswith("|") or stripped.endswith("|") or stripped.count("|") >= 2)


def _is_indented_code(line: str, in_list: bool) -> bool:
    if in_list:
        return False
    return line.startswith("    ") or line.startswith("\t")


def _classify_open_line(line: str, in_list: bool) -> tuple[str, str, str]:
    if not line.strip():
        return KIND_BLANK, "", ""
    heading = ATX_HEADING_RE.match(line)
    if heading:
        return KIND_HEADING, line[: len(line) - len(heading.group(2))], heading.group(2)
    if (
        BLOCKQUOTE_RE.match(line)
        or THEMATIC_RE.match(line)
        or SETEXT_RE.match(line)
        or LINK_DEF_RE.match(line)
        or _is_table_line(line)
        or HTML_BLOCK_RE.match(line)
        or _is_indented_code(line, in_list)
    ):
        return KIND_VERBATIM, line, ""
    item = LIST_ITEM_RE.match(line)
    if item:
        return KIND_LIST_ITEM, item.group(1), item.group(2)
    return KIND_TEXT, "", line


def scan_markdown(text: str) -> list[ScanLine]:
    """Classify every line of a Markdown document while tracking multi-line blocks."""
    lines = text.splitlines()
    result: list[ScanLine] = []
    fm_end = front_matter_end(lines)
    fence: tuple[str, int] | None = None
    html_end: str | None = None
    in_list = False

    for idx, line in enumerate(lines):
        lineno = idx + 1
        if idx < fm_end:
            result.append(ScanLine(lineno, line, KIND_VERBATIM, line, ""))
            continue
        if fence is not None:
            result.append(ScanLine(lineno, line, KIND_VERBATIM, line, ""))
            if _match_fence_close(line, fence[0], fence[1]):
                fence = None
            continue
        if html_end is not None:
            result.append(ScanLine(lineno, line, KIND_VERBATIM, line, ""))
            if html_end in line.lower():
                html_end = None
            continue

        fence_match = FENCE_OPEN_RE.match(line)
        if fence_match and not (fence_match.group(2)[0] == "`" and "`" in fence_match.group(3)):
            fence = (fence_match.group(2)[0], len(fence_match.group(2)))
            result.append(ScanLine(lineno, line, KIND_VERBATIM, line, ""))
            continue

        end_marker = _html_multiline_end(line)
        if end_marker is not None:
            result.append(ScanLine(lineno, line, KIND_VERBATIM, line, ""))
            if end_marker not in line.lower():
                html_end = end_marker
            continue

        kind, prefix, body = _classify_open_line(line, in_list)
        if kind == KIND_LIST_ITEM:
            in_list = True
        elif kind in {KIND_BLANK, KIND_HEADING, KIND_VERBATIM}:
            in_list = False
        result.append(ScanLine(lineno, line, kind, prefix, body))
    return result


def _mask_inline_code(chars: list[str]) -> None:
    text = "".join(chars)
    runs = list(re.finditer(r"`+", text))
    idx = 0
    while idx < len(runs):
        opening = runs[idx]
        length = len(opening.group(0))
        close_idx = idx + 1
        while close_idx < len(runs) and len(runs[close_idx].group(0)) != length:
            close_idx += 1
        if close_idx < len(runs):
            for pos in range(opening.start(), runs[close_idx].end()):
                chars[pos] = " "
            idx = close_idx + 1
        else:
            idx += 1


def _mask_regex(chars: list[str], pattern: re.Pattern[str]) -> None:
    text = "".join(chars)
    for match in pattern.finditer(text):
        for pos in range(match.start(), match.end()):
            chars[pos] = " "


def mask_code_and_urls(line: str) -> str:
    """Replace inline code, autolinks, HTML tags, link targets, and URLs with spaces."""
    chars = list(line)
    _mask_inline_code(chars)
    for pattern in (AUTOLINK_RE, HTML_INLINE_TAG_RE, MD_LINK_TARGET_RE, URL_RE):
        _mask_regex(chars, pattern)
    return "".join(chars)


def mask_protected_spans(line: str) -> str:
    """Replace inline code, URLs, link targets, HTML tags, paths, and CLI flags with spaces."""
    chars = list(mask_code_and_urls(line))
    for pattern in (PATH_RE, CLI_FLAG_RE):
        _mask_regex(chars, pattern)
    return "".join(chars)


def collect_markdown_files(raw_targets: list[str]) -> list[Path]:
    """Collect sorted Markdown files from explicit files or directories."""
    found: dict[Path, Path] = {}
    for raw in raw_targets:
        target = Path(raw)
        if target.is_file():
            found[target.resolve()] = target
            continue
        if not target.is_dir():
            raise FileNotFoundError(f"target does not exist: {raw}")
        for dirpath, dirnames, filenames in os.walk(target, topdown=True):
            dirnames[:] = sorted(name for name in dirnames if name not in SKIP_DIR_NAMES)
            parent = Path(dirpath)
            for name in filenames:
                if name.endswith(".md"):
                    path = parent / name
                    found[path.resolve()] = path
    return [found[key] for key in sorted(found)]


def atomic_write_text(path: Path, text: str) -> None:
    """Write UTF-8 text atomically to avoid partial writes."""
    parent = path.parent
    fd, tmp_name = tempfile.mkstemp(prefix=".wc-tmp-", dir=str(parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(tmp_path, path)
    except BaseException:
        if tmp_path.exists():
            tmp_path.unlink()
        raise
