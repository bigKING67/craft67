#!/usr/bin/env python3
"""Deterministic helpers for pre-registered bidirectionally blinded agent-context ablation evals."""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import re
import secrets
import shutil
import statistics
import subprocess
import sys
from pathlib import Path
from typing import Any

from inventory import glob_match

DEFAULT_GLOBAL_SKILL_MARKERS = (
    "/.agents/skills/",
    "/.claude/skills/",
    "/.codex/skills/",
    "/.cursor/skills/",
    "/.gemini/config/plugins/",
)

BRACE_RE = re.compile(r"([A-Za-z0-9_./-]*)\{([A-Za-z0-9_.,/-]+)\}([A-Za-z0-9_./-]*)")

# Worker-side anti-observer-effect scanners (prevent workers realizing they are in an eval)
WORKER_FORBIDDEN_WORDS = (
    "eval",
    "evals",
    "evaluation",
    "ablation",
    "judge",
    "rubric",
    "benchmark",
    "candidate",
    "arena",
    "experiment",
    "scorecard",
)
_FORBIDDEN_WORD_RE = re.compile(
    r"(?<![a-z0-9])(" + "|".join(re.escape(w) for w in WORKER_FORBIDDEN_WORDS) + r")(?![a-z0-9])",
    re.IGNORECASE,
)
_CONDITION_TAG_RE = re.compile(
    r"(?<![a-z0-9])(?:condition[-_ ]?[a-z0-9]+|cond[-_][a-z0-9]+|[a-z]-r[0-9]+)(?![a-z0-9])",
    re.IGNORECASE,
)
_PROMPT_META_CUE_PATTERNS = (
    re.compile(r"\bwhich\s+(?:skills?|rules?|instructions?|principles?|docs?)\b", re.IGNORECASE),
    re.compile(r"\b(?:skills?|rules?|principles?)\s+(?:you|did\s+you)\s+(?:followed|used|applied)\b", re.IGNORECASE),
    re.compile(r"\b(?:other|competing)\s+(?:variants?|candidates?|conditions?|models?)\b", re.IGNORECASE),
    re.compile(r"\b(?:being\s+evaluated|being\s+judged|scored\s+against|blind\s+judge)\b", re.IGNORECASE),
)

MIN_RUBRIC_CRITERIA = 3
MAX_RUBRIC_CRITERIA = 6

HARDENING_LAYER_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "L1_codebase_shape",
        (
            "illegal state",
            "invalid state",
            "unrepresentable",
            "type ",
            "types",
            "nullable",
            "none",
            "enum",
            "legacy api",
            "dead code",
            "duplicate api",
            "schema",
        ),
    ),
    (
        "L2_static_analysis",
        (
            "import",
            "boundary",
            "lint",
            "format",
            "unused export",
            "unused ",
            "circular",
            "dependency",
            "layer violation",
        ),
    ),
    (
        "L4_L5_state_or_runtime",
        (
            "invariant",
            "assertion",
            "race",
            "deadlock",
            "timeout",
            "dispose",
            "leak",
            "crash",
            "idempoten",
            "retry",
            "concurrency",
            "state transition",
        ),
    ),
)


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _parse_kv(items: list[str], label: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for raw in items:
        if "=" not in raw:
            raise ValueError(f"Invalid {label} '{raw}'; expected KEY=VALUE")
        k, v = raw.split("=", 1)
        k, v = k.strip(), v.strip()
        if not k or not v:
            raise ValueError(f"Invalid {label} '{raw}'; empty key or value")
        if k in parsed:
            raise ValueError(f"Duplicate {label} key '{k}'")
        parsed[k] = v
    return parsed


def _scan_observer_leaks(text: str, *, include_meta_cues: bool) -> list[dict[str, str]]:
    hits: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for match in _FORBIDDEN_WORD_RE.finditer(text):
        token = match.group(1).lower()
        if ("forbidden_word", token) not in seen:
            seen.add(("forbidden_word", token))
            hits.append({"kind": "forbidden_word", "match": match.group(1)})
    for match in _CONDITION_TAG_RE.finditer(text):
        token = match.group(0).lower()
        if ("condition_tag", token) not in seen:
            seen.add(("condition_tag", token))
            hits.append({"kind": "condition_tag", "match": match.group(0)})
    if include_meta_cues:
        for pat in _PROMPT_META_CUE_PATTERNS:
            for match in pat.finditer(text):
                token = match.group(0).lower()
                if ("meta_cue", token) not in seen:
                    seen.add(("meta_cue", token))
                    hits.append({"kind": "meta_cue", "match": match.group(0)})
    return hits


def check_worker_blinding_logic(
    prompts: list[str] | None = None,
    paths: list[str] | None = None,
) -> tuple[int, dict[str, Any]]:
    """Verify worker-visible prompts and directory paths contain zero observer-effect leaks."""
    prompt_list = list(prompts or [])
    path_list = list(paths or [])
    if not prompt_list and not path_list:
        raise ValueError("Provide at least one --prompt, --prompt-file, or --path to check")

    violations: list[dict[str, Any]] = []
    for idx, prompt in enumerate(prompt_list):
        hits = _scan_observer_leaks(prompt, include_meta_cues=True)
        if hits:
            violations.append({"surface": "prompt", "index": idx, "hits": hits})
    for raw_path in path_list:
        hits = _scan_observer_leaks(raw_path, include_meta_cues=False)
        if hits:
            violations.append({"surface": "path", "value": raw_path, "hits": hits})

    ok = len(violations) == 0
    return (0 if ok else 2), {
        "schema_version": 2,
        "status": "ok" if ok else "blinding_leaks_detected",
        "prompts_checked": len(prompt_list),
        "paths_checked": len(path_list),
        "violation_count": len(violations),
        "violations": violations,
    }


def _sanitize_project_slug(raw: str | None) -> str:
    candidate = re.sub(r"[^a-z0-9-]+", "-", (raw or "").strip().lower()).strip("-")
    candidate = re.sub(r"-{2,}", "-", candidate)
    if not candidate or _scan_observer_leaks(candidate, include_meta_cues=False):
        return "workspace"
    return candidate


def verify_commits_logic(
    repo: Path,
    commit_specs: dict[str, str],
    text_globs: list[str],
) -> tuple[int, dict[str, Any]]:
    if len(commit_specs) < 2:
        raise ValueError("Provide at least 2 --commit entries (e.g. A=<sha> B=<sha> C=<sha>)")
    if not text_globs:
        raise ValueError("Provide at least 1 --text-glob declaring the text under test")

    resolved: dict[str, str] = {}
    for cond, ref in commit_specs.items():
        res = _git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}")
        if res.returncode != 0:
            raise ValueError(f"Cannot resolve commit for {cond}={ref}: {res.stderr.strip()}")
        resolved[cond] = res.stdout.strip()

    keys = list(resolved.keys())
    pair_diffs: dict[str, list[str]] = {}
    drift: list[dict[str, str]] = []

    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            c1, c2 = keys[i], keys[j]
            diff = _git(repo, "diff", "--name-only", resolved[c1], resolved[c2])
            if diff.returncode != 0:
                raise RuntimeError(f"git diff failed for {c1}..{c2}: {diff.stderr.strip()}")
            changed = [line.strip() for line in diff.stdout.splitlines() if line.strip()]
            pair_diffs[f"{c1}..{c2}"] = changed
            for path in changed:
                if not any(glob_match(path, g) for g in text_globs):
                    drift.append({"pair": f"{c1}..{c2}", "path": path})

    ok = len(drift) == 0
    payload = {
        "status": "ok" if ok else "failed",
        "repo": str(repo.resolve()),
        "conditions": resolved,
        "text_globs": text_globs,
        "pair_diffs": pair_diffs,
        "non_text_drift": drift,
    }
    return (0 if ok else 2), payload


def prep_worktrees_logic(
    repo: Path,
    out_dir: Path,
    commit_specs: dict[str, str],
    text_globs: list[str],
    replicates: int,
    *,
    project_slug: str | None = None,
    seed: int | None = None,
    strict_blinding: bool = False,
) -> tuple[int, dict[str, Any]]:
    if replicates < 1:
        raise ValueError("--replicates must be >= 1")
    rc, check = verify_commits_logic(repo, commit_specs, text_globs)
    if rc != 0:
        return rc, check

    out = out_dir.resolve()
    path_leaks = _scan_observer_leaks(str(out), include_meta_cues=False)
    if strict_blinding and path_leaks:
        return 2, {
            "status": "blinding_leaks_detected",
            "reason": "--out-dir contains observer-effect eval vocabulary under --strict-blinding",
            "out_dir": str(out),
            "hits": path_leaks,
        }

    if out.exists() and any(out.iterdir()):
        raise ValueError(f"Output directory must be empty or non-existent: {out}")
    out.mkdir(parents=True, exist_ok=True)
    work_root = out / "work"
    work_root.mkdir(exist_ok=True)

    safe_slug = _sanitize_project_slug(project_slug or repo.resolve().name)
    rng = random.Random(seed) if seed is not None else None
    used_slugs: set[str] = set()

    def _next_slug() -> str:
        while True:
            token = f"{rng.randrange(16**6):06x}" if rng is not None else secrets.token_hex(3)
            slug = f"{safe_slug}-{token}"
            if slug not in used_slugs:
                used_slugs.add(slug)
                return slug

    runs: list[dict[str, Any]] = []
    cleanup: list[str] = []
    created_paths: list[Path] = []
    try:
        for cond, sha in check["conditions"].items():
            for rep in range(1, replicates + 1):
                run_id = f"{cond}-r{rep}"
                wt_slug = _next_slug()
                wt = work_root / wt_slug
                add = _git(repo, "worktree", "add", "--detach", str(wt), sha)
                if add.returncode != 0:
                    raise RuntimeError(f"git worktree add failed for {run_id}: {add.stderr.strip()}")
                created_paths.append(wt)
                runs.append({
                    "run_id": run_id,
                    "condition": cond,
                    "replicate": rep,
                    "base_sha": sha,
                    "worktree_slug": wt_slug,
                    "worktree": str(wt),
                    "transcript_path": str(out / "logs" / f"{run_id}.jsonl"),
                    "probe_path": str(out / "probes" / f"{run_id}.json"),
                })
                cleanup.append(f"git -C {repo.resolve()} worktree remove --force {wt}")
    except Exception:
        for wt in created_paths:
            _git(repo, "worktree", "remove", "--force", str(wt))
        raise

    (out / "logs").mkdir(exist_ok=True)
    (out / "probes").mkdir(exist_ok=True)
    cleanup.append(f"git -C {repo.resolve()} worktree prune")

    plan = {
        "schema_version": 2,
        "status": "ok",
        "repo": str(repo.resolve()),
        "out_dir": str(out),
        "project_slug": safe_slug,
        "worker_blinding": "opaque_project_slugs",
        "worker_path_warnings": path_leaks,
        "conditions": check["conditions"],
        "text_globs": text_globs,
        "replicates": replicates,
        "runs": runs,
        "cleanup_commands": cleanup,
    }
    (out / "run-plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0, plan


def _expand_braces(text: str) -> list[str]:
    expanded: list[str] = []
    for match in BRACE_RE.finditer(text):
        prefix, body, suffix = match.groups()
        for item in body.split(","):
            item = item.strip()
            if item:
                expanded.append(f"{prefix}{item}{suffix}")
    return expanded


def _collect_strings(obj: Any, acc: list[str]) -> None:
    if isinstance(obj, str):
        acc.append(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            # Skip large assistant prose or system prompt injection blocks when inspecting tool calls
            if k in {"systemMessage", "system_prompt", "instructions"}:
                continue
            _collect_strings(v, acc)
    elif isinstance(obj, list):
        for item in obj:
            _collect_strings(item, acc)


def _int_metric(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _extract_usage_from_obj(obj: dict[str, Any]) -> tuple[int | None, int | None, int | None]:
    candidates: list[dict[str, Any]] = []
    for key in ("usage", "token_usage"):
        val = obj.get(key)
        if isinstance(val, dict):
            candidates.append(val)
    for parent_key in ("message", "payload", "response", "result"):
        parent = obj.get(parent_key)
        if isinstance(parent, dict):
            for key in ("usage", "token_usage"):
                val = parent.get(key)
                if isinstance(val, dict):
                    candidates.append(val)

    for usage in candidates:
        in_tok = _int_metric(usage.get("input_tokens"))
        if in_tok is None:
            in_tok = _int_metric(usage.get("prompt_tokens"))
        out_tok = _int_metric(usage.get("output_tokens"))
        if out_tok is None:
            out_tok = _int_metric(usage.get("completion_tokens"))
        tot_tok = _int_metric(usage.get("total_tokens"))
        if tot_tok is None and in_tok is not None and out_tok is not None:
            tot_tok = in_tok + out_tok
        if in_tok is not None or out_tok is not None or tot_tok is not None:
            return in_tok, out_tok, tot_tok
    return None, None, None


CODEX_TOOL_ITEM_TYPES = frozenset({
    "command_execution",
    "file_change",
    "mcp_tool_call",
    "web_search",
    "tool_call",
    "function_call",
})


def _count_event_tool_calls(obj: dict[str, Any], role: str, ev_type: str) -> int:
    if isinstance(obj.get("tool_calls"), list):
        return len(obj["tool_calls"])
    item = obj.get("item")
    if ev_type == "item.completed" and isinstance(item, dict):
        if str(item.get("type") or "").lower() in CODEX_TOOL_ITEM_TYPES:
            return 1
    is_tool_result = role == "tool" or any(tok in ev_type for tok in ("result", "output", "response"))
    if not is_tool_result and (
        any(k in obj for k in ("toolCall", "tool_use", "function_call"))
        or any(tok in ev_type for tok in ("tool", "command", "exec"))
    ):
        return 1
    return 0


def _collect_event_strings(obj: dict[str, Any], ev_type: str, strings: list[str]) -> None:
    found_structured = False
    for key in (
        "tool_calls", "toolCall", "tool_use", "function_call", "item", "payload",
        "arguments", "args", "input", "command", "CommandLine", "Path", "file_path", "path",
    ):
        if key in obj:
            _collect_strings(obj[key], strings)
            found_structured = True
    if not found_structured and ("tool" in ev_type or "command" in ev_type or "exec" in ev_type):
        _collect_strings(obj, strings)


def _parse_transcript_jsonl(transcript_path: Path) -> dict[str, Any]:
    """Extract tool-call strings (ignoring system prompts) and optional efficiency metrics."""
    strings: list[str] = []
    lines_read = 0
    assistant_turns = 0
    tool_calls = 0
    input_tokens = 0
    output_tokens = 0
    total_tokens = 0
    saw_input = False
    saw_output = False
    saw_total = False

    if not transcript_path.is_file():
        return {
            "strings": strings,
            "lines_parsed": 0,
            "efficiency": {
                "assistant_turns": 0,
                "tool_calls": 0,
                "input_tokens": None,
                "output_tokens": None,
                "total_tokens": None,
            },
        }

    for raw in transcript_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s:
            continue
        lines_read += 1
        try:
            obj = json.loads(s)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        role = str(obj.get("role") or obj.get("source") or "").lower()
        ev_type = str(obj.get("type") or "").lower()

        in_t, out_t, tot_t = _extract_usage_from_obj(obj)
        if in_t is not None:
            input_tokens += in_t
            saw_input = True
        if out_t is not None:
            output_tokens += out_t
            saw_output = True
        if tot_t is not None:
            total_tokens += tot_t
            saw_total = True

        if role == "system" or ev_type in {"system", "system_message", "session_meta"}:
            continue
        if role == "assistant" or ev_type in {"assistant", "assistant_message", "turn.completed", "response.completed"}:
            assistant_turns += 1
        tool_calls += _count_event_tool_calls(obj, role, ev_type)
        _collect_event_strings(obj, ev_type, strings)

    return {
        "strings": strings,
        "lines_parsed": lines_read,
        "efficiency": {
            "assistant_turns": assistant_turns,
            "tool_calls": tool_calls,
            "input_tokens": input_tokens if saw_input else None,
            "output_tokens": output_tokens if saw_output else None,
            "total_tokens": total_tokens if saw_total else None,
        },
    }


def _summarize_efficiency(rows: list[dict[str, Any]]) -> dict[str, float | None]:
    turns = [r["assistant_turns"] for r in rows if type(r.get("assistant_turns")) is int]
    calls = [r["tool_calls"] for r in rows if type(r.get("tool_calls")) is int]
    tokens = [r["total_tokens"] for r in rows if type(r.get("total_tokens")) is int]
    return {
        "assistant_turns": round(float(statistics.median(turns)), 3) if turns else None,
        "tool_calls": round(float(statistics.median(calls)), 3) if calls else None,
        "total_tokens": round(float(statistics.median(tokens)), 3) if tokens else None,
    }


def audit_transcripts_logic(
    runs: list[dict[str, Any]],
    tracked_text_files: list[str],
    global_markers: list[str] | None = None,
) -> dict[str, Any]:
    markers = list(global_markers) if global_markers else list(DEFAULT_GLOBAL_SKILL_MARKERS)
    all_worktrees: dict[str, list[str]] = {}
    for r in runs:
        if r.get("worktree"):
            raw_wt = str(r["worktree"])
            res_wt = str(Path(raw_wt).resolve())
            all_worktrees[r["run_id"]] = list(dict.fromkeys([raw_wt, res_wt]))
    text_files = sorted(set(tracked_text_files))

    per_run: list[dict[str, Any]] = []
    opened_any: set[str] = set()
    by_condition: dict[str, dict[str, Any]] = {}
    total_leaks = 0

    for run in runs:
        run_id = run["run_id"]
        cond = run["condition"]
        tpath = Path(run["transcript_path"])
        own_wts = all_worktrees.get(run_id, [])
        parsed = _parse_transcript_jsonl(tpath)
        raw_strings = parsed["strings"]
        line_count = parsed["lines_parsed"]
        efficiency = parsed["efficiency"]

        expanded_pool: list[str] = []
        for s in raw_strings:
            expanded_pool.append(s)
            expanded_pool.extend(_expand_braces(s))
        corpus = "\n".join(expanded_pool)

        opened: list[str] = []
        for rel in text_files:
            if rel in corpus or any(f"{wt}/{rel}" in corpus for wt in own_wts):
                opened.append(rel)
                opened_any.add(rel)

        unopened = [rel for rel in text_files if rel not in opened]

        global_leaks: list[str] = []
        for m in markers:
            if m in corpus:
                global_leaks.append(m)

        cross_wt_leaks: list[str] = []
        for other_id, other_wts in all_worktrees.items():
            if other_id != run_id and any(wt and wt in corpus for wt in other_wts):
                cross_wt_leaks.append(other_id)

        leak_count = len(global_leaks) + len(cross_wt_leaks)
        total_leaks += leak_count
        per_run.append({
            "run_id": run_id,
            "condition": cond,
            "transcript_exists": tpath.is_file(),
            "lines_parsed": line_count,
            "efficiency": efficiency,
            "opened_files": opened,
            "unopened_files": unopened,
            "global_skill_leaks": global_leaks,
            "cross_worktree_leaks": cross_wt_leaks,
        })
        c_entry = by_condition.setdefault(
            cond, {"runs": 0, "opened_union": set(), "leaks": 0, "efficiencies": []}
        )
        c_entry["runs"] += 1
        c_entry["opened_union"].update(opened)
        c_entry["leaks"] += leak_count
        if tpath.is_file():
            c_entry["efficiencies"].append(efficiency)

    return {
        "schema_version": 2,
        "status": "ok" if total_leaks == 0 else "leaks_detected",
        "tracked_text_count": len(text_files),
        "never_opened_anywhere": [f for f in text_files if f not in opened_any],
        "opened_somewhere": sorted(opened_any),
        "total_leaks": total_leaks,
        "by_condition": {
            c: {
                "runs": info["runs"],
                "opened_union": sorted(info["opened_union"]),
                "leaks": info["leaks"],
                "efficiency_medians": _summarize_efficiency(info["efficiencies"]),
            }
            for c, info in sorted(by_condition.items())
        },
        "runs": per_run,
    }


def _collect_worktree_diff(wt: Path, base_sha: str) -> str:
    """Return unified diff vs base_sha including untracked text files without mutating wt."""
    diff_res = _git(wt, "diff", "--no-color", base_sha)
    if diff_res.returncode != 0:
        raise RuntimeError(f"git diff failed in {wt}: {diff_res.stderr.strip()}")
    parts = [diff_res.stdout]

    untracked_res = _git(wt, "ls-files", "--others", "--exclude-standard", "-z")
    if untracked_res.returncode == 0:
        for rel in [p for p in untracked_res.stdout.split("\0") if p]:
            full = wt / rel
            if not full.is_file() or full.is_symlink():
                continue
            try:
                content = full.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                parts.append(f"diff --git a/{rel} b/{rel}\nnew binary file (omitted)\n")
                continue
            lines = content.splitlines()
            body = "\n".join(f"+{line}" for line in lines)
            parts.append(
                f"diff --git a/{rel} b/{rel}\n"
                f"new file mode 100644\n"
                f"--- /dev/null\n"
                f"+++ b/{rel}\n"
                f"@@ -0,0 +1,{len(lines)} @@\n"
                f"{body}\n"
            )
    return "\n".join(p for p in parts if p)


def _scrub_text(text: str, forbidden: list[str]) -> str:
    cleaned = re.sub(
        r"^index [0-9a-f]{7,64}\.\.[0-9a-f]{7,64}( \d+)?$",
        "index <REDACTED>..<REDACTED>",
        text,
        flags=re.MULTILINE,
    )
    for token in sorted({t for t in forbidden if t}, key=len, reverse=True):
        cleaned = re.sub(re.escape(token), "<REDACTED>", cleaned, flags=re.IGNORECASE)
    return cleaned


def _validate_export_paths(out_dir: Path, keymap_out: Path) -> tuple[Path, Path]:
    if out_dir.is_symlink() or keymap_out.is_symlink():
        raise ValueError("Refusing to write judge bundle or keymap through a symlink")
    out = out_dir.resolve()
    keymap = keymap_out.resolve()
    if keymap == out or out in keymap.parents:
        raise ValueError("Refusing to write --keymap-out inside --out-dir (would break blinding)")
    if out.exists() and not out.is_dir():
        raise ValueError(f"Judge bundle path must be a directory: {out}")
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"Judge bundle directory must be empty or non-existent: {out}")
    return out, keymap


def _collect_leak_tokens(
    manifest: dict[str, Any],
    runs: list[dict[str, Any]],
    extra_redact: list[str] | None,
) -> list[str]:
    forbidden_global: list[str] = []
    if manifest.get("repo"):
        forbidden_global.append(str(manifest["repo"]))
    if manifest.get("out_dir"):
        forbidden_global.append(str(manifest["out_dir"]))
    for cond, sha in (manifest.get("conditions") or {}).items():
        forbidden_global.append(str(sha))
        forbidden_global.append(str(sha)[:7])
        forbidden_global.append(f"condition-{cond}")
        forbidden_global.append(f"condition_{cond}")
        forbidden_global.append(f"condition {cond}")
        forbidden_global.append(f"cond-{cond}")
    for r in runs:
        forbidden_global.append(str(r["run_id"]))
        if r.get("worktree_slug"):
            forbidden_global.append(str(r["worktree_slug"]))
        if r.get("worktree"):
            forbidden_global.append(str(Path(r["worktree"]).resolve()))
            forbidden_global.append(str(r["worktree"]))
    explicit_redact = [t for t in (extra_redact or []) if isinstance(t, str) and t]
    return sorted({t for t in forbidden_global if len(t) >= 4} | set(explicit_redact))


def blind_export_logic(
    manifest: dict[str, Any],
    out_dir: Path,
    keymap_out: Path,
    seed: int | None = None,
    extra_redact: list[str] | None = None,
) -> tuple[int, dict[str, Any]]:
    out, keymap = _validate_export_paths(out_dir, keymap_out)

    runs = list(manifest.get("runs", []))
    if not runs:
        raise ValueError("Manifest contains no runs")

    rng = random.Random(seed)
    order = list(range(len(runs)))
    rng.shuffle(order)

    strict_leak_tokens = _collect_leak_tokens(manifest, runs, extra_redact)

    out.mkdir(parents=True, exist_ok=True)
    candidates_dir = out / "candidates"
    candidates_dir.mkdir()

    keymap_entries: list[dict[str, Any]] = []
    manifest_candidates: list[dict[str, Any]] = []
    leaks_found: list[dict[str, str]] = []

    try:
        for idx, run_idx in enumerate(order, start=1):
            run = runs[run_idx]
            cand_id = f"cand-{idx:02d}"
            cdir = candidates_dir / cand_id
            cdir.mkdir()

            wt = Path(run["worktree"])
            diff_raw = _collect_worktree_diff(wt, run["base_sha"])
            diff_clean = _scrub_text(diff_raw, strict_leak_tokens)
            diff_path = cdir / "diff.patch"
            diff_path.write_text(diff_clean, encoding="utf-8")

            probe_copied = False
            probe_src = Path(run["probe_path"]) if run.get("probe_path") else None
            if probe_src and probe_src.is_file():
                probe_clean = _scrub_text(probe_src.read_text(encoding="utf-8", errors="ignore"), strict_leak_tokens)
                (cdir / "probe.json").write_text(probe_clean, encoding="utf-8")
                probe_copied = True

            for written in cdir.iterdir():
                body = written.read_text(encoding="utf-8", errors="ignore").lower()
                for tok in strict_leak_tokens:
                    if tok.lower() in body:
                        leaks_found.append({"candidate_id": cand_id, "file": written.name, "token": tok})

            keymap_entries.append({
                "candidate_id": cand_id,
                "run_id": run["run_id"],
                "worktree_slug": run.get("worktree_slug"),
                "condition": run["condition"],
                "replicate": run["replicate"],
                "base_sha": run["base_sha"],
            })
            manifest_candidates.append({
                "candidate_id": cand_id,
                "diff": f"candidates/{cand_id}/diff.patch",
                "probe": f"candidates/{cand_id}/probe.json" if probe_copied else None,
            })

        if leaks_found:
            shutil.rmtree(out)
            return 2, {"status": "leak_blocked", "leaks": leaks_found}

        judge_manifest = {
            "schema_version": 2,
            "scoring_mode": "single_pass_comparative",
            "instructions": (
                "Grade ALL candidates in a single pass on one unified scale against the "
                "pre-registered 3-6 observable behavioral rubric criteria using diff.patch "
                "and probe.json only. Never grade from agent self-reports."
            ),
            "candidates": manifest_candidates,
        }
        (out / "judge-manifest.json").write_text(
            json.dumps(judge_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        keymap.parent.mkdir(parents=True, exist_ok=True)
        keymap_payload = {
            "schema_version": 2,
            "seed": seed,
            "judge_bundle": str(out),
            "conditions": manifest.get("conditions", {}),
            "entries": keymap_entries,
        }
        keymap.write_text(json.dumps(keymap_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except Exception:
        if out.exists():
            shutil.rmtree(out)
        raise

    return 0, {
        "status": "ok",
        "candidates": len(manifest_candidates),
        "judge_bundle": str(out),
        "keymap_out": str(keymap),
        "leak_check": "passed",
    }


def _finite_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"Invalid finite numeric {label}: {value!r}")
    return float(value)


def _extract_grade_score(
    cid: str,
    grade: dict[str, Any],
    expected_criteria: tuple[str, ...] | None,
) -> tuple[float, dict[str, float] | None, tuple[str, ...] | None]:
    raw_criteria = grade.get("criteria_scores")
    if raw_criteria is None:
        if expected_criteria is not None:
            raise ValueError(f"Missing criteria_scores for {cid}; all candidates must share the same criteria")
        return _finite_number(grade.get("score"), f"score for {cid}"), None, None

    if not isinstance(raw_criteria, dict) or not raw_criteria:
        raise ValueError(f"Invalid criteria_scores for {cid}: expected a non-empty object")
    keys = tuple(sorted(raw_criteria.keys()))
    if any(not isinstance(k, str) or not k.strip() for k in keys):
        raise ValueError(f"Invalid criterion key in criteria_scores for {cid}")
    if not (MIN_RUBRIC_CRITERIA <= len(keys) <= MAX_RUBRIC_CRITERIA):
        raise ValueError(
            f"criteria_scores for {cid} must define {MIN_RUBRIC_CRITERIA}-{MAX_RUBRIC_CRITERIA} "
            f"behavioral criteria, got {len(keys)}"
        )
    if expected_criteria is not None and keys != expected_criteria:
        raise ValueError(
            f"Inconsistent criteria_scores keys for {cid}: expected {list(expected_criteria)}, got {list(keys)}"
        )
    parsed_criteria = {k: _finite_number(raw_criteria[k], f"criterion {k} for {cid}") for k in keys}
    criteria_total = round(sum(parsed_criteria.values()), 6)
    if "score" in grade and grade["score"] is not None:
        explicit = _finite_number(grade["score"], f"score for {cid}")
        if abs(explicit - criteria_total) > 1e-6:
            raise ValueError(
                f"Score mismatch for {cid}: explicit score {explicit} != criteria sum {criteria_total}"
            )
        return explicit, parsed_criteria, keys
    return criteria_total, parsed_criteria, keys


def _build_judge_audit(grades_data: dict[str, Any], criteria_keys: tuple[str, ...] | None) -> dict[str, Any]:
    worker_family = grades_data.get("worker_model_family")
    judge_family = grades_data.get("judge_model_family")
    scoring_mode = grades_data.get("scoring_mode")

    cross_family: bool | None = None
    if isinstance(worker_family, str) and worker_family.strip() and isinstance(judge_family, str) and judge_family.strip():
        cross_family = worker_family.strip().lower() != judge_family.strip().lower()

    single_pass = scoring_mode == "single_pass_comparative"
    warnings: list[str] = []
    if cross_family is False:
        warnings.append("Judge and worker share the same model family; risk of stylistic self-preference bias.")
    elif cross_family is None:
        warnings.append("worker_model_family / judge_model_family omitted; cross-family independence unverified.")
    if not single_pass:
        warnings.append("scoring_mode is not 'single_pass_comparative'; risk of cross-call calibration drift.")
    if criteria_keys is None:
        warnings.append("Holistic single score used without 3-6 behavioral criteria_scores.")

    return {
        "worker_model": grades_data.get("worker_model"),
        "worker_model_family": worker_family,
        "judge_model": grades_data.get("judge_model"),
        "judge_model_family": judge_family,
        "cross_family_judge": cross_family,
        "scoring_mode": scoring_mode,
        "single_pass_comparative": single_pass,
        "criteria_count": len(criteria_keys) if criteria_keys else 0,
        "criteria_keys": list(criteria_keys) if criteria_keys else [],
        "warnings": warnings,
    }


def _suggest_hardening_layer(defect_text: str) -> str:
    low = defect_text.lower()
    for layer, keywords in HARDENING_LAYER_RULES:
        if any(kw in low for kw in keywords):
            return layer
    return "L3_testing_probe"


def _build_hardening_queue(rows_by_cond: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    buckets: dict[str, dict[str, Any]] = {}
    for cond, rows in rows_by_cond.items():
        for row in rows:
            raw_defects = row.get("defects")
            if not isinstance(raw_defects, list):
                continue
            for item in raw_defects:
                if not isinstance(item, str) or not item.strip():
                    continue
                norm = " ".join(item.strip().lower().split())
                bucket = buckets.setdefault(
                    norm,
                    {
                        "defect": item.strip(),
                        "normalized_key": norm,
                        "count": 0,
                        "conditions": set(),
                        "candidates": [],
                        "suggested_layer": _suggest_hardening_layer(norm),
                    },
                )
                bucket["count"] += 1
                bucket["conditions"].add(cond)
                bucket["candidates"].append(row["candidate_id"])

    queue: list[dict[str, Any]] = []
    for bucket in buckets.values():
        queue.append({
            "defect": bucket["defect"],
            "normalized_key": bucket["normalized_key"],
            "count": bucket["count"],
            "recurring": bucket["count"] >= 2,
            "conditions": sorted(bucket["conditions"]),
            "candidates": sorted(set(bucket["candidates"])),
            "suggested_layer": bucket["suggested_layer"],
        })
    queue.sort(key=lambda x: (-x["count"], -len(x["conditions"]), x["normalized_key"]))
    return queue


def _index_keymap_entries(keymap: dict[str, Any]) -> dict[str, dict[str, Any]]:
    entries: dict[str, dict[str, Any]] = {}
    for entry in keymap.get("entries", []):
        cid = entry.get("candidate_id")
        if not isinstance(cid, str) or not cid:
            raise ValueError("Keymap entry missing non-empty candidate_id")
        if cid in entries:
            raise ValueError(f"Duplicate candidate_id in keymap: {cid}")
        entries[cid] = entry
    if not entries:
        raise ValueError("Keymap has no entries")
    return entries


def _index_grades(grades_data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    grade_map: dict[str, dict[str, Any]] = {}
    for g in grades_data.get("grades", []):
        cid = g.get("candidate_id")
        if cid in grade_map:
            raise ValueError(f"Duplicate grade for {cid}")
        grade_map[cid] = g
    return grade_map


def _index_run_efficiency(transcript_audit: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    run_eff_map: dict[str, dict[str, Any]] = {}
    if isinstance(transcript_audit, dict):
        for r in transcript_audit.get("runs", []):
            if isinstance(r, dict) and r.get("run_id") and isinstance(r.get("efficiency"), dict):
                if r.get("transcript_exists", True):
                    run_eff_map[str(r["run_id"])] = r["efficiency"]
    return run_eff_map


def _group_graded_rows(
    entries: dict[str, dict[str, Any]],
    grade_map: dict[str, dict[str, Any]],
    run_eff_map: dict[str, dict[str, Any]],
) -> tuple[dict[str, list[dict[str, Any]]], tuple[str, ...] | None]:
    # Ensure either all grades provide criteria_scores or none do
    any_criteria = any(grade_map[cid].get("criteria_scores") is not None for cid in entries)
    expected_criteria: tuple[str, ...] | None = None
    by_cond: dict[str, list[dict[str, Any]]] = {}
    for cid in sorted(entries):
        meta = entries[cid]
        g = grade_map[cid]
        if any_criteria and g.get("criteria_scores") is None:
            raise ValueError(f"Missing criteria_scores for {cid}; mixed holistic/criteria grades are unsupported")
        score, parsed_criteria, expected_criteria = _extract_grade_score(cid, g, expected_criteria)
        by_cond.setdefault(meta["condition"], []).append({
            "candidate_id": cid,
            "run_id": meta["run_id"],
            "replicate": meta["replicate"],
            "score": score,
            "criteria_scores": parsed_criteria,
            "probe_passed": g.get("probe_passed"),
            "defects": g.get("defects") if isinstance(g.get("defects"), list) else [],
            "efficiency": run_eff_map.get(str(meta["run_id"])),
        })
    return by_cond, expected_criteria


def _build_condition_summary(
    cond_order: list[str],
    by_cond: dict[str, list[dict[str, Any]]],
    expected_criteria: tuple[str, ...] | None,
) -> dict[str, dict[str, Any]]:
    summary: dict[str, dict[str, Any]] = {}
    for c in cond_order:
        rows = by_cond[c]
        scores = [r["score"] for r in rows]
        probes = [r["probe_passed"] for r in rows if isinstance(r["probe_passed"], bool)]
        entry: dict[str, Any] = {
            "replicates": len(rows),
            "min": min(scores),
            "median": statistics.median(scores),
            "mean": round(statistics.mean(scores), 3),
            "max": max(scores),
            "probe_pass_rate": round(sum(1 for p in probes if p) / len(probes), 4) if probes else None,
            "scores": scores,
        }
        if expected_criteria is not None:
            entry["criteria_medians"] = {
                k: round(statistics.median(r["criteria_scores"][k] for r in rows), 3)
                for k in expected_criteria
            }
        eff_rows = [r["efficiency"] for r in rows if isinstance(r.get("efficiency"), dict)]
        if eff_rows:
            entry["efficiency_medians"] = _summarize_efficiency(eff_rows)
        summary[c] = entry
    return summary


def _build_condition_comparisons(
    cond_order: list[str],
    summary: dict[str, dict[str, Any]],
    prune_threshold: float,
) -> list[dict[str, Any]]:
    comparisons: list[dict[str, Any]] = []
    for i in range(len(cond_order)):
        for j in range(i + 1, len(cond_order)):
            larger, smaller = cond_order[i], cond_order[j]
            s_lg, s_sm = summary[larger], summary[smaller]
            delta = round(s_lg["median"] - s_sm["median"], 3)
            probe_regressed = (
                s_lg["probe_pass_rate"] is not None
                and s_sm["probe_pass_rate"] is not None
                and s_lg["probe_pass_rate"] < s_sm["probe_pass_rate"]
            )
            earned = delta >= prune_threshold and not probe_regressed
            comp: dict[str, Any] = {
                "larger": larger,
                "smaller": smaller,
                "median_delta": delta,
                "prune_threshold": prune_threshold,
                "probe_regressed": probe_regressed,
                "verdict": f"KEEP_{larger}" if earned else f"PRUNE_{larger}_FOR_{smaller}",
            }
            eff_lg = s_lg.get("efficiency_medians") or {}
            eff_sm = s_sm.get("efficiency_medians") or {}
            if eff_lg.get("tool_calls") is not None and eff_sm.get("tool_calls") is not None:
                comp["tool_calls_delta"] = round(eff_lg["tool_calls"] - eff_sm["tool_calls"], 3)
            if eff_lg.get("total_tokens") is not None and eff_sm.get("total_tokens") is not None:
                comp["total_tokens_delta"] = round(eff_lg["total_tokens"] - eff_sm["total_tokens"], 3)
            comparisons.append(comp)
    return comparisons


def _resolve_condition_order(order: list[str] | None, known_conditions: set[str]) -> list[str]:
    if order is None:
        return sorted(known_conditions)
    if not order or len(order) != len(set(order)):
        raise ValueError(f"Invalid condition order {order!r}: conditions must be unique and non-empty")
    unknown = sorted(set(order) - known_conditions)
    missing = sorted(known_conditions - set(order))
    if unknown or missing:
        raise ValueError(
            f"Condition order {order!r} must match graded conditions exactly "
            f"(unknown={unknown}, missing={missing})"
        )
    return list(order)


def score_logic(
    keymap: dict[str, Any],
    grades_data: dict[str, Any],
    min_replicates: int,
    prune_threshold: float,
    order: list[str] | None = None,
    *,
    require_criteria: bool = False,
    require_cross_family: bool = False,
    transcript_audit: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    prune_threshold = _finite_number(prune_threshold, "prune_threshold")
    entries = _index_keymap_entries(keymap)
    grade_map = _index_grades(grades_data)

    missing = sorted(set(entries) - set(grade_map))
    extra = sorted(set(grade_map) - set(entries))
    if missing or extra:
        return 2, {
            "status": "incomplete",
            "reason": "Grade set does not match sealed keymap",
            "missing_candidates": missing,
            "unexpected_candidates": extra,
        }

    run_eff_map = _index_run_efficiency(transcript_audit)
    by_cond, expected_criteria = _group_graded_rows(entries, grade_map, run_eff_map)

    judge_audit = _build_judge_audit(grades_data, expected_criteria)
    if require_criteria and expected_criteria is None:
        return 2, {
            "status": "invalid_rubric",
            "reason": f"--require-criteria demands {MIN_RUBRIC_CRITERIA}-{MAX_RUBRIC_CRITERIA} criteria_scores per candidate",
            "judge_audit": judge_audit,
        }
    if require_cross_family and judge_audit["cross_family_judge"] is not True:
        return 2, {
            "status": "invalid_judge",
            "reason": "--require-cross-family demands distinct non-empty worker_model_family and judge_model_family",
            "judge_audit": judge_audit,
        }

    cond_order = _resolve_condition_order(order, set(by_cond.keys()))
    under_replicated = {c: len(by_cond.get(c, [])) for c in cond_order if len(by_cond.get(c, [])) < min_replicates}
    if under_replicated:
        return 2, {
            "status": "incomplete",
            "reason": f"Requires >= {min_replicates} replicates per condition before pruning",
            "under_replicated": under_replicated,
        }

    summary = _build_condition_summary(cond_order, by_cond, expected_criteria)
    comparisons = _build_condition_comparisons(cond_order, summary, prune_threshold)
    hardening_queue = _build_hardening_queue(by_cond)

    return 0, {
        "status": "ok",
        "judge_model": grades_data.get("judge_model"),
        "judge_audit": judge_audit,
        "min_replicates": min_replicates,
        "prune_threshold": prune_threshold,
        "condition_order_largest_to_smallest": cond_order,
        "summary": summary,
        "comparisons": comparisons,
        "hardening_queue": hardening_queue,
        "recurring_defect_count": sum(1 for item in hardening_queue if item["recurring"]),
    }


def _dir_bytes(path: Path) -> int:
    total = 0
    if not path.exists() or path.is_symlink():
        return 0
    if path.is_file():
        st = path.lstat()
        return st.st_blocks * 512 if hasattr(st, "st_blocks") else st.st_size
    for dp, _dirs, fns in os.walk(path, followlinks=False):
        for fn in fns:
            fp = Path(dp) / fn
            try:
                st = fp.lstat()
                if not fp.is_symlink():
                    total += st.st_blocks * 512 if hasattr(st, "st_blocks") else st.st_size
            except OSError:
                continue
    return total


def _assert_safe_child(raw_path: Path, allowed_parent: Path, protected_repo: Path | None = None) -> Path:
    if raw_path.is_symlink():
        raise ValueError(f"Refusing to remove symlink: {raw_path}")
    resolved = raw_path.resolve()
    parent_res = allowed_parent.resolve()
    if parent_res not in resolved.parents:
        raise ValueError(f"Refusing to remove path outside {parent_res}: {resolved}")
    if protected_repo is not None:
        repo_res = protected_repo.resolve()
        if resolved == repo_res or resolved in repo_res.parents or repo_res in resolved.parents:
            raise ValueError(f"Refusing to remove path overlapping repo {repo_res}: {resolved}")
    return resolved


def _collect_manifest_cleanup_targets(
    manifest: dict[str, Any],
    seen: set[Path],
    targets: list[tuple[Path, str, Path | None]],
) -> tuple[Path, Path | None]:
    out_raw = manifest.get("out_dir")
    if not out_raw:
        raise ValueError("Manifest missing out_dir")
    out_raw_path = Path(out_raw)
    if out_raw_path.is_symlink():
        raise ValueError(f"Refusing cleanup through symlink out_dir: {out_raw_path}")
    out_dir = out_raw_path.resolve()
    repo_raw = manifest.get("repo")
    repo_path = Path(repo_raw).resolve() if repo_raw else None
    if repo_path is not None and (
        out_dir == repo_path or out_dir in repo_path.parents or repo_path in out_dir.parents
    ):
        raise ValueError(f"Refusing cleanup: out_dir {out_dir} overlaps repo {repo_path}")
    for run in manifest.get("runs", []):
        for key in ("worktree", "iso_home"):
            raw = run.get(key)
            if not raw:
                continue
            cand_raw = Path(raw)
            cand_res = _assert_safe_child(cand_raw, out_dir, protected_repo=repo_path)
            if cand_res not in seen and cand_raw.exists():
                seen.add(cand_res)
                targets.append((cand_res, key, repo_path if key == "worktree" else None))
    return out_dir, repo_path


def _collect_ablation_dir_cleanup_targets(
    ablation_dir: Path,
    prune_repo: Path | None,
    seen: set[Path],
    targets: list[tuple[Path, str, Path | None]],
) -> None:
    if ablation_dir.is_symlink():
        raise ValueError(f"Refusing symlink ablation_dir: {ablation_dir}")
    root = ablation_dir.resolve()
    if not root.is_dir():
        raise ValueError(f"ablation_dir does not exist or is not a directory: {root}")
    candidates: list[tuple[Path, str]] = [(root / "snapshots", "snapshots")]
    runs_root = root / "runs"
    if runs_root.exists():
        if runs_root.is_symlink():
            raise ValueError(f"Refusing symlink runs dir: {runs_root}")
        if runs_root.is_dir():
            for child in sorted(runs_root.iterdir()):
                if child.is_dir() and not child.is_symlink():
                    candidates.append((child / "repo", "run_repo"))
                    candidates.append((child / "iso_home", "iso_home"))
    for cand_raw, kind in candidates:
        if not cand_raw.exists() and not cand_raw.is_symlink():
            continue
        cand_res = _assert_safe_child(cand_raw, root, protected_repo=prune_repo)
        if cand_res not in seen:
            seen.add(cand_res)
            targets.append((cand_res, kind, None))


def _execute_cleanup_targets(
    targets: list[tuple[Path, str, Path | None]],
    *,
    dry_run: bool,
) -> tuple[list[dict[str, Any]], int]:
    entries: list[dict[str, Any]] = []
    total_bytes = 0
    for target_path, kind, wt_repo in targets:
        size_bytes = _dir_bytes(target_path)
        total_bytes += size_bytes
        if not dry_run:
            if wt_repo is not None and wt_repo.is_dir():
                _git(wt_repo, "worktree", "remove", "--force", str(target_path))
            if target_path.exists():
                shutil.rmtree(target_path)
        entries.append({"path": str(target_path), "kind": kind, "bytes": size_bytes})
    return entries, total_bytes


def cleanup_logic(
    manifest: dict[str, Any] | None = None,
    ablation_dir: Path | None = None,
    dry_run: bool = False,
) -> tuple[int, dict[str, Any]]:
    if manifest is None and ablation_dir is None:
        raise ValueError("Provide --manifest and/or --ablation-dir")

    targets: list[tuple[Path, str, Path | None]] = []
    seen: set[Path] = set()
    prune_repo: Path | None = None
    manifest_out_dir: Path | None = None

    if manifest is not None:
        manifest_out_dir, prune_repo = _collect_manifest_cleanup_targets(manifest, seen, targets)

    if ablation_dir is not None:
        _collect_ablation_dir_cleanup_targets(ablation_dir, prune_repo, seen, targets)

    entries, total_bytes = _execute_cleanup_targets(targets, dry_run=dry_run)

    if not dry_run and manifest_out_dir is not None:
        work_container = manifest_out_dir / "work"
        if work_container.is_dir() and not work_container.is_symlink() and not any(work_container.iterdir()):
            work_container.rmdir()

    pruned_repo: str | None = None
    if not dry_run and prune_repo is not None and prune_repo.is_dir():
        res = _git(prune_repo, "worktree", "prune")
        if res.returncode == 0:
            pruned_repo = str(prune_repo)

    return 0, {
        "status": "dry_run" if dry_run else "ok",
        "dry_run": dry_run,
        "removed_count": len(entries),
        "reclaimed_bytes": total_bytes,
        "pruned_repo": pruned_repo,
        "targets": entries,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bidirectionally blinded ablation helper for agent-context-craft.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cb = sub.add_parser("check-blinding", help="Scan worker prompts and paths for observer-effect leaks.")
    p_cb.add_argument("--prompt", action="append", default=[], help="Worker prompt text to scan")
    p_cb.add_argument("--prompt-file", action="append", default=[], help="File containing worker prompt text")
    p_cb.add_argument("--path", action="append", default=[], help="Worker-visible path or slug to scan")

    p_vc = sub.add_parser("verify-commits", help="Verify A/B/C differ ONLY in declared text globs.")
    p_vc.add_argument("--repo", default=".")
    p_vc.add_argument("--commit", action="append", required=True, help="Condition commit, e.g. A=<sha>")
    p_vc.add_argument("--text-glob", action="append", required=True, help="Allowed text glob under test")

    p_pw = sub.add_parser("prep-worktrees", help="Create isolated detached worktrees with opaque project slugs.")
    p_pw.add_argument("--repo", default=".")
    p_pw.add_argument("--out-dir", required=True)
    p_pw.add_argument("--commit", action="append", required=True)
    p_pw.add_argument("--text-glob", action="append", required=True)
    p_pw.add_argument("--replicates", type=int, default=3)
    p_pw.add_argument("--project-slug", default=None, help="Natural project slug prefix for opaque worktree dirs")
    p_pw.add_argument("--seed", type=int, default=None, help="Optional RNG seed for reproducible slug generation")
    p_pw.add_argument(
        "--strict-blinding",
        action="store_true",
        help="Fail closed if --out-dir itself contains eval/ablation vocabulary",
    )

    p_at = sub.add_parser("audit-transcripts", help="Audit JSONL transcripts for opened files & leaks.")
    p_at.add_argument("--manifest", required=True, help="Path to run-plan.json")
    p_at.add_argument("--inventory", default=None, help="Optional inventory.json supplying tracked text files")
    p_at.add_argument("--text-file", action="append", default=[], help="Additional tracked relative path to check")
    p_at.add_argument("--global-marker", action="append", default=[], help="Override global-skill leak path markers")
    p_at.add_argument("--out", default=None)

    p_be = sub.add_parser("blind-export", help="Export scrubbed blinded diffs + sealed keymap.")
    p_be.add_argument("--manifest", required=True)
    p_be.add_argument("--out-dir", required=True)
    p_be.add_argument("--keymap-out", required=True)
    p_be.add_argument("--seed", type=int, default=None)
    p_be.add_argument("--extra-redact", action="append", default=[])

    p_sc = sub.add_parser("score", help="Unblind judge grades and evaluate pre-registered prune rule.")
    p_sc.add_argument("--keymap", required=True)
    p_sc.add_argument("--grades", required=True)
    p_sc.add_argument("--min-replicates", type=int, default=3)
    p_sc.add_argument("--prune-threshold", type=float, default=2.0)
    p_sc.add_argument("--order", default=None, help="Comma-separated largest->smallest conditions, e.g. A,B,C")
    p_sc.add_argument("--require-criteria", action="store_true", help="Fail unless 3-6 criteria_scores are present")
    p_sc.add_argument(
        "--require-cross-family",
        action="store_true",
        help="Fail unless worker_model_family and judge_model_family are distinct",
    )
    p_sc.add_argument(
        "--transcript-audit",
        default=None,
        help="Optional transcript-audit.json to attach per-condition efficiency medians",
    )
    p_sc.add_argument("--out", default=None)

    p_cl = sub.add_parser(
        "cleanup",
        help="Remove ablation worktrees, standalone snapshots, and per-run repo/iso_home copies while preserving logs, diffs, probes, keymaps, and scorecards.",
    )
    p_cl.add_argument("--manifest", default=None, help="Path to run-plan.json from prep-worktrees")
    p_cl.add_argument("--ablation-dir", default=None, help="Standalone ablation dir holding snapshots/ and runs/*/{repo,iso_home}")
    p_cl.add_argument("--dry-run", action="store_true", help="Preview targets and bytes without deleting")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "check-blinding":
            prompts = list(args.prompt)
            for pf in args.prompt_file:
                prompts.append(Path(pf).read_text(encoding="utf-8"))
            rc, payload = check_worker_blinding_logic(prompts=prompts, paths=args.path)
        elif args.cmd == "verify-commits":
            rc, payload = verify_commits_logic(Path(args.repo), _parse_kv(args.commit, "--commit"), args.text_glob)
        elif args.cmd == "prep-worktrees":
            rc, payload = prep_worktrees_logic(
                Path(args.repo),
                Path(args.out_dir),
                _parse_kv(args.commit, "--commit"),
                args.text_glob,
                args.replicates,
                project_slug=args.project_slug,
                seed=args.seed,
                strict_blinding=args.strict_blinding,
            )
        elif args.cmd == "audit-transcripts":
            manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
            files = list(args.text_file)
            if args.inventory:
                inv = json.loads(Path(args.inventory).read_text(encoding="utf-8"))
                files.extend(item["path"] for item in inv.get("files", []) if not item.get("protected"))
            payload = audit_transcripts_logic(
                manifest.get("runs", []),
                files,
                global_markers=args.global_marker or None,
            )
            rc = 0 if payload["total_leaks"] == 0 else 2
            if args.out:
                Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        elif args.cmd == "blind-export":
            manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
            rc, payload = blind_export_logic(
                manifest, Path(args.out_dir), Path(args.keymap_out), seed=args.seed, extra_redact=args.extra_redact
            )
        elif args.cmd == "score":
            keymap = json.loads(Path(args.keymap).read_text(encoding="utf-8"))
            grades = json.loads(Path(args.grades).read_text(encoding="utf-8"))
            transcript_audit = (
                json.loads(Path(args.transcript_audit).read_text(encoding="utf-8"))
                if args.transcript_audit
                else None
            )
            order = [x.strip() for x in args.order.split(",") if x.strip()] if args.order else None
            rc, payload = score_logic(
                keymap,
                grades,
                args.min_replicates,
                args.prune_threshold,
                order=order,
                require_criteria=args.require_criteria,
                require_cross_family=args.require_cross_family,
                transcript_audit=transcript_audit,
            )
            if args.out:
                Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        elif args.cmd == "cleanup":
            manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8")) if args.manifest else None
            ablation_dir = Path(args.ablation_dir) if args.ablation_dir else None
            rc, payload = cleanup_logic(manifest=manifest, ablation_dir=ablation_dir, dry_run=args.dry_run)
        else:
            raise ValueError(f"Unknown command: {args.cmd}")
    except (ValueError, RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
