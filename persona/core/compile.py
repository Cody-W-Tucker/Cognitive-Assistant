"""Prepare deterministic ensemble drafting and synthesis prompts."""

from __future__ import annotations

import argparse
import re
import shutil
import uuid
from pathlib import Path
from typing import Any

from core import paths
from core.adjustments import covered, fingerprint, render
from core.blind import artifact_digest, current_run, diagnosis, last_misses, records, snapshot_dir, snapshot_outputs
from core.compile_runs import (
    ADJUSTMENTS_FINGERPRINT, BASELINE, BASELINE_SCORE, CANDIDATE_COMPLETE, MIN_CANDIDATES, active_run, baseline,
    candidates as run_candidates, corrections_current, label, runs_root, set_active,
)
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
        raise ValueError(f"{profile_name} has no current viable verdict; continue with the persona-interview skill")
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
        tested = _tested_outputs(profile_name, repair_run)
        if tested:
            shutil.copytree(tested[0], run / BASELINE)
            (run / BASELINE_SCORE).write_text(tested[1] + "\n", encoding="utf-8")
            sections.append(_baseline_block(profile_name, run))
        else:
            print(f"warning: no snapshot for repaired run {repair_run}; compiling without a tested baseline")
    target = run / "draft-prompt.md"
    target.write_text(profile.prompt("initial_template.md").replace("{context}", "\n\n".join(sections)), encoding="utf-8")
    set_active(profile_name, run)
    print(run)
    return run


def _tested_outputs(profile_name: str, run_id: str) -> tuple[Path, str] | None:
    """Snapshot of the artifacts blind run `run_id` tested, with its replay score."""
    rows = records()
    run = next((row for row in rows if row["type"] == "run" and row["id"] == run_id), None)
    if run is None:
        return None
    snapshot = snapshot_dir(run["outputs"])
    if not snapshot.is_dir() and artifact_digest(profile_name) == run["outputs"]:
        snapshot = snapshot_outputs(profile_name)
    if not snapshot.is_dir():
        return None
    judged = {row["case"]: row["soul"] for row in rows if row["type"] == "judgment"}
    verdicts = [judged[row["id"]] for row in rows if row["type"] == "case" and row.get("run") == run_id and row["id"] in judged]
    return snapshot, f"{verdicts.count('matched')} of {len(verdicts)}"


def _baseline_block(profile_name: str, run: Path) -> str:
    profile_path = get_profile(profile_name).human_profile_path.relative_to(paths.BUILD_ROOT)
    score = (run / BASELINE_SCORE).read_text(encoding="utf-8").strip()
    text = (run / BASELINE / profile_path).read_text(encoding="utf-8") if (run / BASELINE / profile_path).is_file() else "(missing)"
    return (
        "## Tested baseline\n\n"
        f"This is a repair compile. The profile below matched {score} blind-tested decisions. Revise it; do not "
        "start over. Keep each of its claims, episodes, examples and boundaries unless an active correction or current "
        "evidence contradicts it, and make the narrowest changes the corrections need.\n\n"
        f"<baseline_profile>\n{text.strip()}\n</baseline_profile>"
    )


def _corrections_block(profile_name: str) -> str:
    return (
        "## Active corrections\n\n"
        "Retain every named rule and its boundaries in the resulting profile, even when candidates disagree "
        "or omit it. Express general behavior, not scripts for individual cases.\n\n"
        + render(profile_name)
    )


def synthesize(profile_name: str, run_id: str | None = None) -> Path:
    profile = get_profile(profile_name)
    if run_id is not None:
        if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
            raise ValueError(f"invalid compile run id: {run_id!r}")
        root = runs_root(profile_name).resolve()
        run = (root / run_id).resolve()
        if run.parent != root:
            raise ValueError(f"compile run id escapes profile runs: {run_id!r}")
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
    if baseline(run):
        prompt += (
            "\n\n" + _baseline_block(profile_name, run)
            + "\n\nThe baseline outranks the agreement rule: keep every baseline claim unless an active correction "
            "replaces it or at least two candidates contradict it, even when no candidate repeats it."
        )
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
