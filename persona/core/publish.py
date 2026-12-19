"""Copy the finished SOUL and skills from the build to the prompts repository."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from core import paths, skill_engine


def record_path() -> Path:
    return paths.ca_home() / "published.json"


def _digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def finished() -> dict[str, bytes]:
    """The finished files, keyed by their path in the prompts repository."""
    files = {"hermes/SOUL.md": paths.BOOTSTRAP_SOUL_PATH.read_bytes()}
    for skill in skill_engine.iter_skills():
        for source in sorted(path for path in skill.parent.rglob("*") if path.is_file()):
            target = f"hermes/skills/{skill.parent.name}/{source.relative_to(skill.parent).as_posix()}"
            if target in files:
                raise ValueError(f"two skill groups build {target}")
            files[target] = source.read_bytes()
    return files


def publish() -> list[str]:
    """Write changed files and remove retired ones, leaving files published by hand alone."""
    files = finished()
    repository = str(paths.REPO_ROOT)
    record = json.loads(record_path().read_text(encoding="utf-8")) if record_path().exists() else {}
    previous = record.get(repository, {})
    changed = []
    for name in sorted({*files, *previous}):
        target = paths.REPO_ROOT / name
        existing = _digest(target.read_bytes()) if target.is_file() else None
        wanted = _digest(files[name]) if name in files else None
        if existing == wanted:
            continue
        if existing is not None and existing != previous.get(name):
            raise ValueError(f"{target} was edited outside the build; carry the edit into the build or restore the file")
        changed.append(name)
    for name in changed:
        target = paths.REPO_ROOT / name
        if name in files:
            paths.atomic_write(target, files[name])
        else:
            target.unlink(missing_ok=True)
            parent = target.parent
            while (
                parent != paths.REPO_ROOT
                and parent != paths.REPO_ROOT / "hermes"
                and parent != paths.REPO_ROOT / "hermes" / "skills"
                and parent.is_relative_to(paths.REPO_ROOT)
                and parent.is_dir()
                and not any(parent.iterdir())
            ):
                parent.rmdir()
                parent = parent.parent
    record[repository] = {name: _digest(content) for name, content in files.items()}
    paths.atomic_write(record_path(), json.dumps(record, indent=2, sort_keys=True) + "\n")
    return changed
