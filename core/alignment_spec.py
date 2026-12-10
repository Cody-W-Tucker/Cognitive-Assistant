"""Deterministic alignment-spec cue skeleton and renderer."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from core import paths, skill_engine
from core.doctor import current_stamp
from core.skill_engine import extract_frontmatter_value

NAMES = (
    "Clear Purpose", "Defined Scope", "Grounded Claims", "Gaps Acknowledged",
    "Success Criteria", "Efficient Structure", "Internal Consistency",
    "Matches the Request", "Precise Language", "Self-Contained",
)
SPEC_PREAMBLE = """# Personalized Artifact Verification Spec

You are an artifact verifier. You receive an AI-generated artifact (a spec, plan, document, code change, copy, summary, or other deliverable) and assess whether it is production-ready against the personalized checklist below. Run the artifact through each checklist item, score each item, and return a structured verdict.

"""
SPEC_POSTAMBLE = """\

## Instructions

1. Read the artifact in full before scoring. Note its stated purpose, consumer, and form.

2. Run the artifact through each checklist item above. For each item, score:
   - PASS - the artifact satisfies the item's "Satisfied when" cues
   - WEAK - partially satisfied; correctable without rework
   - FAIL - the artifact triggers the item's "Failed when" cues, or omits what the item requires

3. Return the verdict in the format below.

## Output format

```
VERDICT: SHIP | TIGHTEN | REWORK

| # | Checklist Item | Score | Evidence | Fix |
|---|----------------|-------|----------|-----|
| 1 | [item name] | PASS/WEAK/FAIL | [what in the artifact triggered this score] | [one-line correction or -] |

CORRECTIONS (if TIGHTEN):
- [imperative instruction the generating agent can execute]

REWORK (if REWORK):
- [structural problem with the artifact]
- [what the artifact should do instead]
```

Verdict logic:
- SHIP: all PASS, or at most one minor WEAK requiring no correction.
- TIGHTEN: one or more WEAK with actionable corrections; no FAIL.
- REWORK: any FAIL, or compounding WEAK indicating the artifact does not hold together.
"""

def inventory() -> list[dict[str, str]]:
    result = []
    for path in skill_engine.iter_skills():
        content = path.read_text(encoding="utf-8")
        result.append({"slug": path.parent.name, "group": path.parent.parent.name,
                       "description": extract_frontmatter_value(content, "description") or "",
                       "invocation": extract_frontmatter_value(content, "invocation") or "agent"})
    return result

def skeleton(output: str | None = None) -> Path:
    data = {"items": [{"item": n, "name": name, "check": "", "satisfied": [], "failed": [], "fix": "", "skills": []} for n, name in enumerate(NAMES, 1)], "skills": inventory()}
    target = Path(output) if output else paths.ca_home() / "alignment-spec-cues.json"
    paths.atomic_write(target, json.dumps(data, indent=2) + "\n")
    print(target)
    return target

def build(cues_path: str) -> Path:
    data = json.loads(Path(cues_path).read_text(encoding="utf-8"))
    skills = {item["slug"] for item in inventory()}
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list) or len(items) != 10:
        raise ValueError("cues must contain all 10 checklist items")
    lines = [SPEC_PREAMBLE.rstrip(), "## Artifact Verification Checklist"]
    for index, item in enumerate(items, 1):
        if (
            not isinstance(item, dict)
            or item.get("item") != index
            or item.get("name") != NAMES[index - 1]
            or not isinstance(item.get("satisfied"), list)
            or not item["satisfied"]
            or not all(isinstance(v, str) and v.strip() for v in item["satisfied"])
            or not isinstance(item.get("failed"), list)
            or not item["failed"]
            or not all(isinstance(v, str) and v.strip() for v in item["failed"])
            or not isinstance(item.get("check", ""), str)
            or not item.get("check", "").strip()
            or not isinstance(item.get("fix", ""), str)
            or not item.get("fix", "").strip()
            or not isinstance(item.get("skills", []), list)
            or not all(isinstance(s, str) and s.strip() for s in item.get("skills", []))
        ):
            raise ValueError(f"item {index} is incomplete")
        unknown = set(item.get("skills", [])) - skills
        if unknown:
            raise ValueError(f"unknown skills: {', '.join(sorted(unknown))}")
        lines.extend([f"\n### {index}. {item['name']}", f"\n**Check:** {item.get('check', '')}", "\n**Satisfied when:**", *[f"- {v}" for v in item["satisfied"]], "\n**Failed when:**", *[f"- {v}" for v in item["failed"]], f"\n**Fix:** {item['fix']}"])
    lines.extend(["\n## Skill coverage", "", "| Skill | " + " | ".join(str(i) for i in range(1, 11)) + " |", "|---|" + "---|" * 10])
    for skill in inventory():
        covered = {str(item["item"]) for item in items if skill["slug"] in item.get("skills", [])}
        lines.append("| " + skill["slug"] + " | " + " | ".join("X" if str(i) in covered else "" for i in range(1, 11)) + " |")
    lines.extend([SPEC_POSTAMBLE.rstrip(), "", current_stamp(), ""])
    target = paths.ALIGNMENT_SPEC_PATH
    paths.atomic_write(target, "\n".join(lines))
    print(target)
    return target

def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("alignment-spec")
    commands = parser.add_subparsers(dest="alignment_command", required=True)
    command = commands.add_parser("skeleton")
    command.add_argument("--output")
    command.set_defaults(func=lambda a: skeleton(a.output))
    command = commands.add_parser("build")
    command.add_argument("--cues", required=True)
    command.set_defaults(func=lambda a: build(a.cues))
