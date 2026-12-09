from __future__ import annotations

import hashlib
import json
import os
import re
import socket
import tempfile
import time
from contextlib import AbstractContextManager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_PREFIX = "reverse-craft"
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
SENSITIVE_ASSIGNMENT_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9])"
    r"([A-Za-z0-9_.-]*(?:token|password|passwd|secret|api[_-]?key|authorization|cookie|credential|private[_-]?key)"
    r"[A-Za-z0-9_.-]*)(\s*[=:]\s*)(?!\[REDACTED\])\S+"
)
PRIVATE_DIRECTORY_MODE = 0o700
PRIVATE_FILE_MODE = 0o600


class ReverseCraftError(RuntimeError):
    """Expected user-facing failure."""


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def reject_json_constant(token: str) -> Any:
    raise ReverseCraftError(f"non-finite JSON constant is not allowed: {token}")


def serialize_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2).encode("utf-8") + b"\n"


def load_json(path: Path) -> Any:
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle, parse_constant=reject_json_constant)
    except FileNotFoundError as exc:
        raise ReverseCraftError(f"required file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ReverseCraftError(f"invalid JSON in {path}: {exc}") from exc


def atomic_write_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    tmp = Path(raw_tmp)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
        try:
            dir_fd = os.open(path.parent, os.O_RDONLY)
        except OSError:
            return
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    finally:
        tmp.unlink(missing_ok=True)


def atomic_write_json(path: Path, value: Any) -> None:
    atomic_write_bytes(path, serialize_json(value))


def ensure_private_directory(path: Path, *, parents: bool = True, exist_ok: bool = True) -> None:
    """Create a runtime-owned directory and enforce owner-only access on POSIX."""
    path.mkdir(mode=PRIVATE_DIRECTORY_MODE, parents=parents, exist_ok=exist_ok)
    if os.name != "nt":
        path.chmod(PRIVATE_DIRECTORY_MODE)


def safe_component(value: str, *, field: str = "identifier") -> str:
    if not ID_RE.fullmatch(value):
        raise ReverseCraftError(f"invalid {field}: {value!r}")
    return value


def slugify(value: str, fallback: str = "case") -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return (normalized[:48].strip("-") or fallback)


def home_root(explicit: str | None = None) -> Path:
    raw = explicit or os.environ.get("REVERSE_CRAFT_HOME") or str(Path.home() / ".reverse-craft")
    return Path(raw).expanduser().resolve()


def bounded_text(value: str, limit: int = 4000) -> str:
    if len(value) <= limit:
        return value
    return value[:limit] + f"\n...[truncated {len(value) - limit} chars]"


def redact_sensitive_text(value: str, limit: int = 4000) -> str:
    redacted = re.sub(r"(?i)(authorization:\s*)bearer\s+\S+", r"\1[REDACTED]", value)
    redacted = SENSITIVE_ASSIGNMENT_RE.sub(r"\1\2[REDACTED]", redacted)
    return bounded_text(redacted, limit)


def pid_is_alive(pid: int) -> bool | None:
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return None
    # On Windows os.kill(pid, 0) terminates the process instead of probing it.
    if os.name == "nt":
        return None
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OSError):
        return True
    return True


def _lock_owner_is_dead(path: Path, age: float, stale_after: float) -> bool:
    if os.name == "nt":
        return False
    try:
        owner = load_json(path)
    except (OSError, ReverseCraftError):
        return age > stale_after
    if not isinstance(owner, dict) or owner.get("host") != socket.gethostname():
        return False
    pid = owner.get("pid")
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return False
    return pid_is_alive(pid) is False


def _reclaim_stale_lock(path: Path, expected_id: tuple[int, int]) -> bool:
    reclaim_path = path.with_name(f"{path.name}.reclaim")
    try:
        fd = os.open(reclaim_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
    except FileExistsError:
        try:
            if time.time() - reclaim_path.stat().st_mtime > 5.0:
                reclaim_path.unlink(missing_ok=True)
        except OSError:
            pass
        return False
    except OSError:
        return False
    try:
        current = path.lstat()
        if (current.st_dev, current.st_ino) != expected_id:
            return False
        path.unlink()
        return True
    except FileNotFoundError:
        return True
    finally:
        try:
            reclaim_path.unlink(missing_ok=True)
        except OSError:
            pass


class FileLock(AbstractContextManager["FileLock"]):
    """Portable exclusive-create lock with bounded stale recovery."""

    def __init__(self, path: Path, timeout: float = 10.0, stale_after: float = 21_600.0) -> None:
        self.path = path
        self.timeout = timeout
        self.stale_after = stale_after
        self.acquired = False
        self._lock_id: tuple[int, int] | None = None

    def __enter__(self) -> "FileLock":
        deadline = time.monotonic() + self.timeout
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = canonical_json({"pid": os.getpid(), "host": socket.gethostname(), "created_at": utc_now()}) + b"\n"
        while True:
            try:
                fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "wb") as handle:
                    handle.write(payload)
                    handle.flush()
                    os.fsync(handle.fileno())
                    st = os.fstat(handle.fileno())
                    self._lock_id = (st.st_dev, st.st_ino)
                self.acquired = True
                return self
            except (FileExistsError, PermissionError):
                try:
                    lock_stat = self.path.lstat()
                    age = time.time() - lock_stat.st_mtime
                    lock_id = (lock_stat.st_dev, lock_stat.st_ino)
                except FileNotFoundError:
                    if time.monotonic() >= deadline:
                        raise ReverseCraftError(f"timed out waiting for lock: {self.path}")
                    continue
                except PermissionError:
                    if time.monotonic() >= deadline:
                        raise ReverseCraftError(f"timed out waiting for lock: {self.path}")
                    time.sleep(0.05)
                    continue
                owner_dead = _lock_owner_is_dead(self.path, age, self.stale_after)
                if owner_dead or age > self.stale_after:
                    try:
                        if _reclaim_stale_lock(self.path, lock_id):
                            continue
                    except PermissionError:
                        if time.monotonic() >= deadline:
                            raise ReverseCraftError(f"timed out recovering stale lock: {self.path}")
                        time.sleep(0.05)
                        continue
                if time.monotonic() >= deadline:
                    raise ReverseCraftError(f"timed out waiting for lock: {self.path}")
                time.sleep(0.05)

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        if self.acquired:
            deadline = time.monotonic() + min(self.timeout, 1.0)
            while True:
                try:
                    current = self.path.lstat()
                    if self._lock_id is None or (current.st_dev, current.st_ino) == self._lock_id:
                        self.path.unlink(missing_ok=True)
                    self.acquired = False
                    self._lock_id = None
                    return
                except FileNotFoundError:
                    self.acquired = False
                    self._lock_id = None
                    return
                except PermissionError as release_error:
                    if time.monotonic() >= deadline:
                        raise ReverseCraftError(f"could not release lock: {self.path}") from release_error
                    time.sleep(0.05)
