"""Apply frontier updates to a list of research questions."""

from __future__ import annotations

import copy
from datetime import date
from typing import Any


FIELDS = (
    "id",
    "question",
    "date",
    "evidence",
    "rejected",
    "uncertainty",
    "next_action",
    "stop_rule",
    "status",
)
STRING_FIELDS = ("id", "question", "date", "uncertainty", "next_action", "stop_rule")
LIST_FIELDS = ("evidence", "rejected")
STATUSES = ("open", "resolved")


def validate_entry(entry: Any, label: str) -> None:
    if not isinstance(entry, dict):
        raise ValueError(f"{label} must be an object")
    for key in FIELDS:
        if key not in entry:
            raise ValueError(f"{label} is missing {key}")
    for key in STRING_FIELDS:
        value = entry[key]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{label} {key} must be a non-empty string")
    for key in LIST_FIELDS:
        value = entry[key]
        if not isinstance(value, list):
            raise ValueError(f"{label} {key} must be a list")
        if not all(isinstance(item, str) and item.strip() for item in value):
            raise ValueError(f"{label} {key} must contain non-empty strings")
    if date.fromisoformat(entry["date"]).isoformat() != entry["date"]:
        raise ValueError("use YYYY-MM-DD dates")
    if not entry["evidence"]:
        raise ValueError("supply evidence for the question or update")
    if not isinstance(entry.get("history", []), list):
        raise ValueError("history must be a list")
    if entry["status"] not in STATUSES:
        raise ValueError(f"{label} status must be one of {', '.join(STATUSES)}")


def merge_unique(prior: list[str], new: list[str]) -> list[str]:
    return list(dict.fromkeys(prior + new))


def apply_update(current: dict[str, Any], update: dict[str, Any]) -> dict[str, Any]:
    if update["question"] != current["question"] or update["date"] < current["date"]:
        raise ValueError(f"question {current['id']!r} conflicts with existing question or date")
    if current["status"] == "resolved" and update["status"] == "open":
        raise ValueError(f"question {current['id']!r} is resolved and cannot reopen")
    merged = copy.deepcopy(current)
    merged.update(copy.deepcopy(update))
    merged["evidence"] = merge_unique(current["evidence"], update["evidence"])
    merged["rejected"] = merge_unique(current["rejected"], update["rejected"])
    if merged.get("history", []) != current.get("history", []):
        raise ValueError("updates cannot replace prior history")
    if merged != current:
        previous = {key: copy.deepcopy(value) for key, value in current.items() if key != "history"}
        merged.setdefault("history", []).append(previous)
    return merged


def update(document: dict[str, Any]) -> dict[str, Any]:
    """Return questions with new and updated entries applied; input is unchanged."""
    if not isinstance(document, dict):
        raise ValueError("document must be an object")
    if "questions" not in document or "updates" not in document:
        raise ValueError("document needs questions and updates")
    if not isinstance(document["questions"], list) or not isinstance(document["updates"], list):
        raise ValueError("document questions and updates must be lists")

    questions: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    for index, raw in enumerate(document["questions"], 1):
        validate_entry(raw, f"question {index}")
        if raw["id"] in by_id:
            raise ValueError(f"duplicate question id: {raw['id']}")
        entry = copy.deepcopy(raw)
        entry["evidence"] = merge_unique([], entry["evidence"])
        entry["rejected"] = merge_unique([], entry["rejected"])
        by_id[entry["id"]] = entry
        questions.append(entry)

    pending: list[dict[str, Any]] = []
    seen_updates: set[str] = set()
    for index, raw in enumerate(document["updates"], 1):
        validate_entry(raw, f"update {index}")
        if raw["id"] in seen_updates:
            raise ValueError(f"duplicate update id: {raw['id']}")
        seen_updates.add(raw["id"])
        pending.append(copy.deepcopy(raw))

    positions = {question["id"]: index for index, question in enumerate(questions)}
    for entry in pending:
        identifier = entry["id"]
        if identifier in by_id:
            current = by_id[identifier]
            merged = apply_update(current, entry)
            questions[positions[identifier]] = merged
            by_id[identifier] = merged
        else:
            entry["evidence"] = merge_unique([], entry["evidence"])
            entry["rejected"] = merge_unique([], entry["rejected"])
            positions[identifier] = len(questions)
            questions.append(entry)
            by_id[identifier] = entry

    return {"questions": questions}
