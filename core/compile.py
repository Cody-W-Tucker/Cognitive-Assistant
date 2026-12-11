"""Prepare deterministic ensemble drafting and synthesis prompts."""

from __future__ import annotations

import argparse
import csv
import re
import uuid
from pathlib import Path
from typing import Any

from core import paths
from core.config import get_profile, list_profiles
from core.evidence import current_records
from core.situations import DIRECTIONS, current_records as current_situations, grade, stale_evidence_ids
from core.viability import current as current_viability

ENSEMBLE_MIN = 3

def prepare(profile_name: str) -> Path:
    profile = get_profile(profile_name)
    if (current_viability(profile_name) or {}).get("verdict") != "viable":
        raise ValueError(f"{profile_name} has no current viable verdict; run `python -m core next`")
    run = paths.ca_home() / "compile" / profile_name / str(uuid.uuid4())
    run.mkdir(parents=True)
    categories: dict[str, str] = {}
    try:
        with profile.questions_csv.open(encoding="utf-8", newline="") as handle:
            try:
                reader = csv.DictReader(handle)
                for row in reader:
                    category = next((v for k, v in row.items() if isinstance(k, str) and k.casefold() == "category"), "")
                    if category:
                        text = " ".join(value for value in row.values() if isinstance(value, str) and value)
                        categories[category] = f"{categories[category]} {text}" if category in categories else text
            except csv.Error as error:
                raise ValueError(f"malformed questions csv: {error}") from error
    except OSError:
        pass
    categorized: dict[str, list[str]] = {name: [] for name in categories}

    def place(text: str) -> str:
        words = set(re.findall(r"[a-z]{4,}", text.casefold()))
        stop = {"that", "with", "from", "this", "what", "when", "they", "their", "about", "your"}
        words -= stop
        scores = {name: len(words & set(re.findall(r"[a-z]{4,}", context.casefold())) - stop) for name, context in categories.items()}
        best = max(scores, key=scores.get) if scores else "Unplaced"
        return best if scores.get(best, 0) else "Unplaced"

    evidence = current_records()
    evidence.sort(key=lambda row: (not row.get("verified", False), row.get("created_at", "")))
    for row in evidence:
        if row.get("profile") not in (None, profile_name):
            continue
        target = place(row["claim"] + " " + row["quote"])
        categorized.setdefault(target, []).append(f"- Claim: {row['claim']}\n  Source: {row['source']}\n  Quote: {row['quote']}")
    by_id = {row["id"]: row for row in evidence}
    known = set(by_id)
    for situation in current_situations():
        if situation.get("profile") not in (None, profile_name) or grade(situation) < 2 or stale_evidence_ids(situation, known):
            continue
        for direction in DIRECTIONS:
            for evidence_id in situation["compass"][direction]["evidence"]:
                row = by_id.get(evidence_id)
                if row:
                    target = place(row["claim"] + " " + row["quote"])
                    categorized.setdefault(target, []).append(f"- [{direction}] {row['claim']}: {row['quote']}")
    categorized.setdefault("Unplaced", [])
    context = "\n\n".join(
        f"## {category}\n\n{categories.get(category, 'Claims and quotes not deterministically placed in a questionnaire category.')}\n\n"
        + ("\n".join(items) if items else "(No evidence placed.)")
        for category, items in categorized.items()
    )
    prompt = profile.prompt("initial_template.md").replace("{context}", context)
    target = run / "draft-prompt.md"
    target.write_text(prompt, encoding="utf-8")
    print(run)
    return run

def synthesize(profile_name: str, run_id: str | None = None) -> Path:
    profile = get_profile(profile_name)
    root = paths.ca_home() / "compile" / profile_name
    runs = [p for p in root.iterdir() if p.is_dir()] if root.is_dir() else []
    if run_id:
        run = root / run_id
        if not run.is_dir():
            raise ValueError(f"no compile run {run_id} for {profile_name}")
    elif runs:
        run = max(runs, key=lambda p: p.stat().st_mtime)
    else:
        raise ValueError(f"no compile run for {profile_name}; run `compile prepare --profile {profile_name}` first")
    candidates = sorted(run.glob("candidate-*.md"))
    if len(candidates) < ENSEMBLE_MIN:
        raise ValueError(f"need at least {ENSEMBLE_MIN} candidate-<label>.md files")
    blocks = [f'<candidate label="{re.sub(r"[^a-zA-Z0-9_-]", "", p.stem.removeprefix("candidate-"))}">\n{p.read_text(encoding="utf-8")}\n</candidate>' for p in candidates]
    output = run / "synthesis-prompt.md"
    output.write_text(profile.prompt("ensemble_synthesis_template.md").replace("{candidate_profiles}", "\n\n".join(blocks)), encoding="utf-8")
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
