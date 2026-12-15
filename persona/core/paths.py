#!/usr/bin/env python3
"""Library, prompts repository and runtime paths.

The library (this package) carries the process: questionnaires, prompts and
worker instructions. A person's prompts repository, named by ``$CA_REPO`` and
defaulting to the current directory, carries everything the process produces:
skills under ``persona/workspaces/skills/<group>/<slug>/SKILL.md`` and the
alignment layer (SOUL, interaction posture, alignment spec). Per-profile paths
live on ``core.config.LayerProfile``. Interview notes, blind-test notes and
runtime state live under CA home, which ``$CA_HOME`` overrides.
"""

from __future__ import annotations

import fcntl
import json
import os
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List

LIBRARY_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(os.environ.get("CA_REPO") or Path.cwd()).expanduser().resolve()
PERSONA_ROOT = REPO_ROOT / "persona"
PROFILES_DIR = LIBRARY_ROOT / "profiles"
WORKER_PROMPTS_DIR = LIBRARY_ROOT / "worker-prompts"
ALIGNMENT_PROMPTS_DIR = PROFILES_DIR / "alignment" / "prompts"
SKILLS_DIR = PERSONA_ROOT / "workspaces" / "skills"
ALIGNMENT_ARTIFACTS_DIR = PERSONA_ROOT / "workspaces" / "alignment" / "artifacts"
BOOTSTRAP_SOUL_PATH = ALIGNMENT_ARTIFACTS_DIR / "SOUL.md"
INTERACTION_POSTURE_PATH = ALIGNMENT_ARTIFACTS_DIR / "INTERACTION_POSTURE.md"
ALIGNMENT_SPEC_PATH = ALIGNMENT_ARTIFACTS_DIR / "alignment_spec.md"
INTERVIEW_NOTES_SOURCE = "workspaces/interview/data/persona-interview-notes.md"


def ca_home() -> Path:
    """Root of all CA runtime state (``$CA_HOME`` or the XDG data dir)."""
    override = os.environ.get("CA_HOME")
    if override:
        return Path(override).expanduser()
    base = os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")
    return Path(base) / "cognitive-assistant"


def source_path(source: Path | str) -> Path:
    """Locate a recorded source: notes (``workspaces/<name>/data/``) in CA home, the rest in the prompts repository."""
    parts = Path(source).parts
    notes = len(parts) > 3 and parts[0] == "workspaces" and parts[2] == "data"
    return (ca_home() if notes else PERSONA_ROOT) / source


INTERVIEW_NOTES_PATH = source_path(INTERVIEW_NOTES_SOURCE)


def atomic_write(path: Path, content: str) -> None:
    """Replace ``path`` with ``content`` so readers never see a partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def utc_now() -> str:
    """Current UTC time as ISO-8601 to the second."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def ledger_lock(path: Path) -> Iterator[None]:
    """Hold an exclusive lock on ``path`` so a check against it and the append it allows are one step."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_name(f".{path.name}.lock"), "w", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def append_jsonl(path: Path, rows: Iterable[Dict], *, sort_keys: bool = True) -> None:
    """Append one JSON line per row to ``path``, creating its directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=sort_keys) + "\n")


def read_jsonl(path: Path) -> List[Any]:
    """Parsed lines of ``path``, skipping unparseable ones; [] when it is missing or unreadable.

    Undecodable bytes only spoil their own line, so one corrupt line never hides
    the rest of an append-only ledger (``doctor`` reports the corrupt lines).
    """
    if not path.exists():
        return []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    rows = []
    for line in text.splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows
