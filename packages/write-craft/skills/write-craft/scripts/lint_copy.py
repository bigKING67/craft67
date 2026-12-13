#!/usr/bin/env python3
"""Lightweight zero-dependency Chinese copy & typography linter for write-craft.

Severity tiers:
- error: deterministic typos and unambiguous technical proper-noun casing.
- warning: context-dependent confusables, quantitative logic errors, and buzzword cues.
- style: CJK-Latin/unit spacing and conservative punctuation/quote consistency cues.

Code blocks, inline code, URLs, Markdown link targets, paths, and CLI options are
protected. Lines containing ``<!-- write-craft-lint-disable-line -->`` or
``<!-- copy-lint-disable-line -->`` are skipped.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from md_structure import (
    KIND_HEADING,
    KIND_LIST_ITEM,
    KIND_TEXT,
    ScanLine,
    atomic_write_text,
    collect_markdown_files,
    mask_code_and_urls,
    mask_protected_spans,
    scan_markdown,
)

__all__ = [
    "Violation",
    "format_markdown_typography",
    "lint_markdown_text",
]

IGNORE_MARKERS = ("<!-- write-craft-lint-disable-line -->", "<!-- copy-lint-disable-line -->")
HAN_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
FULLWIDTH_PUNCT = frozenset("，。！？；：、（）「」『』《》【】“”‘’……——")
UNITS = frozenset("B KB MB GB TB PB KiB MiB GiB TiB ms ns μs Hz kHz MHz GHz mm cm km kg °C Mbps Gbps".split())

TYPO_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"阀值"), "应写作「阈值」"),
    (re.compile(r"布署"), "应写作「部署」"),
    (re.compile(r"反回"), "应写作「返回」"),
    (re.compile(r"回朔"), "应写作「回溯」"),
    (re.compile(r"做为"), "应写作「作为」"),
    (re.compile(r"\bembeding\b", re.I), "拼写错误，应写作「embedding」"),
    (re.compile(r"提示工程学"), "通常应写作「提示工程」"),
)

CASING_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?<![A-Za-z0-9_.-])javascript(?![A-Za-z0-9_.-])"), "JavaScript"),
    (re.compile(r"(?<![A-Za-z0-9_.-])typescript(?![A-Za-z0-9_.-])"), "TypeScript"),
    (re.compile(r"(?<![A-Za-z0-9_.-])github(?![A-Za-z0-9_.-])"), "GitHub"),
    (re.compile(r"(?<![A-Za-z0-9_.-])gitlab(?![A-Za-z0-9_.-])"), "GitLab"),
    (re.compile(r"(?<![A-Za-z0-9_.-])postgresql(?![A-Za-z0-9_.-])"), "PostgreSQL"),
    (re.compile(r"(?<![A-Za-z0-9_.-])graphql(?![A-Za-z0-9_.-])"), "GraphQL"),
    (re.compile(r"(?<![A-Za-z0-9_.-])websocket(?![A-Za-z0-9_.-])"), "WebSocket"),
    (re.compile(r"(?<![A-Za-z0-9_.-])grpc(?![A-Za-z0-9_.-])"), "gRPC"),
    (re.compile(r"(?<![A-Za-z0-9_.-])nodejs(?![A-Za-z0-9_.-])", re.I), "Node.js"),
    (re.compile(r"(?<![A-Za-z0-9_.-])chatgpt(?![A-Za-z0-9_.-])"), "ChatGPT"),
    (re.compile(r"(?<![A-Za-z0-9_.-])OpenAI api(?![A-Za-z0-9_.-])"), "OpenAI API"),
    (re.compile(r"(?<![A-Za-z0-9_.-])openai api(?![A-Za-z0-9_.-])"), "OpenAI API"),
)

QUANTITY_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?:缩小|降低|减少)了?\s*\d+(?:\.\d+)?\s*倍"), "中文「倍」只用于增加，减少请改用分数或比例"),
    (re.compile(r"(?:不超过|不高于)\s*\d+(?:\.\d+)?\s*(?:%|个|次|人|万|元|天|小时|分钟|秒)?\s*以上"), "「不超过……以上」语义重复或矛盾，请删去「以上」"),
    (re.compile(r"(?:至少|不低于)\s*\d+(?:\.\d+)?\s*(?:%|个|次|人|万|元|天|小时|分钟|秒)?\s*以下"), "「至少……以下」语义矛盾，请核对上下界"),
    (re.compile(r"翻了\s*[1一]\s*倍"), "「翻了 1 倍」易歧义，建议改为「变为原来的 2 倍」或「增长 100%」"),
    (re.compile(r"预计大约|大约[^，。；\n]{1,10}左右"), "存在重叠约数限定，保留一个即可"),
)

CONTEXT_WORD_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"登陆(?:系统|账号|账户|后台|平台|客户端|账号)"), "核对是否应为「登录」"),
    (re.compile(r"配制(?:参数|文件|环境|项|规则|选项)"), "核对是否应为「配置」"),
    (re.compile(r"起用(?:功能|开关|选项|配置|模式|服务)"), "核对是否应为「启用」"),
    (re.compile(r"截止\s*(?:\d{4}\s*年)?\s*\d{1,2}\s*月(?:\s*\d{1,2}\s*日)?"), "后接时间点时通常应写作「截至」"),
)

BUZZWORD_RE = re.compile(r"赋能|抓手|闭环|拉通|打通|势能|心智|赛道|兜底|落盘|收口|透传")
OPTION_RE = re.compile(r"(?<![A-Za-z0-9_.-])(?:--[A-Za-z][\w-]*|-[A-Za-z])(?=[ \t=]|\d)")
HALFWIDTH_PUNCT_RE = re.compile(r"(?:[,;:!?()](?=[\u3400-\u9fff])|(?<=[\u3400-\u9fff])[,;:!?()])")
ASCII_ELLIPSIS_RE = re.compile(r"(?<=[\u3400-\u9fff])\.{3}(?!\.)|(?<!\.)\.{3}(?=[\u3400-\u9fff])")
STRAIGHT_QUOTE_RE = re.compile(r'(?<=[\u3400-\u9fff])"|"(?=[\u3400-\u9fff])')

TOKEN_RE = re.compile(
    r"(?P<code>(?P<ticks>`+)(?!`).+?(?<!`)(?P=ticks)(?!`))"
    r"|(?P<link>\[(?P<label>[^\[\]`]+)\]\([^()\n]*\))"
    r"|(?P<brand>Node\.js)"
    r"|(?P<literal>(?:[a-zA-Z][a-zA-Z0-9+.-]*://|www\.)\S+"
    r"|(?:/|\.{1,2}/|~/)"
    r"[^\s，。；：！？、（）「」『』【】“”‘’]+"
    r"|(?<![\w.-])[\w.+-]+[/@][^\s，。；：！？、（）「」『』【】“”‘’]+"
    r"|(?<![\w.-])(?!\w*Node\.js)[\w.+-]+\.[a-zA-Z]{2,}(?![a-zA-Z]))"
    r"|(?P<unit>°C|μs)"
    r"|(?P<number>[+-]?\d+(?:[.,]\d+)*)"
    r"|(?P<latin>[A-Za-z][A-Za-z0-9]*(?:[.-][A-Za-z0-9]+)*[+#]*)"
    r"|(?P<space> +)"
    r"|(?P<char>.)"
)

TYPOGRAPHY_MESSAGES: dict[str, str] = {
    "T001": "中文与英文之间留一个半角空格",
    "T002": "中文与数字之间留一个半角空格",
    "T003": "中文与行内代码之间留一个半角空格",
    "T004": "去掉中文全角标点旁的多余空格",
    "T005": "合并正文中的重复空格",
    "T006": "数字与计量单位之间留一个半角空格",
    "T007": "百分号或角度符号紧跟数字",
    "T008": "确认是否应使用中文全角标点",
    "T009": "确认中文省略号是否应改为……",
    "T010": "确认中文引号风格是否统一（避免混用弯引号、直角引号或直引号）",
    "T011": "疑似未包行内代码的命令参数，已跳过该行自动排版",
}


@dataclass(frozen=True)
class Violation:
    path: str
    lineno: int
    col: int
    severity: str
    rule: str
    message: str
    snippet: str


def _is_ignored(line: str, keep: tuple[str, ...]) -> bool:
    if any(marker in line for marker in IGNORE_MARKERS):
        return True
    return any(term and term in line for term in keep)


def _append_regex_matches(
    out: list[Violation],
    path: str,
    lineno: int,
    offset: int,
    masked: str,
    severity: str,
    rule: str,
    pattern: re.Pattern[str],
    message: str,
) -> None:
    for match in pattern.finditer(masked):
        out.append(
            Violation(
                path=path,
                lineno=lineno,
                col=offset + match.start() + 1,
                severity=severity,
                rule=rule,
                message=message,
                snippet=match.group(0),
            )
        )


def _check_copy_line(path: str, row: ScanLine, out: list[Violation]) -> None:
    masked = mask_protected_spans(row.body)
    offset = len(row.prefix)
    for pattern, msg in TYPO_RULES:
        _append_regex_matches(out, path, row.lineno, offset, masked, "error", "E001", pattern, msg)
    for pattern, canonical in CASING_RULES:
        _append_regex_matches(
            out, path, row.lineno, offset, masked, "error", "E002", pattern, f"技术专名建议写作「{canonical}」"
        )
    for pattern, msg in QUANTITY_RULES:
        _append_regex_matches(out, path, row.lineno, offset, masked, "warning", "W001", pattern, msg)
    for pattern, msg in CONTEXT_WORD_RULES:
        _append_regex_matches(out, path, row.lineno, offset, masked, "warning", "W002", pattern, msg)
    _append_regex_matches(
        out,
        path,
        row.lineno,
        offset,
        masked,
        "warning",
        "W003",
        BUZZWORD_RE,
        "疑似空泛黑话，请核对是否可换为具体动作或结果",
    )


def _token_edge(token: re.Match[str], first: bool) -> str:
    kind = token.lastgroup
    if kind == "code":
        return "code"
    if kind in {"unit", "brand", "literal"}:
        return "latin"
    if kind == "number":
        return "number"
    if kind == "latin":
        return "unit" if token.group(0) in UNITS else "latin"
    value = token.group("label") if kind == "link" else token.group(0)
    ch = value[0] if first else value[-1]
    if HAN_RE.match(ch):
        return "han"
    if ch in FULLWIDTH_PUNCT:
        return "punct"
    if ch.isdigit():
        return "number"
    if ch.isascii() and ch.isalpha():
        return "latin"
    return ch


def _desired_gap(left_tok: re.Match[str], right_tok: re.Match[str], gap: str) -> tuple[str, str | None]:
    left = _token_edge(left_tok, first=False)
    right = _token_edge(right_tok, first=True)
    if left == "punct" or right == "punct":
        return ("", "T004" if gap else None)
    if left == "number" and (right_tok.lastgroup == "unit" or right == "unit"):
        return (" ", "T006" if gap != " " else None)
    if left == "number" and right in {"%", "°"}:
        return ("", "T007" if gap else None)
    if left == "han" and right in {"latin", "unit"} or left in {"latin", "unit"} and right == "han":
        return (" ", "T001" if gap != " " else None)
    if left == "han" and right == "number" or left == "number" and right == "han":
        return (" ", "T002" if gap != " " else None)
    if (left == "han" and right == "code") or (left == "code" and right == "han"):
        return (" ", "T003" if gap != " " else None)
    if len(gap) > 1:
        return (" ", "T005")
    return (gap, None)


def _format_typography_body(
    path: str, lineno: int, offset: int, body: str, out: list[Violation]
) -> str:
    visible_without_code = mask_code_and_urls(body)
    if OPTION_RE.search(visible_without_code):
        out.append(Violation(path, lineno, offset + 1, "style", "T011", TYPOGRAPHY_MESSAGES["T011"], body[:40]))
        return body

    tokens = list(TOKEN_RE.finditer(body))
    if not tokens:
        return body

    rebuilt: list[str] = []
    idx = 0
    while idx < len(tokens):
        tok = tokens[idx]
        if tok.lastgroup == "space":
            prev_tok = tokens[idx - 1] if idx > 0 else None
            next_tok = tokens[idx + 1] if idx + 1 < len(tokens) else None
            if prev_tok is not None and next_tok is not None:
                want, rule = _desired_gap(prev_tok, next_tok, tok.group(0))
                if rule:
                    out.append(Violation(path, lineno, offset + tok.start() + 1, "style", rule, TYPOGRAPHY_MESSAGES[rule], tok.group(0)))
                rebuilt.append(want)
            else:
                rebuilt.append(tok.group(0))
            idx += 1
            continue

        rebuilt.append(tok.group(0))
        if idx + 1 < len(tokens) and tokens[idx + 1].lastgroup != "space":
            want, rule = _desired_gap(tok, tokens[idx + 1], "")
            if rule:
                out.append(
                    Violation(
                        path,
                        lineno,
                        offset + tok.end() + 1,
                        "style",
                        rule,
                        TYPOGRAPHY_MESSAGES[rule],
                        tok.group(0) + tokens[idx + 1].group(0),
                    )
                )
                rebuilt.append(want)
        idx += 1
    return "".join(rebuilt)


def _check_advisory_punctuation(path: str, row: ScanLine, out: list[Violation]) -> tuple[bool, bool]:
    masked = mask_protected_spans(row.body)
    offset = len(row.prefix)
    _append_regex_matches(out, path, row.lineno, offset, masked, "style", "T008", HALFWIDTH_PUNCT_RE, TYPOGRAPHY_MESSAGES["T008"])
    _append_regex_matches(out, path, row.lineno, offset, masked, "style", "T009", ASCII_ELLIPSIS_RE, TYPOGRAPHY_MESSAGES["T009"])
    _append_regex_matches(out, path, row.lineno, offset, masked, "style", "T010", STRAIGHT_QUOTE_RE, TYPOGRAPHY_MESSAGES["T010"])
    has_curly = ("“" in masked) or ("”" in masked)
    has_corner = ("「" in masked) or ("」" in masked)
    return has_curly, has_corner


def format_markdown_typography(
    text: str, path: str = "<memory>", keep: tuple[str, ...] = ()
) -> tuple[str, list[Violation]]:
    """Format conservative spacing in visible Markdown prose and return (updated_text, style_issues)."""
    if not text:
        return text, []
    trailing_newline = text.endswith("\n")
    scanned = scan_markdown(text)
    issues: list[Violation] = []
    out_lines: list[str] = []
    seen_curly = False
    seen_corner = False
    first_mixed_line = 0

    for row in scanned:
        if row.kind not in {KIND_TEXT, KIND_LIST_ITEM} or _is_ignored(row.raw, keep):
            out_lines.append(row.raw)
            continue
        updated_body = _format_typography_body(path, row.lineno, len(row.prefix), row.body, issues)
        out_lines.append(row.prefix + updated_body)
        curly, corner = _check_advisory_punctuation(path, row, issues)
        if curly:
            seen_curly = True
        if corner:
            seen_corner = True
        if seen_curly and seen_corner and first_mixed_line == 0:
            first_mixed_line = row.lineno

    if seen_curly and seen_corner:
        issues.append(
            Violation(path, first_mixed_line, 1, "style", "T010", TYPOGRAPHY_MESSAGES["T010"], "“” / 「」")
        )
    rebuilt = "\n".join(out_lines) + ("\n" if trailing_newline else "")
    return rebuilt, issues


def lint_markdown_text(
    text: str,
    path: str = "<memory>",
    include_typography: bool = False,
    keep: tuple[str, ...] = (),
) -> list[Violation]:
    """Run copy rules (and optional typography rules) on Markdown text."""
    violations: list[Violation] = []
    for row in scan_markdown(text):
        if row.kind not in {KIND_TEXT, KIND_LIST_ITEM, KIND_HEADING}:
            continue
        if _is_ignored(row.raw, keep):
            continue
        _check_copy_line(path, row, violations)
    if include_typography:
        _, style_issues = format_markdown_typography(text, path=path, keep=keep)
        violations.extend(style_issues)
    violations.sort(key=lambda item: (item.lineno, item.col, item.rule))
    return violations


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lint Chinese copy rules and conservative Markdown typography.")
    parser.add_argument("targets", nargs="+", help="Markdown files or directories.")
    parser.add_argument("--typography", action="store_true", help="Include Chinese typography and spacing checks.")
    parser.add_argument("--fix", action="store_true", help="Auto-fix conservative typography spacing.")
    parser.add_argument("--diff", action="store_true", help="Preview --fix changes as unified diff without writing.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings and style hints as exit code 2.")
    parser.add_argument("--keep", action="append", default=[], help="Skip lines containing this brand/literal string.")
    parser.add_argument("--json", action="store_true", help="Output findings as JSON.")
    return parser.parse_args(argv)


def _apply_fix(path: Path, keep: tuple[str, ...], preview_diff: bool) -> list[Violation]:
    original = path.read_text(encoding="utf-8")
    updated, issues = format_markdown_typography(original, path=str(path), keep=keep)
    if updated != original:
        second_pass, _ = format_markdown_typography(updated, path=str(path), keep=keep)
        if second_pass != updated:
            raise RuntimeError(f"non-idempotent typography rewrite detected for {path}")
        if preview_diff:
            diff = difflib.unified_diff(
                original.splitlines(keepends=True),
                updated.splitlines(keepends=True),
                fromfile=f"a/{path}",
                tofile=f"b/{path}",
            )
            sys.stdout.writelines(diff)
        else:
            atomic_write_text(path, updated)
            print(f"FIXED {path}")
    return [item for item in issues if item.rule in {"T008", "T009", "T010", "T011"}]


def _emit_report(all_violations: list[Violation], as_json: bool) -> int:
    if as_json:
        print(json.dumps([asdict(item) for item in all_violations], ensure_ascii=False, indent=2))
    else:
        for item in all_violations:
            print(f"{item.path}:{item.lineno}:{item.col}: [{item.severity}] {item.rule} {item.message} ({item.snippet!r})")
    has_error = any(item.severity == "error" for item in all_violations)
    if has_error:
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.diff and not args.fix:
        print("ERROR: --diff must be used together with --fix", file=sys.stderr)
        return 1
    try:
        targets = collect_markdown_files(args.targets)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    keep = tuple(args.keep)
    all_violations: list[Violation] = []
    for path in targets:
        if args.fix:
            advisory = _apply_fix(path, keep, preview_diff=args.diff)
            for item in advisory:
                print(
                    f"{item.path}:{item.lineno}:{item.col}: [{item.severity}] {item.rule} {item.message}",
                    file=sys.stderr,
                )
            all_violations.extend(advisory)
        else:
            text = path.read_text(encoding="utf-8")
            include_typo = args.typography or args.strict
            all_violations.extend(lint_markdown_text(text, path=str(path), include_typography=include_typo, keep=keep))

    if not args.fix:
        code = _emit_report(all_violations, args.json)
        if code:
            return code
        if args.strict and all_violations:
            return 2
        if not args.json and not all_violations:
            print(f"PASS: {len(targets)} file(s) clean")
    elif args.strict and all_violations:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
