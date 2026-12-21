"""Private state under CA_HOME, serialized by a file lock and atomic replace."""

from __future__ import annotations

import copy
import fcntl
import json
import os
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

STATE_VERSION = 1
COLLECTIONS = (
    "interviews",
    "questions",
    "answers",
    "interpretations",
    "evidence",
    "deferrals",
    "cards",
    "artifacts",
    "evaluations",
    "overrides",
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


def state_path() -> Path:
    """Location of the standalone interview state document."""
    return ca_home() / "interview" / "state.json"


def utc_now() -> str:
    """Current UTC time as ISO-8601 with microsecond ordering."""
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def new_state() -> dict[str, Any]:
    """An empty state document."""
    return {"version": STATE_VERSION, **{name: {} for name in COLLECTIONS}}


def _load(path: Path) -> dict[str, Any]:
    if not path.exists():
        return new_state()
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ToolError(f"cannot read interview state at {path}: {error}") from error
    if not isinstance(state, dict) or state.get("version") != STATE_VERSION:
        raise ToolError(f"unsupported interview state format at {path}")
    for name in COLLECTIONS:
        if not isinstance(state.get(name), dict):
            raise ToolError(f"corrupt interview state: {name} must be an object")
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
def transaction() -> Iterator[dict[str, Any]]:
    """Lock, load, yield mutable state, then atomically save it on success."""
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(".state.lock")
    with open(lock_path, "a+", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = _load(path)
        yield state
        _save(path, state)


def get_record(
    state: dict[str, Any], collection: str, identifier: Any, label: str
) -> dict[str, Any]:
    """Return an existing record or fail with a clear invariant error."""
    if not isinstance(identifier, str) or not identifier:
        raise ToolError(f"{label} id must be a non-empty string")
    record = state[collection].get(identifier)
    if record is None:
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
