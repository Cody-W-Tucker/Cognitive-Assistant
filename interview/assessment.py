"""Independent evaluation verdicts and explicit reasoned human overrides."""

from __future__ import annotations

from typing import Any

from interview.store import (
    ToolError,
    get_record,
    new_id,
    optional_nonempty,
    require_nonempty,
    snapshot,
    sorted_records,
    utc_now,
)
from interview.validation import tool_definition

_STRING = {"type": "string", "minLength": 1}
_VERDICTS = ["pass", "fail", "inconclusive"]
_TARGETS = {
    "evaluation": "evaluations",
    "artifact": "artifacts",
    "interpretation": "interpretations",
    "deferral": "deferrals",
    "card": "cards",
}

TOOLS = {
    "evaluation_add": tool_definition(
        "Record an independent evaluation verdict on an artifact. The evaluator must differ "
        "from the artifact producer and any source card worker.",
        {
            "artifact_id": _STRING,
            "evaluator": _STRING,
            "verdict": {"type": "string", "enum": _VERDICTS},
            "rationale": _STRING,
        },
        ["artifact_id", "evaluator", "verdict"],
    ),
    "evaluation_list": tool_definition(
        "List evaluation verdicts, optionally filtered by interview or artifact.",
        {"interview_id": _STRING, "artifact_id": _STRING},
        [],
    ),
    "override_add": tool_definition(
        "Record an explicit reasoned human override of a result, preserving a snapshot of the "
        "original record without modifying it.",
        {
            "target_kind": {"type": "string", "enum": list(_TARGETS)},
            "target_id": _STRING,
            "human": _STRING,
            "reason": _STRING,
            "decision": _STRING,
            "note": _STRING,
        },
        ["target_kind", "target_id", "human", "reason", "decision"],
    ),
    "override_list": tool_definition(
        "List human overrides, optionally filtered by interview, target kind, or target id.",
        {"interview_id": _STRING, "target_kind": _STRING, "target_id": _STRING},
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


def _check_independence(state: dict[str, Any], artifact: dict[str, Any], evaluator: str) -> None:
    if evaluator == artifact["producer"]:
        raise ToolError("evaluator must be independent of the artifact producer")
    card_id = artifact.get("source_card_id")
    if card_id is None:
        return
    card = state["cards"].get(card_id)
    if card is None:
        return
    workers = {card.get("claimed_by"), card.get("completed_by")} - {None}
    if evaluator in workers:
        raise ToolError("evaluator must be independent of the source card worker")


def handle_evaluation_add(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    artifact = get_record(state, "artifacts", args["artifact_id"], "artifact")
    evaluator = require_nonempty(args["evaluator"], "evaluator")
    verdict = args["verdict"]
    if verdict not in _VERDICTS:
        raise ToolError("verdict must be pass, fail, or inconclusive")
    rationale = optional_nonempty(args.get("rationale"), "rationale")
    _check_independence(state, artifact, evaluator)
    evaluation_id = new_id(state, "eval", "evaluations")
    record = {
        "id": evaluation_id,
        "interview_id": artifact["interview_id"],
        "artifact_id": artifact["id"],
        "artifact_sha256": artifact["sha256"],
        "evaluator": evaluator,
        "verdict": verdict,
        "rationale": rationale,
        "created_at": utc_now(),
    }
    state["evaluations"][evaluation_id] = record
    return snapshot(record)


def handle_evaluation_list(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    rows = list(state["evaluations"].values())
    return {"items": _list_filter(rows, args, ("interview_id", "artifact_id"))}


def handle_override_add(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    target_kind = args["target_kind"]
    collection = _TARGETS.get(target_kind)
    if collection is None:
        raise ToolError(f"unsupported target kind: {target_kind}")
    target = get_record(state, collection, args["target_id"], target_kind)
    human = require_nonempty(args["human"], "human")
    reason = require_nonempty(args["reason"], "reason")
    decision = require_nonempty(args["decision"], "decision")
    note = optional_nonempty(args.get("note"), "note")
    override_id = new_id(state, "ovr", "overrides")
    record = {
        "id": override_id,
        "target_kind": target_kind,
        "target_id": target["id"],
        "interview_id": target.get("interview_id"),
        "original": snapshot(target),
        "decision": decision,
        "reason": reason,
        "human": human,
        "note": note,
        "created_at": utc_now(),
    }
    state["overrides"][override_id] = record
    return snapshot(record)


def handle_override_list(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    rows = list(state["overrides"].values())
    return {"items": _list_filter(rows, args, ("interview_id", "target_kind", "target_id"))}


HANDLERS = {
    "evaluation_add": handle_evaluation_add,
    "evaluation_list": handle_evaluation_list,
    "override_add": handle_override_add,
    "override_list": handle_override_list,
}
