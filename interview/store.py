"""Directory-scoped private interview state under CA_HOME, atomically replaced."""

from __future__ import annotations

import copy
import fcntl
import hashlib
import json
import os
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

STATE_VERSION = 2
LEGACY_STATE_VERSION = 1
COLLECTIONS = (
    "interviews",
    "questions",
    "answers",
    "interpretations",
    "evidence",
    "deferrals",
    "artifacts",
)


class ToolError(ValueError):
    """Raised when a tool call violates an interview invariant."""


def ca_home() -> Path:
    """Root of private runtime state, read from the environment on each call."""
    override = os.environ.get("CA_HOME")
    if override:
        return Path(override).expanduser()
    base = os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")
    return Path(base) / "cognitive-assistant"


def current_directory() -> str:
    """Canonical working directory that owns the current interview sessions."""
    return os.path.realpath(os.getcwd())


def same_directory(value: Any, directory: str | None = None) -> bool:
    """Whether a stored path names the given directory, if any."""
    if not isinstance(value, str) or not value:
        return False
    return os.path.realpath(value) == (directory or current_directory())


def directory_key(directory: str | None = None) -> str:
    """Stable private key for one working directory's session state."""
    canonical = os.path.realpath(directory) if directory else current_directory()
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def state_path(directory: str | None = None) -> Path:
    """Location of the current directory's interview session state document."""
    return ca_home() / "interview" / "sessions" / directory_key(directory) / "state.json"


def legacy_state_path() -> Path:
    """Location of the former universal interview state document."""
    return ca_home() / "interview" / "state.json"


def utc_now() -> str:
    """Current UTC time as ISO-8601 with microsecond ordering."""
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def new_state() -> dict[str, Any]:
    """An empty state document."""
    return {"version": STATE_VERSION, **{name: {} for name in COLLECTIONS}}


def _read_document(path: Path, version: int) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ToolError(f"cannot read interview state at {path}: {error}") from error
    if not isinstance(state, dict) or state.get("version") != version:
        raise ToolError(f"unsupported interview state format at {path}")
    for name in COLLECTIONS:
        if not isinstance(state.get(name), dict):
            raise ToolError(f"corrupt interview state: {name} must be an object")
    return state


def _scope(state: dict[str, Any] | None, directory: str) -> dict[str, Any]:
    scoped = new_state()
    if state is None:
        return scoped
    for identifier, record in state.get("interviews", {}).items():
        if (
            isinstance(identifier, str)
            and isinstance(record, dict)
            and same_directory(record.get("directory"), directory)
        ):
            scoped["interviews"][identifier] = copy.deepcopy(record)
    owned = set(scoped["interviews"])
    for name in COLLECTIONS[1:]:
        for identifier, record in state.get(name, {}).items():
            if (
                isinstance(identifier, str)
                and isinstance(record, dict)
                and record.get("interview_id") in owned
            ):
                scoped[name][identifier] = copy.deepcopy(record)
    return scoped


def _load() -> dict[str, Any]:
    directory = current_directory()
    legacy = _read_document(legacy_state_path(), LEGACY_STATE_VERSION)
    current = _read_document(state_path(), STATE_VERSION)
    state = _scope(legacy, directory)
    if current is not None:
        owned = _scope(current, directory)
        for name in COLLECTIONS:
            state[name].update(owned[name])
    return state


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".state-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def _save(path: Path, state: dict[str, Any]) -> None:
    content = json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
    _atomic_write(path, content)


@contextmanager
def read() -> Iterator[dict[str, Any]]:
    """Load the current directory's state without creating or changing files."""
    yield _load()


@contextmanager
def transaction() -> Iterator[dict[str, Any]]:
    """Lock, load, yield mutable state, then atomically save it on success."""
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(".state.lock")
    with open(lock_path, "a+", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = _load()
        yield state
        _save(path, state)


def owns(state: dict[str, Any], collection: str, record: dict[str, Any]) -> bool:
    """Whether a record belongs to an interview owned by the current directory."""
    if collection == "interviews":
        return same_directory(record.get("directory"))
    interview = state.get("interviews", {}).get(record.get("interview_id"))
    return isinstance(interview, dict) and same_directory(interview.get("directory"))


def owned_records(state: dict[str, Any], collection: str) -> list[dict[str, Any]]:
    """Return records from one collection that belong to the current directory."""
    rows = state.get(collection, {})
    if not isinstance(rows, dict):
        return []
    return [
        row for row in rows.values()
        if isinstance(row, dict) and owns(state, collection, row)
    ]


def get_record(
    state: dict[str, Any], collection: str, identifier: Any, label: str
) -> dict[str, Any]:
    """Return a record in the current directory or fail with a clear invariant error."""
    if not isinstance(identifier, str) or not identifier:
        raise ToolError(f"{label} id must be a non-empty string")
    record = state[collection].get(identifier)
    if record is None or not isinstance(record, dict) or not owns(state, collection, record):
        raise ToolError(f"{label} not found: {identifier}")
    return record


def new_id(state: dict[str, Any], prefix: str, collection: str) -> str:
    """Generate an identifier unique in its collection."""
    while True:
        candidate = f"{prefix}_{uuid.uuid4().hex[:12]}"
        if candidate not in state[collection]:
            return candidate


def require_nonempty(value: Any, name: str) -> str:
    """Validate a non-empty string without changing its contents."""
    if not isinstance(value, str) or not value.strip():
        raise ToolError(f"{name} must be a non-empty string")
    return value


def optional_nonempty(value: Any, name: str) -> str | None:
    """Validate an optional non-empty string."""
    if value is None:
        return None
    return require_nonempty(value, name)


def require_object(value: Any, name: str) -> dict[str, Any]:
    """Validate a JSON object."""
    if not isinstance(value, dict):
        raise ToolError(f"{name} must be an object")
    return value


def snapshot(record: Any) -> Any:
    """Return a deep copy so callers cannot mutate stored records."""
    return copy.deepcopy(record)


def sorted_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Order records by creation time and identifier for stable listings."""
    return sorted(records, key=lambda row: (str(row.get("created_at") or row.get("issued_at") or ""), str(row.get("id") or "")))
