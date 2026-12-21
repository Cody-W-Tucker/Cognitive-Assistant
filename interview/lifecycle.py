"""Bounded interview lifecycle, questions, and verbatim answers."""

from __future__ import annotations

import hashlib
from typing import Any

from interview.store import (
    ToolError,
    current_directory,
    get_record,
    new_id,
    optional_nonempty,
    owned_records,
    require_nonempty,
    require_object,
    snapshot,
    utc_now,
)
from interview.validation import tool_definition

_STRING = {"type": "string", "minLength": 1}
_BOUNDS = {
    "type": "object",
    "properties": {"max_questions": {"type": "integer", "minimum": 1}},
    "required": ["max_questions"],
    "additionalProperties": False,
}
_OUTCOMES = ["completed", "abandoned"]

TOOLS = {
    "interview_start": tool_definition(
        "Start a bounded interview in this directory with a finite question budget.",
        {
            "title": _STRING,
            "purpose": _STRING,
            "bounds": _BOUNDS,
        },
        ["title", "bounds"],
    ),
    "interview_list": tool_definition(
        "Find unfinished interviews started in this directory, without returning answers.",
        {},
        [],
    ),
    "interview_get": tool_definition(
        "Return an interview in this directory with counts and, on request, its questions and verbatim answers.",
        {"interview_id": _STRING, "transcript": {"type": "boolean"}},
        ["interview_id"],
    ),
    "interview_pause": tool_definition(
        "Pause an active interview, optionally recording why.",
        {"interview_id": _STRING, "reason": _STRING},
        ["interview_id"],
    ),
    "interview_resume": tool_definition(
        "Resume a paused interview.",
        {"interview_id": _STRING},
        ["interview_id"],
    ),
    "interview_close": tool_definition(
        "Close an interview as completed or abandoned. Completion requires no open questions.",
        {"interview_id": _STRING, "outcome": {"type": "string", "enum": _OUTCOMES}, "reason": _STRING},
        ["interview_id", "outcome"],
    ),
    "interview_ask": tool_definition(
        "Record the next question while the interview is active and within its question bound.",
        {"interview_id": _STRING, "question": _STRING, "topic": _STRING},
        ["interview_id", "question"],
    ),
    "interview_skip": tool_definition(
        "Skip an open question without fabricating an answer or resetting the question budget.",
        {"question_id": _STRING, "reason": _STRING},
        ["question_id"],
    ),
    "interview_answer": tool_definition(
        "Record a verbatim answer to an open question, preserving the answer text exactly.",
        {"question_id": _STRING, "answer": _STRING, "author": _STRING},
        ["question_id", "answer"],
    ),
    "interview_answer_reference": tool_definition(
        "Close an open question by referencing a verbatim answer kept in a consumer's own record, "
        "without copying its text into this interview.",
        {
            "question_id": _STRING,
            "consumer": _STRING,
            "record_id": _STRING,
            "locator": _STRING,
        },
        ["question_id", "consumer", "record_id"],
    ),
}


def _interview(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    return get_record(state, "interviews", args["interview_id"], "interview")


def _count_for(state: dict[str, Any], collection: str, interview_id: str) -> int:
    return sum(
        1 for row in owned_records(state, collection)
        if row.get("interview_id") == interview_id
    )


def _counts(state: dict[str, Any], interview_id: str) -> dict[str, int]:
    questions = [
        row for row in owned_records(state, "questions")
        if row.get("interview_id") == interview_id
    ]
    deferrals = [
        row for row in owned_records(state, "deferrals")
        if row.get("interview_id") == interview_id
    ]
    return {
        "questions": len(questions),
        "open_questions": sum(1 for row in questions if row["status"] == "open"),
        "answers": _count_for(state, "answers", interview_id),
        "answer_references": sum(1 for row in questions if row["status"] == "referenced"),
        "interpretations": _count_for(state, "interpretations", interview_id),
        "evidence": _count_for(state, "evidence", interview_id),
        "deferrals_open": sum(1 for row in deferrals if row["status"] == "open"),
        "deferrals_resolved": sum(1 for row in deferrals if row["status"] == "resolved"),
        "artifacts": _count_for(state, "artifacts", interview_id),
    }


def handle_start(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    title = require_nonempty(args["title"], "title")
    purpose = optional_nonempty(args.get("purpose"), "purpose")
    bounds = require_object(args["bounds"], "bounds")
    max_questions = bounds.get("max_questions")
    if not isinstance(max_questions, int) or isinstance(max_questions, bool) or max_questions < 1:
        raise ToolError("bounds.max_questions must be a positive integer")
    now = utc_now()
    interview_id = new_id(state, "int", "interviews")
    record = {
        "id": interview_id,
        "title": title,
        "directory": current_directory(),
        "purpose": purpose,
        "bounds": {"max_questions": max_questions},
        "status": "active",
        "created_at": now,
        "updated_at": now,
        "paused_at": None,
        "pause_reason": None,
        "closed_at": None,
        "outcome": None,
        "close_reason": None,
    }
    state["interviews"][interview_id] = record
    return snapshot(record)


def handle_list(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    return {"interviews": [
        {key: row[key] for key in ("id", "title", "status", "updated_at")}
        for row in owned_records(state, "interviews")
        if row["status"] in ("active", "paused")
    ]}


def handle_get(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    record = _interview(state, args)
    result = snapshot(record)
    result["counts"] = _counts(state, record["id"])
    if args.get("transcript"):
        transcript = []
        questions = sorted(
            (
                row for row in owned_records(state, "questions")
                if row.get("interview_id") == record["id"]
            ),
            key=lambda row: row.get("created_at", ""),
        )
        for question in questions:
            view = snapshot(question)
            answer_id = question.get("answer_id")
            view["answer"] = (
                snapshot(state["answers"].get(answer_id)) if answer_id is not None else None
            )
            view.setdefault("reference", None)
            transcript.append(view)
        result["transcript"] = transcript
    return result


def handle_pause(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    record = _interview(state, args)
    if record["status"] != "active":
        raise ToolError(f"cannot pause interview in status {record['status']}")
    reason = optional_nonempty(args.get("reason"), "reason")
    now = utc_now()
    record["status"] = "paused"
    record["paused_at"] = now
    record["pause_reason"] = reason
    record["updated_at"] = now
    return snapshot(record)


def handle_resume(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    record = _interview(state, args)
    if record["status"] != "paused":
        raise ToolError(f"cannot resume interview in status {record['status']}")
    record["status"] = "active"
    record["paused_at"] = None
    record["pause_reason"] = None
    record["updated_at"] = utc_now()
    return snapshot(record)


def handle_close(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    record = _interview(state, args)
    if record["status"] not in ("active", "paused"):
        raise ToolError(f"cannot close interview in status {record['status']}")
    outcome = args["outcome"]
    if outcome not in _OUTCOMES:
        raise ToolError("outcome must be completed or abandoned")
    reason = optional_nonempty(args.get("reason"), "reason")
    if outcome == "completed":
        open_questions = [
            row for row in owned_records(state, "questions")
            if row.get("interview_id") == record["id"] and row["status"] == "open"
        ]
        if open_questions:
            raise ToolError(f"cannot complete interview with {len(open_questions)} unanswered question(s)")
    now = utc_now()
    record["status"] = "closed"
    record["outcome"] = outcome
    record["closed_at"] = now
    record["close_reason"] = reason
    record["updated_at"] = now
    return snapshot(record)


def handle_ask(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    record = _interview(state, args)
    if record["status"] != "active":
        raise ToolError(f"interview is {record['status']}; questions require an active interview")
    question_text = require_nonempty(args["question"], "question")
    topic = optional_nonempty(args.get("topic"), "topic")
    existing = _count_for(state, "questions", record["id"])
    limit = record["bounds"]["max_questions"]
    if existing >= limit:
        raise ToolError(f"question bound reached ({limit})")
    now = utc_now()
    question_id = new_id(state, "q", "questions")
    question = {
        "id": question_id,
        "interview_id": record["id"],
        "text": question_text,
        "topic": topic,
        "status": "open",
        "created_at": now,
        "answered_at": None,
        "answer_id": None,
        "reference": None,
    }
    state["questions"][question_id] = question
    record["updated_at"] = now
    return snapshot(question)


def _open_question(state: dict[str, Any], args: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    question = get_record(state, "questions", args["question_id"], "question")
    if question["status"] != "open":
        raise ToolError(f"question is not open: {question['id']}")
    interview = get_record(state, "interviews", question["interview_id"], "interview")
    if interview["status"] != "active":
        raise ToolError(f"interview is {interview['status']}; answers require an active interview")
    return interview, question


def handle_skip(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    interview, question = _open_question(state, args)
    question.update(status="skipped", skip_reason=optional_nonempty(args.get("reason"), "reason"))
    interview["updated_at"] = question["skipped_at"] = utc_now()
    return snapshot(question)


def handle_answer(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    interview, question = _open_question(state, args)
    answer_text = require_nonempty(args["answer"], "answer")
    author = optional_nonempty(args.get("author"), "author")
    now = utc_now()
    answer_id = new_id(state, "ans", "answers")
    answer = {
        "id": answer_id,
        "interview_id": interview["id"],
        "question_id": question["id"],
        "text": answer_text,
        "author": author,
        "sha256": hashlib.sha256(answer_text.encode("utf-8")).hexdigest(),
        "created_at": now,
    }
    state["answers"][answer_id] = answer
    question["status"] = "answered"
    question["answered_at"] = now
    question["answer_id"] = answer_id
    interview["updated_at"] = now
    return snapshot(answer)


def handle_answer_reference(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    interview, question = _open_question(state, args)
    consumer = require_nonempty(args["consumer"], "consumer")
    record_id = require_nonempty(args["record_id"], "record_id")
    locator = optional_nonempty(args.get("locator"), "locator")
    now = utc_now()
    question["status"] = "referenced"
    question["answered_at"] = now
    question["answer_id"] = None
    question["reference"] = {
        "consumer": consumer,
        "record_id": record_id,
        "locator": locator,
        "created_at": now,
    }
    interview["updated_at"] = now
    return snapshot(question)


HANDLERS = {
    "interview_list": handle_list,
    "interview_skip": handle_skip,
    "interview_start": handle_start,
    "interview_get": handle_get,
    "interview_pause": handle_pause,
    "interview_resume": handle_resume,
    "interview_close": handle_close,
    "interview_ask": handle_ask,
    "interview_answer": handle_answer,
    "interview_answer_reference": handle_answer_reference,
}
