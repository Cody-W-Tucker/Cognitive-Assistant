"""Interpretations kept separate from verbatim answers, and evidence provenance."""

from __future__ import annotations

from typing import Any

from interview.store import (
    ToolError,
    get_record,
    new_id,
    optional_nonempty,
    owned_records,
    require_nonempty,
    snapshot,
    sorted_records,
    utc_now,
)
from interview.validation import tool_definition

_STRING = {"type": "string", "minLength": 1}

TOOLS = {
    "interpretation_add": tool_definition(
        "Record an interpretation of an answer without changing the verbatim answer.",
        {"answer_id": _STRING, "interpretation": _STRING, "author": _STRING},
        ["answer_id", "interpretation"],
    ),
    "interpretation_list": tool_definition(
        "List interpretations in this directory, optionally filtered by interview or answer.",
        {"interview_id": _STRING, "answer_id": _STRING},
        [],
    ),
    "evidence_add": tool_definition(
        "Record evidence with provenance: exactly one of answer_id or source, plus a non-empty quote. "
        "An answer quote must appear verbatim in that answer.",
        {
            "interview_id": _STRING,
            "answer_id": _STRING,
            "source": _STRING,
            "quote": _STRING,
            "claim": _STRING,
            "author": _STRING,
        },
        ["interview_id", "quote"],
    ),
    "evidence_list": tool_definition(
        "List evidence in this directory, optionally filtered by interview or answer.",
        {"interview_id": _STRING, "answer_id": _STRING},
        [],
    ),
}


def _list_filter(rows: list[dict[str, Any]], args: dict[str, Any], keys: tuple[str, ...]) -> list[dict[str, Any]]:
    selected = []
    for row in rows:
        if all(args.get(key) is None or row.get(key) == args[key] for key in keys):
            selected.append(snapshot(row))
    return sorted_records(selected)


def handle_interpretation_add(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    answer = get_record(state, "answers", args["answer_id"], "answer")
    text = require_nonempty(args["interpretation"], "interpretation")
    author = optional_nonempty(args.get("author"), "author")
    interpretation_id = new_id(state, "interp", "interpretations")
    record = {
        "id": interpretation_id,
        "interview_id": answer["interview_id"],
        "answer_id": answer["id"],
        "interpretation": text,
        "author": author,
        "created_at": utc_now(),
    }
    state["interpretations"][interpretation_id] = record
    return snapshot(record)


def handle_interpretation_list(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    rows = owned_records(state, "interpretations")
    return {"items": _list_filter(rows, args, ("interview_id", "answer_id"))}


def _answer_evidence(
    state: dict[str, Any], interview_id: str, args: dict[str, Any]
) -> dict[str, Any]:
    answer_id = args["answer_id"]
    answer = get_record(state, "answers", answer_id, "answer")
    if answer["interview_id"] != interview_id:
        raise ToolError("answer does not belong to interview")
    quote = args["quote"]
    offset = answer["text"].find(quote)
    if offset < 0:
        raise ToolError("quote does not appear verbatim in the answer")
    return {
        "answer_id": answer_id,
        "source": None,
        "source_kind": "answer",
        "source_id": answer_id,
        "offset": offset,
        "end_offset": offset + len(quote),
        "verified": True,
    }


def handle_evidence_add(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    interview = get_record(state, "interviews", args["interview_id"], "interview")
    has_answer = args.get("answer_id") is not None
    has_source = args.get("source") is not None
    if has_answer == has_source:
        raise ToolError("evidence requires exactly one of answer_id or source")
    quote = require_nonempty(args["quote"], "quote")
    claim = optional_nonempty(args.get("claim"), "claim")
    author = optional_nonempty(args.get("author"), "author")
    if has_answer:
        provenance = _answer_evidence(state, interview["id"], args)
    else:
        source = require_nonempty(args["source"], "source")
        provenance = {
            "answer_id": None,
            "source": source,
            "source_kind": "external",
            "source_id": source,
            "offset": None,
            "end_offset": None,
            "verified": False,
        }
    evidence_id = new_id(state, "ev", "evidence")
    record = {
        "id": evidence_id,
        "interview_id": interview["id"],
        "quote": quote,
        "claim": claim,
        "author": author,
        "created_at": utc_now(),
        **provenance,
    }
    state["evidence"][evidence_id] = record
    return snapshot(record)


def handle_evidence_list(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    rows = owned_records(state, "evidence")
    return {"items": _list_filter(rows, args, ("interview_id", "answer_id"))}


HANDLERS = {
    "interpretation_add": handle_interpretation_add,
    "interpretation_list": handle_interpretation_list,
    "evidence_add": handle_evidence_add,
    "evidence_list": handle_evidence_list,
}
