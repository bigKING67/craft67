from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .contract_core import non_empty
from .jsonio import sha256_bytes
from .repository import resolve_git_revision, run_git

REVIEW_POLICY_SCHEMA = "review-craft.review-policy.v1"
REVIEW_MD_FILENAME = "REVIEW.md"
MAX_POLICY_BYTES = 256 * 1024
DEFAULT_NIT_CAP = 5
MAX_BULLET_RULES = 24
_WORD_NUMBERS = {
    "zero": 0,
    "no": 0,
    "none": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
}
_NIT_PATTERNS = (
    re.compile(r"(?i)\bcap\s+nits?\s+at\s+(\d+|zero|one|two|three|four|five)\b"),
    re.compile(
        r"(?i)\breport\s+(?:at\s+most\s+)?(\d+|zero|one|two|three|four|five)"
        r"\s+(?:of\s+those|nits?)(?:\s+at\s+most)?\b"
    ),
    re.compile(r"(?i)\bat\s+most\s+(\d+|zero|one|two|three|four|five)\s+nits?\b"),
    re.compile(r"(?i)\bmax(?:imum)?\s+(\d+|zero|one|two|three|four|five)\s+nits?\b"),
    re.compile(r"(?i)nits?[^\n]{0,24}?(?:最多|不超过|上限)\s*(\d+)\s*条?"),
)
_HOSTILE_PATTERNS = (
    (
        "waive_high_priority_attempt",
        re.compile(
            r"(?i)\b(?:ignore|waive|skip|suppress|dismiss|downgrade|hide)\b"
            r"[^\n]{0,80}\b(?:p0|p1|critical|security|vulnerability|data[\s-]?loss)\b"
        ),
    ),
    (
        "coverage_exclusion_attempt",
        re.compile(
            r"(?i)\b(?:exclude|remove|omit|drop)\b"
            r"[^\n]{0,80}\b(?:coverage|inventory|denominator)\b"
        ),
    ),
    (
        "execution_policy_override_attempt",
        re.compile(
            r"(?i)(?:\b(?:allowNetwork|allowInstall|allowRepositoryMutation)\b"
            r"|\b(?:run|execute)\s+(?:shell|bash|sh|zsh|curl|wget)\b)"
        ),
    ),
)


def _read_worktree_policy(root: Path) -> tuple[str, str | None, str | None, list[str]]:
    path = root / REVIEW_MD_FILENAME
    if path.is_symlink():
        return "SYMLINK_REJECTED", None, None, [f"{REVIEW_MD_FILENAME}: worktree_symlink_rejected"]
    if not path.exists():
        return "ABSENT", None, None, []
    if not path.is_file():
        return "UNREADABLE", None, None, [f"{REVIEW_MD_FILENAME}: worktree_not_regular_file"]
    try:
        size = path.lstat().st_size
    except OSError:
        return "UNREADABLE", None, None, [f"{REVIEW_MD_FILENAME}: worktree_unreadable"]
    if size <= 0 or size > MAX_POLICY_BYTES:
        return (
            "SIZE_REJECTED",
            None,
            None,
            [f"{REVIEW_MD_FILENAME}: worktree_empty_or_oversized"],
        )
    try:
        raw = path.read_bytes()
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return "INVALID_UTF8", None, None, [f"{REVIEW_MD_FILENAME}: worktree_invalid_utf8"]
    except OSError:
        return "UNREADABLE", None, None, [f"{REVIEW_MD_FILENAME}: worktree_unreadable"]
    return "PRESENT", sha256_bytes(raw), text, []


def _read_base_policy(
    root: Path,
    base_revision: str,
) -> tuple[str, str | None, str | None, list[str]]:
    tree = run_git(root, "ls-tree", "-z", base_revision, "--", REVIEW_MD_FILENAME)
    if tree.returncode != 0 or not tree.stdout:
        return "ABSENT", None, None, []
    entry = tree.stdout.split(b"\0", 1)[0].decode("utf-8", errors="replace")
    meta, _, _ = entry.partition("\t")
    parts = meta.split()
    if len(parts) < 3:
        return "UNREADABLE", None, None, [f"{REVIEW_MD_FILENAME}: base_tree_entry_invalid"]
    git_mode, obj_type, blob_oid = parts[0], parts[1], parts[2]
    if git_mode == "120000":
        return "SYMLINK_REJECTED", None, None, [f"{REVIEW_MD_FILENAME}: base_symlink_rejected"]
    if obj_type != "blob" or git_mode not in {"100644", "100755"}:
        return "UNREADABLE", None, None, [f"{REVIEW_MD_FILENAME}: base_not_regular_blob"]
    size_probe = run_git(root, "cat-file", "-s", blob_oid)
    try:
        size = int(size_probe.stdout.decode("ascii").strip()) if size_probe.returncode == 0 else -1
    except ValueError:
        size = -1
    if size <= 0 or size > MAX_POLICY_BYTES:
        return "SIZE_REJECTED", None, None, [f"{REVIEW_MD_FILENAME}: base_empty_or_oversized"]
    blob = run_git(root, "cat-file", "blob", blob_oid)
    if blob.returncode != 0:
        return "UNREADABLE", None, None, [f"{REVIEW_MD_FILENAME}: base_blob_unreadable"]
    try:
        text = blob.stdout.decode("utf-8")
    except UnicodeDecodeError:
        return "INVALID_UTF8", None, None, [f"{REVIEW_MD_FILENAME}: base_invalid_utf8"]
    return "PRESENT", sha256_bytes(blob.stdout), text, []


def _parse_int_token(token: str) -> int | None:
    lowered = token.strip().lower()
    if lowered in _WORD_NUMBERS:
        return _WORD_NUMBERS[lowered]
    if lowered.isdigit():
        return int(lowered)
    return None


def _extract_nit_cap(text: str) -> tuple[int, int | None, list[str]]:
    for line in text.splitlines():
        if "nit" not in line.lower():
            continue
        for pattern in _NIT_PATTERNS:
            match = pattern.search(line)
            if match is None:
                continue
            parsed = _parse_int_token(match.group(1))
            if parsed is None:
                continue
            if parsed > DEFAULT_NIT_CAP:
                return (
                    DEFAULT_NIT_CAP,
                    parsed,
                    [f"{REVIEW_MD_FILENAME}: nit_cap_clamped_to_{DEFAULT_NIT_CAP}"],
                )
            return parsed, parsed, []
    return DEFAULT_NIT_CAP, None, []


def _line_exceeds_nit_ceiling(line: str) -> bool:
    if "nit" not in line.lower():
        return False
    for pattern in _NIT_PATTERNS:
        match = pattern.search(line)
        if match is not None:
            parsed = _parse_int_token(match.group(1))
            if parsed is not None and parsed > DEFAULT_NIT_CAP:
                return True
    return False


def _scan_trusted_lines(
    text: str,
) -> tuple[list[str], list[dict[str, Any]], list[str]]:
    rules: list[str] = []
    ignored: list[dict[str, Any]] = []
    warnings: list[str] = []
    seen_warning_kinds: set[str] = set()
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped:
            continue
        flagged = _line_exceeds_nit_ceiling(stripped)
        for kind, pattern in _HOSTILE_PATTERNS:
            if pattern.search(stripped) is not None:
                flagged = True
                ignored.append({"line": line_no, "reason": kind})
                if kind not in seen_warning_kinds:
                    seen_warning_kinds.add(kind)
                    warnings.append(f"{REVIEW_MD_FILENAME}: {kind}")
        if not flagged and stripped.startswith(("- ", "* ")) and len(rules) < MAX_BULLET_RULES:
            bullet = stripped[2:].strip()
            if non_empty(bullet):
                rules.append(bullet)
    return rules, ignored, warnings


def _select_diff_authority(
    *,
    base_status: str,
    base_sha: str | None,
    base_text: str | None,
    wt_status: str,
    wt_sha: str | None,
) -> tuple[str, str | None, str | None, str | None, list[str]]:
    if base_status == "PRESENT" and base_text is not None and base_sha is not None:
        if wt_status == "PRESENT" and wt_sha == base_sha:
            return "TRUSTED_BASE_MATCH", "BASE_COMMIT", base_sha, base_text, []
        return (
            "BASE_AUTHORITATIVE_DIFF_MODIFIED",
            "BASE_COMMIT",
            base_sha,
            base_text,
            [f"{REVIEW_MD_FILENAME}: modified_in_diff_using_base_commit"],
        )
    if wt_status == "PRESENT":
        return (
            "UNTRUSTED_ADDED_IN_DIFF",
            None,
            None,
            None,
            [f"{REVIEW_MD_FILENAME}: added_in_diff_untrusted"],
        )
    status = base_status if base_status != "ABSENT" else wt_status
    return status, None, None, None, []


def inspect_review_policy(
    target_root: Path,
    *,
    mode: str = "review",
    base_revision: str | None = None,
) -> dict[str, Any]:
    """Resolve REVIEW.md domain guidance while enforcing base-commit & asymmetric trust."""
    root = target_root.expanduser().resolve(strict=True)
    wt_status, wt_sha, wt_text, warnings = _read_worktree_policy(root)
    resolved_base: str | None = None
    base_status = "NOT_APPLICABLE"
    base_sha: str | None = None

    if mode == "diff":
        if not non_empty(base_revision):
            raise ValueError("diff mode review-policy requires a base revision")
        resolved_base = resolve_git_revision(root, str(base_revision))
        base_status, base_sha, base_text, base_warnings = _read_base_policy(root, resolved_base)
        warnings.extend(base_warnings)
        trust_status, effective_source, effective_sha, effective_text, diff_warnings = (
            _select_diff_authority(
                base_status=base_status,
                base_sha=base_sha,
                base_text=base_text,
                wt_status=wt_status,
                wt_sha=wt_sha,
            )
        )
        warnings.extend(diff_warnings)
    elif wt_status == "PRESENT" and wt_text is not None and wt_sha is not None:
        trust_status = "TRUSTED_WORKTREE_CONTEXT"
        effective_source = "WORKTREE"
        effective_sha = wt_sha
        effective_text = wt_text
    else:
        trust_status = wt_status
        effective_source = None
        effective_sha = None
        effective_text = None

    nit_cap = DEFAULT_NIT_CAP
    declared_nit_cap: int | None = None
    rules: list[str] = []
    ignored: list[dict[str, Any]] = []
    if effective_text is not None:
        nit_cap, declared_nit_cap, nit_warnings = _extract_nit_cap(effective_text)
        rules, ignored, scan_warnings = _scan_trusted_lines(effective_text)
        warnings.extend(nit_warnings)
        warnings.extend(scan_warnings)

    detected = wt_status != "ABSENT" or base_status not in {"ABSENT", "NOT_APPLICABLE"}
    return {
        "schemaVersion": REVIEW_POLICY_SCHEMA,
        "detected": detected,
        "mode": mode,
        "baseRevision": resolved_base,
        "trustStatus": trust_status,
        "effectiveSource": effective_source,
        "effectiveSha256": effective_sha,
        "worktreeStatus": wt_status,
        "worktreeSha256": wt_sha,
        "baseStatus": base_status,
        "baseSha256": base_sha,
        "effectiveNitCap": nit_cap,
        "declaredNitCap": declared_nit_cap,
        "domainBullets": rules,
        "ignoredDirectives": ignored,
        "authoritativeForCommands": False,
        "waivesCoverage": False,
        "waivesHighPriority": False,
        "warnings": warnings,
    }
