"""Render deterministic next-step cards for the persona workflow."""

from __future__ import annotations

import argparse
import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from core import paths, skill_engine
from core.config import get_profile, list_profiles
from core.doctor import MIN_EVIDENCE_PER_PROFILE, STAGES, _invalid_skills, current_stamp, run_after_verdict, stage_results
from core.evidence import HYPOTHETICAL_HEADING, current_records as evidence_records
from core.interview import covered as covered_rows, rows as question_rows, records as coverage_records
from core.situations import DIRECTIONS, current_records as situation_records, grade, state
from core.viability import current as current_viability, status as viability_status

MIN_CANDIDATES = 3
SOURCE_RANGE = re.compile(r"^(.*):(\d+)(?:-(\d+))?$")
INTERVIEW_ENTRY_HEADING = re.compile(r"^## ")


def _prompt(name: str, **values: str) -> str:
    content = (paths.PROFILES_DIR / "workflow" / name).read_text(encoding="utf-8", errors="replace")
    for key, value in values.items():
        content = content.replace("{" + key + "}", value)
    return content


def _notes_path(name: str) -> Path:
    return paths.REPO_ROOT / "workspaces" / name / "data" / "persona-interview-notes.md"


def _note_lines(name: str) -> tuple[Path, list[str]] | None:
    note_path = _notes_path(name)
    try:
        text = note_path.read_text(encoding="utf-8", errors="replace")
        resolved = note_path.resolve()
    except OSError:
        return None
    lines = text.splitlines()
    if not lines:
        return None
    return resolved, lines


def _entry_ranges(lines: list[str]) -> list[tuple[int, int]]:
    starts = [index for index, line in enumerate(lines) if INTERVIEW_ENTRY_HEADING.match(line)]
    boundaries = starts if starts else [0]
    entries: list[tuple[int, int]] = []
    for index, start in enumerate(boundaries):
        end = (boundaries[index + 1] - 1) if index + 1 < len(boundaries) else len(lines) - 1
        while end >= start and not lines[end].strip():
            end -= 1
        if end >= start:
            entries.append((start + 1, end + 1))
    return entries


def _source_bounds(source: str, resolved_notes: Path) -> tuple[int, int] | None:
    match = SOURCE_RANGE.fullmatch(source)
    if not match:
        return None
    source_path = Path(match.group(1))
    if not source_path.is_absolute():
        source_path = paths.REPO_ROOT / source_path
    try:
        if source_path.resolve() != resolved_notes:
            return None
    except OSError:
        return None
    first = int(match.group(2))
    last = int(match.group(3)) if match.group(3) else first
    return first, last


def _evidence_bounds(resolved_notes: Path) -> list[tuple[int, int]]:
    bounds: list[tuple[int, int]] = []
    for row in evidence_records():
        parsed = _source_bounds(row.get("source", ""), resolved_notes)
        if parsed is not None:
            bounds.append(parsed)
    return bounds


def _coverage_bounds(name: str, resolved_notes: Path) -> list[tuple[int, int]]:
    bounds: list[tuple[int, int]] = []
    for row in coverage_records():
        if row.get("profile") != name:
            continue
        parsed = _source_bounds(row.get("source", ""), resolved_notes)
        if parsed is not None:
            bounds.append(parsed)
    return bounds


def _none_bounds(name: str, resolved_notes: Path) -> list[tuple[int, int]]:
    bounds: list[tuple[int, int]] = []
    for row in coverage_records():
        if row.get("profile") != name or not row.get("none"):
            continue
        parsed = _source_bounds(row.get("source", ""), resolved_notes)
        if parsed is not None:
            bounds.append(parsed)
    return bounds


def _overlaps(entry: tuple[int, int], bounds: list[tuple[int, int]]) -> bool:
    return any(first <= entry[1] and last >= entry[0] for first, last in bounds)


def _uncovered_ranges(name: str) -> list[tuple[int, int]]:
    loaded = _note_lines(name)
    if loaded is None:
        return []
    resolved, lines = loaded
    entries = _entry_ranges(lines)
    evidence = _evidence_bounds(resolved)
    coverage = _coverage_bounds(name, resolved)
    none = _none_bounds(name, resolved)
    return [
        entry for entry in entries
        if not (_overlaps(entry, none) or (_overlaps(entry, evidence) and _overlaps(entry, coverage)))
    ]


def _card(
    stage: str,
    step: str,
    who: str,
    commands: list[str],
    prompt: str | None,
    then: str,
    skill: str = "",
) -> dict[str, Any]:
    author = f"dispatch-{uuid.uuid4()}" if skill in ("persona-evidence", "situation-compass") else ""
    if author and prompt is not None:
        prompt = f"Author: {author}\nSet `author` to this value on every record you add.\n\n{prompt}"
    return {
        "stage": stage,
        "step": step,
        "who": who,
        "skill": skill,
        "author": author,
        "commands": commands,
        "prompt": prompt,
        "then": then,
    }


def _mine(row: dict[str, Any], name: str) -> bool:
    return row.get("profile") in (None, name)


def _situation_listing(name: str) -> str:
    known = {row["id"] for row in evidence_records()}
    lines = []
    for row in situation_records():
        if not _mine(row, name):
            continue
        lines.append(f"- {row['id']} [{state(row, known)}, grade {grade(row)}] {row['summary']}")
        lines.extend(f"  - open question: {item}" for item in row.get("open_questions", []))
    return "\n".join(lines) or "(none)"


def _progress(name: str) -> str:
    known = {row["id"] for row in evidence_records()}
    states = [state(row, known) for row in situation_records() if _mine(row, name)]
    counts = ", ".join(f"{states.count(value)} {value}" for value in ("settled", "set aside", "awaiting compile", "open questions"))
    return (
        f"Rows covered {len(covered_rows(name))}/{len(question_rows(name))}; "
        f"entries awaiting filing {len(_uncovered_ranges(name))}; situations: {counts}; "
        f"viability: {viability_status(name)}"
    )


def _evidence_card(name: str, source_range: tuple[int, int]) -> dict[str, Any]:
    first, last = source_range
    source = f"workspaces/{name}/data/persona-interview-notes.md"
    loaded = _note_lines(name)
    heading = loaded[1][first - 1] if loaded and first <= len(loaded[1]) else ""
    kind = "hypothetical" if HYPOTHETICAL_HEADING.match(heading) else "observed or self-report"
    prompt = _prompt(
        "evidence.md", profile=name, source=source, start=str(first), end=str(last),
        kind=kind, situations=_situation_listing(name),
    )
    return _card(
        "evidence",
        "file interview entry and raise situations",
        "subagent running persona-evidence",
        [
            "python -m core evidence template",
            "python -m core evidence add <records.json>",
            "python -m core evidence check",
            f"python -m core situation list --profile {name}",
            "python -m core situation template",
            "python -m core situation add <record.json>",
            f"python -m core interview rows --profile {name}",
            f"python -m core interview answered --profile {name} --source {source}:{first}-{last} --row <row-id> [--row <row-id> ...]",
            f"python -m core interview answered --profile {name} --source {source}:{first}-{last} --none --reason \"<why no row applies>\"",
        ],
        prompt,
        "dispatch in the background without waiting, then run `python -m core next --stage interview` to ask the next question",
        "persona-evidence",
    )


def _category_block(name: str) -> str:
    covered = covered_rows(name)
    uncovered = [row for row in question_rows(name) if row["id"] not in covered]
    if not uncovered:
        return "Every questionnaire row is covered."
    category = uncovered[0]["category"]
    grouped = [row for row in uncovered if row["category"] == category]
    lines = [f"Category: {category}", "Uncovered goals and elements:"]
    lines += [f"- {row['goal']} / {row['element']}" for row in grouped]
    lines.append("Raw material, not wording to repeat:")
    lines += [
        f"- {value}" for row in grouped for key, value in row.items()
        if re.fullmatch(r"question\s*\d+", key, re.I)
    ]
    others = sorted({row["category"] for row in uncovered} - {category})
    if others:
        lines.append("Other uncovered categories: " + ", ".join(others))
    return "\n".join(lines)


def _ask_card(name: str) -> dict[str, Any]:
    verdict = current_viability(name)
    gaps = verdict.get("gaps", []) if verdict and verdict["verdict"] == "not_yet" else []
    prompt = _prompt(
        "interview.md",
        profile=name,
        progress=_progress(name),
        category_block=_category_block(name),
        situations=_situation_listing(name),
        gaps="\n".join(f"- {gap}" for gap in gaps) or "(none)",
    )
    prompt += "\n\nFollow-up question bank:\n" + _prompt("followups.md")
    return _card(
        "interview",
        "ask next question",
        "main agent",
        [],
        prompt,
        "append the entry to the notes, then run `python -m core next`",
        "persona-interview",
    )


def _evidence_step(name: str) -> dict[str, Any]:
    ranges = _uncovered_ranges(name)
    if ranges:
        return _evidence_card(name, ranges[-1])
    enough = sum(_mine(row, name) for row in evidence_records()) >= MIN_EVIDENCE_PER_PROFILE
    if len(covered_rows(name)) < len(question_rows(name)) or not enough:
        return _ask_card(name)
    return _card(
        "evidence",
        "evidence gate",
        "main agent",
        [f"python -m core doctor --stage evidence --profile {name}"],
        None,
        "run `python -m core next`",
    )


def _evidence_listing(rows: list[dict[str, Any]]) -> str:
    return "\n".join(f"- {row['id']} [{row.get('kind', 'unrecorded kind')}]: {row['claim']}" for row in rows) or "(none)"


def _compass_compile_card(name: str, row: dict[str, Any], evidence: list[dict[str, Any]]) -> dict[str, Any]:
    evidence_by_id = {item["id"]: item for item in evidence}
    expanded = {
        direction: {
            **row["compass"][direction],
            "evidence": [evidence_by_id[item] if item in evidence_by_id else {"id": item, "missing_from_current_evidence": True} for item in row["compass"][direction]["evidence"]],
        }
        for direction in DIRECTIONS
    }
    prompt = _prompt(
        "compass-compile.md",
        profile=name,
        situation=json.dumps({**row, "compass": expanded}, indent=2),
        evidence=_evidence_listing(evidence),
    )
    return _card(
        "situations",
        "compile the compass",
        "subagent running situation-compass",
        [f"python -m core situation show {row['id']}", "python -m core situation add <compiled-record.json>"],
        prompt,
        "run `python -m core next`",
        "situation-compass",
    )


def _create_card(name: str, unlinked: list[dict[str, Any]]) -> dict[str, Any]:
    return _card(
        "situations",
        "create a situation",
        "subagent running situation-compass",
        ["python -m core situation template", "python -m core situation add <record.json>"],
        _prompt("compass.md", profile=name, evidence=_evidence_listing(unlinked)),
        "run `python -m core next`",
        "situation-compass",
    )


def _viability_card(name: str, evidence: list[dict[str, Any]]) -> dict[str, Any]:
    covered = covered_rows(name)
    rows = "\n".join(
        f"- {row['id']} [{'covered' if row['id'] in covered else 'uncovered'}] {row['category']} / {row['goal']}"
        for row in question_rows(name)
    )
    prompt = _prompt(
        "viability.md",
        profile=name,
        progress=_progress(name),
        rows=rows,
        situations=_situation_listing(name),
        evidence=_evidence_listing(evidence),
    )
    return _card(
        "situations",
        "verify viability",
        "subagent running situation-compass",
        [
            f"python -m core situation list --profile {name} --json",
            "python -m core viability template",
            "python -m core viability add <verdict.json>",
        ],
        prompt,
        "run `python -m core next`",
        "situation-compass",
    )


def _situation_step(name: str) -> dict[str, Any]:
    ranges = _uncovered_ranges(name)
    if ranges:
        return _evidence_card(name, ranges[-1])
    evidence = [row for row in evidence_records() if _mine(row, name)]
    known = {row["id"] for row in evidence_records()}
    rows = [row for row in situation_records() if _mine(row, name)]
    if not rows:
        return _create_card(name, evidence)
    waiting = next((row for row in rows if state(row, known) == "awaiting compile"), None)
    if waiting is not None:
        return _compass_compile_card(name, waiting, evidence)
    if any(state(row, known) == "open questions" for row in rows):
        return _ask_card(name)
    verdict = current_viability(name)
    if verdict is None:
        return _viability_card(name, evidence)
    if verdict["verdict"] == "not_yet":
        return _ask_card(name)
    return _card(
        "situations",
        "situation gate",
        "main agent",
        [f"python -m core doctor --stage situations --profile {name}"],
        None,
        "run `python -m core next`",
    )


def _latest_run(name: str) -> Path | None:
    root = paths.ca_home() / "compile" / name
    runs = [item for item in root.glob("*") if item.is_dir()] if root.is_dir() else []
    return max(runs, key=lambda item: item.stat().st_mtime) if runs else None


def _compile_prepare(name: str) -> dict[str, Any]:
    return _card(
        "compile",
        "prepare compile run",
        "main agent",
        [f"python -m core compile prepare --profile {name}"],
        None,
        "run `python -m core next`",
    )


def _compile_candidates(name: str, run: Path, candidates: list[Path]) -> dict[str, Any]:
    labels = ", ".join(path.stem.removeprefix("candidate-") for path in candidates) or "none"
    prompt = _prompt(
        "drafter.md",
        profile=name,
        draft_prompt=str(run / "draft-prompt.md"),
        run_dir=str(run),
        remaining=str(max(0, MIN_CANDIDATES - len(candidates))),
        labels=labels,
    )
    return _card(
        "compile",
        "draft candidate profiles",
        "subagent running persona-compile",
        [],
        prompt,
        "run `python -m core next`",
        "persona-compile",
    )


def _compile_synthesize(name: str, run: Path) -> dict[str, Any]:
    return _card(
        "compile",
        "prepare synthesis prompt",
        "main agent",
        [f"python -m core compile synthesize --profile {name} --run {run.name}"],
        None,
        "run `python -m core next`",
    )


def _compile_human_profile(name: str, synthesis: Path) -> dict[str, Any]:
    target = get_profile(name).human_profile_path
    prompt = _prompt(
        "synthesis.md",
        profile=name,
        synthesis_prompt=str(synthesis),
        human_profile=str(target),
    )
    return _card(
        "compile",
        "synthesize human profile",
        "subagent running persona-compile",
        [],
        prompt,
        "run `python -m core next`",
        "persona-compile",
    )


def _stale(path: Path, reference: Path) -> bool:
    return not path.is_file() or path.stat().st_mtime < reference.stat().st_mtime


def _compile_alignment(name: str, human_profile: Path) -> dict[str, Any] | None:
    targets = (
        ("INTERACTION_POSTURE.md", "interaction_posture_seed.md", "create interaction posture"),
        ("SOUL.md", "soul_seed.md", "create SOUL"),
    )
    for filename, seed_name, label in targets:
        target = paths.ALIGNMENT_ARTIFACTS_DIR / filename
        if _stale(target, human_profile):
            seed = paths.ALIGNMENT_PROMPTS_DIR / seed_name
            prompt = (
                seed.read_text(encoding="utf-8")
                + f"\n\nWrite `{target}` using both profile artifacts listed in the seed. "
                + f"Use `{human_profile}` as the profile currently being compiled."
            )
            return _card(
                "compile", label, "subagent running persona-compile", [], prompt,
                "run `python -m core next`", "persona-compile",
            )
    return None


def _compile_profile_skills(name: str, human_profile: Path) -> dict[str, Any] | None:
    root = paths.SKILLS_DIR / name
    files = list(root.glob("*/SKILL.md")) if root.is_dir() else []
    if not files or any(path.stat().st_mtime < human_profile.stat().st_mtime for path in files):
        template_path = get_profile(name).prompts_dir / "skills_creation_template.md"
        template = template_path.read_text(encoding="utf-8")
        prompt = (
            template
            + f"\n\nRead `{human_profile}` and save each resulting SKILL.md under "
            + f"`workspaces/skills/{name}/<slug>/SKILL.md`."
        )
        return _card(
            "compile", "create profile skills", "subagent running persona-compile", [],
            prompt, "run `python -m core next`", "persona-compile",
        )
    return None


def _compile_tool_skills(name: str, human_profile: Path) -> dict[str, Any] | None:
    if name != "operational":
        return None
    root = paths.SKILLS_DIR / "tools"
    files = list(root.glob("*/SKILL.md")) if root.is_dir() else []
    if not files or any(path.stat().st_mtime < human_profile.stat().st_mtime for path in files):
        template_path = get_profile(name).prompts_dir / "tool_specs_creation_template.md"
        template = template_path.read_text(encoding="utf-8")
        prompt = (
            template
            + "\n\nRead `workspaces/operational/artifacts/human_profile.md` and save each "
            + "tool skill at `workspaces/skills/tools/<tool>/SKILL.md`."
        )
        return _card(
            "compile", "create operational tool skills",
            "subagent running persona-compile", [], prompt,
            "run `python -m core next`", "persona-compile",
        )
    return None


def _compile_spec(name: str) -> dict[str, Any] | None:
    target = paths.ALIGNMENT_SPEC_PATH
    stamp = current_stamp()
    if target.is_file() and stamp in target.read_text(encoding="utf-8", errors="replace"):
        return None
    cues = paths.ca_home() / "alignment-spec-cues.json"
    prompt = _prompt("alignment-cues.md", profile=name, cues=str(cues))
    return _card(
        "compile", "fill and build alignment specification", "subagent running persona-compile",
        [f"python -m core alignment-spec skeleton --output {cues}",
         f"python -m core alignment-spec build --cues {cues}"],
        prompt, "run `python -m core next`", "persona-compile",
    )


def _compile_stamps(name: str) -> dict[str, Any]:
    stamp = current_stamp()
    targets = [
        str(paths.ALIGNMENT_ARTIFACTS_DIR / filename)
        for filename in ("INTERACTION_POSTURE.md", "SOUL.md", "alignment_spec.md")
    ]
    files = [Path(target) for target in targets]
    if all(path.is_file() and stamp in path.read_text(encoding="utf-8", errors="replace") for path in files):
        return _card(
            "compile", "verify compile gate", "main agent",
            [f"python -m core doctor --stage compile --profile {name}"],
            None, "run `python -m core next`",
        )
    return _card(
        "compile", "stamp alignment artifacts", "main agent",
        ["python -m core doctor --stamp --write", f"python -m core doctor --stage compile --profile {name}"],
        None, "run `python -m core next`",
    )


def _compile_step(name: str) -> dict[str, Any]:
    run = _latest_run(name)
    if run is None or not run_after_verdict(name, run):
        return _compile_prepare(name)
    candidates = sorted(run.glob("candidate-*.md"))
    if len(candidates) < MIN_CANDIDATES:
        return _compile_candidates(name, run, candidates)
    synthesis = run / "synthesis-prompt.md"
    if not synthesis.is_file():
        return _compile_synthesize(name, run)
    human_profile = get_profile(name).human_profile_path
    if _stale(human_profile, synthesis):
        return _compile_human_profile(name, synthesis)
    for step in (_compile_alignment(name, human_profile),
                 _compile_profile_skills(name, human_profile),
                 _compile_tool_skills(name, human_profile),
                 _compile_spec(name)):
        if step:
            return step
    return _compile_stamps(name)


def _skill_step(name: str) -> dict[str, Any]:
    invalid = _invalid_skills()
    if invalid:
        prompt = _prompt(
            "skill-enhance.md", profile=name, skill="; ".join(invalid),
            evidence="validation errors",
        )
        return _card(
            "skills", "repair invalid skills", "subagent running skill-enhance", [],
            prompt, "run `python -m core next`", "skill-enhance",
        )
    for situation in situation_records():
        for slug in situation.get("skills", []):
            path = skill_engine.find_skill(slug)
            if path is None:
                continue
            try:
                timestamp = datetime.fromisoformat(situation["created_at"]).timestamp()
                newer = timestamp > path.stat().st_mtime
            except (KeyError, ValueError, OSError):
                newer = False
            if newer:
                evidence_ids = sorted({
                    item for direction in situation["compass"].values()
                    for item in direction["evidence"]
                })
                prompt = _prompt(
                    "skill-enhance.md", profile=name, skill=slug,
                    evidence=", ".join(evidence_ids),
                )
                return _card(
                    "skills", f"enhance {slug}", "subagent running skill-enhance", [],
                    prompt, "run `python -m core next`", "skill-enhance",
                )
    return _card(
        "skills", "skills gate", "main agent",
        ["python -m core doctor --stage skills"],
        None, "run `python -m core next`",
    )


def _complete_step(name: str) -> dict[str, Any]:
    return _card(
        "complete", "workflow complete", "main agent",
        [f"python -m core situation handoff --profile {name}"],
        None, "downstream handoff",
    )


STAGE_STEPS: dict[str, Callable[[str], dict[str, Any]]] = {
    "interview": _evidence_step,
    "evidence": _evidence_step,
    "situations": _situation_step,
    "compile": _compile_step,
    "skills": _skill_step,
    "complete": _complete_step,
}


def _interview_profile() -> str | None:
    profiles = list_profiles()
    for name in profiles:
        if _uncovered_ranges(name):
            return name
    for name in profiles:
        notes = _notes_path(name)
        if not notes.is_file() or not notes.stat().st_size:
            return name
        if len(covered_rows(name)) < len(question_rows(name)):
            return name
    return None


def _compile_profile_in_progress() -> str | None:
    for name in list_profiles():
        profile = get_profile(name)
        run = _latest_run(name)
        if run is None or not run_after_verdict(name, run) or len(list(run.glob("candidate-*.md"))) < MIN_CANDIDATES:
            return name
        synthesis = run / "synthesis-prompt.md"
        if not synthesis.is_file() or _stale(profile.human_profile_path, synthesis):
            return name
    return None


def _compile_tool_profile() -> str | None:
    name = "operational"
    if name not in list_profiles():
        return None
    profile_path = get_profile(name).human_profile_path
    root = paths.SKILLS_DIR / "tools"
    skills = list(root.glob("*/SKILL.md")) if root.is_dir() else []
    if not skills or any(item.stat().st_mtime < profile_path.stat().st_mtime for item in skills):
        return name
    return None


def _profile_for_stage(stage: str, requested: str | None) -> str:
    if requested:
        return requested
    if stage in {"interview", "evidence"}:
        selected = _interview_profile()
        if selected:
            return selected
    if stage == "compile":
        selected = _compile_profile_in_progress() or _compile_tool_profile()
        if selected:
            return selected
    return list_profiles()[0]


def next_step(profile_name: str | None = None, requested_stage: str | None = None) -> dict[str, Any]:
    rows = stage_results(profile_name)
    current = next((row["stage"] for row in rows if not row["healthy"]), "complete")
    stage = requested_stage or current
    name = _profile_for_stage(stage, profile_name)
    if requested_stage == "interview":
        return _ask_card(name)
    return STAGE_STEPS[stage](name)


def add_parser(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("next", help="Print the next workflow step card.")
    parser.add_argument("--profile", choices=list_profiles())
    parser.add_argument("--stage", choices=(*STAGES, "complete"))
    parser.add_argument("--json", action="store_true")


def handle_next(args: argparse.Namespace) -> int:
    card = next_step(args.profile, args.stage)
    if args.json:
        print(json.dumps(card, indent=2))
        return 0
    print(f"# Next: {card['stage']} - {card['step']}")
    print(f"Who: {card['who']}")
    if card["skill"]:
        print(f"Skill: {card['skill']}")
    if card["author"]:
        print(f"Author: {card['author']}")
    if card["commands"]:
        print("Do:")
    for index, command in enumerate(card["commands"], 1):
        print(f"{index}. Run `{command}`")
    if card["prompt"]:
        print("Prompt:")
        print(card["prompt"])
    print("Then: " + card["then"])
    return 0
