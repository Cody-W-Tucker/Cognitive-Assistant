"""Locate a profile's active compile run and its finished candidates."""

from __future__ import annotations

from pathlib import Path

from core import paths
from core.adjustments import fingerprint

ACTIVE_POINTER = "active"
MIN_CANDIDATES = 3
CANDIDATE_COMPLETE = "<!-- ca-candidate-complete -->"
ADJUSTMENTS_FINGERPRINT = "adjustments-fingerprint"
BASELINE = "baseline"
BASELINE_SCORE = "baseline-score"


def runs_root(profile_name: str) -> Path:
    return paths.ca_home() / "compile" / profile_name


def set_active(profile_name: str, run: Path) -> None:
    (runs_root(profile_name) / ACTIVE_POINTER).write_text(run.name + "\n", encoding="utf-8")


def corrections_current(profile_name: str, run: Path) -> bool:
    """Whether a prepared run captured the current active corrections.

    Runs predating correction tracking are compatible only when none are active.
    """
    if not (run / "draft-prompt.md").is_file():
        return False
    marker = run / ADJUSTMENTS_FINGERPRINT
    try:
        recorded = marker.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        recorded = ""
    except OSError:
        return False
    return recorded == fingerprint(profile_name)


def active_run(profile_name: str) -> Path | None:
    """Return the run named by the active pointer, else the newest prepared run.

    Runs are ordered by their draft prompt, which is written once at prepare
    time, so adding candidates to an older run never makes it current again.
    """
    root = runs_root(profile_name)
    pointer = root / ACTIVE_POINTER
    if pointer.is_file():
        run = root / pointer.read_text(encoding="utf-8").strip()
        if (run / "draft-prompt.md").is_file():
            return run
    runs = [item for item in root.glob("*") if (item / "draft-prompt.md").is_file()] if root.is_dir() else []
    return max(runs, key=lambda item: (item / "draft-prompt.md").stat().st_mtime) if runs else None


def is_complete(candidate: Path) -> bool:
    try:
        return candidate.read_text(encoding="utf-8", errors="replace").rstrip().endswith(CANDIDATE_COMPLETE)
    except OSError:
        return False


def candidates(run: Path) -> tuple[list[Path], list[Path]]:
    """Split a run's candidate files into finished and unfinished ones."""
    found = sorted(run.glob("candidate-*.md"))
    return [path for path in found if is_complete(path)], [path for path in found if not is_complete(path)]


def baseline(run: Path | None) -> Path | None:
    """The tested artifacts a repair run revises, mirrored at paths relative to `$CA_HOME`."""
    if run is None:
        return None
    path = run / BASELINE
    return path if path.is_dir() else None


def label(candidate: Path) -> str:
    return candidate.stem.removeprefix("candidate-")
