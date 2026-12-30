"""Copy the finished SOUL and skills from the build to the prompts repository."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from core import paths, skill_engine


def record_path() -> Path:
    return paths.ca_home() / "published.json"


def _digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def repository_root(repository: Path | None = None) -> Path:
    """The primary checkout root shared by every linked worktree of the prompts repository."""
    root = (repository or paths.REPO_ROOT).resolve()
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir"],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError) as error:
        if (root / ".git").exists():
            raise ValueError(f"cannot resolve the primary repository for {root}") from error
        return root
    common = Path(result.stdout.strip())
    if not common.is_absolute():
        common = (root / common).resolve()
    if common.name != ".git" or not common.is_dir():
        raise ValueError(f"cannot resolve the primary repository for {root}: unexpected git common directory {common}")
    primary = common.parent.resolve()
    if not primary.is_dir():
        raise ValueError(f"cannot resolve the primary repository for {root}: primary directory is missing")
    return primary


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


def _legacy_path(name: str) -> str | None:
    if name == "SOUL.md":
        return "hermes/SOUL.md"
    if name.startswith("skills/"):
        return "hermes/" + name
    return None


def _previous_files(
    destination: Path, previous: dict[str, Any]
) -> tuple[dict[str, str], dict[str, str]]:
    normalized: dict[str, str] = {}
    for name, digest in previous.items():
        if not isinstance(name, str) or not isinstance(digest, str):
            raise ValueError("published record entries must map file paths to digests")
        if _legacy_path(name) is None:
            normalized[name] = digest
    mismatched: dict[str, str] = {}
    for name, digest in previous.items():
        moved = _legacy_path(name)
        if moved is None or moved in normalized or moved in mismatched:
            continue
        if (destination / name).exists():
            normalized[name] = digest
            continue
        target = destination / moved
        if not target.is_file():
            continue
        if _digest(target.read_bytes()) == digest:
            normalized[moved] = digest
        else:
            mismatched[moved] = digest
    return normalized, mismatched


def _reconcile_rules(reconcile: list[dict[str, Any]] | None) -> dict[str, tuple[str, str]]:
    rules: dict[str, tuple[str, str]] = {}
    for item in reconcile or []:
        if not isinstance(item, dict):
            raise ValueError("reconcile entries must be objects")
        name = item.get("path")
        previous = item.get("previous_digest")
        current = item.get("current_digest")
        if not isinstance(name, str) or not name or Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("reconcile path must be a relative path inside the prompts repository")
        if not isinstance(previous, str) or not previous or not isinstance(current, str) or not current:
            raise ValueError("reconcile requires exact previous_digest and current_digest strings")
        if name in rules:
            raise ValueError(f"duplicate reconcile entry for {name}")
        rules[name] = (previous, current)
    return rules


def _prune(target: Path, destination: Path) -> None:
    parent = target.parent
    stops = {
        destination,
        destination / "skills",
        destination / "hermes",
        destination / "hermes" / "skills",
    }
    while (
        parent not in stops
        and parent.is_relative_to(destination)
        and parent.is_dir()
        and not any(parent.iterdir())
    ):
        parent.rmdir()
        parent = parent.parent


def publish(reconcile: list[dict[str, Any]] | None = None) -> list[str]:
    """Write changed files and remove retired ones, leaving files published by hand alone."""
    files = finished()
    destination = paths.REPO_ROOT.resolve()
    repository = str(repository_root(destination))
    record = json.loads(record_path().read_text(encoding="utf-8")) if record_path().exists() else {}
    previous, legacy_mismatched = _previous_files(destination, record.get(repository, {}))
    rules = _reconcile_rules(reconcile)
    changed = []
    used_rules: set[str] = set()
    for name in sorted({*files, *previous, *legacy_mismatched}):
        target = destination / name
        existing = _digest(target.read_bytes()) if target.is_file() else None
        wanted = _digest(files[name]) if name in files else None
        if existing == wanted:
            continue
        expected = legacy_mismatched.get(name, previous.get(name))
        if existing is not None and existing != expected:
            rule = rules.get(name)
            if rule is not None and rule == (expected, existing):
                used_rules.add(name)
            else:
                raise ValueError(
                    f"{target} was edited outside the build; carry the edit into the build, "
                    "restore the file, or reconcile it with the exact previous and current digests"
                )
        changed.append(name)
    unused = sorted(set(rules) - used_rules)
    if unused:
        raise ValueError(
            "reconcile entries do not match an edited published file and its exact digests: "
            + ", ".join(unused)
        )
    for name in changed:
        target = destination / name
        if name in files:
            paths.atomic_write(target, files[name])
        else:
            target.unlink(missing_ok=True)
            _prune(target, destination)
    record[repository] = {name: _digest(content) for name, content in files.items()}
    paths.atomic_write(record_path(), json.dumps(record, indent=2, sort_keys=True) + "\n")
    return changed
