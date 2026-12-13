"""Prepare deterministic ensemble drafting and synthesis prompts."""

from __future__ import annotations

import argparse
import re
import uuid
from pathlib import Path
from typing import Any

from core.adjustments import covered, fingerprint, render
from core.blind import current_run, diagnosis, last_misses
from core.compile_runs import ADJUSTMENTS_FINGERPRINT, CANDIDATE_COMPLETE, MIN_CANDIDATES, active_run, candidates as run_candidates, corrections_current, label, runs_root, set_active
from core.config import get_profile, list_profiles
from core.evidence import current_records
from core.interview import seeds
from core.predictions import matched_roots
from core.situations import DIRECTIONS, current_records as current_situations, grade, state
from core.viability import current as current_viability


def _situation_block(situation: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> str:
    lines = [f"### {situation['summary']} (grade {grade(situation)})", f"Translation: {situation['translation']}"]
    for direction in DIRECTIONS:
        lines.append(f"{direction.title()}: {situation['compass'][direction]['findings']}")
        lines.extend(
            f"- [{direction}] {by_id[item]['claim']}: {by_id[item]['quote']}"
            for item in situation["compass"][direction]["evidence"] if item in by_id
        )
    return "\n".join(lines)


def prepare(profile_name: str) -> Path:
    profile = get_profile(profile_name)
    if (current_viability(profile_name) or {}).get("verdict") != "viable":
        raise ValueError(f"{profile_name} has no current viable verdict; run `python -m core next`")
    misses = last_misses(profile_name)
    repair_run = misses[0]["run"] if misses else None
    if repair_run and (current_run(profile_name) or {}).get("id") == repair_run:
        decision = diagnosis(repair_run)
        if decision and decision["action"] == "recompile" and not covered(profile_name, repair_run):
            raise ValueError("record adjustments for the diagnosed misses before recompiling")
    material = seeds(profile_name)
    evidence = [row for row in current_records() if row.get("profile") in (None, profile_name)]
    by_id = {row["id"]: row for row in evidence}
    known = set(by_id)
    matched = matched_roots()
    settled = [
        row for row in current_situations()
        if row.get("profile") == profile_name and state(row, known, matched) == "settled"
    ]
    placed: dict[str, list[str]] = {category: [] for category in material}
    cited: set[str] = set()
    for situation in settled:
        block = _situation_block(situation, by_id)
        for category in situation.get("categories", []):
            placed.setdefault(category, []).append(block)
        cited.update(item for direction in DIRECTIONS for item in situation["compass"][direction]["evidence"])
    sections = [
        f"## {category}\n\n" + "\n".join(f"- {line}" for line in material.get(category, [])) + "\n\n"
        + ("\n\n".join(blocks) if blocks else "(No settled situation.)")
        for category, blocks in placed.items()
    ]
    other = [f"- Claim: {row['claim']}\n  Source: {row['source']}\n  Quote: {row['quote']}" for row in evidence if row["id"] not in cited]
    sections.append("## Evidence outside settled situations\n\n" + ("\n".join(other) or "(none)"))
    corrections = fingerprint(profile_name)
    if corrections:
        sections.append(_corrections_block(profile_name))
    run = runs_root(profile_name) / str(uuid.uuid4())
    run.mkdir(parents=True)
    (run / ADJUSTMENTS_FINGERPRINT).write_text(corrections + "\n", encoding="utf-8")
    if repair_run:
        (run / "repair-run").write_text(repair_run, encoding="utf-8")
    target = run / "draft-prompt.md"
    target.write_text(profile.prompt("initial_template.md").replace("{context}", "\n\n".join(sections)), encoding="utf-8")
    set_active(profile_name, run)
    print(run)
    return run


def _corrections_block(profile_name: str) -> str:
    return (
        "## Active corrections\n\n"
        "Retain every named rule and its boundaries in the resulting profile, even when candidates disagree "
        "or omit it. Express general behavior, not scripts for individual cases.\n\n"
        + render(profile_name)
    )


def synthesize(profile_name: str, run_id: str | None = None) -> Path:
    profile = get_profile(profile_name)
    if run_id:
        run = runs_root(profile_name) / run_id
        if not run.is_dir():
            raise ValueError(f"no compile run {run_id} for {profile_name}")
    else:
        run = active_run(profile_name)
        if run is None:
            raise ValueError(f"no compile run for {profile_name}; run `compile prepare --profile {profile_name}` first")
    if not corrections_current(profile_name, run):
        raise ValueError(f"compile run {run.name} has stale corrections; run `compile prepare --profile {profile_name}`")
    complete, unfinished = run_candidates(run)
    if len(complete) < MIN_CANDIDATES:
        detail = f"; unfinished (no `{CANDIDATE_COMPLETE}` last line): {', '.join(p.name for p in unfinished)}" if unfinished else ""
        raise ValueError(f"need at least {MIN_CANDIDATES} finished candidate-<label>.md files, found {len(complete)}{detail}")
    blocks = [
        f'<candidate label="{re.sub(r"[^a-zA-Z0-9_-]", "", label(p))}">\n'
        f'{p.read_text(encoding="utf-8").rstrip().removesuffix(CANDIDATE_COMPLETE).rstrip()}\n</candidate>'
        for p in complete
    ]
    output = run / "synthesis-prompt.md"
    prompt = profile.prompt("ensemble_synthesis_template.md").replace("{candidate_profiles}", "\n\n".join(blocks))
    if fingerprint(profile_name):
        prompt += "\n\n" + _corrections_block(profile_name)
    output.write_text(prompt, encoding="utf-8")
    print(output)
    return output


def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("compile")
    commands = parser.add_subparsers(dest="compile_command", required=True)
    command = commands.add_parser("prepare")
    command.add_argument("--profile", choices=list_profiles(), required=True)
    command.set_defaults(func=lambda a: prepare(a.profile))
    command = commands.add_parser("synthesize")
    command.add_argument("--profile", choices=list_profiles(), required=True)
    command.add_argument("--run")
    command.set_defaults(func=lambda a: synthesize(a.profile, a.run))
