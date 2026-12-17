#!/usr/bin/env python3
"""Document hygiene checker for write-craft: Han budget, style metrics, links, structure, and carrier targets."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

from md_structure import (
    KIND_HEADING,
    KIND_LIST_ITEM,
    KIND_TEXT,
    KIND_VERBATIM,
    ScanLine,
    collect_markdown_files,
    front_matter_end,
    mask_code_and_urls,
    scan_markdown,
)

__all__ = [
    "DEFAULT_WINDOW",
    "TARGETS",
    "check_document_links",
    "check_markdown_structure",
    "check_prose_style",
    "check_target_format",
    "document_metrics",
    "extract_heading_slugs",
    "github_heading_slug",
]

DEFAULT_WINDOW = 12
TARGETS = ("feishu", "wechat", "blog", "github")
HAN_RE = re.compile(r"[\u4e00-\u9fff]")
CONTRAST_RE = re.compile(r"不是|不代表|不能证明|不等于|并非|不作为|不要求|不阻塞|不影响|仅用于")
INLINE_CODE_RE = re.compile(r"(`+)(.*?)\1")
MD_LINK_RE = re.compile(r"(!?)\[([^\]]*)\]\(([^)\n]+)\)")
EXTERNAL_SCHEME_RE = re.compile(r"^(?:https?://|mailto:|tel:|data:|javascript:)", re.I)
STRIP_INLINE_MD_RE = re.compile(r"`([^`]*)`|\*\*([^*]+)\*\*|\*([^*]+)\*|__([^_]+)__|_([^_]+)_")
SLUG_DROP_RE = re.compile(r"[^\w\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff -]", re.UNICODE)
ATX_LEVEL_RE = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+|$)")
FENCE_OPEN_RE = re.compile(r"^([ \t]*)(?:(?:[-+*]|\d{1,9}[.)])[ \t]+)?(`{3,}|~{3,})(.*)$")
TABLE_SEP_CELL_RE = re.compile(r"^:?-{1,}:?$")
EXTERNAL_URL_RE = re.compile(r"https?://[^\s<>()]+", re.I)
BOLD_BULLET_RE = re.compile(r"^\*\*[^*\n]{1,24}\*\*[：:]")
BOLD_LEADIN_PARA_RE = re.compile(r"^\*\*[^*\n]{8,60}[。！？!?：:]\*\*[ \t]*\S")
SENTENCE_SPLIT_RE = re.compile(r"[。！？!?]+")
AI_CLICHE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ai_warmup", re.compile(r"在当今[^，。；\n]{0,16}(?:时代|背景下)|随着[^，。；\n]{0,16}(?:快速发展|不断深化|持续演进)")),
    ("hollow_antithesis", re.compile(r"(?:不仅(?:仅)?是|不只是)[^，。；\n]{1,24}[，,]?更是|与其说[^，。；\n]{1,20}[，,]?不如说")),
    ("filler_transition", re.compile(r"值得注意的是|不难发现|总而言之|综上所述")),
    ("hollow_elevation", re.compile(r"标志着[^，。；\n]{1,20}迈上|彰显了|没有银弹|任重道远")),
)
SESSION_LEAK_RE = re.compile(
    r"(?:决策|审计|草案|设计稿)\s*[#§第]?\s*\d+"
    r"|(?:上一轮|上轮|本轮)(?:评审|讨论|改写|重组)"
    r"|(?:本文|本次)(?:仅重组表达|未同步修改)"
    r"|\((?:decision|audit)\s+[A-Za-z]?\d+\)"
    r"|a later PR in this stack",
    re.I,
)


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


def _check_heading_levels(scanned: list[ScanLine]) -> list[dict[str, object]]:
    issues: list[dict[str, object]] = []
    prev_level = 0
    for row in scanned:
        if row.kind != KIND_HEADING:
            continue
        match = ATX_LEVEL_RE.match(row.raw)
        if not match:
            continue
        level = len(match.group(1))
        if prev_level and level > prev_level + 1:
            issues.append(
                {
                    "line": row.lineno,
                    "kind": "heading_jump",
                    "detail": f"heading level jumped from H{prev_level} to H{level}",
                }
            )
        prev_level = level
    return issues


def _iter_fenced_blocks(text: str) -> list[tuple[int, str, list[tuple[int, str]]]]:
    lines = text.splitlines()
    fm_end = front_matter_end(lines)
    blocks: list[tuple[int, str, list[tuple[int, str]]]] = []
    open_fence: tuple[int, str, int, str, list[tuple[int, str]]] | None = None
    for idx in range(fm_end, len(lines)):
        line = lines[idx]
        lineno = idx + 1
        if open_fence is not None:
            start_ln, ch, length, info, body = open_fence
            stripped = line.lstrip(" \t")
            run = len(stripped) - len(stripped.lstrip(ch)) if stripped.startswith(ch) else 0
            if run >= length and stripped[run:].strip() == "":
                blocks.append((start_ln, info, body))
                open_fence = None
            else:
                body.append((lineno, line))
            continue
        match = FENCE_OPEN_RE.match(line)
        if match and not (match.group(2)[0] == "`" and "`" in match.group(3)):
            open_fence = (lineno, match.group(2)[0], len(match.group(2)), match.group(3).strip(), [])
    if open_fence is not None:
        blocks.append((open_fence[0], open_fence[3], open_fence[4]))
    return blocks


def _split_table_cells(raw_line: str) -> list[str]:
    stripped = raw_line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|") and not stripped.endswith(r"\|"):
        stripped = stripped[:-1]
    masked = INLINE_CODE_RE.sub(lambda m: "x" * len(m.group(0)), stripped).replace(r"\|", "xx")
    cells: list[str] = []
    start = 0
    for idx, ch in enumerate(masked):
        if ch == "|":
            cells.append(stripped[start:idx].strip())
            start = idx + 1
    cells.append(stripped[start:].strip())
    return cells


def _is_pipe_table_row(line: str) -> bool:
    stripped = line.strip()
    return "|" in stripped and (stripped.startswith("|") or stripped.endswith("|") or stripped.count("|") >= 2)


def _extract_table_blocks(text: str) -> list[list[tuple[int, str]]]:
    lines = text.splitlines()
    fm_end = front_matter_end(lines)
    fenced_lines = {ln for _, _, body in _iter_fenced_blocks(text) for ln, _ in body}
    fence_open_lines = {start_ln for start_ln, _, _ in _iter_fenced_blocks(text)}
    tables: list[list[tuple[int, str]]] = []
    current: list[tuple[int, str]] = []
    for idx in range(fm_end, len(lines)):
        lineno = idx + 1
        line = lines[idx]
        if lineno in fenced_lines or lineno in fence_open_lines or not _is_pipe_table_row(line):
            if len(current) >= 2:
                tables.append(current)
            current = []
            continue
        current.append((lineno, line))
    if len(current) >= 2:
        tables.append(current)
    return tables


def _check_tables(text: str) -> list[dict[str, object]]:
    issues: list[dict[str, object]] = []
    for block in _extract_table_blocks(text):
        header_ln, header_line = block[0]
        sep_ln, sep_line = block[1]
        header_cols = len(_split_table_cells(header_line))
        sep_cells = _split_table_cells(sep_line)
        if not sep_cells or not all(TABLE_SEP_CELL_RE.match(cell) for cell in sep_cells):
            issues.append({"line": sep_ln, "kind": "table_separator", "detail": "invalid GFM table separator row"})
            continue
        if len(sep_cells) != header_cols:
            issues.append(
                {
                    "line": sep_ln,
                    "kind": "table_columns",
                    "detail": f"separator has {len(sep_cells)} columns, header at line {header_ln} has {header_cols}",
                }
            )
        for row_ln, row_line in block[2:]:
            cols = len(_split_table_cells(row_line))
            if cols != header_cols:
                issues.append(
                    {
                        "line": row_ln,
                        "kind": "table_columns",
                        "detail": f"row has {cols} columns, header at line {header_ln} has {header_cols}",
                    }
                )
    return issues


def check_markdown_structure(text: str) -> list[dict[str, object]]:
    """Check heading-level continuity, fenced code language tags, and GFM table column integrity."""
    scanned = scan_markdown(text)
    issues = _check_heading_levels(scanned)
    for start_ln, info, _ in _iter_fenced_blocks(text):
        if not info:
            issues.append(
                {
                    "line": start_ln,
                    "kind": "missing_code_language",
                    "detail": "fenced code block is missing a language identifier",
                }
            )
    issues.extend(_check_tables(text))
    issues.sort(key=lambda item: (int(item["line"]), str(item["kind"])))
    return issues


def _feishu_hints(text: str, scanned: list[ScanLine]) -> list[dict[str, object]]:
    hints: list[dict[str, object]] = []
    if front_matter_end(text.splitlines()) > 0:
        hints.append({"line": 1, "kind": "feishu_frontmatter", "detail": "YAML/TOML front matter should be stripped before importing to Feishu"})
    for row in scanned:
        if row.kind != KIND_LIST_ITEM:
            continue
        indent = len(row.prefix) - len(row.prefix.lstrip(" \t"))
        tabs = row.prefix[:indent].count("\t")
        if indent >= 6 or tabs >= 2:
            hints.append({"line": row.lineno, "kind": "feishu_deep_list", "detail": "list nesting >= 3 levels may render poorly in Feishu"})
    for block in _extract_table_blocks(text):
        cols = len(_split_table_cells(block[0][1]))
        if cols > 5:
            hints.append({"line": block[0][0], "kind": "feishu_wide_table", "detail": f"table has {cols} columns (>5); consider narrowing for Feishu"})
    return hints


def _wechat_hints(text: str, scanned: list[ScanLine]) -> list[dict[str, object]]:
    hints: list[dict[str, object]] = []
    in_ref_section = False
    for row in scanned:
        if row.kind == KIND_HEADING:
            in_ref_section = any(word in row.body for word in ("参考链接", "参考资料", "延伸阅读", "References"))
            continue
        if row.kind == KIND_TEXT and len(HAN_RE.findall(row.body)) > 220:
            hints.append({"line": row.lineno, "kind": "wechat_long_paragraph", "detail": "paragraph exceeds 220 Han chars; consider splitting for mobile screens"})
        if row.kind in {KIND_TEXT, KIND_LIST_ITEM} and not in_ref_section:
            without_code = INLINE_CODE_RE.sub("", row.body)
            if EXTERNAL_URL_RE.search(without_code):
                hints.append({"line": row.lineno, "kind": "wechat_inline_link", "detail": "external link in body is not clickable on WeChat; move URL to a bottom reference list"})
    for block in _extract_table_blocks(text):
        cols = len(_split_table_cells(block[0][1]))
        if cols > 3:
            hints.append({"line": block[0][0], "kind": "wechat_wide_table", "detail": f"table has {cols} columns (>3); consider a list or fewer columns for mobile"})
    for _, _, body in _iter_fenced_blocks(text):
        for ln, code_line in body:
            if len(code_line) > 72:
                hints.append({"line": ln, "kind": "wechat_wide_code", "detail": f"code line length {len(code_line)} (>72) causes horizontal scroll on mobile"})
                break
    return hints


def check_target_format(text: str, target: str) -> list[dict[str, object]]:
    """Return advisory carrier-specific formatting hints for feishu, wechat, blog, or github."""
    scanned = scan_markdown(text)
    if target == "feishu":
        return _feishu_hints(text, scanned)
    if target == "wechat":
        return _wechat_hints(text, scanned)
    return []


def _collect_ai_cliches(scanned: list[ScanLine]) -> list[dict[str, object]]:
    hits: list[dict[str, object]] = []
    for row in scanned:
        if row.kind not in {KIND_TEXT, KIND_LIST_ITEM}:
            continue
        cleaned = mask_code_and_urls(row.body)
        for kind, pattern in AI_CLICHE_PATTERNS:
            for match in pattern.finditer(cleaned):
                hits.append({"line": row.lineno, "kind": kind, "snippet": match.group(0)})
    return hits


def _collect_session_leaks(scanned: list[ScanLine]) -> list[dict[str, object]]:
    hits: list[dict[str, object]] = []
    for row in scanned:
        if row.kind not in {KIND_TEXT, KIND_LIST_ITEM}:
            continue
        cleaned = mask_code_and_urls(row.body)
        for match in SESSION_LEAK_RE.finditer(cleaned):
            hits.append({"line": row.lineno, "kind": "session_leakage", "snippet": match.group(0)})
    return hits


def _analyze_sentences(scanned: list[ScanLine]) -> tuple[dict[str, object], list[dict[str, object]]]:
    lengths: list[int] = []
    hints: list[dict[str, object]] = []
    for row in scanned:
        if row.kind != KIND_TEXT:
            continue
        cleaned = mask_code_and_urls(row.body)
        for segment in SENTENCE_SPLIT_RE.split(cleaned):
            han_len = len(HAN_RE.findall(segment))
            if han_len < 4:
                continue
            lengths.append(han_len)
            if han_len > 65:
                hints.append(
                    {
                        "line": row.lineno,
                        "kind": "overlong_sentence",
                        "detail": f"sentence has {han_len} Han chars (>65); consider splitting for sharper cadence",
                    }
                )
    if not lengths:
        return {"sentence_count": 0, "mean_han": 0.0, "std_han": 0.0, "cv": 0.0}, hints
    mean = sum(lengths) / len(lengths)
    variance = sum((val - mean) ** 2 for val in lengths) / len(lengths)
    std = math.sqrt(variance)
    cv = std / mean if mean else 0.0
    if len(lengths) >= 6 and mean >= 18.0 and cv < 0.22:
        hints.append(
            {
                "line": 1,
                "kind": "monotonous_cadence",
                "detail": f"sentence lengths are overly uniform (mean={mean:.1f}, cv={cv:.2f}); mix short punchy sentences with longer ones",
            }
        )
    summary = {
        "sentence_count": len(lengths),
        "mean_han": round(mean, 1),
        "std_han": round(std, 1),
        "cv": round(cv, 2),
    }
    return summary, hints


def _scan_structure_counts(
    scanned: list[ScanLine],
) -> tuple[int, int, list[int], int, int, list[dict[str, object]]]:
    total_bullets = 0
    bold_bullets = 0
    sections: list[list[int]] = []  # [level, han_count, has_content]
    prose_han = 0
    brick_paragraphs = 0
    hints: list[dict[str, object]] = []
    in_subsection = False
    for row in scanned:
        if row.kind == KIND_HEADING:
            match = ATX_LEVEL_RE.match(row.raw)
            level = len(match.group(1)) if match else 1
            if sections and sections[-1][2] == 0 and level > sections[-1][0]:
                sections.pop()
            in_subsection = level >= 2
            if in_subsection:
                sections.append([level, 0, 0])
            continue
        if row.kind == KIND_LIST_ITEM:
            total_bullets += 1
            if BOLD_BULLET_RE.match(row.body.strip()):
                bold_bullets += 1
        elif row.kind == KIND_TEXT:
            para_han = len(HAN_RE.findall(mask_code_and_urls(row.body)))
            prose_han += para_han
            if para_han > 200:
                brick_paragraphs += 1
                hints.append(
                    {
                        "line": row.lineno,
                        "kind": "brick_paragraph",
                        "detail": f"paragraph has {para_han} Han chars (>200); split at evidence/turn boundaries for screen breathing room",
                    }
                )
            elif para_han > 130 and BOLD_LEADIN_PARA_RE.match(row.body.strip()):
                hints.append(
                    {
                        "line": row.lineno,
                        "kind": "bold_leadin_clump",
                        "detail": f"bold lead-in thesis is glued to a {para_han}-Han body; break into heading/standalone line + new paragraph",
                    }
                )
        if in_subsection and row.kind in {KIND_TEXT, KIND_LIST_ITEM, KIND_VERBATIM}:
            content = row.raw if row.kind == KIND_VERBATIM else row.body
            han = len(HAN_RE.findall(content))
            sections[-1][1] += han
            if han > 0 or content.strip():
                sections[-1][2] = 1
    section_counts = [entry[1] for entry in sections]
    return total_bullets, bold_bullets, section_counts, prose_han, brick_paragraphs, hints


def _analyze_structure_habits(text: str, scanned: list[ScanLine]) -> tuple[dict[str, object], list[dict[str, object]]]:
    total_bullets, bold_bullets, section_counts, prose_han, brick_paragraphs, hints = _scan_structure_counts(scanned)
    tables = _extract_table_blocks(text)
    table_count = len(tables)
    if table_count >= 5 and prose_han > 0 and table_count / (prose_han / 1000) >= 1.4:
        hints.append(
            {
                "line": tables[0][0][0],
                "kind": "table_fatigue",
                "detail": f"{table_count} tables across {prose_han} prose Han chars; replace low-value summary tables with flowing narrative",
            }
        )

    ratio = round(bold_bullets / total_bullets, 2) if total_bullets else 0.0
    if bold_bullets >= 4 and ratio >= 0.7:
        hints.append(
            {
                "line": 1,
                "kind": "bold_bullet_wall",
                "detail": f"{bold_bullets}/{total_bullets} list items use '**label**:' card style; consider flowing prose for arguments",
            }
        )
    subheadings = len(section_counts)
    section_total = sum(section_counts)
    avg_han = round(section_total / subheadings, 1) if subheadings else 0.0
    thin_sections = sum(1 for count in section_counts if count < 35)
    if subheadings >= 4 and ((section_total >= 40 and avg_han < 45.0) or thin_sections >= 3):
        hints.append(
            {
                "line": 1,
                "kind": "fragmented_headings",
                "detail": f"{subheadings} subheadings ({thin_sections} under 35 Han chars, avg {avg_han}); merge thin sections",
            }
        )
    metrics = {
        "total_bullets": total_bullets,
        "bold_bullets": bold_bullets,
        "bold_bullet_ratio": ratio,
        "subheadings": subheadings,
        "avg_han_per_subheading": avg_han,
        "table_count": table_count,
        "brick_paragraphs": brick_paragraphs,
    }
    return metrics, hints


def check_prose_style(text: str) -> dict[str, object]:
    """Return advisory prose-craft diagnostics: AI cliches, session leakage, sentence cadence, bold-bullet walls, table fatigue, and brick paragraphs."""
    scanned = scan_markdown(text)
    cliches = _collect_ai_cliches(scanned)
    leaks = _collect_session_leaks(scanned)
    rhythm, rhythm_hints = _analyze_sentences(scanned)
    habits, habit_hints = _analyze_structure_habits(text, scanned)
    hints = [
        {"line": item["line"], "kind": item["kind"], "detail": f"AI-style cliché detected: {item['snippet']!r}"}
        for item in cliches
    ]
    hints.extend(
        {"line": item["line"], "kind": "session_leakage", "detail": f"authoring-session leakage detected: {item['snippet']!r}"}
        for item in leaks
    )
    hints.extend(rhythm_hints)
    hints.extend(habit_hints)
    hints.sort(key=lambda item: (int(item["line"]), str(item["kind"])))
    return {
        "ai_cliche_count": len(cliches),
        "session_leakage_count": len(leaks),
        "sentence_rhythm": rhythm,
        "structure_habits": habits,
        "hints": hints,
    }


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check Han budget, metrics, links, structure, style, and target format.")
    parser.add_argument("targets", nargs="+", help="Markdown files or directories.")
    parser.add_argument("--max-han", type=int, default=None, help="Fail if Han character count exceeds N.")
    parser.add_argument("--window", type=int, default=DEFAULT_WINDOW, help="Minimum repeated Han passage length.")
    parser.add_argument("--check-links", action="store_true", help="Verify local relative links, images, and anchors.")
    parser.add_argument("--check-structure", action="store_true", help="Check heading jumps, code fence languages, and tables.")
    parser.add_argument("--check-style", action="store_true", help="Emit advisory prose cadence, AI-cliche, and layout-habit diagnostics.")
    parser.add_argument("--target", choices=TARGETS, default=None, help="Check formatting hints for a publishing carrier.")
    parser.add_argument("--json", action="store_true", help="Emit JSON report.")
    return parser.parse_args(argv)


def _evaluate_file(path: Path, args: argparse.Namespace) -> tuple[dict[str, object], bool]:
    text = path.read_text(encoding="utf-8")
    entry = document_metrics(text, window=args.window)
    failed = False
    if args.max_han is not None:
        over = int(entry["han_characters"]) > args.max_han
        entry["max_han_limit"] = args.max_han
        entry["within_max_han"] = not over
        failed = failed or over
    if args.check_links or args.target in {"blog", "github"}:
        broken = check_document_links(path, text)
        entry["broken_links"] = broken
        failed = failed or bool(broken)
    if args.check_structure or args.target is not None:
        structure = check_markdown_structure(text)
        entry["structure_issues"] = structure
        failed = failed or bool(structure)
    if args.check_style:
        entry["style_diagnostics"] = check_prose_style(text)
    if args.target is not None:
        entry["target"] = args.target
        entry["target_hints"] = check_target_format(text, args.target)
    return entry, failed


def _print_human_report(report: dict[str, dict[str, object]]) -> None:
    for file_path, entry in report.items():
        has_fail = (
            entry.get("within_max_han") is False
            or bool(entry.get("broken_links"))
            or bool(entry.get("structure_issues"))
        )
        status = "FAIL" if has_fail else "PASS"
        print(
            f"{status} {file_path}: han={entry['han_characters']} "
            f"contrasts={entry['contrast_phrases']} ({entry['contrast_per_1000_han']}/1k) "
            f"repeats={entry['repeated_passages']}"
        )
        for broken_item in entry.get("broken_links", []):  # type: ignore[union-attr]
            print(f"  BROKEN line {broken_item['line']}: {broken_item['target']} ({broken_item['reason']})")
        for struct_item in entry.get("structure_issues", []):  # type: ignore[union-attr]
            print(f"  STRUCTURE line {struct_item['line']}: [{struct_item['kind']}] {struct_item['detail']}")
        style_diag = entry.get("style_diagnostics")
        if isinstance(style_diag, dict):
            rhythm = style_diag["sentence_rhythm"]
            print(
                f"  STYLE cliches={style_diag['ai_cliche_count']} "
                f"sentences={rhythm['sentence_count']} mean_han={rhythm['mean_han']} cv={rhythm['cv']}"
            )
            for hint_item in style_diag.get("hints", []):
                print(f"  STYLE_HINT line {hint_item['line']}: [{hint_item['kind']}] {hint_item['detail']}")
        for hint_item in entry.get("target_hints", []):  # type: ignore[union-attr]
            print(f"  HINT({entry.get('target')}) line {hint_item['line']}: [{hint_item['kind']}] {hint_item['detail']}")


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
        entry, file_failed = _evaluate_file(path, args)
        report[str(path)] = entry
        failed = failed or file_failed

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        _print_human_report(report)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
