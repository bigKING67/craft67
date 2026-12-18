"""Security, local-asset policy, and zero-dependency structural frontend parsing."""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from typing import Any
from urllib.parse import unquote, urlsplit

sys.dont_write_bytecode = True

__all__ = [
    "FRONTEND_MARKUP_SUFFIXES",
    "FRONTEND_SCRIPT_SUFFIXES",
    "FRONTEND_SKIP_DIRS",
    "FRONTEND_STYLE_CARRIER_SUFFIXES",
    "FRONTEND_STYLE_SUFFIXES",
    "FRONTEND_TEXT_SUFFIXES",
    "MAX_HTML_BYTES",
    "MarkupTag",
    "extract_style_blocks",
    "is_token_declaration_line",
    "is_token_definition_path",
    "iter_frontend_files",
    "iter_markup_tags",
    "iter_paired_elements",
    "linked_stylesheet_files",
    "redact_url_userinfo",
    "sanitize_payload",
    "scan_structural_antipatterns",
    "strip_comments_preserving_lines",
]

URL_USERINFO = re.compile(
    r"(?P<prefix>(?:[A-Za-z][A-Za-z0-9+.-]*:)?//)"
    r"(?P<userinfo>[^/@\s<>\"']+)@"
    r"(?P<host>[^\s<>\"']+)"
)
MAX_HTML_BYTES = 1024 * 1024
MAX_SCAN_FILE_BYTES = 400_000

FRONTEND_SKIP_DIRS = frozenset(
    {
        ".git",
        ".next",
        ".nuxt",
        ".svelte-kit",
        ".turbo",
        "build",
        "coverage",
        "dist",
        "node_modules",
        "out",
        "upstreams",
    }
)
FRONTEND_STYLE_SUFFIXES = frozenset({".css", ".scss", ".sass", ".less"})
FRONTEND_STYLE_CARRIER_SUFFIXES = frozenset(
    {".html", ".htm", ".vue", ".svelte", ".astro"}
)
FRONTEND_MARKUP_SUFFIXES = frozenset(
    {".html", ".htm", ".js", ".jsx", ".ts", ".tsx", ".mdx", ".vue", ".svelte", ".astro"}
)
FRONTEND_SCRIPT_SUFFIXES = frozenset(
    {".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro"}
)
FRONTEND_TEXT_SUFFIXES = FRONTEND_STYLE_SUFFIXES | FRONTEND_MARKUP_SUFFIXES

STYLE_BLOCK_RE = re.compile(r"<style\b[^>]*>(?P<body>.*?)</style\s*>", re.I | re.S)
BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/|<!--.*?-->", re.S)
LINE_COMMENT_RE = re.compile(r"(?<![:\w])//[^\n]*")
CUSTOM_PROP_DECL_RE = re.compile(r"^\s*--[A-Za-z0-9_-]+\s*:")
TOKEN_FILE_STEM_RE = re.compile(
    r"(?:^|[._-])(?:tokens?|theme|palette|variables|design-tokens)(?:$|[._-])",
    re.I,
)
TAG_START_RE = re.compile(r"<(?P<closing>/)?(?P<name>[A-Za-z][A-Za-z0-9:._-]*)\b")
CLASS_OR_STYLE_ATTR_RE = re.compile(
    r"""\b(?:class|className|style)\s*=\s*(?:["'](?P<quoted>[^"']*)["']|\{(?P<expr>[^{}]*)\})""",
    re.I,
)
GRADIENT_TEXT_CLASS_RE = re.compile(
    r"\bbg-clip-text\b(?=.*\btext-transparent\b)(?=.*\bbg-(?:gradient-to|linear-to)-[a-z]+\b)",
    re.I,
)
GRADIENT_TEXT_CSS_RE = re.compile(
    r"(?:background(?:-image)?\s*:[^;{}]*linear-gradient[^;{}]*;[^}]*?(?:-webkit-)?background-clip\s*:\s*text|(?:-webkit-)?background-clip\s*:\s*text[^}]*?background(?:-image)?\s*:[^;{}]*linear-gradient)",
    re.I | re.S,
)
AI_PALETTE_CLASS_RE = re.compile(
    r"\bfrom-(?:purple|indigo|violet)-\d{2,3}\b[^\n\"']*?\b(?:via-(?:purple|indigo|violet|pink|fuchsia)-\d{2,3}\b[^\n\"']*?)?\bto-(?:indigo|purple|violet|pink|fuchsia|blue)-\d{2,3}\b",
    re.I,
)
SIDE_ACCENT_CLASS_RE = re.compile(
    r"\bborder-l-(?:[3-8]|\[[3-8]px\])\b",
    re.I,
)
ROUNDED_POSITIVE_CLASS_RE = re.compile(
    r"\brounded(?:-(?!none\b)(?:sm|md|lg|xl|2xl|3xl|\[[1-9][^\]]*\]))?\b",
    re.I,
)


@dataclass(frozen=True)
class MarkupTag:
    """Parsed HTML/JSX/SFC opening or closing tag with balanced attribute expressions."""

    name: str
    attrs: str
    start: int
    end: int
    line: int
    closing: bool
    self_closing: bool


def redact_url_userinfo(value: str) -> str:
    """Redact URL userinfo without masking ordinary email addresses."""
    return URL_USERINFO.sub(
        lambda match: f"{match.group('prefix')}[REDACTED]@{match.group('host')}",
        value,
    )


def sanitize_payload(value: Any) -> Any:
    """Recursively redact URL credentials in detector-controlled JSON."""
    if isinstance(value, str):
        return redact_url_userinfo(value)
    if isinstance(value, list):
        return [sanitize_payload(item) for item in value]
    if isinstance(value, tuple):
        return [sanitize_payload(item) for item in value]
    if isinstance(value, dict):
        return {
            redact_url_userinfo(key) if isinstance(key, str) else key: sanitize_payload(item)
            for key, item in value.items()
        }
    return value


def iter_frontend_files(
    root: Path,
    *,
    suffixes: frozenset[str] = FRONTEND_TEXT_SUFFIXES,
    max_bytes: int = MAX_SCAN_FILE_BYTES,
) -> list[Path]:
    """Return deterministic, size-bounded frontend source files under root."""
    if root.is_file():
        if root.suffix.lower() in suffixes and root.stat().st_size <= max_bytes:
            return [root]
        return []
    if not root.is_dir():
        return []
    matched: list[Path] = []
    for candidate in sorted(root.rglob("*")):
        if not candidate.is_file() or candidate.suffix.lower() not in suffixes:
            continue
        rel_parts = candidate.relative_to(root).parts
        if any(part in FRONTEND_SKIP_DIRS for part in rel_parts):
            continue
        try:
            if candidate.stat().st_size <= max_bytes:
                matched.append(candidate)
        except OSError:
            continue
    return matched


def _blank_preserving_newlines(match: re.Match[str]) -> str:
    chunk = match.group(0)
    return "\n" * chunk.count("\n")


def strip_comments_preserving_lines(text: str) -> str:
    """Remove block, HTML, and single-line comments while preserving 1-based line numbers."""
    without_blocks = BLOCK_COMMENT_RE.sub(_blank_preserving_newlines, text)
    return LINE_COMMENT_RE.sub("", without_blocks)


def extract_style_blocks(path: Path, text: str) -> list[tuple[int, str]]:
    """Extract stylesheet text and 1-based starting line offsets from CSS or SFC/HTML files."""
    suffix = path.suffix.lower()
    if suffix in FRONTEND_STYLE_SUFFIXES:
        return [(1, text)]
    if suffix not in FRONTEND_STYLE_CARRIER_SUFFIXES:
        return []
    blocks: list[tuple[int, str]] = []
    for match in STYLE_BLOCK_RE.finditer(text):
        start_line = text.count("\n", 0, match.start("body")) + 1
        blocks.append((start_line, match.group("body")))
    return blocks


def is_token_definition_path(path: Path) -> bool:
    """Return True when the file path itself represents a dedicated design-token definition module."""
    lower_name = path.name.lower()
    if lower_name.startswith("tailwind.config."):
        return True
    return bool(TOKEN_FILE_STEM_RE.search(path.stem))


def is_token_declaration_line(line_text: str) -> bool:
    """Return True when a line declares a CSS custom property (`--token: value`)."""
    return bool(CUSTOM_PROP_DECL_RE.match(line_text))


def _scan_tag_end(text: str, pos: int) -> int:
    """Find closing `>` of a markup tag while balancing quotes and JSX `{...}` blocks."""
    n = len(text)
    brace_depth = 0
    quote: str | None = None
    i = pos
    while i < n:
        ch = text[i]
        if quote is not None:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
        elif ch == "{":
            brace_depth += 1
        elif ch == "}" and brace_depth > 0:
            brace_depth -= 1
        elif ch == ">" and brace_depth == 0:
            return i
        i += 1
    return -1


def iter_markup_tags(text: str) -> list[MarkupTag]:
    """Parse HTML/JSX/Vue/Svelte tags with balanced attribute braces and exact line numbers."""
    cleaned = strip_comments_preserving_lines(text)
    tags: list[MarkupTag] = []
    cursor = 0
    while True:
        match = TAG_START_RE.search(cleaned, cursor)
        if match is None:
            break
        end = _scan_tag_end(cleaned, match.end())
        if end == -1:
            break
        closing = bool(match.group("closing"))
        raw_attrs = cleaned[match.end() : end]
        stripped_attrs = raw_attrs.rstrip()
        self_closing = (not closing) and stripped_attrs.endswith("/")
        if self_closing:
            raw_attrs = stripped_attrs[:-1]
        line = cleaned.count("\n", 0, match.start()) + 1
        tags.append(
            MarkupTag(
                name=match.group("name"),
                attrs=raw_attrs,
                start=match.start(),
                end=end + 1,
                line=line,
                closing=closing,
                self_closing=self_closing,
            )
        )
        cursor = end + 1
    return tags


def iter_paired_elements(
    text: str,
    target_names: frozenset[str],
) -> list[tuple[MarkupTag, str]]:
    """Yield `(opening_tag, inner_source)` for non-self-closing matching elements."""
    tags = iter_markup_tags(text)
    stack: list[MarkupTag] = []
    results: list[tuple[MarkupTag, str]] = []
    for tag in tags:
        lower = tag.name.lower()
        if lower not in target_names:
            continue
        if tag.self_closing:
            results.append((tag, ""))
            continue
        if not tag.closing:
            stack.append(tag)
            continue
        for idx in range(len(stack) - 1, -1, -1):
            if stack[idx].name.lower() == lower:
                opener = stack.pop(idx)
                results.append((opener, text[opener.end : tag.start]))
                break
    return results


def _carrier_findings_for_tag(tag: MarkupTag, rel_path: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    carriers = [
        (m.group("quoted") or m.group("expr") or "")
        for m in CLASS_OR_STYLE_ATTR_RE.finditer(tag.attrs)
    ]
    if not carriers:
        return findings
    joined = " ".join(carriers)
    if GRADIENT_TEXT_CLASS_RE.search(joined):
        findings.append(
            {
                "source": "design-craft.structural",
                "severity": "warn",
                "rule": "gradient-text",
                "path": rel_path,
                "line": tag.line,
                "message": "Gradient text styling detected on element carrier; avoid decorative gradient headlines unless required by brand authority.",
            }
        )
    if AI_PALETTE_CLASS_RE.search(joined):
        findings.append(
            {
                "source": "design-craft.structural",
                "severity": "info",
                "rule": "ai-color-palette",
                "path": rel_path,
                "line": tag.line,
                "message": "Generic purple/indigo gradient utility detected on style carrier; verify palette comes from project DESIGN.md.",
            }
        )
    if (
        SIDE_ACCENT_CLASS_RE.search(joined)
        and ROUNDED_POSITIVE_CLASS_RE.search(joined)
        and "rounded-none" not in joined.lower()
    ):
        findings.append(
            {
                "source": "design-craft.structural",
                "severity": "info",
                "rule": "border-accent-on-rounded",
                "path": rel_path,
                "line": tag.line,
                "message": "Thick side border combined with rounded corners; prefer uniform hairline border or sharp editorial callout edge.",
            }
        )
    return findings


def scan_structural_antipatterns(path: Path, text: str, rel_path: str) -> list[dict[str, Any]]:
    """Detect high-signal structural UI anti-patterns in style/class carriers without flagging prose."""
    findings: list[dict[str, Any]] = []
    suffix = path.suffix.lower()
    if suffix in FRONTEND_MARKUP_SUFFIXES:
        for tag in iter_markup_tags(text):
            if not tag.closing:
                findings.extend(_carrier_findings_for_tag(tag, rel_path))
    for base_line, block in extract_style_blocks(path, strip_comments_preserving_lines(text)):
        for match in GRADIENT_TEXT_CSS_RE.finditer(block):
            line = base_line + block.count("\n", 0, match.start())
            findings.append(
                {
                    "source": "design-craft.structural",
                    "severity": "warn",
                    "rule": "gradient-text",
                    "path": rel_path,
                    "line": line,
                    "message": "CSS gradient-text (`background-clip: text` with `linear-gradient`) detected; verify brand authority.",
                }
            )
    return findings


class _StylesheetLinks(HTMLParser):
    def __init__(self, *, limit: int) -> None:
        super().__init__(convert_charrefs=True)
        self.limit = limit
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "link" or len(self.hrefs) >= self.limit:
            return
        values = {key.lower(): value or "" for key, value in attrs}
        rel = {part.lower() for part in values.get("rel", "").split()}
        href = values.get("href", "").strip()
        if "stylesheet" in rel and href:
            self.hrefs.append(href)


def _inside(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _has_symlink_component(path: Path, root: Path) -> bool:
    try:
        relative = path.relative_to(root)
    except ValueError:
        return True
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            return True
    return False


def linked_stylesheet_files(
    html_path: Path,
    project_root: Path,
    *,
    asset_root: Path | None = None,
    max_links: int = 64,
) -> tuple[list[Path], list[str]]:
    """Resolve bounded local CSS links without leaving or tunneling through a project."""
    if max_links < 1:
        return [], ["linked stylesheet scan disabled by a non-positive limit"]
    html_path = html_path.expanduser().resolve()
    project_root = project_root.expanduser().resolve()
    asset_root = asset_root.expanduser().resolve() if asset_root is not None else None
    if asset_root is not None and not _inside(asset_root, project_root):
        return [], ["root-relative stylesheet asset root leaves the project boundary"]
    try:
        if html_path.stat().st_size > MAX_HTML_BYTES:
            return [], [f"HTML exceeds the {MAX_HTML_BYTES}-byte linked stylesheet scan bound"]
        source = html_path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return [], [f"unable to read HTML for linked stylesheets: {exc}"]
    parser = _StylesheetLinks(limit=max_links)
    try:
        parser.feed(source)
    except Exception as exc:
        return [], [f"unable to parse linked stylesheets: {exc}"]

    files: list[Path] = []
    issues: list[str] = []
    seen: set[Path] = set()
    for href in parser.hrefs:
        try:
            parsed = urlsplit(href)
        except ValueError:
            issues.append(f"rejected malformed stylesheet URL: {redact_url_userinfo(href)}")
            continue
        if parsed.scheme or parsed.netloc or href.startswith("//"):
            continue
        decoded = unquote(parsed.path)
        if not decoded or "\x00" in decoded:
            issues.append("rejected empty or invalid local stylesheet path")
            continue
        if decoded.startswith("/"):
            if asset_root is None:
                issues.append(
                    f"skipped ambiguous root-relative stylesheet without a package asset root: {decoded}"
                )
                continue
            lexical = asset_root / decoded.lstrip("/")
        else:
            lexical = html_path.parent / decoded
        resolved = lexical.resolve()
        if not _inside(resolved, project_root):
            issues.append(f"rejected stylesheet outside project root: {decoded}")
            continue
        if _has_symlink_component(lexical, project_root):
            issues.append(f"rejected stylesheet through symlink: {decoded}")
            continue
        if resolved.suffix.lower() != ".css" or not resolved.is_file():
            continue
        if resolved not in seen:
            files.append(resolved)
            seen.add(resolved)
    return files, issues
