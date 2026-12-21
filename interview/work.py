"""Deferred work, worker cards, and immutable artifacts with provenance."""

from __future__ import annotations

import hashlib
from typing import Any

from interview.store import (
    ToolError,
    get_record,
    new_id,
    optional_nonempty,
    require_nonempty,
    require_object,
    snapshot,
    sorted_records,
    utc_now,
)
from interview.validation import tool_definition

_STRING = {"type": "string", "minLength": 1}
_STATUSES = ["open", "claimed", "completed"]
_DEFER_STATUSES = ["open", "resolved"]

TOOLS = {
    "defer_add": tool_definition(
        "Record deferred work with a reason and an optional resume condition.",
        {"interview_id": _STRING, "description": _STRING, "reason": _STRING, "resume_when": _STRING},
        ["interview_id", "description", "reason"],
    ),
    "defer_resolve": tool_definition(
        "Resolve open deferred work with a non-empty resolution.",
        {"deferral_id": _STRING, "resolution": _STRING},
        ["deferral_id", "resolution"],
    ),
    "defer_list": tool_definition(
        "List deferred work, optionally filtered by interview or status.",
        {"interview_id": _STRING, "status": {"type": "string", "enum": _DEFER_STATUSES}},
        [],
    ),
    "card_issue": tool_definition(
        "Issue a worker card for an interview.",
        {
            "interview_id": _STRING,
            "role": _STRING,
            "title": _STRING,
            "instructions": _STRING,
            "metadata": {"type": "object"},
        },
        ["interview_id", "role", "title", "instructions"],
    ),
    "card_claim": tool_definition(
        "Claim an open worker card for a named worker; claiming an already claimed card fails.",
        {"card_id": _STRING, "worker": _STRING},
        ["card_id", "worker"],
    ),
    "card_complete": tool_definition(
        "Complete a card claimed by the same worker and store its JSON result.",
        {"card_id": _STRING, "worker": _STRING, "result": {}},
        ["card_id", "worker", "result"],
    ),
    "card_release": tool_definition(
        "Release a card claimed by the same worker back to open.",
        {"card_id": _STRING, "worker": _STRING},
        ["card_id", "worker"],
    ),
    "card_list": tool_definition(
        "List worker cards, optionally filtered by interview or status.",
        {"interview_id": _STRING, "status": {"type": "string", "enum": _STATUSES}},
        [],
    ),
    "artifact_add": tool_definition(
        "Add an immutable artifact with producer provenance, optional source card and evidence, "
        "and optional supersedes revision. Reusing a current name requires supersedes.",
        {
            "interview_id": _STRING,
            "name": _STRING,
            "content": _STRING,
            "media_type": _STRING,
            "producer": _STRING,
            "source_card_id": _STRING,
            "evidence_ids": {"type": "array", "items": _STRING},
            "supersedes": _STRING,
        },
        ["interview_id", "name", "content", "producer"],
    ),
    "artifact_get": tool_definition(
        "Return one artifact by id.",
        {"artifact_id": _STRING},
        ["artifact_id"],
    ),
    "artifact_list": tool_definition(
        "List artifacts, optionally filtered by interview, name, or current revisions only.",
        {
            "interview_id": _STRING,
            "name": _STRING,
            "current_only": {"type": "boolean"},
        },
        [],
    ),
}


def _list_filter(
    rows: list[dict[str, Any]], args: dict[str, Any], keys: tuple[str, ...]
) -> list[dict[str, Any]]:
    selected = [
        snapshot(row) for row in rows
        if all(args.get(key) is None or row.get(key) == args[key] for key in keys)
    ]
    return sorted_records(selected)


def handle_defer_add(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    interview = get_record(state, "interviews", args["interview_id"], "interview")
    description = require_nonempty(args["description"], "description")
    reason = require_nonempty(args["reason"], "reason")
    resume_when = optional_nonempty(args.get("resume_when"), "resume_when")
    deferral_id = new_id(state, "def", "deferrals")
    record = {
        "id": deferral_id,
        "interview_id": interview["id"],
        "description": description,
        "reason": reason,
        "resume_when": resume_when,
        "status": "open",
        "created_at": utc_now(),
        "resolved_at": None,
        "resolution": None,
    }
    state["deferrals"][deferral_id] = record
    return snapshot(record)


def handle_defer_resolve(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    record = get_record(state, "deferrals", args["deferral_id"], "deferral")
    if record["status"] != "open":
        raise ToolError(f"deferral is not open: {record['id']}")
    resolution = require_nonempty(args["resolution"], "resolution")
    record["status"] = "resolved"
    record["resolved_at"] = utc_now()
    record["resolution"] = resolution
    return snapshot(record)


def handle_defer_list(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    rows = list(state["deferrals"].values())
    return {"items": _list_filter(rows, args, ("interview_id", "status"))}


def handle_card_issue(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    interview = get_record(state, "interviews", args["interview_id"], "interview")
    role = require_nonempty(args["role"], "role")
    title = require_nonempty(args["title"], "title")
    instructions = require_nonempty(args["instructions"], "instructions")
    metadata = require_object(args.get("metadata", {}), "metadata")
    card_id = new_id(state, "card", "cards")
    record = {
        "id": card_id,
        "interview_id": interview["id"],
        "role": role,
        "title": title,
        "instructions": instructions,
        "metadata": snapshot(metadata),
        "status": "open",
        "issued_at": utc_now(),
        "claimed_by": None,
        "claimed_at": None,
        "completed_by": None,
        "completed_at": None,
        "result": None,
    }
    state["cards"][card_id] = record
    return snapshot(record)


def handle_card_claim(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    card = get_record(state, "cards", args["card_id"], "card")
    worker = require_nonempty(args["worker"], "worker")
    if card["status"] != "open":
        raise ToolError(f"card is not open: {card['status']}")
    card["status"] = "claimed"
    card["claimed_by"] = worker
    card["claimed_at"] = utc_now()
    return snapshot(card)


def _require_result(value: Any) -> Any:
    if value is None:
        raise ToolError("result must not be null")
    if isinstance(value, str) and not value.strip():
        raise ToolError("result must not be an empty string")
    return value


def handle_card_complete(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    card = get_record(state, "cards", args["card_id"], "card")
    worker = require_nonempty(args["worker"], "worker")
    if card["status"] != "claimed":
        raise ToolError(f"card is not claimed: {card['status']}")
    if card["claimed_by"] != worker:
        raise ToolError("card is claimed by a different worker")
    result = _require_result(args["result"])
    card["status"] = "completed"
    card["completed_by"] = worker
    card["completed_at"] = utc_now()
    card["result"] = snapshot(result)
    return snapshot(card)


def handle_card_release(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    card = get_record(state, "cards", args["card_id"], "card")
    worker = require_nonempty(args["worker"], "worker")
    if card["status"] != "claimed":
        raise ToolError(f"card is not claimed: {card['status']}")
    if card["claimed_by"] != worker:
        raise ToolError("card is claimed by a different worker")
    card["status"] = "open"
    card["claimed_by"] = None
    card["claimed_at"] = None
    return snapshot(card)


def handle_card_list(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    rows = list(state["cards"].values())
    return {"items": _list_filter(rows, args, ("interview_id", "status"))}


def _superseded_ids(state: dict[str, Any]) -> set[str]:
    return {row["supersedes"] for row in state["artifacts"].values() if row.get("supersedes")}


def _evidence_ids(state: dict[str, Any], interview_id: str, value: Any) -> list[str]:
    if not isinstance(value, list):
        raise ToolError("evidence_ids must be an array")
    if len(set(value)) != len(value):
        raise ToolError("evidence_ids must be unique")
    for evidence_id in value:
        evidence = get_record(state, "evidence", evidence_id, "evidence")
        if evidence["interview_id"] != interview_id:
            raise ToolError(f"evidence does not belong to interview: {evidence_id}")
    return list(value)


def _source_card(state: dict[str, Any], interview_id: str, value: Any) -> str | None:
    if value is None:
        return None
    card = get_record(state, "cards", value, "card")
    if card["interview_id"] != interview_id:
        raise ToolError("source card does not belong to interview")
    return value


def _check_revision(
    state: dict[str, Any], interview_id: str, name: str, supersedes: Any
) -> str | None:
    if supersedes is None:
        for row in state["artifacts"].values():
            if row["interview_id"] == interview_id and row["name"] == name and row["id"] not in _superseded_ids(state):
                raise ToolError(f"artifact already exists for name {name}; pass supersedes to revise it")
        return None
    previous = get_record(state, "artifacts", supersedes, "artifact")
    if previous["interview_id"] != interview_id:
        raise ToolError("supersedes artifact does not belong to interview")
    if previous["name"] != name:
        raise ToolError("supersedes must reference an artifact with the same name")
    if supersedes in _superseded_ids(state):
        raise ToolError(f"artifact is already superseded: {supersedes}")
    return supersedes


def handle_artifact_add(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    interview = get_record(state, "interviews", args["interview_id"], "interview")
    name = require_nonempty(args["name"], "name")
    content = require_nonempty(args["content"], "content")
    media_type = args.get("media_type", "text/plain")
    media_type = require_nonempty(media_type, "media_type")
    producer = require_nonempty(args["producer"], "producer")
    supersedes = args.get("supersedes")
    supersedes = _check_revision(state, interview["id"], name, supersedes)
    source_card_id = _source_card(state, interview["id"], args.get("source_card_id"))
    evidence_ids = _evidence_ids(state, interview["id"], args.get("evidence_ids", []))
    artifact_id = new_id(state, "art", "artifacts")
    record = {
        "id": artifact_id,
        "interview_id": interview["id"],
        "name": name,
        "content": content,
        "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
        "media_type": media_type,
        "producer": producer,
        "source_card_id": source_card_id,
        "evidence_ids": evidence_ids,
        "supersedes": supersedes,
        "created_at": utc_now(),
    }
    state["artifacts"][artifact_id] = record
    return snapshot(record)


def handle_artifact_get(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    return snapshot(get_record(state, "artifacts", args["artifact_id"], "artifact"))


def handle_artifact_list(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    rows = list(state["artifacts"].values())
    if args.get("current_only"):
        superseded = _superseded_ids(state)
        rows = [row for row in rows if row["id"] not in superseded]
    return {"items": _list_filter(rows, args, ("interview_id", "name"))}


HANDLERS = {
    "defer_add": handle_defer_add,
    "defer_resolve": handle_defer_resolve,
    "defer_list": handle_defer_list,
    "card_issue": handle_card_issue,
    "card_claim": handle_card_claim,
    "card_complete": handle_card_complete,
    "card_release": handle_card_release,
    "card_list": handle_card_list,
    "artifact_add": handle_artifact_add,
    "artifact_get": handle_artifact_get,
    "artifact_list": handle_artifact_list,
}
