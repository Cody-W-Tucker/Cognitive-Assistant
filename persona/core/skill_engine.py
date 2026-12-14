"""Parsing and validation for skills stored in the checkout."""

from __future__ import annotations

import re
from pathlib import Path

from core import paths

MIN_SKILL_CHARS = 200
DESCRIPTION_PREFIX = "Use "


def validate_skill_slug(skill_name: str) -> None:
    """Validate a lowercase hyphenated skill slug."""
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", skill_name):
        raise ValueError(
            f"Skill name '{skill_name}' must be a lowercase hyphenated slug"
        )


def skill_path(group: str, slug: str) -> Path:
    """Return the store path for a validated skill slug."""
    validate_skill_slug(slug)
    return paths.SKILLS_DIR / group / slug / "SKILL.md"


def iter_skills() -> list[Path]:
    """List skill documents in deterministic order."""
    return sorted(paths.SKILLS_DIR.glob("*/*/SKILL.md"))


def inventory(*fields: str) -> list[dict[str, str]]:
    """Read the requested frontmatter fields in skill-store order."""
    rows = []
    for path in iter_skills():
        row = {"slug": path.parent.name, "group": path.parent.parent.name}
        if fields:
            content = path.read_text(encoding="utf-8")
            for field in fields:
                default = "agent" if field == "invocation" else ""
                row[field] = extract_frontmatter_value(content, field) or default
        rows.append(row)
    return rows


def find_skill(slug: str) -> Path | None:
    """Find a skill by slug across groups."""
    validate_skill_slug(slug)
    matches = sorted(paths.SKILLS_DIR.glob(f"*/{slug}/SKILL.md"))
    return matches[0] if matches else None


def _split_frontmatter(content: str) -> tuple[str | None, str]:
    if not content.startswith("---"):
        return None, content
    parts = content.split("---", 2)
    return (parts[1], parts[2]) if len(parts) == 3 else (None, content)


def extract_frontmatter_value(content: str, key: str) -> str | None:
    """Read a simple scalar from YAML frontmatter."""
    frontmatter = _split_frontmatter(content)[0]
    if frontmatter is None:
        return None
    match = re.search(
        rf"^{re.escape(key)}:[ \t]*(?P<value>[^\n#]+?)[ \t]*$",
        frontmatter,
        re.MULTILINE,
    )
    return match.group("value").strip().strip("\"'") if match else None


def body_without_frontmatter(content: str) -> str:
    """Return the document body."""
    frontmatter, body = _split_frontmatter(content)
    return body if frontmatter is not None else content


def validate_skill_document(
    skill_name: str, content: str, *, label: str = "Skill"
) -> None:
    """Validate the canonical skill document contract."""
    validate_skill_slug(skill_name)
    if len(content.strip()) < MIN_SKILL_CHARS:
        raise ValueError(f"{label} {skill_name} is unexpectedly short")
    if extract_frontmatter_value(content, "name") != skill_name:
        raise ValueError(f"{label} {skill_name} is missing matching frontmatter name")
    description = extract_frontmatter_value(content, "description")
    if description is None:
        raise ValueError(f"{label} {skill_name} is missing required description frontmatter")
    if not description.startswith(DESCRIPTION_PREFIX):
        raise ValueError(
            f"{label} {skill_name} description must start with '{DESCRIPTION_PREFIX}' and say when to load the skill"
        )
    invocation = extract_frontmatter_value(content, "invocation") or "agent"
    if invocation not in {"agent", "human"}:
        raise ValueError(f"{label} {skill_name} invocation must be agent or human")
    if invocation == "human" and extract_frontmatter_value(content, "disable-model-invocation") != "true":
        raise ValueError(f"{label} {skill_name} human invocation requires disable-model-invocation: true")
