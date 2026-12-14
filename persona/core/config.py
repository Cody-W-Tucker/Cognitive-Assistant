"""Static profile metadata for persona artifacts and the situation ledger."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from core import paths


@dataclass(frozen=True)
class LayerProfile:
    """Paths and requirements that differ by persona profile."""

    name: str

    @property
    def profile_dir(self) -> Path:
        return paths.PROFILES_DIR / self.name

    @property
    def prompts_dir(self) -> Path:
        return self.profile_dir / "prompts"

    @property
    def questions_csv(self) -> Path:
        return self.profile_dir / "questions.csv"

    def prompt(self, name: str) -> str:
        return (self.prompts_dir / name).read_text(encoding="utf-8")

    @property
    def workspace_dir(self) -> Path:
        return paths.REPO_ROOT / "persona" / "workspaces" / self.name

    @property
    def artifacts_dir(self) -> Path:
        return self.workspace_dir / "artifacts"

    @property
    def data_dir(self) -> Path:
        return self.workspace_dir / "data"

    @property
    def human_profile_path(self) -> Path:
        return self.artifacts_dir / "human_profile.md"


EXISTENTIAL_PROFILE = LayerProfile(name="existential")
OPERATIONAL_PROFILE = LayerProfile(name="operational")
_PROFILES = {
    profile.name: profile for profile in (EXISTENTIAL_PROFILE, OPERATIONAL_PROFILE)
}


def register_profile(profile: LayerProfile) -> None:
    """Register a layer profile."""
    _PROFILES[profile.name] = profile


def get_profile(name: str) -> LayerProfile:
    """Resolve a profile by name."""
    if name not in _PROFILES:
        raise KeyError(
            f"Unknown profile '{name}'. Available: {', '.join(list_profiles())}"
        )
    return _PROFILES[name]


def list_profiles() -> list[str]:
    """Return registered profile names."""
    return sorted(_PROFILES)


def all_profiles() -> list[LayerProfile]:
    """Return all profiles in stable name order."""
    return [_PROFILES[name] for name in list_profiles()]
