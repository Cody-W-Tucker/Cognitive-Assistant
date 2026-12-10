#!/usr/bin/env python3
"""Build the translation layer from every profile's human profile.

1. Posture: the profile sources and the posture seed produce INTERACTION_POSTURE.md.
2. SOUL: the profile sources, that posture and the soul seed produce SOUL.md.
"""

from __future__ import annotations

from typing import List

from core import llm, paths
from core.config import all_profiles

def requirements() -> List[str]:
    issues = llm.missing_config(llm.DEFAULT_PROVIDER)
    issues.extend(
        f"Human profile not found at {profile.human_profile_path}; run build-prompts --profile {profile.name}"
        for profile in all_profiles()
        if not profile.human_profile_path.exists()
    )
    return issues


def load_profile_sources() -> str:
    """Every profile's human profile, tagged with its layer."""
    return "\n\n".join(
        f'<profile_source layer="{profile.name}" artifact="human_profile">\n'
        f"{profile.human_profile_path.read_text(encoding='utf-8').strip()}\n"
        "</profile_source>"
        for profile in all_profiles()
    )


async def build() -> None:
    sources = load_profile_sources()
    posture = await llm.complete(
        (paths.ALIGNMENT_PROMPTS_DIR / "interaction_posture_seed.md").read_text(encoding="utf-8").format(profile_sources=sources),
        label="interaction posture",
    )
    paths.INTERACTION_POSTURE_PATH.parent.mkdir(parents=True, exist_ok=True)
    paths.INTERACTION_POSTURE_PATH.write_text(posture + "\n", encoding="utf-8")
    print(f"Info: Wrote interaction posture to {paths.INTERACTION_POSTURE_PATH}")

    soul = await llm.complete(
        (paths.ALIGNMENT_PROMPTS_DIR / "soul_seed.md").read_text(encoding="utf-8").format(
            profile_sources=sources, interaction_posture=posture
        ),
        label="translation soul",
    )
    paths.BOOTSTRAP_SOUL_PATH.write_text(soul + "\n", encoding="utf-8")
    print(f"Info: Wrote translation layer soul to {paths.BOOTSTRAP_SOUL_PATH}")
