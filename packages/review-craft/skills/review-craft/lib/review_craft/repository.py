from __future__ import annotations

import codecs
import fnmatch
import hashlib
import os
import re
import stat as stat_mode
import subprocess
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from json.encoder import encode_basestring
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from .constants import DEFAULT_EXCLUDES
from .jsonio import canonical_compact, sha256_bytes

_MAX_IO_WORKERS = min(8, os.cpu_count() or 4)
_PARALLEL_FILE_THRESHOLD = 64
_GLOB_META_CHARS = frozenset("*?[")
_SAFE_REMOTE_SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*://", flags=re.IGNORECASE)
_SAFE_REMOTE_SCP_RE = re.compile(r"^[^@/\s]+@(?P<host>\[[^\]]+\]|[^:/\s]+):(?P<path>.+)$")
_SAFE_REMOTE_SPLIT_RE = re.compile(r"[?#]")


@dataclass(frozen=True)
class GitState:
    is_repository: bool
    root: Path
    revision: str | None
    branch: str | None
    remote: str | None
    status: str
    unborn: bool


def run_git(root: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        check=check,
    )


def safe_remote(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    if _SAFE_REMOTE_SCHEME_RE.match(value):
        try:
            split = urlsplit(value)
            host = split.hostname or ""
        except ValueError:
            # A malformed remote is not safe identity material because userinfo
            # cannot be separated from the host reliably.
            return None
        if not host:
            return None
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        try:
            port = split.port
        except ValueError:
            return None
        if port:
            host = f"{host}:{port}"
        return urlunsplit((split.scheme, host, split.path, "", ""))
    scp_like = _SAFE_REMOTE_SCP_RE.match(value)
    if scp_like:
        path = _SAFE_REMOTE_SPLIT_RE.split(scp_like.group("path"), maxsplit=1)[0]
        return f"{scp_like.group('host')}:{path}" if path else None
    if "@" in value:
        return None
    return value


def _git_status_args(*, _legacy_identity: bool = False) -> tuple[str, ...]:
    if _legacy_identity:
        return ("status", "--porcelain=v1", "-z")
    return (
        "-c",
        f"core.fileMode={'false' if os.name == 'nt' else 'true'}",
        "status",
        "--porcelain=v1",
        "-z",
        "--untracked-files=normal",
        "--ignore-submodules=none",
    )


def _git_root(target: Path, *, _legacy_identity: bool = False) -> tuple[bool, Path]:
    resolved_target = target.resolve(strict=True)
    probe = run_git(resolved_target, "rev-parse", "--show-toplevel")
    if probe.returncode != 0:
        return False, resolved_target
    root_text = (
        probe.stdout.decode("utf-8", errors="replace").strip()
        if _legacy_identity
        else os.fsdecode(probe.stdout.removesuffix(b"\n"))
    )
    return True, Path(root_text).resolve()


def _run_status_checked(root: Path, *, _legacy_identity: bool = False) -> str:
    status_result = run_git(root, *_git_status_args(_legacy_identity=_legacy_identity))
    if status_result.returncode != 0:
        raise RuntimeError(
            f"git status failed (exit code {status_result.returncode}); "
            "worktree cleanliness is unknown"
        )
    return status_result.stdout.decode("utf-8", errors="surrogateescape")


def git_status(target: Path, *, _legacy_identity: bool = False) -> str:
    """Return raw porcelain Git status for a repository, or empty string for non-Git targets."""
    resolved = target.resolve(strict=True)
    if (resolved / ".git").exists():
        return _run_status_checked(resolved, _legacy_identity=_legacy_identity)
    is_repo, root = _git_root(resolved, _legacy_identity=_legacy_identity)
    if not is_repo:
        return ""
    return _run_status_checked(root, _legacy_identity=_legacy_identity)


def inspect_git(target: Path, *, _legacy_identity: bool = False) -> GitState:
    is_repo, root = _git_root(target, _legacy_identity=_legacy_identity)
    if not is_repo:
        return GitState(False, root, None, None, None, "", False)
    status_args = _git_status_args(_legacy_identity=_legacy_identity)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rev_fut = pool.submit(run_git, root, "rev-parse", "HEAD")
        branch_fut = pool.submit(run_git, root, "symbolic-ref", "--short", "-q", "HEAD")
        remote_fut = pool.submit(run_git, root, "remote", "get-url", "origin")
        status_fut = pool.submit(run_git, root, *status_args)
        revision_result = rev_fut.result()
        branch_result = branch_fut.result()
        remote_result = remote_fut.result()
        status_result = status_fut.result()
    revision = (
        revision_result.stdout.decode("utf-8", errors="replace").strip()
        if revision_result.returncode == 0
        else None
    )
    branch = (
        branch_result.stdout.decode("utf-8", errors="replace").strip()
        if branch_result.returncode == 0
        else None
    )
    remote = (
        safe_remote(remote_result.stdout.decode("utf-8", errors="replace"))
        if remote_result.returncode == 0
        else None
    )
    if status_result.returncode != 0:
        raise RuntimeError(
            f"git status failed (exit code {status_result.returncode}); "
            "worktree cleanliness is unknown"
        )
    status = status_result.stdout.decode("utf-8", errors="surrogateescape")
    return GitState(True, root, revision, branch, remote, status, revision is None)


def resolve_git_revision(root: Path, value: str, *, _legacy_identity: bool = False) -> str:
    if not value or value.startswith("-") or any(character in value for character in "\0\r\n"):
        raise ValueError("diff base must be a non-option Git revision")
    is_repo, repo_root = _git_root(root, _legacy_identity=_legacy_identity)
    if not is_repo:
        raise ValueError("diff mode requires a Git repository")
    result = run_git(repo_root, "rev-parse", "--verify", f"{value}^{{commit}}")
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"invalid diff base {value!r}: {message or 'not a commit'}")
    return result.stdout.decode("ascii").strip()


def git_diff_changes(
    root: Path,
    base_revision: str,
    *,
    _legacy_identity: bool = False,
) -> list[dict[str, Any]]:
    is_repo, repo_root = _git_root(root, _legacy_identity=_legacy_identity)
    if not is_repo:
        raise ValueError("diff mode requires a Git repository")
    diff_args = (
        *(
            []
            if _legacy_identity
            else ["-c", f"core.fileMode={'false' if os.name == 'nt' else 'true'}"]
        ),
        "diff",
        "--name-status",
        "-z",
        "--find-renames",
        *([] if _legacy_identity else ["--ignore-submodules=none"]),
        base_revision,
        "--",
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        diff_fut = pool.submit(run_git, repo_root, *diff_args)
        untracked_fut = pool.submit(
            run_git, repo_root, "ls-files", "--others", "--exclude-standard", "-z"
        )
        result = diff_fut.result()
        untracked = untracked_fut.result()
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace").strip())
    tokens = [
        item.decode("utf-8", errors="surrogateescape")
        for item in result.stdout.split(b"\0")
        if item
    ]
    changes: dict[str, dict[str, Any]] = {}
    index = 0
    while index < len(tokens):
        status_token = tokens[index]
        index += 1
        status = status_token[0]
        if status in {"R", "C"}:
            if index + 1 >= len(tokens):
                raise RuntimeError("git diff returned a truncated rename/copy record")
            previous = tokens[index]
            path = tokens[index + 1]
            index += 2
            row = {
                "path": _normalize_posix_path(path),
                "status": status,
                "statusDetail": status_token,
                "previousPath": _normalize_posix_path(previous),
                "untracked": False,
            }
        else:
            if index >= len(tokens):
                raise RuntimeError("git diff returned a truncated path record")
            path = tokens[index]
            index += 1
            row = {
                "path": _normalize_posix_path(path),
                "status": status,
                "statusDetail": status_token,
                "untracked": False,
            }
        changes[row["path"]] = row
    if untracked.returncode != 0:
        raise RuntimeError(untracked.stderr.decode("utf-8", errors="replace").strip())
    for item in untracked.stdout.split(b"\0"):
        if not item:
            continue
        path = _normalize_posix_path(item.decode("utf-8", errors="surrogateescape"))
        changes.setdefault(
            path,
            {
                "path": path,
                "status": "A",
                "statusDetail": "untracked",
                "untracked": True,
            },
        )
    return [changes[path] for path in sorted(changes)]


def _normalize_posix_path(relative: str) -> str:
    if (
        os.name != "nt"
        and "\\" not in relative
        and "//" not in relative
        and not relative.startswith("./")
        and "/./" not in relative
        and not relative.endswith("/.")
        and relative != "."
    ):
        return relative
    return Path(relative).as_posix()


def _compile_pattern_matcher(patterns: Iterable[str]) -> Callable[[str], bool]:
    exact_prefixes: set[str] = set()
    slash_prefixes: list[str] = []
    regex_parts: list[str] = []
    case_insensitive = os.name == "nt"
    for raw in patterns:
        normalized = raw.removeprefix("./")
        if normalized.endswith("/**"):
            prefix = normalized[:-3].rstrip("/")
            if prefix and not any(ch in _GLOB_META_CHARS for ch in prefix):
                key = prefix.lower() if case_insensitive else prefix
                exact_prefixes.add(key)
                slash_prefixes.append(key + "/")
                continue
        regex_parts.append(fnmatch.translate(normalized))
    if not exact_prefixes and not regex_parts:
        return lambda _path: False
    prefix_tuple = tuple(slash_prefixes)
    compiled = (
        re.compile("|".join(regex_parts), re.IGNORECASE if case_insensitive else 0)
        if regex_parts
        else None
    )

    def _match(path: str) -> bool:
        probe = path.lower() if case_insensitive else path
        if exact_prefixes and (probe in exact_prefixes or probe.startswith(prefix_tuple)):
            return True
        if compiled is not None:
            return bool(compiled.match(path) or compiled.match(f"{path}/"))
        return False

    return _match


def _compile_scope_matcher(
    scopes: Iterable[str], *, _legacy_identity: bool = False
) -> Callable[[str], bool]:
    exact: set[str] = set()
    prefixes: list[str] = []
    for scope in scopes:
        normalized = scope.removeprefix("./")
        while not _legacy_identity and normalized.startswith("./"):
            normalized = normalized.removeprefix("./")
        normalized = normalized.rstrip("/")
        if not normalized or normalized == ".":
            return lambda _path: True
        exact.add(normalized)
        prefixes.append(normalized + "/")
    if not exact:
        return lambda _path: False
    prefix_tuple = tuple(prefixes)
    return lambda path: path in exact or path.startswith(prefix_tuple)


def _matches(path: str, patterns: Iterable[str]) -> bool:
    return _compile_pattern_matcher(patterns)(path)


def _is_in_scope(
    path: str, scopes: Iterable[str], *, _legacy_identity: bool = False
) -> bool:
    return _compile_scope_matcher(scopes, _legacy_identity=_legacy_identity)(path)


def _path_exists_or_symlink(root_str: str, relative: str) -> bool:
    try:
        os.lstat(os.path.join(root_str, relative))
    except OSError:
        return False
    return True


def _untracked_paths(root: Path) -> set[str]:
    result = run_git(root, "ls-files", "--others", "--exclude-standard", "-z")
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace").strip())
    return {
        item.decode("utf-8", errors="surrogateescape")
        for item in result.stdout.split(b"\0")
        if item
    }


def _git_paths(root: Path) -> list[str]:
    result = run_git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace").strip())
    root_str = str(root)
    paths = {
        item.decode("utf-8", errors="surrogateescape")
        for item in result.stdout.split(b"\0")
        if item
    }
    # Full-review identity follows the current filesystem. Diff mode supplies
    # deleted paths explicitly so it can preserve their base-revision content.
    return sorted(path for path in paths if _path_exists_or_symlink(root_str, path))


def _filesystem_paths(root: Path) -> list[str]:
    paths: list[str] = []
    for directory, names, files in os.walk(root, followlinks=False):
        names[:] = sorted(name for name in names if name != ".git")
        for name in sorted(files):
            paths.append((Path(directory) / name).relative_to(root).as_posix())
        for name in names:
            candidate = Path(directory) / name
            if candidate.is_symlink():
                paths.append(candidate.relative_to(root).as_posix())
    return sorted(set(paths))


def repository_paths(root: Path) -> list[str]:
    is_repo, resolved = _git_root(root)
    return _git_paths(resolved) if is_repo else _filesystem_paths(resolved)


def _binary_preview(preview: bytes, *, complete: bool) -> bool:
    if b"\0" in preview:
        return True
    try:
        if complete:
            preview.decode("utf-8")
        else:
            decoder = codecs.getincrementaldecoder("utf-8")(errors="strict")
            decoder.decode(preview, final=False)
    except UnicodeDecodeError:
        return True
    return False


def _file_record(root: Path, relative: str) -> dict[str, Any]:
    full_path = os.path.join(str(root), relative)
    stat = os.lstat(full_path)
    mode = stat.st_mode
    if stat_mode.S_ISLNK(mode):
        target = os.readlink(full_path)
        return {
            "path": relative,
            "kind": "symlink",
            "sizeBytes": stat.st_size,
            "sha256": sha256_bytes(target.encode("utf-8", errors="surrogateescape")),
            "linkTarget": target,
            "binary": False,
        }
    if not stat_mode.S_ISREG(mode):
        return {
            "path": relative,
            "kind": "other",
            "sizeBytes": stat.st_size,
            "sha256": sha256_bytes(b""),
            "binary": True,
        }
    if stat.st_size <= 1024 * 1024:
        with open(full_path, "rb") as handle:
            data = handle.read()
        size = len(data)
        preview = data[:8192]
        digest_hex = hashlib.sha256(data).hexdigest()
    else:
        digest = hashlib.sha256()
        preview = b""
        size = 0
        with open(full_path, "rb") as handle:
            while True:
                chunk = handle.read(1024 * 1024)
                if not chunk:
                    break
                if len(preview) < 8192:
                    preview += chunk[: 8192 - len(preview)]
                digest.update(chunk)
                size += len(chunk)
        digest_hex = digest.hexdigest()
    return {
        "path": relative,
        "kind": "file",
        "sizeBytes": size,
        "sha256": digest_hex,
        "binary": _binary_preview(preview, complete=size == len(preview)),
        "sourceIdentity": {
            "executable": bool(mode & 0o100),
            "gitlink": None,
            "checkout": None,
        },
    }


def _index_entries_from_stdout(stdout: bytes) -> dict[str, tuple[str, str]]:
    entries: dict[str, tuple[str, str]] = {}
    for item in stdout.split(b"\0"):
        if not item:
            continue
        metadata, path = item.split(b"\t", 1)
        mode, oid, stage = metadata.decode("ascii").split()
        relative = path.decode("utf-8", errors="surrogateescape")
        entries[relative] = (mode if stage == "0" else "unmerged", oid)
    return entries


def _index_entries(root: Path) -> dict[str, tuple[str, str]]:
    result = run_git(root, "ls-files", "--stage", "-z")
    if result.returncode != 0:
        raise RuntimeError("git index inspection failed; source identity is unknown")
    return _index_entries_from_stdout(result.stdout)


def _submodule_top_and_rev(path: Path) -> tuple[Path | None, str | None]:
    combined = run_git(path, "rev-parse", "--show-toplevel", "HEAD")
    if combined.returncode == 0:
        lines = combined.stdout.splitlines()
        if len(lines) >= 2:
            top_root = Path(os.fsdecode(lines[0])).resolve()
            revision = lines[1].decode("utf-8", errors="replace").strip()
            return top_root, revision or None
    top_res = run_git(path, "rev-parse", "--show-toplevel")
    top_root = (
        Path(os.fsdecode(top_res.stdout.removesuffix(b"\n"))).resolve()
        if top_res.returncode == 0
        else None
    )
    return top_root, None


def _submodule_record(root: Path, relative: str, oid: str) -> dict[str, Any]:
    path = root / relative
    checkout = None
    nested_identity = sha256_bytes(b"")
    if path.is_symlink():
        raise RuntimeError(f"submodule {relative!r} is a symlink; identity is unknown")
    if (path / ".git").exists():
        resolved = path.resolve()
        status_args = (
            "-c",
            f"core.fileMode={'false' if os.name == 'nt' else 'true'}",
            "-c",
            "status.showUntrackedFiles=normal",
            "status",
            "--porcelain=v1",
            "-z",
            "--untracked-files=normal",
            "--ignore-submodules=none",
        )
        with ThreadPoolExecutor(max_workers=4) as pool:
            top_rev_fut = pool.submit(_submodule_top_and_rev, path)
            status_fut = pool.submit(run_git, path, *status_args)
            flags_fut = pool.submit(run_git, path, "ls-files", "-v", "-z")
            stage_fut = pool.submit(run_git, path, "ls-files", "--stage", "-z")
            top_root, revision = top_rev_fut.result()
            status_res = status_fut.result()
            flags_res = flags_fut.result()
            stage_res = stage_fut.result()
        if top_root != resolved or revision is None:
            raise RuntimeError(f"submodule {relative!r} checkout identity is unknown")
        if status_res.returncode != 0 or status_res.stdout:
            raise RuntimeError(
                f"submodule {relative!r} is dirty or unreadable; "
                "recursive worktree identity is not supported"
            )
        checkout = revision
        nested_identity = _submodule_index_identity(
            path, _flags_result=flags_res, _stage_result=stage_res
        )
    elif path.exists() and (not path.is_dir() or any(path.iterdir())):
        raise RuntimeError(f"submodule {relative!r} has no verifiable checkout")
    return {
        "path": relative,
        "kind": "other",
        "sizeBytes": 0,
        "sha256": nested_identity,
        "binary": True,
        "sourceIdentity": {"executable": None, "gitlink": oid, "checkout": checkout},
    }


def _submodule_index_identity(
    root: Path,
    *,
    _flags_result: subprocess.CompletedProcess[bytes] | None = None,
    _stage_result: subprocess.CompletedProcess[bytes] | None = None,
) -> str:
    flags = _flags_result if _flags_result is not None else run_git(root, "ls-files", "-v", "-z")
    if flags.returncode != 0:
        raise RuntimeError(f"submodule {root.name!r} index visibility is unknown")
    for row in flags.stdout.split(b"\0"):
        if row and (row[:1].islower() or row[:1] == b"S"):
            raise RuntimeError(
                f"submodule {root.name!r} has hidden index flags; worktree cleanliness is unknown"
            )
    if _stage_result is not None:
        if _stage_result.returncode != 0:
            raise RuntimeError("git index inspection failed; source identity is unknown")
        entries = _index_entries_from_stdout(_stage_result.stdout)
    else:
        entries = _index_entries(root)
    nested = [
        _submodule_record(root, path, oid)
        for path, (mode, oid) in sorted(entries.items())
        if mode == "160000"
    ]
    return sha256_bytes(canonical_compact(nested).encode("utf-8"))


def _current_file_record(
    root: Path,
    relative: str,
    entry: tuple[str, str] | None,
    deleted_revision: str | None,
) -> dict[str, Any]:
    if entry is not None:
        mode, oid = entry
        if mode == "unmerged":
            raise RuntimeError(f"unmerged index entry: {relative}")
        if mode == "160000":
            return _submodule_record(root, relative, oid)
    if deleted_revision is not None and not _path_exists_or_symlink(str(root), relative):
        return _file_record_at_revision(root, deleted_revision, relative)
    record = _file_record(root, relative)
    if os.name == "nt" and record["kind"] == "file":
        # Windows has no POSIX executable bit: bind Git's tracked executable flag.
        record["sourceIdentity"]["executable"] = entry is not None and entry[0] == "100755"
    return record


def _payload_at_revision(root: Path, revision: str, relative: str) -> bytes:
    result = run_git(root, "show", f"{revision}:{relative}")
    if result.returncode != 0:
        raise OSError(result.stderr.decode("utf-8", errors="replace").strip())
    return result.stdout


def _file_record_at_revision(
    root: Path,
    revision: str,
    relative: str,
    *,
    _legacy_identity: bool = False,
) -> dict[str, Any]:
    tree = run_git(root, "ls-tree", "-z", revision, "--", f":(literal){relative}")
    if tree.returncode != 0 or not tree.stdout:
        raise OSError(f"cannot read base source identity: {relative}")
    mode, _, oid = tree.stdout.split(b"\t", 1)[0].decode("ascii").split()
    if mode == "160000" and not _legacy_identity:
        return {
            "path": relative,
            "kind": "deleted",
            "sizeBytes": 0,
            "sha256": sha256_bytes(b""),
            "binary": True,
            "sourceIdentity": {"executable": None, "gitlink": oid, "checkout": None},
        }
    payload = _payload_at_revision(root, revision, relative)
    preview = payload[:8192]
    return {
        "path": relative,
        "kind": "deleted",
        "sizeBytes": len(payload),
        "sha256": sha256_bytes(payload),
        "binary": _binary_preview(preview, complete=len(payload) == len(preview)),
        "sourceIdentity": {"executable": mode == "100755", "gitlink": None, "checkout": None},
    }


def _current_source_path(root: str, parts: list[str], relative: str) -> str:
    """Check every component on every read; this is not an atomic snapshot."""
    path = root
    try:
        for part in parts:
            path += os.sep + part
            metadata = os.lstat(path)
            if stat_mode.S_ISLNK(metadata.st_mode) or (
                getattr(metadata, "st_file_attributes", 0) & stat_mode.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                raise ValueError(f"source path traverses a symlink or reparse point: {relative}")
        # A canonical root, relative components without '..', and no links/reparse
        # points establish containment without a second full realpath traversal.
        if not stat_mode.S_ISREG(metadata.st_mode):
            raise ValueError(f"source path is not a regular current file: {relative}")
    except (FileNotFoundError, NotADirectoryError) as error:
        raise ValueError(f"source path no longer matches the inventory: {relative}") from error
    return path


def _source_parts(relative: str) -> list[str]:
    native = relative.replace("\\", "/") if os.name == "nt" else relative
    parts = [part for part in native.split("/") if part and part != "."]
    if not parts or native.startswith("/") or ".." in parts or os.path.splitdrive(native)[0]:
        raise ValueError("source record path is invalid")
    if os.name == "nt" and any(part.endswith((" ", ".")) or ":" in part for part in parts):
        raise ValueError("source record path is invalid")
    return parts


class SourceReader:
    """One bounded analysis shares root normalization, never file state or content."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve(strict=True)
        self.root_string = str(self.root)

    def read(self, record: Mapping[str, Any], *, diff_base: str | None) -> bytes:
        relative = record.get("path")
        if not isinstance(relative, str) or not relative:
            raise ValueError("source record path is invalid")
        parts = _source_parts(relative)
        if record.get("kind") == "deleted":
            if not diff_base:
                raise ValueError("deleted source requires an immutable diff base")
            payload = _payload_at_revision(self.root, diff_base, relative)
        else:
            path = _current_source_path(self.root_string, parts, relative)
            with open(path, "rb") as source:
                payload = source.read()
        if sha256_bytes(payload) != record.get("sha256"):
            raise ValueError(f"source content no longer matches the inventory: {relative}")
        return payload


def source_payload(root: Path, record: Mapping[str, Any], *, diff_base: str | None) -> bytes:
    """Read the exact source side represented by one canonical inventory record."""
    return SourceReader(root).read(record, diff_base=diff_base)


def _inventory_candidates(
    root: Path,
    *,
    is_repository: bool,
    paths: Iterable[str] | None,
    _legacy_identity: bool,
) -> tuple[dict[str, tuple[str, str]], list[str]]:
    if not is_repository:
        candidate_paths = sorted(set(paths)) if paths is not None else _filesystem_paths(root)
        return {}, candidate_paths
    if _legacy_identity:
        candidate_paths = sorted(set(paths)) if paths is not None else _git_paths(root)
        return {}, candidate_paths
    if paths is not None:
        return _index_entries(root), sorted(set(paths))
    with ThreadPoolExecutor(max_workers=2) as pool:
        entries_fut = pool.submit(_index_entries, root)
        untracked_fut = pool.submit(_untracked_paths, root)
        entries = entries_fut.result()
        untracked = untracked_fut.result()
    root_str = str(root)
    present = [
        path
        for path in (set(entries) | untracked)
        if entries.get(path, (None,))[0] in {"160000", "unmerged"}
        or _path_exists_or_symlink(root_str, path)
    ]
    return entries, sorted(present)


def _read_inventory_record(
    root: Path,
    relative: str,
    entry: tuple[str, str] | None,
    *,
    deleted_revision: str | None,
    _legacy_identity: bool,
    is_generated: Callable[[str], bool],
    is_vendored: Callable[[str], bool],
) -> dict[str, Any]:
    try:
        if _legacy_identity:
            if deleted_revision and not _path_exists_or_symlink(str(root), relative):
                record = _file_record_at_revision(
                    root, deleted_revision, relative, _legacy_identity=True
                )
            else:
                record = _file_record(root, relative)
            record.pop("sourceIdentity", None)
        else:
            record = _current_file_record(root, relative, entry, deleted_revision)
    except OSError as error:
        if entry is not None and entry[0] == "160000":
            raise RuntimeError(f"submodule {relative!r} identity is unreadable") from error
        record = {
            "path": relative,
            "kind": "unreadable",
            "sizeBytes": 0,
            "sha256": sha256_bytes(str(error).encode("utf-8")),
            "binary": True,
            "readError": type(error).__name__,
        }
    if is_generated(relative):
        record["classification"] = "generated"
    elif is_vendored(relative):
        record["classification"] = "vendored"
    else:
        record["classification"] = "source"
    return record


def _read_inventory_batch(
    root: Path,
    batch: list[str],
    entries: dict[str, tuple[str, str]],
    *,
    deleted_revision: str | None,
    _legacy_identity: bool,
    is_generated: Callable[[str], bool],
    is_vendored: Callable[[str], bool],
) -> list[dict[str, Any]]:
    return [
        _read_inventory_record(
            root,
            rel,
            entries.get(rel),
            deleted_revision=deleted_revision,
            _legacy_identity=_legacy_identity,
            is_generated=is_generated,
            is_vendored=is_vendored,
        )
        for rel in batch
    ]


def _collect_inventory_records(
    root: Path,
    selected: list[str],
    entries: dict[str, tuple[str, str]],
    *,
    deleted_revision: str | None,
    _legacy_identity: bool,
    is_generated: Callable[[str], bool],
    is_vendored: Callable[[str], bool],
) -> list[dict[str, Any]]:
    submodules = [rel for rel in selected if entries.get(rel, (None,))[0] == "160000"]
    regular = (
        [rel for rel in selected if entries.get(rel, (None,))[0] != "160000"]
        if submodules
        else selected
    )
    if len(regular) < _PARALLEL_FILE_THRESHOLD and len(submodules) < 2:
        return _read_inventory_batch(
            root,
            selected,
            entries,
            deleted_revision=deleted_revision,
            _legacy_identity=_legacy_identity,
            is_generated=is_generated,
            is_vendored=is_vendored,
        )
    chunks: list[list[str]] = [[rel] for rel in submodules]
    if regular:
        worker_count = min(_MAX_IO_WORKERS, max(1, len(regular) // 32))
        chunk_size = (len(regular) + worker_count - 1) // worker_count
        chunks.extend(
            regular[index : index + chunk_size] for index in range(0, len(regular), chunk_size)
        )
    with ThreadPoolExecutor(max_workers=min(_MAX_IO_WORKERS, len(chunks))) as pool:
        futures = [
            pool.submit(
                _read_inventory_batch,
                root,
                chunk,
                entries,
                deleted_revision=deleted_revision,
                _legacy_identity=_legacy_identity,
                is_generated=is_generated,
                is_vendored=is_vendored,
            )
            for chunk in chunks
        ]
        records: list[dict[str, Any]] = []
        for future in futures:
            records.extend(future.result())
    return records


def inventory(
    root: Path,
    *,
    scopes: Iterable[str] = (".",),
    excludes: Iterable[str] = (),
    generated: Iterable[str] = (),
    vendored: Iterable[str] = (),
    paths: Iterable[str] | None = None,
    deleted_revision: str | None = None,
    _legacy_identity: bool = False,
    _is_repository: bool | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    root = root.resolve(strict=True)
    is_repository = (
        _is_repository
        if _is_repository is not None
        else run_git(root, "rev-parse", "--show-toplevel").returncode == 0
    )
    entries, candidate_paths = _inventory_candidates(
        root,
        is_repository=is_repository,
        paths=paths,
        _legacy_identity=_legacy_identity,
    )
    in_scope = _compile_scope_matcher(scopes, _legacy_identity=_legacy_identity)
    is_excluded = _compile_pattern_matcher((*DEFAULT_EXCLUDES, *excludes))
    is_generated = _compile_pattern_matcher(generated)
    is_vendored = _compile_pattern_matcher(vendored)
    selected: list[str] = []
    excluded: list[dict[str, str]] = []
    for raw_relative in candidate_paths:
        relative = _normalize_posix_path(raw_relative)
        if not in_scope(relative):
            excluded.append({"path": relative, "reason": "outside configured scope"})
            continue
        if is_excluded(relative):
            excluded.append({"path": relative, "reason": "matched exclude pattern"})
            continue
        selected.append(relative)

    included = _collect_inventory_records(
        root,
        selected,
        entries,
        deleted_revision=deleted_revision,
        _legacy_identity=_legacy_identity,
        is_generated=is_generated,
        is_vendored=is_vendored,
    )
    return sorted(included, key=lambda item: item["path"]), sorted(
        excluded, key=lambda item: item["path"]
    )


def inventory_for_mode(
    root: Path,
    *,
    mode: str,
    scopes: Iterable[str] = (".",),
    excludes: Iterable[str] = (),
    generated: Iterable[str] = (),
    vendored: Iterable[str] = (),
    diff_base: str | None = None,
    _legacy_identity: bool = False,
    _is_repository: bool | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any] | None]:
    if mode != "diff":
        records, excluded = inventory(
            root,
            scopes=scopes,
            excludes=excludes,
            generated=generated,
            vendored=vendored,
            _legacy_identity=_legacy_identity,
            _is_repository=_is_repository,
        )
        return records, excluded, None
    if not diff_base:
        raise ValueError("diff mode requires a diff base")
    base_revision = resolve_git_revision(root, diff_base, _legacy_identity=_legacy_identity)
    changes = git_diff_changes(root, base_revision, _legacy_identity=_legacy_identity)
    records, excluded = inventory(
        root,
        scopes=scopes,
        excludes=excludes,
        generated=generated,
        vendored=vendored,
        paths=[row["path"] for row in changes],
        deleted_revision=base_revision,
        _legacy_identity=_legacy_identity,
        _is_repository=True,
    )
    changes_by_path = {row["path"]: row for row in changes}
    for record in records:
        change = changes_by_path[record["path"]]
        record["diffStatus"] = change["status"]
        if change.get("previousPath"):
            record["previousPath"] = change["previousPath"]
        if change["untracked"]:
            record["untracked"] = True
    included_paths = {row["path"] for row in records}
    excluded_reasons = {row["path"]: row["reason"] for row in excluded}
    scoped_changes = []
    for change in changes:
        row = dict(change)
        row["inScope"] = row["path"] in included_paths
        row["reason"] = (
            "in configured scope"
            if row["inScope"]
            else excluded_reasons.get(row["path"], "not present in the selected inventory")
        )
        scoped_changes.append(row)
    return records, excluded, {"baseRevision": base_revision, "changes": scoped_changes}


def source_inventory_configuration(
    configuration: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return the only configuration fields allowed to influence source identity."""
    value = configuration or {}
    return {
        "mode": value.get("mode", "review"),
        "scope": list(value.get("scope", ["."])),
        "exclude": list(value.get("exclude", [])),
        "generated": list(value.get("generated", [])),
        "vendored": list(value.get("vendored", [])),
        "diffBase": value.get("diffBase"),
    }


def inventory_for_configuration(
    root: Path,
    configuration: Mapping[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any] | None]:
    value = source_inventory_configuration(configuration)
    return inventory_for_mode(
        root,
        mode=value["mode"],
        scopes=value["scope"],
        excludes=value["exclude"],
        generated=value["generated"],
        vendored=value["vendored"],
        diff_base=value["diffBase"],
    )


_PLAIN_IDENTITIES = (
    {"executable": False, "gitlink": None, "checkout": None},
    {"executable": True, "gitlink": None, "checkout": None},
)
_PLAIN_IDENTITY_JSON = tuple(canonical_compact(value) for value in _PLAIN_IDENTITIES)


def _inventory_fingerprint_row(row: Mapping[str, Any]) -> str:
    extra = ("diffStatus", "previousPath", "untracked")
    identity = row.get("sourceIdentity")
    if (
        not any(field in row for field in extra)
        and identity in _PLAIN_IDENTITIES
        and type(identity["executable"]) is bool
    ):
        # Preserve the exact canonical JSON bytes while avoiding repeated nested
        # dictionary serialization for the two ordinary-file identity shapes.
        suffix = _PLAIN_IDENTITY_JSON[_PLAIN_IDENTITIES.index(identity)]
        return (
            f'{{"classification":{encode_basestring(row["classification"])},'
            f'"kind":{encode_basestring(row["kind"])},'
            f'"path":{encode_basestring(row["path"])},'
            f'"sha256":{encode_basestring(row["sha256"])},"sourceIdentity":{suffix}}}'
        )
    value = {field: row[field] for field in ("path", "kind", "sha256", "classification")}
    value.update((field, row[field]) for field in (*extra, "sourceIdentity") if field in row)
    return canonical_compact(value)


def fingerprint_inventory(records: list[dict[str, Any]]) -> str:
    rows = (_inventory_fingerprint_row(row) for row in sorted(records, key=lambda r: r["path"]))
    return sha256_bytes(("[" + ",".join(rows) + "]").encode("utf-8"))


def worktree_fingerprint(
    root: Path,
    *,
    records: Iterable[dict[str, Any]] | None = None,
    configuration: Mapping[str, Any] | None = None,
) -> str:
    """Hash the canonical source projection without reopening excluded content."""
    root = root.resolve(strict=True)
    if records is not None and configuration is not None:
        raise ValueError("worktree fingerprint accepts records or configuration, not both")
    if records is None:
        records, _, _ = inventory_for_configuration(root, configuration)
    return fingerprint_inventory(list(records))


def repository_identity(
    state: GitState,
    records: list[dict[str, Any]],
    *,
    _source_fingerprint: str | None = None,
) -> str:
    seed = {
        "remote": state.remote,
        "revision": state.revision,
        "branch": state.branch,
        "sourceFingerprint": (
            _source_fingerprint
            if _source_fingerprint is not None
            else fingerprint_inventory(records)
        ),
    }
    return sha256_bytes(canonical_compact(seed).encode("utf-8"))
