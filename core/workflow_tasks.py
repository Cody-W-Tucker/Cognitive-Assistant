"""Structured work for the harness workflow driver."""

from __future__ import annotations

from typing import Any

from core import blind, next_step
from core.compile import prepare, synthesize
from core.compile_runs import MIN_CANDIDATES, active_run, candidates
from core.config import get_profile, list_profiles
from core.doctor import stamp_files

DISCOVERY = {"interview", "evidence", "situations"}
MAIN_ACTIONS = {
    "prepare compile run": "prepare",
    "prepare synthesis prompt": "synthesize",
    "stamp alignment artifacts": "stamp",
    "start replay": "start_replay",
}


def worker(card: dict[str, Any], profile: str) -> dict[str, Any]:
    issued = next_step._finish(card, profile, False)
    return {
        "id": issued["card"], "skill": issued["skill"], "profile": issued["profile"],
        "label": issued["step"], "running": bool(issued["claimed_at"]) and not issued["claim_stale"],
    }


def _discovery(stage: str) -> list[tuple[str, dict[str, Any]]]:
    name = next_step._profile_for_stage(stage, None)
    wave = next_step._wave()
    if wave:
        return [(card["profile"] or name, card) for card in wave]
    if stage != "situations":
        return [(name, next_step.STAGE_STEPS[stage](name))]
    for profile in list_profiles():
        step = next_step._situation_step(profile)
        if step["step"] == "pause for human review":
            return [(profile, step)]
    readiness = []
    for profile in list_profiles():
        if next_step.current_viability(profile) is not None:
            continue
        states = [state for _, state in next_step._states(profile)]
        if "settled" in states and "awaiting compile" not in states:
            evidence = [row for row in next_step.evidence_records() if next_step._mine(row, profile)]
            readiness.append((profile, next_step._viability_card(profile, evidence)))
    return readiness or [(name, next_step._ask_card())]


def _compile_jobs(name: str) -> list[dict[str, Any]]:
    step = next_step._compile_profile_step(name)
    if step is None:
        return []
    if step["step"] not in {"draft candidate profiles", "finish interrupted candidate"}:
        return [step]
    run = active_run(name)
    if run is None:
        return [step]
    complete, unfinished = candidates(run)
    slots = [run / f"candidate-workflow-{slot}.md" for slot in range(1, MIN_CANDIDATES + 1)]
    if any(path not in slots for path in unfinished):
        return [step]
    batch = []
    for path in [slot for slot in slots if slot not in complete][:MIN_CANDIDATES - len(complete)]:
        card = next_step._compile_candidates(name, run, complete, [path] if path in unfinished else [], path)
        card["key"] = f"draft:{name}:{run.name}:{path.name}"
        batch.append(card)
    return batch


def _validation_jobs(name: str) -> list[dict[str, Any]]:
    step = next_step._validate_step(name)
    if step["step"] not in {"replay soul predictions", "held-out soul predictions"}:
        return [step]
    replay_passed = step["step"].startswith("held-out")
    rows = [row for row in blind.cases(name) if replay_passed or row["origin"] == "replay"]
    control = next_step._prediction_arm(name, rows, replay_passed, "control")
    return [step, control] if control else [step]


def _compile_batch() -> list[tuple[str, dict[str, Any]]]:
    pending = [(name, card) for name in list_profiles() for card in _compile_jobs(name)]
    if pending:
        return pending
    profiles = {name: get_profile(name).human_profile_path for name in list_profiles()}
    newest = max(profiles, key=lambda name: profiles[name].stat().st_mtime)
    alignment = next_step._compile_alignment(newest, profiles[newest])
    if alignment:
        return [(newest, alignment)]
    skills = [(name, card) for name, path in profiles.items()
              for card in (next_step._compile_profile_skills(name, path), next_step._compile_tool_skills(name, path))
              if card]
    if skills:
        return skills
    return [(newest, next_step._compile_spec(newest) or next_step._compile_stamps(newest))]


def _step_cards(stage: str) -> list[tuple[str, dict[str, Any]]]:
    if stage in DISCOVERY:
        return _discovery(stage)
    if stage == "compile":
        return _compile_batch()
    if stage == "validate" and not next_step._invalid_skills():
        return [(name, card) for name in list_profiles()
                if not blind.results(name)["passed"] or next_step.adjustment_review.blocker(name)
                for card in _validation_jobs(name)]
    name = next_step._profile_for_stage(stage, None)
    return [(name, next_step.STAGE_STEPS[stage](name))]


def work(stage: str) -> dict[str, Any]:
    workers = {}
    questions = []
    actions = []
    main = None
    steps = [] if stage == "complete" else _step_cards(stage)
    for profile, card in steps:
        label = card["step"]
        if card["who"].startswith("subagent"):
            task = worker(card, profile)
            workers[task["id"]] = task
        elif label in MAIN_ACTIONS:
            action = {"kind": MAIN_ACTIONS[label], "profile": profile if label != "stamp alignment artifacts" else None}
            if action not in actions:
                actions.append(action)
        elif label == "pose held-out hypotheticals":
            questions.extend(
                {"id": row["id"], "question": row["hypothetical"], "profile": profile}
                for row in blind.cases(profile)
                if row["origin"] == "held-out" and row["answer"] is None and set(row["predictions"]) == set(blind.ARMS)
            )
        elif label in {"pose a hypothetical", "pause for human review", "resolve one validation gap"}:
            candidate = {"kind": label, "context": card["prompt"], "title": card.get("answer_title")}
            if main is None or label == "pause for human review":
                main = candidate
    return {"workers": list(workers.values()), "actions": actions, "held_out": questions, "main": main}


def perform(action: dict[str, Any]) -> None:
    kind = action["kind"]
    profile = action["profile"]
    if kind == "prepare":
        prepare(profile)
    elif kind == "synthesize":
        synthesize(profile)
    elif kind == "stamp":
        stamp_files()
    elif kind == "start_replay":
        blind.start(profile)
    else:
        raise ValueError(f"unknown workflow action: {kind}")
