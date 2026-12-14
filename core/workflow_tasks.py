"""Structured work for the harness workflow driver."""

from __future__ import annotations

from typing import Any

from core import adjustment_review, blind, work_cards
from core.compile import prepare, synthesize
from core.config import get_profile, list_profiles
from core.doctor import _invalid_skills, stamp_files

DISCOVERY = {"interview", "evidence", "situations"}


def _worker(card: dict[str, Any], profile: str) -> dict[str, Any]:
    issued = work_cards.issue(card, profile)
    return {
        "id": issued["card"], "skill": issued["skill"], "profile": issued["profile"],
        "label": issued["step"], "running": bool(issued["claimed_at"]) and not issued["claim_stale"],
    }


def _discovery(stage: str) -> list[tuple[str, dict[str, Any]]]:
    name = work_cards.profile_for_stage(stage)
    wave = work_cards.discovery_cards()
    if wave:
        return [(card["profile"] or name, card) for card in wave]
    if stage != "situations":
        return [(name, work_cards.interview_question())]
    for profile in list_profiles():
        if blocker := work_cards.readiness_blocker(profile):
            return [(profile, blocker)]
    readiness = [(profile, card) for profile in list_profiles() if (card := work_cards.readiness_card(profile))]
    return readiness or [(name, work_cards.interview_question())]


def _compile_batch() -> list[tuple[str, dict[str, Any]]]:
    pending = [(name, card) for name in list_profiles() for card in work_cards.compile_profile_cards(name)]
    if pending:
        return pending
    profiles = {name: get_profile(name).human_profile_path for name in list_profiles()}
    newest = max(profiles, key=lambda name: profiles[name].stat().st_mtime)
    alignment = work_cards.compile_alignment(newest, profiles[newest])
    if alignment:
        return [(newest, alignment)]
    skills = [(name, card) for name, path in profiles.items()
              for card in (work_cards.compile_profile_skills(name, path), work_cards.compile_tool_skills(name, path))
              if card]
    if skills:
        return skills
    final = work_cards.compile_spec(newest) or work_cards.compile_stamp()
    return [(newest, final)] if final else []


def _step_cards(stage: str) -> list[tuple[str, dict[str, Any]]]:
    if stage in DISCOVERY:
        return _discovery(stage)
    if stage == "compile":
        return _compile_batch()
    if stage == "validate" and not _invalid_skills():
        return [(name, card) for name in list_profiles()
                if not blind.results(name)["passed"] or adjustment_review.blocker(name)
                for card in work_cards.validation_cards(name)]
    name = work_cards.profile_for_stage(stage)
    card = work_cards.skill_card(name)
    return [(name, card)] if card else []


def work(stage: str) -> dict[str, Any]:
    workers = {}
    questions = []
    actions = []
    main = None
    steps = [] if stage == "complete" else _step_cards(stage)
    for profile, card in steps:
        kind = card["kind"]
        if kind == "worker":
            task = _worker(card, profile)
            workers[task["id"]] = task
        elif kind == "action":
            action = card["action"]
            if action not in actions:
                actions.append(action)
        elif kind == "held_out":
            questions.extend(card["questions"])
        elif main is None or kind == "review":
            main = card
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
