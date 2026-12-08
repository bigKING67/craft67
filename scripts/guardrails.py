#!/usr/bin/env python3
"""Zero-dependency L2 static guardrails for craft67: import boundaries, dead code, and complexity."""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTRACT = ROOT / "contracts/guardrails.json"
SKIP_DIRS = {"__pycache__", ".venv", "venv", "node_modules", ".git", ".pytest_cache", ".ruff_cache", "dist", "runtime"}
STDLIB_MODULES = frozenset(sys.stdlib_module_names) | {"__future__"}
IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
MD_LINK_RE = re.compile(r"\]\(([^)]+)\)")
BACKTICK_MD_RE = re.compile(r"`([^`\n]+\.md)(?:#[^`\n]*)?`")
JS_EXTS = (".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs")
JS_IMPORT_FROM_RE = re.compile(
    r"""(?msx)
    (?:^|[;\n])\s*(?:import|export)\s+
    (?:type\s+)?
    (?:
        \* \s+ as \s+ [A-Za-z_$][\w$]*
      | \*
      | \{[^}]*\}
      | [A-Za-z_$][\w$]* (?:\s*,\s*(?:\{[^}]*\}|\*\s+as\s+[A-Za-z_$][\w$]*))?
    )
    \s+ from \s+ ['"]([^'"]+)['"]
    """
)
JS_SIDE_EFFECT_RE = re.compile(r"""(?m)^\s*import\s+['"]([^'"]+)['"]""")
JS_DYN_RE = re.compile(r"""(?<!\.)\b(?:import|require)\(\s*['"]([^'"]+)['"]\s*\)""")


def glob_match(rel_path: str, pattern: str) -> bool:
    """Match a POSIX relative path against a glob supporting **."""
    rel = rel_path.strip("/")
    pat = pattern.strip("/")
    if not pat:
        return False
    parts: list[str] = []
    i = 0
    while i < len(pat):
        if pat[i : i + 3] == "**/":
            parts.append("(?:.*/)?")
            i += 3
        elif pat[i : i + 2] == "**":
            parts.append(".*")
            i += 2
        elif pat[i] == "*":
            parts.append("[^/]*")
            i += 1
        elif pat[i] == "?":
            parts.append("[^/]")
            i += 1
        else:
            parts.append(re.escape(pat[i]))
            i += 1
    return re.fullmatch("".join(parts), rel) is not None


def _iter_python_files(scope_root: Path, roots: list[str]) -> list[Path]:
    found: dict[str, Path] = {}
    for raw in roots:
        base = scope_root / raw
        if base.is_file() and base.suffix == ".py":
            found[base.relative_to(scope_root).as_posix()] = base
            continue
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.py")):
            if any(part in SKIP_DIRS for part in path.relative_to(scope_root).parts):
                continue
            found[path.relative_to(scope_root).as_posix()] = path
    return [found[key] for key in sorted(found)]


def _iter_js_files(scope_root: Path, roots: list[str]) -> list[Path]:
    found: dict[str, Path] = {}
    for raw in roots:
        base = scope_root / raw
        if base.is_file() and base.suffix in JS_EXTS:
            found[base.relative_to(scope_root).as_posix()] = base
            continue
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file() or path.suffix not in JS_EXTS:
                continue
            if any(part in SKIP_DIRS for part in path.relative_to(scope_root).parts):
                continue
            found[path.relative_to(scope_root).as_posix()] = path
    return [found[key] for key in sorted(found)]


def _strip_js_non_code(text: str) -> str:
    """Strip JS/TS comments and template literals while preserving line numbers."""
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            i = text.find("\n", i)
            if i == -1:
                break
        elif ch == "/" and nxt == "*":
            end = text.find("*/", i + 2)
            chunk = text[i : (n if end == -1 else end + 2)]
            out.append("\n" * chunk.count("\n"))
            i = n if end == -1 else end + 2
        elif ch == "`":
            i = _consume_js_template(text, i + 1, out)
        elif ch in ("'", '"'):
            i = _consume_js_quote(text, i, ch, out)
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _consume_js_template(text: str, start: int, out: list[str]) -> int:
    out.append('""')
    i, n = start, len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == "\n":
            out.append("\n")
        elif ch == "`":
            return i + 1
        i += 1
    return n


def _consume_js_quote(text: str, start: int, quote: str, out: list[str]) -> int:
    out.append(quote)
    i, n = start + 1, len(text)
    while i < n:
        ch = text[i]
        out.append(ch)
        i += 1
        if ch == "\\" and i < n:
            out.append(text[i])
            i += 1
        elif ch == quote:
            return i
    return n


def _iter_js_imports(text: str) -> list[tuple[int, str]]:
    clean = _strip_js_non_code(text)
    rows: list[tuple[int, str]] = []
    for regex in (JS_IMPORT_FROM_RE, JS_SIDE_EFFECT_RE, JS_DYN_RE):
        for match in regex.finditer(clean):
            lineno = clean.count("\n", 0, match.start()) + 1
            rows.append((lineno, match.group(1)))
    return rows


def _js_package_name(spec: str) -> str:
    if spec.startswith("@"):
        parts = spec.split("/")
        return "/".join(parts[:2]) if len(parts) >= 2 else spec
    return spec.split("/", 1)[0]


def _resolve_js_relative(scope_root: Path, rel: str, spec: str) -> str | None:
    base = scope_root / Path(rel).parent / spec
    try:
        resolved = base.resolve()
    except OSError:
        return None
    if not resolved.is_relative_to(scope_root):
        return None
    candidates = [resolved]
    if resolved.suffix == ".js":
        candidates.append(resolved.with_suffix(".ts"))
    elif not resolved.suffix:
        candidates.extend(resolved.with_suffix(ext) for ext in JS_EXTS)
        candidates.extend(resolved / f"index{ext}" for ext in JS_EXTS)
    for cand in candidates:
        if cand.is_file() and cand.is_relative_to(scope_root):
            return cand.relative_to(scope_root).as_posix()
    return resolved.relative_to(scope_root).as_posix()


def check_js_import_boundaries(
    scope_root: Path,
    js_imports: dict[str, list[tuple[int, str]]],
    rules: list[dict[str, Any]],
) -> list[str]:
    errors: list[str] = []
    for rule in rules:
        errors.extend(_check_one_js_boundary(scope_root, js_imports, rule))
    return errors


def _check_one_js_boundary(
    scope_root: Path,
    js_imports: dict[str, list[tuple[int, str]]],
    rule: dict[str, Any],
) -> list[str]:
    name = rule.get("name", "unnamed-js-rule")
    patterns = rule.get("files", [])
    allow_node = bool(rule.get("allowNodeBuiltins", True))
    allow_ext = rule.get("allowExternalPackages")
    allow_ext_set = set(allow_ext) if allow_ext is not None else None
    forbid_ext = set(rule.get("forbidExternalPackages", []))
    forbid_prefixes = tuple(rule.get("forbidRelativePrefixes", []))
    errors: list[str] = []
    for rel, rows in js_imports.items():
        if not any(glob_match(rel, pat) for pat in patterns):
            continue
        for lineno, spec in rows:
            if spec.startswith("."):
                resolved = _resolve_js_relative(scope_root, rel, spec)
                if resolved is None:
                    errors.append(f"{rel}:{lineno}: [{name}] relative import '{spec}' escapes package root")
                elif any(resolved.startswith(prefix) for prefix in forbid_prefixes):
                    errors.append(f"{rel}:{lineno}: [{name}] forbidden relative import '{spec}' -> '{resolved}'")
                continue
            if spec.startswith("node:"):
                if not allow_node:
                    errors.append(f"{rel}:{lineno}: [{name}] node builtin '{spec}' not allowed")
                continue
            pkg = _js_package_name(spec)
            if pkg in forbid_ext or (allow_ext_set is not None and pkg not in allow_ext_set):
                errors.append(f"{rel}:{lineno}: [{name}] external package '{spec}' not allowed")
    return errors


def _check_orphaned_js_modules(
    scope_root: Path,
    js_imports: dict[str, list[tuple[int, str]]],
    runtime_roots: list[str],
    entrypoints: set[str],
) -> list[str]:
    errors: list[str] = []
    for rel in sorted(entrypoints):
        if not (scope_root / rel).is_file():
            errors.append(f"{rel}: declared JS/TS entrypoint does not exist")
    imported: set[str] = set()
    for rel, rows in js_imports.items():
        for _lineno, spec in rows:
            if spec.startswith("."):
                target = _resolve_js_relative(scope_root, rel, spec)
                if target is not None:
                    imported.add(target)
    for path in _iter_js_files(scope_root, runtime_roots):
        rel = path.relative_to(scope_root).as_posix()
        if rel in entrypoints or rel in imported:
            continue
        errors.append(f"{rel}: orphaned JS/TS runtime module (never imported and not an entrypoint)")
    return errors


def _parse_files(scope_root: Path, files: list[Path]) -> dict[str, tuple[ast.Module, list[str]]]:
    parsed: dict[str, tuple[ast.Module, list[str]]] = {}
    for path in files:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(scope_root).as_posix()
        parsed[rel] = (ast.parse(text, filename=rel), text.splitlines())
    return parsed


def _iter_imports(tree: ast.Module) -> list[tuple[int, str, str, bool]]:
    """Yield (lineno, full_spec, top_level, is_relative) for every import in tree."""
    rows: list[tuple[int, str, str, bool]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".", 1)[0]
                rows.append((node.lineno, alias.name, top, False))
        elif isinstance(node, ast.ImportFrom):
            if node.level > 0:
                prefix = "." * node.level
                if node.module:
                    rows.append((node.lineno, f"{prefix}{node.module}", "", True))
                else:
                    for alias in node.names:
                        rows.append((node.lineno, f"{prefix}{alias.name}", "", True))
            elif node.module:
                top = node.module.split(".", 1)[0]
                rows.append((node.lineno, node.module, top, False))
    return rows


def _matches_forbidden(spec: str, top: str, forbidden: list[str]) -> bool:
    for bad in forbidden:
        if spec == bad or top == bad or spec.startswith(bad + "."):
            return True
    return False


def check_import_boundaries(
    parsed: dict[str, tuple[ast.Module, list[str]]],
    rules: list[dict[str, Any]],
) -> list[str]:
    errors: list[str] = []
    for rule in rules:
        name = rule.get("name", "unnamed-rule")
        patterns = rule.get("files", [])
        stdlib_only = bool(rule.get("stdlibOnly", False))
        allow_local = set(rule.get("allowLocalModules", []))
        allow_rel = rule.get("allowRelativeModules")
        allow_rel_set = set(allow_rel) if allow_rel is not None else None
        forbid = list(rule.get("forbidImports", []))
        for rel, (tree, _lines) in parsed.items():
            if not any(glob_match(rel, pat) for pat in patterns):
                continue
            for lineno, spec, top, is_rel in _iter_imports(tree):
                if _matches_forbidden(spec, top, forbid):
                    errors.append(f"{rel}:{lineno}: [{name}] forbidden import '{spec}'")
                if is_rel and allow_rel_set is not None and spec not in allow_rel_set:
                    errors.append(f"{rel}:{lineno}: [{name}] relative import '{spec}' outside boundary")
                if not is_rel and stdlib_only and top not in STDLIB_MODULES and top not in allow_local:
                    errors.append(f"{rel}:{lineno}: [{name}] non-stdlib import '{spec}' not allowed")
    return errors


def _collect_used_names(tree: ast.Module) -> set[str]:
    used: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Load, ast.Del)):
            used.add(node.id)
        elif isinstance(node, ast.arg) and isinstance(node.annotation, ast.Constant):
            if isinstance(node.annotation.value, str):
                used.update(IDENT_RE.findall(node.annotation.value))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and isinstance(node.returns, ast.Constant):
            if isinstance(node.returns.value, str):
                used.update(IDENT_RE.findall(node.returns.value))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.annotation, ast.Constant):
            if isinstance(node.annotation.value, str):
                used.update(IDENT_RE.findall(node.annotation.value))
    return used


def _extract_string_sequence(node: ast.AST | None) -> set[str]:
    if not isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return set()
    return {
        elt.value
        for elt in node.elts
        if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
    }


def _collect_dunder_all_names(tree: ast.Module) -> set[str]:
    exported: set[str] = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            if any(isinstance(t, ast.Name) and t.id == "__all__" for t in stmt.targets):
                exported.update(_extract_string_sequence(stmt.value))
        elif isinstance(stmt, (ast.AugAssign, ast.AnnAssign)):
            if isinstance(stmt.target, ast.Name) and stmt.target.id == "__all__":
                exported.update(_extract_string_sequence(stmt.value))
    return exported


def _check_unused_imports_in_file(rel: str, tree: ast.Module, lines: list[str]) -> list[str]:
    if Path(rel).name == "__init__.py":
        return []
    used = _collect_used_names(tree) | _collect_dunder_all_names(tree)
    errors: list[str] = []
    for stmt in tree.body:
        line = lines[stmt.lineno - 1] if 1 <= stmt.lineno <= len(lines) else ""
        if "noqa" in line:
            continue
        if isinstance(stmt, ast.Import):
            for alias in stmt.names:
                bound = alias.asname or alias.name.split(".", 1)[0]
                if bound not in used:
                    errors.append(f"{rel}:{stmt.lineno}: unused import '{bound}'")
        elif isinstance(stmt, ast.ImportFrom) and stmt.module != "__future__":
            for alias in stmt.names:
                if alias.name == "*":
                    continue
                bound = alias.asname or alias.name
                if bound not in used:
                    errors.append(f"{rel}:{stmt.lineno}: unused import '{bound}'")
    return errors


def _check_unreachable_block(rel: str, stmts: list[ast.stmt], errors: list[str]) -> None:
    for idx, stmt in enumerate(stmts):
        if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
            if idx + 1 < len(stmts):
                errors.append(f"{rel}:{stmts[idx + 1].lineno}: unreachable statement after {type(stmt).__name__.lower()}")
            break
        for attr in ("body", "orelse", "finalbody"):
            sub = getattr(stmt, attr, None)
            if isinstance(sub, list):
                _check_unreachable_block(rel, sub, errors)
        if isinstance(stmt, ast.Try):
            for handler in stmt.handlers:
                _check_unreachable_block(rel, handler.body, errors)
        if hasattr(ast, "TryStar") and isinstance(stmt, ast.TryStar):
            for handler in stmt.handlers:
                _check_unreachable_block(rel, handler.body, errors)
        if hasattr(ast, "Match") and isinstance(stmt, ast.Match):
            for case in stmt.cases:
                _check_unreachable_block(rel, case.body, errors)


def _check_unused_private_defs(
    parsed: dict[str, tuple[ast.Module, list[str]]],
    allowlist: list[dict[str, Any]],
) -> list[str]:
    used_everywhere: set[str] = set()
    private_defs: dict[tuple[str, str], int] = {}
    for rel, (tree, _lines) in parsed.items():
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Load, ast.Del)):
                used_everywhere.add(node.id)
            elif isinstance(node, ast.Attribute):
                used_everywhere.add(node.attr)
        for stmt in tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                name = stmt.name
                if name.startswith("_") and not (name.startswith("__") and name.endswith("__")):
                    private_defs[(rel, name)] = stmt.lineno

    allowed: dict[tuple[str, str], str] = {}
    errors: list[str] = []
    for row in allowlist:
        key = (str(row.get("path", "")), str(row.get("symbol", "")))
        reason = str(row.get("reason", "")).strip()
        if not key[0] or not key[1] or not reason:
            errors.append(f"invalid allowUnusedPrivate entry: {row!r}")
            continue
        allowed[key] = reason

    for (rel, name), lineno in sorted(private_defs.items()):
        if name not in used_everywhere and (rel, name) not in allowed:
            errors.append(f"{rel}:{lineno}: unused private definition '{name}'")
    for key in sorted(allowed):
        if key not in private_defs or key[1] in used_everywhere:
            errors.append(f"{key[0]}:{key[1]}: stale allowUnusedPrivate entry")
    return errors


def _check_orphaned_modules(
    scope_root: Path,
    parsed: dict[str, tuple[ast.Module, list[str]]],
    runtime_roots: list[str],
    entrypoints: set[str],
    dynamic_entrypoints: set[str],
) -> list[str]:
    errors: list[str] = []
    for rel in sorted(entrypoints | dynamic_entrypoints):
        if not (scope_root / rel).is_file():
            errors.append(f"{rel}: declared entrypoint does not exist")
    imported_stems: set[str] = set()
    for _rel, (tree, _lines) in parsed.items():
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported_stems.update(alias.name.split("."))
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported_stems.update(node.module.split("."))
                for alias in node.names:
                    imported_stems.add(alias.name)
    for path in _iter_python_files(scope_root, runtime_roots):
        rel = path.relative_to(scope_root).as_posix()
        if path.name == "__init__.py" or rel in entrypoints or rel in dynamic_entrypoints:
            continue
        if path.stem not in imported_stems:
            errors.append(f"{rel}: orphaned runtime module (never imported and not an entrypoint)")
    return errors


def _extract_markdown_targets(text: str, current: Path, skill_root: Path) -> list[Path]:
    targets: list[Path] = []
    raw_links = list(MD_LINK_RE.findall(text)) + list(BACKTICK_MD_RE.findall(text))
    for link in raw_links:
        if "://" in link or link.startswith("#"):
            continue
        clean = link.split("#", 1)[0].strip()
        if not clean:
            continue
        bases = [current.parent, skill_root]
        if "/" not in clean:
            bases.append(skill_root / "references")
        for base in bases:
            target = (base / clean).resolve()
            if target.is_file() and target.is_relative_to(skill_root) and target.suffix == ".md":
                targets.append(target)
                break
    return targets


def _check_orphaned_skill_references(scope_root: Path, skill_root_rel: str) -> list[str]:
    skill_root = (scope_root / skill_root_rel).resolve()
    entry = skill_root / "SKILL.md"
    if not entry.is_file():
        return [f"{skill_root_rel}/SKILL.md: missing Skill entrypoint"]
    visited: set[Path] = set()
    queue = [entry]
    while queue:
        current = queue.pop(0)
        if current in visited or not current.is_file():
            continue
        visited.add(current)
        text = current.read_text(encoding="utf-8")
        queue.extend(_extract_markdown_targets(text, current, skill_root))
    refs_dir = skill_root / "references"
    if not refs_dir.is_dir():
        return []
    errors: list[str] = []
    for ref in sorted(refs_dir.glob("*.md")):
        if ref.resolve() not in visited:
            errors.append(f"{ref.relative_to(scope_root.resolve()).as_posix()}: orphaned Skill reference")
    return errors


def check_dead_code(
    scope_root: Path,
    parsed: dict[str, tuple[ast.Module, list[str]]],
    scope_cfg: dict[str, Any],
) -> list[str]:
    cfg = scope_cfg.get("deadCode") or {}
    errors: list[str] = []
    if cfg.get("unusedImports"):
        for rel, (tree, lines) in parsed.items():
            errors.extend(_check_unused_imports_in_file(rel, tree, lines))
    if cfg.get("unusedPrivateDefs"):
        errors.extend(_check_unused_private_defs(parsed, cfg.get("allowUnusedPrivate", [])))
    if cfg.get("unreachableStatements"):
        for rel, (tree, _lines) in parsed.items():
            _check_unreachable_block(rel, tree.body, errors)
    if cfg.get("orphanedModules") and scope_cfg.get("runtimeRoots"):
        errors.extend(
            _check_orphaned_modules(
                scope_root,
                parsed,
                scope_cfg["runtimeRoots"],
                set(scope_cfg.get("entrypoints", [])),
                set(scope_cfg.get("dynamicEntrypoints", [])),
            )
        )
    if cfg.get("orphanedSkillReferences"):
        skill_roots: list[str] = []
        if scope_cfg.get("skillRoot"):
            skill_roots.append(scope_cfg["skillRoot"])
        skill_roots.extend(scope_cfg.get("skillRoots", []))
        for skill_root_rel in skill_roots:
            errors.extend(_check_orphaned_skill_references(scope_root, skill_root_rel))
    return errors


def _expr_complexity(stmt: ast.stmt) -> int:
    added = 0
    for child in ast.iter_child_nodes(stmt):
        if isinstance(child, ast.expr):
            for sub in ast.walk(child):
                if isinstance(sub, ast.IfExp):
                    added += 1
                elif isinstance(sub, ast.comprehension):
                    added += 1 + len(sub.ifs)
    return added


def _stmts_complexity(stmts: list[ast.stmt]) -> int:
    total = 0
    for stmt in stmts:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        total += _expr_complexity(stmt)
        if isinstance(stmt, (ast.If, ast.For, ast.AsyncFor, ast.While)):
            total += 1 + _stmts_complexity(stmt.body) + _stmts_complexity(stmt.orelse)
        elif isinstance(stmt, ast.Try) or (hasattr(ast, "TryStar") and isinstance(stmt, ast.TryStar)):
            total += len(stmt.handlers) + (1 if stmt.orelse else 0)
            total += _stmts_complexity(stmt.body) + _stmts_complexity(stmt.orelse) + _stmts_complexity(stmt.finalbody)
            for handler in stmt.handlers:
                total += _stmts_complexity(handler.body)
        elif isinstance(stmt, (ast.With, ast.AsyncWith)):
            total += _stmts_complexity(stmt.body)
        elif hasattr(ast, "Match") and isinstance(stmt, ast.Match):
            total += len(stmt.cases)
            for case in stmt.cases:
                total += _stmts_complexity(case.body)
    return total


def mccabe_c901(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Compute flake8/ruff-compatible McCabe C901 complexity for a function AST."""
    return 1 + _stmts_complexity(node.body)


def _measure_complexities(
    scope_root: Path,
    roots: list[str],
) -> dict[tuple[str, str], int]:
    measured: dict[tuple[str, str], int] = {}
    for path in _iter_python_files(scope_root, roots):
        rel = path.relative_to(scope_root).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        stack: list[str] = []

        def walk(nodes: list[ast.stmt]) -> None:
            for node in nodes:
                if isinstance(node, ast.ClassDef):
                    stack.append(node.name)
                    walk(node.body)
                    stack.pop()
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    qual = ".".join([*stack, node.name])
                    measured[(rel, qual)] = mccabe_c901(node)
                    stack.append(node.name)
                    walk(node.body)
                    stack.pop()

        walk(tree.body)
    return measured


def check_complexity(
    scope_root: Path,
    complexity_cfg: dict[str, Any] | None,
) -> tuple[list[str], dict[str, Any]]:
    if not complexity_cfg:
        return [], {"status": "disabled"}
    if complexity_cfg.get("delegated"):
        return [], {"status": "delegated", "delegated": complexity_cfg["delegated"]}

    default_max = complexity_cfg["defaultMaximum"]
    measured = _measure_complexities(scope_root, complexity_cfg["roots"])
    entries: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
    errors: list[str] = []

    for kind, key_name in (("ceiling", "ceilings"), ("debt", "debtExceptions")):
        for row in complexity_cfg.get(key_name, []):
            key = (str(row["path"]), str(row["function"]))
            if key in entries:
                errors.append(f"{key[0]}:{key[1]}: duplicate complexity entry")
            entries[key] = (kind, row)

    for key, (kind, row) in entries.items():
        actual = measured.get(key)
        if actual is None:
            errors.append(f"{key[0]}:{key[1]}: configured function not found")
            continue
        if kind == "ceiling":
            maximum = row["maximum"]
            if actual > maximum:
                errors.append(f"{key[0]}:{key[1]}: complexity {actual} exceeds ceiling {maximum}")
        else:
            observed = row["observed"]
            if actual > observed:
                errors.append(f"{key[0]}:{key[1]}: complexity {actual} exceeds debt ratchet {observed}")
            elif actual < observed:
                errors.append(
                    f"{key[0]}:{key[1]}: complexity improved to {actual} (< {observed}); tighten or remove debt exception"
                )

    for key, actual in sorted(measured.items()):
        if actual > default_max and key not in entries:
            errors.append(f"{key[0]}:{key[1]}: complexity {actual} exceeds defaultMaximum {default_max}")

    return errors, {"status": "ok" if not errors else "failed", "scannedFunctions": len(measured), "defaultMaximum": default_max}


def evaluate_scope(repo_root: Path, scope_cfg: dict[str, Any]) -> dict[str, Any]:
    scope_root = (repo_root / scope_cfg["path"]).resolve()
    files = _iter_python_files(scope_root, scope_cfg.get("pythonRoots", []))
    parsed = _parse_files(scope_root, files)
    js_files = _iter_js_files(scope_root, scope_cfg.get("jsRoots", []))
    js_imports = {
        path.relative_to(scope_root).as_posix(): _iter_js_imports(path.read_text(encoding="utf-8", errors="replace"))
        for path in js_files
    }
    import_errors = check_import_boundaries(parsed, scope_cfg.get("importBoundaries", []))
    import_errors.extend(
        check_js_import_boundaries(scope_root, js_imports, scope_cfg.get("jsImportBoundaries", []))
    )
    dead_errors = check_dead_code(scope_root, parsed, scope_cfg)
    cfg = scope_cfg.get("deadCode") or {}
    if cfg.get("orphanedModules") and scope_cfg.get("jsRuntimeRoots"):
        dead_errors.extend(
            _check_orphaned_js_modules(
                scope_root,
                js_imports,
                scope_cfg["jsRuntimeRoots"],
                set(scope_cfg.get("jsEntrypoints", [])),
            )
        )
    complexity_errors, complexity_meta = check_complexity(scope_root, scope_cfg.get("complexity"))
    return {
        "name": scope_cfg["name"],
        "path": scope_cfg["path"],
        "scannedFiles": len(files) + len(js_files),
        "ok": not (import_errors or dead_errors or complexity_errors),
        "importBoundaryErrors": import_errors,
        "deadCodeErrors": dead_errors,
        "complexity": complexity_meta,
        "complexityErrors": complexity_errors,
    }


def evaluate_contract(
    repo_root: Path,
    contract: dict[str, Any],
    selected_scopes: list[str] | None = None,
) -> dict[str, Any]:
    if contract.get("schema") != "craft67.static-guardrails.v1":
        raise ValueError("Unsupported guardrails contract schema")
    scopes = contract.get("scopes")
    if not isinstance(scopes, list) or not scopes:
        raise ValueError("Guardrails contract must define at least one scope")
    known = {row["name"] for row in scopes}
    if selected_scopes:
        unknown = sorted(set(selected_scopes) - known)
        if unknown:
            raise ValueError(f"Unknown guardrails scope(s): {', '.join(unknown)}")
        wanted = set(selected_scopes)
        scopes = [row for row in scopes if row["name"] in wanted]
    results = [evaluate_scope(repo_root, row) for row in scopes]
    return {
        "schema": "craft67.static-guardrails-result.v1",
        "ok": all(row["ok"] for row in results),
        "scopes": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", default=str(DEFAULT_CONTRACT), help="Path to guardrails.json")
    parser.add_argument("--scope", action="append", default=[], help="Restrict check to specific scope name(s)")
    args = parser.parse_args(argv)
    try:
        contract = json.loads(Path(args.contract).read_text(encoding="utf-8"))
        report = evaluate_contract(ROOT, contract, selected_scopes=args.scope or None)
    except (OSError, ValueError, KeyError, json.JSONDecodeError, SyntaxError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
