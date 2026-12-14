"""Render deterministic next-step cards for the persona workflow."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from core import adjustment_review, adjustments, blind, paths, skill_engine
from core.cards import CLAIM_STALE_MINUTES, claim_age, issue as issue_card, stale_claim
from core.compile_runs import MIN_CANDIDATES, active_run, baseline as run_baseline, candidates as run_candidates, label as candidate_label
from core.config import get_profile, list_profiles
from core.doctor import STAGES, _invalid_skills, current_stamp, run_after_verdict, stage_results
from core.evidence import current_records as evidence_records
from core.interview import seeds, skips as skip_records, suggestions as suggestion_records
from core.predictions import matched_roots, predictions
from core.situations import DIRECTIONS, SETTLED_GRADE, STATES, _complete as compass_complete, current_records as situation_records, grade, missed_twice, state
from core.viability import blocked_reviews, current as current_viability, fingerprint as viability_fingerprint, latest as latest_viability, status as viability_status

VIABILITY_TURNS = 5
QUIET_TURNS = 3
RECENT = 6
RETURN_PATHS = "\n\nReturn one line only: the paths you wrote, or the error that stopped you."
SOURCE_RANGE = re.compile(r"^(.*):(\d+)(?:-(\d+))?$")
INTERVIEW_ENTRY_HEADING = re.compile(r"^## ")
RECORDING_SKILLS = ("persona-evidence", "situation-compass", "situation-predict", "blind-test")


def _prompt(name: str, **values: str) -> str:
    content = (paths.PROFILES_DIR / "workflow" / name).read_text(encoding="utf-8", errors="replace")
    for key, value in values.items():
        content = content.replace("{" + key + "}", value)
    return content


def _note_lines() -> tuple[Path, list[str]] | None:
    note_path = paths.INTERVIEW_NOTES_PATH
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


def _skip_bounds(resolved_notes: Path) -> list[tuple[int, int]]:
    bounds: list[tuple[int, int]] = []
    for row in skip_records():
        parsed = _source_bounds(row.get("source", ""), resolved_notes)
        if parsed is not None:
            bounds.append(parsed)
    return bounds


def _overlaps(entry: tuple[int, int], bounds: list[tuple[int, int]]) -> bool:
    return any(first <= entry[1] and last >= entry[0] for first, last in bounds)


def _uncovered_ranges() -> list[tuple[int, int]]:
    loaded = _note_lines()
    if loaded is None:
        return []
    resolved, lines = loaded
    filed = _evidence_bounds(resolved) + _skip_bounds(resolved)
    return [entry for entry in _entry_ranges(lines) if not _overlaps(entry, filed)]


def _card(
    stage: str,
    step: str,
    who: str,
    commands: list[str],
    prompt: str | None,
    then: str,
    skill: str = "",
) -> dict[str, Any]:
    return {
        "stage": stage,
        "step": step,
        "profile": None,
        "who": who,
        "skill": skill,
        "author": "",
        "commands": commands,
        "prompt": prompt,
        "then": then,
        "key": "",
        "card": "",
        "claimed_at": None,
        "claim_stale": False,
    }


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def _issue(card: dict[str, Any]) -> dict[str, Any]:
    if not card["who"].startswith("subagent") or card["prompt"] is None:
        return card
    key = card["key"] or f"{card['stage']}:{card['step']}:{card['profile']}:{_digest(card['prompt'])}"
    row = issue_card(key, card["skill"], card["profile"] or "", card["commands"], card["prompt"], card["skill"] in RECORDING_SKILLS)
    return {**card, "key": key, "card": row["id"], "author": row["author"], "commands": row["commands"], "claimed_at": row["claimed_at"], "claim_stale": stale_claim(row["claimed_at"])}


def _mine(row: dict[str, Any], name: str) -> bool:
    return row.get("profile") in (None, name)


def _states(name: str) -> list[tuple[dict[str, Any], str]]:
    known = {row["id"] for row in evidence_records()}
    matched = matched_roots()
    return [(row, state(row, known, matched)) for row in situation_records() if _mine(row, name)]


def _history(root: str) -> list[str]:
    lines = []
    for row in predictions():
        if row["situation"] != root:
            continue
        if row["check"] is None:
            lines.append(f"  - prediction {row['id']} awaiting the person's answer")
        else:
            lines.append(f"  - {row['check']['verdict']}: {row['check']['learning']}")
    return lines


def _situation_listing(name: str) -> str:
    lines = []
    for row, value in _states(name):
        categories = ", ".join(row.get("categories", [])) or "no category"
        lines.append(f"- {row['root']} [{value}, grade {grade(row)}; {categories}] {row['summary']}")
        if value == "set aside":
            lines.append(f"  - set aside: {row['set_aside']}")
        elif row.get("hypothetical"):
            lines.append(f"  - hypothetical: {row['hypothetical']}")
        lines.extend(_history(row["root"]))
    return "\n".join(lines) or "(none)"


def _by_profile(render: Callable[[str], str]) -> str:
    return "\n\n".join(f"### {name}\n{render(name)}" for name in list_profiles())


def _unseeded(name: str) -> list[str]:
    used = {item for row, _value in _states(name) for item in row.get("categories", [])}
    return [category for category in seeds(name) if category not in used]


def _progress(name: str) -> str:
    states = [value for _row, value in _states(name)]
    counts = ", ".join(f"{states.count(value)} {value}" for value in STATES)
    rows = predictions(name)
    checked = [row["check"]["verdict"] for row in rows if row["check"]]
    return (
        f"situations: {counts}; "
        f"predictions: {checked.count('matched')} matched, {checked.count('missed')} missed, "
        f"{sum(row['check'] is None for row in rows)} awaiting an answer; "
        f"unseeded categories {len(_unseeded(name))}; viability: {viability_status(name)}"
    )


def _shared_progress() -> str:
    lines = [f"interview entries awaiting filing {len(_uncovered_ranges())}"]
    lines.extend(f"{name}: {_progress(name)}" for name in list_profiles())
    return "\n".join(lines)


def _entry_text(entry: tuple[int, int]) -> str:
    loaded = _note_lines()
    return "\n".join(loaded[1][entry[0] - 1:entry[1]]) if loaded else ""


def _evidence_card(source_range: tuple[int, int]) -> dict[str, Any]:
    first, last = source_range
    source = paths.INTERVIEW_NOTES_SOURCE
    prompt = _prompt(
        "evidence.md", source=source, start=str(first), end=str(last),
        situations=_by_profile(_situation_listing),
        categories=_by_profile(lambda name: "\n".join(f"- {item}" for item in seeds(name))),
    )
    card = _card(
        "evidence",
        "file interview entry and place it in situations",
        "subagent running persona-evidence",
        [
            "python -m core evidence template",
            "python -m core evidence add <records.json>",
            "python -m core evidence check",
            "python -m core situation list",
            "python -m core situation show <id>",
            "python -m core situation template",
            "python -m core situation add <record.json>",
            f"python -m core interview skip --source {source}:{first}-{last} --reason \"<why the entry holds no evidence>\"",
            "python -m core interview suggest --root <root> --reason \"<why ask it next>\" --author <your author>",
        ],
        prompt,
        "dispatch in the background without waiting, then run `python -m core next --wave` and dispatch every card it prints at once before taking its question card",
        "persona-evidence",
    )
    card["key"] = f"evidence:{first}-{last}"
    card["profile"] = ""
    return card


def _checked(rows: list[dict[str, Any]], root: str) -> list[dict[str, Any]]:
    found = [row for row in rows if row["situation"] == root and row["check"] and row["check"]["verdict"] != "void"]
    return sorted(found, key=lambda row: row["check"]["created_at"])


def _stuck(row: dict[str, Any], rows: list[dict[str, Any]]) -> bool:
    return missed_twice(rows, row["root"], row["hypothetical"])


def _deferred(root: str, rows: list[dict[str, Any]]) -> bool:
    recent = _checked(rows, root)[-3:]
    return len(recent) == 3 and all(item["check"]["verdict"] == "missed" for item in recent)


def _stuck_rows(name: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row, value in _states(name) if value == "hypothetical" and _stuck(row, rows) and not _deferred(row["root"], rows)]


def _open_rows(name: str, rows: list[dict[str, Any]]) -> list[tuple[int, dict[str, Any], str]]:
    waiting = {row["situation"]: _answer_entry(row) is not None for row in rows if row["check"] is None}
    ranked = []
    for row, value in _states(name):
        if value != "hypothetical" or _stuck(row, rows) or _deferred(row["root"], rows):
            continue
        checked = _checked(rows, row["root"])
        missed = bool(checked) and checked[-1]["check"]["verdict"] == "missed"
        if row["root"] in waiting:
            ranked.append((3, row, "answered; its comparison is pending" if waiting[row["root"]] else "prediction awaiting an answer"))
        elif grade(row) >= SETTLED_GRADE and compass_complete(row):
            ranked.append((1, row, "a match settles it; missed before") if missed else (0, row, "a match settles it"))
        else:
            ranked.append((2, row, "below grade 2: the answer feeds evidence; a match counts once compiled at grade 2"))
    return sorted(ranked, key=lambda item: item[0])


def _open_listing(rows: list[dict[str, Any]]) -> str:
    lines = []
    for name in list_profiles():
        for _rank, row, tag in _open_rows(name, rows):
            lines.append(f"- {row['root']} [{name}, grade {grade(row)}; {tag}] {row['hypothetical']}")
            checked = _checked(rows, row["root"])
            if checked:
                lines.append(f"  last check {checked[-1]['check']['verdict']}: {checked[-1]['check']['learning']}")
    return "\n".join(lines) or "(none)"


def _recent_listing() -> str:
    known = {row["id"] for row in evidence_records()}
    matched = matched_roots()
    latest = sorted(situation_records(), key=lambda row: row.get("created_at", ""), reverse=True)[:RECENT]
    return "\n".join(
        f"- {row['root']} ({row['profile']}): {state(row, known, matched)}, grade {grade(row)}" for row in latest
    ) or "(none)"


def _suggestion_listing(rows: list[dict[str, Any]]) -> str:
    open_roots = {row["root"] for name in list_profiles() for _rank, row, _tag in _open_rows(name, rows)}
    asked = {}
    for row in rows:
        asked[row["situation"]] = max(asked.get(row["situation"], ""), row["created_at"])
    fresh = [
        row for row in suggestion_records()
        if row["root"] in open_roots and row["created_at"] > asked.get(row["root"], "")
    ]
    return "\n".join(f"- {row['root']}: {row['reason']}" for row in reversed(fresh[-4:])) or "(none)"


def _advice(name: str, rows: list[dict[str, Any]]) -> list[str]:
    lines = []
    stuck = _stuck_rows(name, rows)
    if stuck:
        lines.append(
            f"{name}: {', '.join(row['root'] for row in stuck)} missed twice on the same hypothetical. "
            "Stop asking it; its compile card in `next --wave` rewrites the hypothetical or sets it aside."
        )
    if viability_status(name) == "viable":
        return lines
    values = [value for _row, value in _states(name)]
    settled = values.count("settled")
    ranked = _open_rows(name, rows)
    verdict = latest_viability(name)
    since = verdict["created_at"] if verdict else ""
    mine = [row for row in rows if row["profile"] == name]
    turns = sorted({row["notes_lines"] for row in mine if row["created_at"] > since})
    recent = [row for row in mine if row["notes_lines"] in turns[-QUIET_TURNS:]]
    quiet = len(turns) >= QUIET_TURNS and all(row["check"] for row in recent) and not any(
        row["check"]["verdict"] == "matched" for row in recent
    )
    viability = f"run `python -m core next --profile {name} --viability`; a not_yet verdict names the gaps to ask next"
    if values and not ranked and not stuck and "awaiting compile" not in values:
        lines.append(f"{name}: no open situation is left: {viability}.")
    elif len(turns) >= VIABILITY_TURNS:
        lines.append(f"{name}: {len(turns)} questions since the last viability verdict: {viability}.")
    elif quiet and settled >= len(ranked):
        lines.append(f"{name}: the last {QUIET_TURNS} questions settled nothing and most situations are settled: {viability}.")
    elif quiet:
        lines.append(
            f"{name}: the last {QUIET_TURNS} questions matched nothing. Change direction: ask about open situations "
            "no prediction has tried, a viability gap, or an unseeded category."
        )
    if ranked and all(rank == 2 for rank, _row, _tag in ranked):
        lines.append(
            f"{name}: every open situation is below grade 2. Ask for real episodes that would fill their empty "
            "directions; matches will not settle them until they are compiled at grade 2."
        )
    return lines


def _ask_card() -> dict[str, Any]:
    rows = predictions()
    gaps = []
    for name in list_profiles():
        verdict = current_viability(name)
        if verdict and verdict.get("readiness") and verdict["verdict"] == "not_yet":
            gaps.extend(f"- {name}: {gap}" for gap in verdict.get("gaps", []))
    advice = ["Ask only the blocking question below, then return to next."] if gaps else [
        line for name in list_profiles() for line in _advice(name, rows)
    ]
    prompt = _prompt(
        "interview.md",
        notes=paths.INTERVIEW_NOTES_SOURCE,
        progress=_shared_progress(),
        suggest="\n".join(f"- {line}" for line in advice) or "(none: keep asking)",
        open=_open_listing(rows),
        recent=_recent_listing(),
        suggestions=_suggestion_listing(rows),
        unseeded="\n".join(f"- {name}: {', '.join(_unseeded(name)) or '(none)'}" for name in list_profiles()),
        gaps="\n".join(gaps) or "(none)",
    )
    card = _card(
        "interview",
        "pose a hypothetical",
        "main agent",
        [] if gaps else ["python -m core next --predict <situation-root> [<situation-root> ...] --question \"<the question>\""],
        prompt,
        "record the answer with `python -m core interview add`, then run `python -m core next --wave`",
        "persona-interview",
    )
    card["profile"] = ""
    return card


def _predict_card(root: str, question: str = "") -> dict[str, Any]:
    states = {row["root"]: (row, value) for name in list_profiles() for row, value in _states(name)}
    if root not in states:
        raise ValueError(f"no current situation with root {root}")
    row, value = states[root]
    if value != "hypothetical":
        raise ValueError(f"situation {root} is {value}, not hypothetical")
    if _deferred(root, predictions()):
        raise ValueError("three misses across this situation; defer it and run `python -m core next`")
    name = row["profile"]
    evidence = {item["id"]: item for item in evidence_records()}
    expanded = {
        direction: [evidence[item] for item in row["compass"][direction]["evidence"] if item in evidence]
        for direction in DIRECTIONS
    }
    prompt = _prompt(
        "predict.md", profile=name, root=root, hypothetical=row["hypothetical"],
        question=question or row["hypothetical"],
        situation=json.dumps({**row, "compass": {d: {**row["compass"][d], "evidence": expanded[d]} for d in DIRECTIONS}}, indent=2),
        history="\n".join(_history(root)) or "(none)",
    )
    card = _card(
        "interview",
        "predict the person's answer",
        "subagent running situation-predict",
        ["python -m core prediction template", "python -m core prediction add <prediction.json>"],
        prompt,
        "pose the question to the person while every predictor runs in the background",
        "situation-predict",
    )
    card["key"] = f"predict:{row['id']}:{len((_note_lines() or (None, []))[1])}:{_digest(question or row['hypothetical'])}"
    card["profile"] = name
    return card


def _answer_entry(prediction: dict[str, Any]) -> tuple[int, int] | None:
    loaded = _note_lines()
    if loaded is None:
        return None
    used = {row["check"]["source"] for row in predictions() if row["check"] and row["situation"] == prediction["situation"]}
    notes = paths.INTERVIEW_NOTES_SOURCE
    entries = [
        entry for entry in _entry_ranges(loaded[1])
        if entry[0] > prediction.get("notes_lines", 0)
        and prediction["situation"] in loaded[1][entry[0] - 1]
        and f"{notes}:{entry[0]}-{entry[1]}" not in used
    ]
    return entries[-1] if entries else None


def _answered() -> dict[tuple[int, int], list[dict[str, Any]]]:
    found: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for prediction in predictions():
        if prediction["check"] is None:
            entry = _answer_entry(prediction)
            if entry is not None:
                found.setdefault(entry, []).append(prediction)
    return found


def _compare_card(entry: tuple[int, int], rows: list[dict[str, Any]]) -> dict[str, Any]:
    source = f"{paths.INTERVIEW_NOTES_SOURCE}:{entry[0]}-{entry[1]}"
    listing = "\n\n".join(
        f"### Prediction {row['id']} ({row['profile']}, situation {row['situation']})\n"
        f"Situation hypothetical: {row['hypothetical']}\n"
        f"Prediction (recorded before the answer):\n{row['prediction']}\n"
        f"Earlier checks for this situation:\n" + ("\n".join(_history(row["situation"])) or "(none)")
        for row in rows
    )
    prompt = _prompt("compare.md", answer=_entry_text(entry), predictions=listing)
    card = _card(
        "situations",
        "compare predictions with the answer",
        "subagent running situation-compass",
        [
            f"python -m core prediction check {row['id']} --source {source} --author <your author> --verdict <matched|missed|void> --learning \"<what the answer taught>\""
            for row in rows
        ],
        prompt,
        "run `python -m core next`",
        "situation-compass",
    )
    card["key"] = f"compare:{source}:{','.join(row['id'] for row in rows)}"
    card["profile"] = ""
    return card


def _seed_card(name: str, categories: list[str]) -> dict[str, Any]:
    material = seeds(name)
    prompt = _prompt(
        "seed.md", profile=name,
        seeds="\n\n".join(f"## {item}\n" + "\n".join(f"- {line}" for line in material[item]) for item in categories),
        situations=_by_profile(_situation_listing),
    )
    card = _card(
        "situations",
        "seed situations from questionnaire categories",
        "subagent running situation-compass",
        ["python -m core situation template", "python -m core situation add <record.json>"],
        prompt,
        "run `python -m core next`",
        "situation-compass",
    )
    card["key"] = f"seed:{name}:{','.join(categories)}"
    card["profile"] = name
    return card


def _seed_cards() -> list[dict[str, Any]]:
    return [_seed_card(name, unseeded) for name in list_profiles() if (unseeded := _unseeded(name))]


def _evidence_step(_name: str = "") -> dict[str, Any]:
    ranges = _uncovered_ranges()
    if ranges:
        return _evidence_card(ranges[-1])
    return next(iter(_seed_cards()), None) or _ask_card()


def _wave() -> list[dict[str, Any]]:
    """Every discovery card that can run now, in parallel, whichever profile it belongs to."""
    cards = [_evidence_card(entry) for entry in reversed(_uncovered_ranges())]
    answered = _answered()
    cards.extend(_compare_card(entry, rows) for entry, rows in answered.items())
    if cards:
        return cards
    rows = predictions()
    for name in list_profiles():
        evidence = [row for row in evidence_records() if _mine(row, name)]
        cards.extend(
            _compass_compile_card(name, row, evidence)
            for row, value in _states(name) if value == "awaiting compile"
        )
        cards.extend(_compass_compile_card(name, row, evidence) for row in _stuck_rows(name, rows))
    return cards + _seed_cards()


def _discovery_step() -> dict[str, Any] | None:
    return next(iter(_wave()), None)


def _evidence_listing(rows: list[dict[str, Any]]) -> str:
    return "\n".join(f"- {row['id']}: {row['claim']}" for row in rows) or "(none)"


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
        history="\n".join(_history(row["root"])) or "(none)",
        categories=", ".join(seeds(name)),
    )
    card = _card(
        "situations",
        "compile the compass",
        "subagent running situation-compass",
        [f"python -m core situation show {row['id']}", "python -m core situation add <compiled-record.json>"],
        prompt,
        "run `python -m core next`",
        "situation-compass",
    )
    card["key"] = f"compile:{row['id']}"
    card["profile"] = name
    return card


def _viability_card(name: str, evidence: list[dict[str, Any]]) -> dict[str, Any]:
    situations = [
        f"- {row['root']} [{value}] {row['summary']}: {row['translation']}"
        for row, value in _states(name) if value != "set aside"
    ]
    prompt = _prompt(
        "viability.md",
        profile=name,
        progress=_progress(name),
        situations="\n".join(situations),
        evidence=_evidence_listing(evidence[-12:]),
    )
    card = _card(
        "situations",
        "verify viability",
        "subagent running situation-compass",
        [
            f"python -m core situation list --profile {name} --json",
            f"python -m core prediction list --profile {name}",
            "python -m core viability template",
            "python -m core viability add <verdict.json>",
        ],
        prompt,
        "run `python -m core next`",
        "situation-compass",
    )
    card["key"] = f"readiness:{name}:{viability_fingerprint(name)}:{_digest(prompt)}"
    card["profile"] = name
    return card


def _review(stage: str, reason: str) -> dict[str, Any]:
    return _card(stage, "pause for human review", "main agent", [], reason, "stop and discuss the blocker with the person")


def _situation_step(name: str) -> dict[str, Any]:
    shared = _discovery_step()
    if shared is not None:
        return shared
    verdict = current_viability(name)
    if verdict is not None and verdict["verdict"] == "viable":
        card = _card(
            "situations",
            "situation gate",
            "main agent",
            [f"python -m core doctor --stage situations --profile {name}"],
            None,
            "run `python -m core next`",
        )
        card["profile"] = name
        return card
    rows = predictions(name)
    settled = any(value == "settled" for _, value in _states(name))
    previous = latest_viability(name)
    if blocked_reviews(name) >= 2:
        return _review("situations", f"{name}: two readiness checks blocked compilation. Review the gaps: {previous['gaps'] if previous else []}")
    if verdict and verdict.get("readiness"):
        if verdict.get("notes_lines") != len((_note_lines() or (None, []))[1]):
            return _review("situations", f"{name}: the latest answer did not change the evidence for the blocking question. Check its filing.")
        return _ask_card()
    turns = sorted({row["notes_lines"] for row in rows if row["check"]})
    quiet = len(turns) >= QUIET_TURNS and not any(
        row["check"] and row["check"]["verdict"] == "matched"
        for row in rows if row["notes_lines"] in turns[-QUIET_TURNS:]
    )
    if settled and (previous or len(turns) >= VIABILITY_TURNS or quiet or not _open_rows(name, rows)):
        return _viability_card(name, [item for item in evidence_records() if _mine(item, name)])
    if not settled and (not _open_rows(name, rows) or len(turns) >= 2 * VIABILITY_TURNS):
        return _review("situations", f"{name}: no settled example for replay. Review the prediction misses before continuing.")
    return _ask_card()


def _compile_prepare(name: str) -> dict[str, Any]:
    return _card(
        "compile",
        "prepare compile run",
        "main agent",
        [f"python -m core compile prepare --profile {name}"],
        None,
        "run `python -m core next`",
    )


def _compile_candidates(
    name: str, run: Path, complete: list[Path], unfinished: list[Path], target: Path | None = None,
) -> dict[str, Any]:
    if unfinished:
        return _card(
            "compile",
            "finish interrupted candidate",
            "subagent running persona-compile",
            [],
            _prompt(
                "drafter-finish.md",
                profile=name,
                draft_prompt=str(run / "draft-prompt.md"),
                candidate=str(unfinished[0]),
            ),
            "run `python -m core next`",
            "persona-compile",
        )
    prompt = _prompt(
        "drafter.md",
        profile=name,
        draft_prompt=str(run / "draft-prompt.md"),
        target=str(target or run / "candidate-<unique-label>.md"),
        remaining=str(max(0, MIN_CANDIDATES - len(complete))),
        labels=", ".join(candidate_label(path) for path in complete) or "none",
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


def _baseline_copy(name: str, target: Path) -> Path | None:
    """The tested copy of `target` when the active compile run repairs a blind run."""
    root = run_baseline(active_run(name))
    copy = root / target.relative_to(paths.REPO_ROOT) if root else None
    return copy if copy and copy.is_file() else None


def _baseline_note(name: str, target: Path) -> str:
    copy = _baseline_copy(name, target)
    if copy is None:
        return ""
    return (
        f"\n\nThis is a repair compile. `{copy}` is the blind-tested version of this file. Revise it rather than "
        "starting over: keep its wording, examples and boundaries wherever the updated profile and active "
        "corrections still support them, and change only what they require."
    )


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
                + _baseline_note(name, target)
                + RETURN_PATHS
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
        tested = run_baseline(active_run(name))
        tested_root = tested / root.relative_to(paths.REPO_ROOT) if tested else None
        if tested_root and tested_root.is_dir():
            method = (
                f"This is a repair compile. `{tested_root}` holds the blind-tested skills. Revise them rather than "
                "starting over: keep each tested skill's text wherever the updated profile and active corrections "
                "still support it, change only what they require, add a skill only for a behavior none covers, and "
                "remove a skill directory only when the profile no longer supports it."
            )
        else:
            method = (
                "Derive the skill set fresh from this profile: decide which skills it supports, write each one anew "
                "without reusing existing skill text, and remove every skill directory in that group that the "
                "profile no longer supports."
            )
        prompt = (
            template
            + f"\n\nRead `{human_profile}` and save each resulting SKILL.md under "
            + f"`{root}/<slug>/SKILL.md`. {method}"
            + RETURN_PATHS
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
        tested = run_baseline(active_run(name))
        tested_root = tested / root.relative_to(paths.REPO_ROOT) if tested else None
        prompt = (
            template
            + f"\n\nRead `{human_profile}` and save each tool skill at `{root}/<tool>/SKILL.md`. "
            + "Keep the tool set, since tools are fixed contracts. "
            + (
                f"This is a repair compile. `{tested_root}` holds the blind-tested tool skills. Revise each one "
                "rather than starting over, changing only what the updated profile and active corrections require."
                if tested_root and tested_root.is_dir()
                else "Rewrite each tool skill from this profile without reusing existing skill text."
            )
            + RETURN_PATHS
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


def _compile_profile_step(name: str) -> dict[str, Any] | None:
    run = active_run(name)
    if run is None or not run_after_verdict(name, run):
        return _compile_prepare(name)
    complete, unfinished = run_candidates(run)
    if len(complete) < MIN_CANDIDATES:
        return _compile_candidates(name, run, complete, unfinished)
    synthesis = run / "synthesis-prompt.md"
    if not synthesis.is_file():
        return _compile_synthesize(name, run)
    human_profile = get_profile(name).human_profile_path
    if _stale(human_profile, synthesis):
        return _compile_human_profile(name, synthesis)
    return None


def _compile_step(name: str) -> dict[str, Any]:
    profile_step = _compile_profile_step(name)
    if profile_step is not None:
        return profile_step
    human_profile = get_profile(name).human_profile_path
    for step in (_compile_alignment(name, human_profile),
                 _compile_profile_skills(name, human_profile),
                 _compile_tool_skills(name, human_profile),
                 _compile_spec(name)):
        if step:
            return step
    return _compile_stamps(name)


def _blind_cases_text(rows: list[dict[str, Any]]) -> str:
    return "\n".join(f"- {row['id']}: {row['hypothetical']}" for row in rows) or "(none)"


def _blind_subagent(step: str, prompt_name: str, commands: list[str], **values: str) -> dict[str, Any]:
    return _card(
        "validate", step, "subagent running blind-test", commands,
        _prompt(prompt_name, **values), "wait for it to return, then run `python -m core next`", "blind-test",
    )


def _blind_judge_text(rows: list[dict[str, Any]]) -> str:
    blocks = []
    for row in rows:
        first = blind.first_arm(row["id"])
        second = blind.ARMS[1 - blind.ARMS.index(first)]
        blocks.append(
            f"## Case {row['id']}\nHypothetical: {row['hypothetical']}\n\nPrediction 1: {row['predictions'][first]['prediction']}\n\n"
            f"Prediction 2: {row['predictions'][second]['prediction']}\n\nThe person's answer:\n{row['answer']}"
        )
    return "\n\n".join(blocks)


def _validate_replay_rows(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    if blind.replay_passed(rows):
        return rows, None
    replay_rows = [row for row in rows if row["origin"] == "replay"]
    if not replay_rows or any(not row["answer"] for row in replay_rows):
        return replay_rows, _review("validate", "Replay needs a settled example with a readable answer. Check the interview citations.")
    return replay_rows, None


def _validate_held_out_batch(name: str, rows: list[dict[str, Any]], replay: bool, held_out: list[dict[str, Any]], target: int) -> dict[str, Any] | None:
    if not replay or len(held_out) >= target:
        return None
    counts = {category: 0 for category in seeds(name)}
    for row in rows:
        for category in row.get("categories", []):
            counts[category] = counts.get(category, 0) + 1
    tied = bool(held_out) and len(held_out) >= blind.HELD_OUT
    return _blind_subagent(
        "write held-out hypotheticals", "blind-cases.md", ["python -m core blind case <case.json>"],
        profile=name, needed=str(target - len(held_out)), cases=_blind_cases_text(rows),
        boundaries="\n".join(f"- When: {rule['when']} / exception: {rule['unless']}" for rule in adjustments.active(name)),
        tie="The control tied. Test a distinctive tradeoff with two plausible choices." if tied else "",
        earlier=_blind_cases_text(blind.earlier_held_out(name)),
        categories="\n".join(f"- {category}: {count} case(s)" for category, count in counts.items()),
    )


def _prediction_arm(name: str, rows: list[dict[str, Any]], replay: bool, arm: str) -> dict[str, Any] | None:
    missing = [row for row in rows if arm not in row["predictions"]]
    if not missing:
        return None
    batch = "held-out" if replay else "replay"
    prompt_name = "blind-predict.md" if arm == "soul" else "blind-control.md"
    return _blind_subagent(
        f"{batch} {arm} predictions", prompt_name, ["python -m core blind predict <prediction.json>"],
        profile=name, cases=_blind_cases_text(missing), arm=arm,
        artifacts="\n".join(f"- {path}" for path in blind.artifacts(name)),
    )


def _validate_prediction_batch(name: str, rows: list[dict[str, Any]], replay: bool, held_out: list[dict[str, Any]]) -> dict[str, Any] | None:
    for arm in blind.ARMS:
        prediction = _prediction_arm(name, rows, replay, arm)
        if prediction:
            return prediction
    unanswered = [row for row in held_out if row["answer"] is None]
    if unanswered:
        prompt = _prompt("blind-ask.md", profile=name, cases=_blind_cases_text(unanswered), notes=str(blind.notes_path(name)))
        return _card("validate", "pose held-out hypotheticals", "main agent", [], prompt, "run `python -m core next`")
    unjudged = [row for row in rows if row["judgment"] is None]
    if unjudged:
        return _blind_subagent(
            "judge blind predictions", "blind-judge.md", ["python -m core blind judge <judgment.json>"],
            profile=name, cases=_blind_judge_text(unjudged),
        )
    return None


def _validate_gap_card(name: str, result: dict[str, Any], decision: dict[str, Any]) -> dict[str, Any]:
    notes = _note_lines() or (None, [])
    if any(line.startswith("## ") and result["run"] in line for line in notes[1]):
        return _review("validate", "The targeted answer was already recorded. Review its evidence links before asking again.")
    card = _card(
        "interview", "resolve one validation gap", "main agent", [],
        f"{decision['reason']}\nUse the existing held-out answer if sufficient, otherwise ask only the missing question. "
        f"Record verbatim via `python -m core interview add --title \"Validation gap {result['run']}\" "
        "--question \"<question>\" --answer - --reading \"<reading>\"`. File the answer before recompiling.",
        "run `python -m core next`",
    )
    card["answer_title"] = f"Validation gap {result['run']}"
    return card


def _validate_diagnosis_step(name: str, result: dict[str, Any]) -> dict[str, Any]:
    if result["passed"]:
        return _card("validate", "blind test gate", "main agent", [f"python -m core doctor --stage validate --profile {name}"], None, "run `python -m core next`")
    if not result["misses"]:
        return _review("validate", "Control still tied after extra cases. Review whether the test distinguishes these outputs.")
    if blind.failure_count(name) >= blind.MAX_FAILURES:
        return _review(
            "validate",
            f"{name}: three failed runs. Inspect `python -m core blind show --profile {name}` with the person; "
            f"only on their decision record `python -m core blind resume --profile {name} --reason \"<their decision>\" "
            "--author <who decided>` to diagnose and retry.",
        )
    decision = blind.diagnosis(result["run"])
    regression = _regression_note(result)
    if decision is None:
        misses = "\n".join(
            f"- {row['id']} ({row['origin']}{', regressed' if row['regressed'] else ''}): {row['hypothetical']}\n  {row['judgment']['reason']}"
            for row in result["misses"]
        )
        return _blind_subagent(
            "diagnose prediction misses", "blind-misses.md", ["python -m core blind diagnose <diagnosis.json>"],
            profile=name, run=result["run"], misses=misses + regression,
        )
    if decision["action"] == "review":
        return _review("validate", decision["reason"])
    if decision["action"] == "interview":
        return _validate_gap_card(name, result, decision)
    run = active_run(name)
    if run and (run / "repair-run").is_file() and (run / "repair-run").read_text(encoding="utf-8").strip() == result["run"]:
        return _review("validate", "Recompilation reproduced the same tested outputs. Review the missing rule before retrying.")
    if not adjustments.covered(name, result["run"]):
        return _blind_subagent(
            "generalize missed decisions", "adjustment.md", ["python -m core adjustment add <batch.json>"],
            profile=name, run=result["run"], diagnosis=decision["reason"] + regression,
            cases=", ".join(row["id"] for row in blind.cases(name) if (row["judgment"] or {}).get("soul") == "missed"),
        )
    return _compile_prepare(name)


def _regression_note(result: dict[str, Any]) -> str:
    if not result["regressions"]:
        return ""
    earlier = next((row for row in blind.records() if row["type"] == "run" and row["id"] == result["previous_run"]), None)
    snapshot = blind.snapshot_dir(earlier["outputs"]) if earlier else None
    where = f" Its tested artifacts are under `{snapshot}`." if snapshot and snapshot.is_dir() else ""
    return (
        f"\n\nRegressed misses matched in the previous judged run {result['previous_run']}, so the earlier "
        f"artifacts expressed a decision this recompile lost.{where} Compare the two versions and name what was "
        "dropped or overridden before proposing a new rule."
    )


def _validate_step(name: str) -> dict[str, Any]:
    if _invalid_skills():
        return _skill_step(name)
    problem = adjustment_review.blocker(name)
    if problem:
        if adjustment_review.latest(name):
            return _review("validate", problem)
        return _blind_subagent(
            "verify adjustment coverage", "adjustment-review.md", ["python -m core adjustment review <review.json>"],
            profile=name, snapshot=adjustment_review.snapshot(name), rules=adjustments.render(name),
            targets=json.dumps(adjustment_review.targets(name), indent=2),
        )
    if blind.current_run(name) is None:
        try:
            blind.replay_cases(name)
        except ValueError as error:
            return _review("validate", f"Check replay citations before starting: {error}")
        return _card("validate", "start replay", "main agent", [f"python -m core blind start --profile {name}"], None, "run `python -m core next`")
    rows = blind.cases(name)
    replay = blind.replay_passed(rows)
    rows, replay_step = _validate_replay_rows(rows)
    if replay_step is not None:
        return replay_step
    held_out = [row for row in rows if row["origin"] == "held-out"]
    target = blind.held_out_target(rows)
    held_out_step = _validate_held_out_batch(name, rows, replay, held_out, target)
    if held_out_step is not None:
        return held_out_step
    prediction_step = _validate_prediction_batch(name, rows, replay, held_out)
    if prediction_step is not None:
        return prediction_step
    return _validate_diagnosis_step(name, blind.results(name))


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
    "validate": _validate_step,
    "skills": _skill_step,
    "complete": _complete_step,
}


def _compile_profile_in_progress() -> str | None:
    for name in list_profiles():
        profile = get_profile(name)
        run = active_run(name)
        if run is None or not run_after_verdict(name, run) or len(run_candidates(run)[0]) < MIN_CANDIDATES:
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


def _unhealthy_profile(stage: str) -> str | None:
    for name in list_profiles():
        rows = stage_results(name)
        if not next(row["healthy"] for row in rows if row["stage"] == stage):
            return name
    return None


def _profile_for_stage(stage: str, requested: str | None) -> str:
    if requested:
        return requested
    if stage == "validate":
        for name in list_profiles():
            if not blind.replay_passed(blind.cases(name)):
                return name
    if stage in {"evidence", "situations", "validate"}:
        selected = _unhealthy_profile(stage)
        if selected:
            return selected
    if stage == "compile":
        selected = _compile_profile_in_progress()
        if selected:
            return selected
        for name in list_profiles():
            if _compile_profile_skills(name, get_profile(name).human_profile_path):
                return name
        return _compile_tool_profile() or max(list_profiles(), key=lambda p: get_profile(p).human_profile_path.stat().st_mtime)
    return list_profiles()[0]


def _finish(card: dict[str, Any], name: str, scoped: bool) -> dict[str, Any]:
    if card["skill"] == "persona-compile" and card["stage"] == "compile":
        shared = card["step"] in {"create SOUL", "create interaction posture", "fill and build alignment specification"}
        if shared:
            rules = "\n".join(filter(None, (adjustments.render(p, adjustments.SHARED_TARGETS) for p in list_profiles())))
        else:
            rules = adjustments.render(name)
        if rules:
            card["prompt"] += (
                "\n\nThese corrections bind every compiled artifact, not only their named targets. State each rule "
                "with its when and unless in its named target. Wherever this artifact covers the same behavior, follow "
                "the rule and keep its limits: never turn a conditional rule into a blanket default or contradict it. "
                "Do not copy IDs.\n" + rules
            )
    if card["profile"] is None:
        card["profile"] = name
    if scoped and card["profile"]:
        card["then"] = card["then"].replace("python -m core next", f"python -m core next --profile {card['profile']}")
    return _issue(card)


def next_cards(
    profile_name: str | None = None, requested_stage: str | None = None,
    predict: list[str] | None = None, viability: bool = False,
    wave: bool = False, question: str = "",
) -> list[dict[str, Any]]:
    if question and not predict:
        raise ValueError("--question requires --predict")
    if predict and (wave or viability):
        raise ValueError("--predict cannot be combined with --wave or --viability")
    if wave and viability:
        raise ValueError("--wave cannot be combined with --viability")
    if predict and len(set(predict)) != len(predict):
        raise ValueError("duplicate situation root in --predict")
    rows = stage_results(profile_name)
    current = next((row["stage"] for row in rows if not row["healthy"]), "complete")
    stage = requested_stage or current
    name = _profile_for_stage(stage, profile_name)
    if predict:
        cards = [_predict_card(root, question) for root in predict]
    elif wave and current in {"interview", "evidence", "situations"}:
        cards = _wave() or [STAGE_STEPS[current](name)]
    elif viability:
        cards = [_viability_card(name, [row for row in evidence_records() if _mine(row, name)])]
    elif requested_stage == "interview":
        cards = [STAGE_STEPS[current](name)]
    else:
        cards = [STAGE_STEPS[stage](name)]
    return [_finish(card, name, bool(profile_name)) for card in cards]


def next_step(
    profile_name: str | None = None, requested_stage: str | None = None,
    predict: str | None = None, viability: bool = False,
) -> dict[str, Any]:
    return next_cards(profile_name, requested_stage, [predict] if predict else None, viability)[0]


def add_parser(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("next", help="Print the next workflow step card.")
    parser.add_argument("--profile", choices=list_profiles())
    parser.add_argument("--stage", choices=(*STAGES, "complete"))
    parser.add_argument("--predict", nargs="+", metavar="SITUATION_ROOT", help="Print one predictor card per situation the posed question tests.")
    parser.add_argument("--question", default="", help="The question actually posed, when it tests several situations at once.")
    parser.add_argument("--wave", action="store_true", help="Print parallel discovery work or the next gated step.")
    parser.add_argument("--viability", action="store_true", help="Print the viability verifier card.")
    parser.add_argument("--json", action="store_true")


def _print_card(card: dict[str, Any]) -> None:
    print(f"# Next: {card['stage']} - {card['step']}")
    print(f"Who: {card['who']}")
    if card["profile"]:
        print(f"Profile: {card['profile']}")
    if card["skill"]:
        print(f"Skill: {card['skill']}")
    if card["card"]:
        if card["claimed_at"]:
            age = claim_age(card["claimed_at"])
            if age is None:
                print(f"Card: {card['card']} (claimed {card['claimed_at']}; its subagent is running. Dispatch it again only if that subagent returned without finishing)")
            elif not stale_claim(card["claimed_at"]):
                print(f"Card: {card['card']} (claimed {age} min ago; its subagent is running. Dispatch it again only if that subagent returned without finishing)")
            else:
                print(f"Card: {card['card']} (claimed {age} min ago with no result after {CLAIM_STALE_MINUTES} min; its subagent most likely stopped, for example at a usage limit, so dispatch it again)")
                print(f"Dispatch: run the {card['skill'] or 'named'} skill with this prompt and nothing else: \"Run `python -m core card {card['card']}` and follow it. Return only the one line it asks for.\"")
        else:
            print(f"Card: {card['card']}")
            print(f"Dispatch: run the {card['skill'] or 'named'} skill with this prompt and nothing else: \"Run `python -m core card {card['card']}` and follow it. Return only the one line it asks for.\"")
        print("Then: " + card["then"])
        return
    if card["commands"]:
        print("Do:")
    for index, command in enumerate(card["commands"], 1):
        print(f"{index}. Run `{command}`")
    if card["prompt"]:
        print("Prompt:")
        print(card["prompt"])
    print("Then: " + card["then"])


def handle_next(args: argparse.Namespace) -> int:
    many = bool(args.wave or (args.predict and len(args.predict) > 1))
    try:
        cards = next_cards(args.profile, args.stage, args.predict, args.viability, args.wave, args.question)
    except ValueError as error:
        raise SystemExit(f"next: {error}") from error
    if args.json:
        print(json.dumps(cards if many else cards[0], indent=2))
        return 0
    if many:
        running = sum(bool(card["claimed_at"]) and not stale_claim(card["claimed_at"]) for card in cards)
        print(f"# {len(cards)} cards, {running} already running. Dispatch every other subagent card at once in the background with its Dispatch line; the main agent card is yours.\n")
    for index, card in enumerate(cards):
        if index:
            print("\n---\n")
        _print_card(card)
    return 0
