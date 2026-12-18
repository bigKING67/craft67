from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .contract_core import non_empty, safe_relative
from .jsonio import sha256_bytes
from .repository import run_git

WORKFLOW_PROOF_SCHEMA = "review-craft.workflow-proof.v1"
WORKFLOW_ROOT_NAMES = (".workflow", ".team-workflow")
TASK_RECORD_PREFIXES = (".workflow/tasks/", ".team-workflow/tasks/")
MAX_HANDOFF_BYTES = 1024 * 1024
MAX_ARTIFACT_BYTES = 4 * 1024 * 1024
MAX_TASKS = 32
SHA256_RE = re.compile(r"[a-f0-9]{64}")
HEX_OID_RE = re.compile(r"[a-f0-9]{40}|[a-f0-9]{64}")


def _has_symlink_component(root: Path, path: Path) -> bool:
    current = path
    while True:
        if current.is_symlink():
            return True
        if current == root or current.parent == current:
            return False
        current = current.parent


def _bounded_read_bytes(path: Path, max_bytes: int) -> bytes | None:
    try:
        stat = path.lstat()
    except OSError:
        return None
    if stat.st_size <= 0 or stat.st_size > max_bytes:
        return None
    try:
        return path.read_bytes()
    except OSError:
        return None


def _string_entries(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if non_empty(item)]


def _is_handoff_payload(payload: dict[str, Any]) -> bool:
    return payload.get("kind") == "Handoff" or payload.get("record_type") == "Handoff"


def _is_task_record_only_advance(
    root: Path,
    claimed_head: str,
    current_revision: str,
) -> bool:
    git_entry = root / ".git"
    if git_entry.is_symlink() or not git_entry.exists():
        return False
    if (
        HEX_OID_RE.fullmatch(claimed_head) is None
        or HEX_OID_RE.fullmatch(current_revision) is None
    ):
        return False
    ancestry = run_git(root, "merge-base", "--is-ancestor", claimed_head, current_revision)
    if ancestry.returncode != 0:
        return False
    diff = run_git(
        root,
        "diff",
        "--no-renames",
        "--name-only",
        "-z",
        claimed_head,
        current_revision,
        "--",
    )
    if diff.returncode != 0 or not diff.stdout:
        return False
    changed = [
        raw.decode("utf-8", errors="surrogateescape")
        for raw in diff.stdout.split(b"\0")
        if raw
    ]
    return bool(changed) and all(path.startswith(TASK_RECORD_PREFIXES) for path in changed)


def _classify_freshness(
    root: Path,
    claimed_head: str | None,
    current_revision: str | None,
    dirty: bool | None,
) -> str:
    if not non_empty(claimed_head) or not non_empty(current_revision):
        return "UNVERIFIED"
    claimed, current = str(claimed_head), str(current_revision)
    if claimed != current and not _is_task_record_only_advance(root, claimed, current):
        return "STALE_HEAD"
    if dirty is True:
        return "HEAD_MATCH_DIRTY"
    if dirty is False:
        return "HEAD_MATCH_CLEAN"
    return "HEAD_MATCH_UNKNOWN_DIRTY"


def _verify_proof_artifact(root: Path, item: Any) -> dict[str, Any]:
    if not isinstance(item, dict):
        return {"path": None, "status": "INVALID_ENTRY"}
    relative = item.get("path")
    claimed_sha = item.get("sha256")
    if not safe_relative(relative):
        return {"path": relative if isinstance(relative, str) else None, "status": "PATH_REJECTED"}
    if not isinstance(claimed_sha, str) or SHA256_RE.fullmatch(claimed_sha) is None:
        return {"path": relative, "status": "INVALID_SHA256"}
    candidate = root / relative
    if _has_symlink_component(root, candidate):
        return {"path": relative, "claimedSha256": claimed_sha, "status": "SYMLINK_REJECTED"}
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(root)
    except (OSError, ValueError):
        return {"path": relative, "claimedSha256": claimed_sha, "status": "MISSING"}
    if not resolved.is_file():
        return {"path": relative, "claimedSha256": claimed_sha, "status": "MISSING"}
    content = _bounded_read_bytes(resolved, MAX_ARTIFACT_BYTES)
    if content is None:
        return {"path": relative, "claimedSha256": claimed_sha, "status": "SIZE_EXCEEDED"}
    actual_sha = sha256_bytes(content)
    status = "MATCHED" if actual_sha == claimed_sha else "HASH_MISMATCH"
    return {
        "path": relative,
        "claimedSha256": claimed_sha,
        "actualSha256": actual_sha,
        "status": status,
    }


def _extract_proof_summary(payload: dict[str, Any]) -> dict[str, Any] | None:
    summary = payload.get("proof_summary")
    if not isinstance(summary, dict):
        return None
    raw_layers = summary.get("layers")
    layers: dict[str, dict[str, Any]] = {}
    if isinstance(raw_layers, dict):
        for layer, info in sorted(raw_layers.items()):
            if not non_empty(layer) or not isinstance(info, dict):
                continue
            layers[layer] = {
                "passed": info.get("passed", 0),
                "total": info.get("total", 0),
                "checks": _string_entries(info.get("checks")),
            }
    return {
        "layers": layers,
        "totalDurationSeconds": summary.get("total_duration_seconds"),
        "nonHermeticChecks": _string_entries(summary.get("non_hermetic_checks")),
        "unitOnlyWarning": bool(summary.get("unit_only_warning", False)),
    }


def _handoff_warnings(
    relative: str,
    payload: dict[str, Any],
    freshness: str,
    artifacts: list[dict[str, Any]],
    proof_summary: dict[str, Any] | None,
) -> list[str]:
    warnings: list[str] = []
    if payload.get("merge_authorized") is not False:
        warnings.append(f"{relative}: handoff_claimed_merge_authorized")
    if freshness == "STALE_HEAD":
        warnings.append(f"{relative}: handoff_stale_head")
    elif freshness == "HEAD_MATCH_DIRTY":
        warnings.append(f"{relative}: handoff_worktree_dirty")
    if any(row.get("status") != "MATCHED" for row in artifacts):
        warnings.append(f"{relative}: proof_artifact_integrity_failed")
    if proof_summary is not None:
        if proof_summary["unitOnlyWarning"]:
            warnings.append(f"{relative}: unit_only_proof_warning")
        if proof_summary["nonHermeticChecks"]:
            warnings.append(f"{relative}: non_hermetic_checks_present")
    return warnings


def _inspect_handoff_file(
    root: Path,
    path: Path,
    *,
    current_revision: str | None,
    dirty: bool | None,
) -> tuple[dict[str, Any] | None, list[str]]:
    relative = path.relative_to(root).as_posix()
    if _has_symlink_component(root, path):
        return None, [f"{relative}: symlink_rejected"]
    content = _bounded_read_bytes(path, MAX_HANDOFF_BYTES)
    if content is None:
        return None, [f"{relative}: unreadable_or_oversized"]
    try:
        payload = json.loads(content.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, [f"{relative}: invalid_json"]
    if not isinstance(payload, dict) or not _is_handoff_payload(payload):
        return None, [f"{relative}: not_a_workflow_handoff"]
    code = payload.get("code") if isinstance(payload.get("code"), dict) else {}
    claimed_head = code.get("head") if isinstance(code.get("head"), str) else None
    freshness = _classify_freshness(root, claimed_head, current_revision, dirty)
    raw_artifacts = payload.get("proof_artifacts")
    artifacts = (
        [_verify_proof_artifact(root, item) for item in raw_artifacts]
        if isinstance(raw_artifacts, list)
        else []
    )
    proof_summary = _extract_proof_summary(payload)
    warnings = _handoff_warnings(relative, payload, freshness, artifacts, proof_summary)
    entry = {
        "path": relative,
        "taskRef": payload.get("task_ref"),
        "taskRevision": payload.get("task_revision"),
        "readiness": payload.get("readiness"),
        "claimedHead": claimed_head,
        "freshness": freshness,
        "blockers": _string_entries(payload.get("blockers")),
        "unknowns": _string_entries(payload.get("unknowns")),
        "guardrailsAdded": _string_entries(payload.get("guardrails_added")),
        "proofSummary": proof_summary,
        "proofArtifacts": artifacts,
    }
    return entry, warnings


def _discover_handoff_paths(root: Path) -> tuple[list[Path], list[str]]:
    found: list[Path] = []
    warnings: list[str] = []
    for dirname in WORKFLOW_ROOT_NAMES:
        workflow_dir = root / dirname
        if workflow_dir.is_symlink():
            warnings.append(f"{dirname}: symlink_rejected")
            continue
        tasks_dir = workflow_dir / "tasks"
        if tasks_dir.is_symlink():
            warnings.append(f"{dirname}/tasks: symlink_rejected")
            continue
        if not tasks_dir.is_dir():
            continue
        for task_dir in sorted(tasks_dir.iterdir()):
            if task_dir.is_symlink():
                warnings.append(f"{task_dir.relative_to(root).as_posix()}: symlink_rejected")
                continue
            handoff = task_dir / "handoff.json"
            if handoff.exists() or handoff.is_symlink():
                found.append(handoff)
    if len(found) > MAX_TASKS:
        warnings.append(f"workflow_handoff_limit_exceeded: truncated to {MAX_TASKS}")
        found = found[:MAX_TASKS]
    return found, warnings


def inspect_workflow_proof(
    target_root: Path,
    *,
    current_revision: str | None = None,
    dirty: bool | None = None,
) -> dict[str, Any]:
    """Read-only advisory inspection of workflow-craft handoff proof packets.

    Handoff files live inside the untrusted target repository, so every claim
    must be independently verified and never treated as authoritative evidence.
    """
    root = target_root.expanduser().resolve(strict=True)
    paths, warnings = _discover_handoff_paths(root)
    handoffs: list[dict[str, Any]] = []
    for path in paths:
        entry, item_warnings = _inspect_handoff_file(
            root, path, current_revision=current_revision, dirty=dirty
        )
        warnings.extend(item_warnings)
        if entry is not None:
            handoffs.append(entry)
    return {
        "schemaVersion": WORKFLOW_PROOF_SCHEMA,
        "detected": bool(handoffs),
        "trust": "UNTRUSTED_ADVISORY_CLAIMS",
        "authoritative": False,
        "waivesCoverage": False,
        "waivesPriority": False,
        "handoffs": handoffs,
        "warnings": warnings,
    }
