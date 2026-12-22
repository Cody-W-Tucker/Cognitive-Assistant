"""Generic interview loop: situation, account, lesson, blind predictions, comparisons."""

from __future__ import annotations

from typing import Any

from interview.store import (
    ToolError,
    current_directory,
    get_record,
    new_id,
    optional_nonempty,
    owned_records,
    require_nonempty,
    snapshot,
    utc_now,
)
from interview.validation import tool_definition

_STRING = {"type": "string", "minLength": 1}
_FORBIDDEN_ACTORS = {"interviewer", "main agent"}
DIRECTIONS = ("north", "west", "east", "south")
_COMPASS_STATUSES = ("found", "none found")


def _int_arg(args: dict[str, Any], key: str, default: int, low: int, high: int) -> int:
    value = args.get(key, default)
    if type(value) is not int or not low <= value <= high:
        raise ToolError(f"{key} must be an integer between {low} and {high}")
    return value


def _actor(value: Any, name: str) -> str:
    text = require_nonempty(value, name).strip()
    if text.casefold() in _FORBIDDEN_ACTORS:
        raise ToolError(f"{name} must be an independent subagent or person, not {text!r}")
    return text


def _hypotheticals(state: dict[str, Any], case: dict[str, Any]) -> list[dict[str, Any]]:
    identifiers = case.get("hypothetical_ids")
    if isinstance(identifiers, list):
        found = []
        for identifier in identifiers:
            record = state.get("hypotheticals", {}).get(identifier)
            if isinstance(record, dict) and record.get("case_id") == case["id"]:
                found.append(record)
        return found
    return sorted(
        (
            row for row in owned_records(state, "hypotheticals")
            if row.get("case_id") == case["id"]
        ),
        key=lambda row: (str(row.get("created_at") or ""), str(row.get("id") or "")),
    )


def _current_revision(case: dict[str, Any]) -> int:
    revisions = case.get("lesson_revisions", [])
    return revisions[-1]["revision"] if revisions else 0


def _verdict(state: dict[str, Any], case: dict[str, Any]) -> dict[str, Any]:
    revision = _current_revision(case)
    needed = case.get("holds_after", 1)
    compared = [
        row for row in _hypotheticals(state, case)
        if isinstance(row.get("comparison"), dict)
    ]
    compared.sort(
        key=lambda row: (
            str(row["comparison"].get("created_at") or ""),
            str(row.get("created_at") or ""),
            str(row.get("id") or ""),
        )
    )
    streak = 0
    misses = 0
    for row in compared:
        comparison = row["comparison"]
        prediction = row.get("prediction") if isinstance(row.get("prediction"), dict) else {}
        if comparison.get("verdict") == "missed":
            misses += 1
        if (
            comparison.get("verdict") == "matched"
            and revision > 0
            and prediction.get("lesson_revision") == revision
        ):
            streak += 1
        else:
            streak = 0
    compass = case.get("compass") or {}
    status = {}
    for direction in DIRECTIONS:
        entry = compass.get(direction) or {}
        raw = entry.get("status", "open") if isinstance(entry, dict) else "open"
        sources = entry.get("sources") if isinstance(entry, dict) else None
        sourced = isinstance(sources, list) and any(
            isinstance(item, str) and item.strip() for item in sources
        )
        status[direction] = "found" if raw == "found" and sourced else ("open" if raw == "found" else raw)
    predicted = revision > 0 and streak >= needed
    east = status["east"] == "found" or predicted
    return {
        "holds": revision > 0 and status["south"] == "found" and east,
        "compass": status,
        "grade": sum(value == "found" for value in status.values()),
        "predicted": predicted,
        "streak": streak,
        "needed": needed,
        "misses": misses,
        "revision": revision,
    }


def _case_view(state: dict[str, Any], case: dict[str, Any]) -> dict[str, Any]:
    view = snapshot(case)
    view["hypotheticals"] = snapshot(_hypotheticals(state, case))
    view["verdict"] = _verdict(state, case)
    return view


def _case_summary(state: dict[str, Any], case: dict[str, Any]) -> dict[str, Any]:
    hypotheticals = _hypotheticals(state, case)
    return {
        "id": case["id"],
        "subject": case["subject"],
        "situation": case["situation"],
        "source": case.get("source"),
        "status": case["status"],
        "max_hypotheticals": case["max_hypotheticals"],
        "holds_after": case["holds_after"],
        "created_at": case["created_at"],
        "updated_at": case["updated_at"],
        "verdict": _verdict(state, case),
        "counts": {
            "account": len(case.get("account", [])),
            "lesson_revisions": len(case.get("lesson_revisions", [])),
            "hypotheticals": len(hypotheticals),
            "predictions": sum(isinstance(row.get("prediction"), dict) for row in hypotheticals),
            "answers": sum(isinstance(row.get("answer"), dict) for row in hypotheticals),
            "comparisons": sum(isinstance(row.get("comparison"), dict) for row in hypotheticals),
        },
    }


def _open_case(state: dict[str, Any], identifier: Any) -> dict[str, Any]:
    case = get_record(state, "cases", identifier, "case")
    if case.get("status") != "open":
        raise ToolError(f"case is {case.get('status')}: {case['id']}")
    return case


def _case_for_hypothetical(
    state: dict[str, Any], identifier: Any
) -> tuple[dict[str, Any], dict[str, Any]]:
    hypothetical = get_record(state, "hypotheticals", identifier, "hypothetical")
    case = get_record(state, "cases", hypothetical.get("case_id"), "case")
    return case, hypothetical


def _touch(case: dict[str, Any], now: str) -> None:
    case["updated_at"] = now


TOOLS = {
    "case_open": tool_definition(
        "Open a subject-scoped interview case in this directory with a situation and prediction thresholds. "
        'Example: {"subject": "alignment", "situation": "Reviewing a routing mismatch"}',
        {
            "subject": {**_STRING, "description": "Free-text subject such as alignment or brand."},
            "situation": {**_STRING, "description": "The situation the interview starts from."},
            "source": {**_STRING, "description": 'Optional reference such as "langfuse:observation/<id>".'},
            "max_hypotheticals": {
                "type": "integer",
                "minimum": 1,
                "maximum": 12,
                "default": 3,
                "description": "Maximum hypotheticals allowed for the case.",
            },
            "holds_after": {
                "type": "integer",
                "minimum": 1,
                "maximum": 5,
                "default": 1,
                "description": "Consecutive matched comparisons on the current lesson needed to hold.",
            },
        },
        ["subject", "situation"],
    ),
    "case_list": tool_definition(
        "List open interview cases in this directory with computed verdicts and no answer text. "
        "Example: {}",
        {},
        [],
    ),
    "case_get": tool_definition(
        "Return one case in this directory with its account, lesson revisions, hypotheticals, predictions, "
        "answers, comparisons, and computed verdict. "
        'Example: {"case_id": "case_0123456789ab"}',
        {"case_id": {**_STRING, "description": "Case id returned by case_open."}},
        ["case_id"],
    ),
    "case_account": tool_definition(
        "Append the person's own words verbatim to the case account. "
        'Example: {"case_id": "case_0123456789ab", "text": "When I see a mismatch I ask why first."}',
        {
            "case_id": {**_STRING, "description": "Case id."},
            "text": {**_STRING, "description": "The person's words verbatim."},
        },
        ["case_id", "text"],
    ),
    "compass_set": tool_definition(
        "Record what the evidence shows in one compass direction of the case: north is the origin context and "
        "goals; west is the same pattern in separate cases; east is a real counterexample or limit; south is how "
        "the person acts or says they would. A case holds when south is found and east is either found or "
        "covered by a matched blind prediction. "
        'Example: {"case_id": "case_0123456789ab", "direction": "west", "status": "found", '
        '"findings": "Same correction in two other sessions.", "sources": ["session ses_abc"]}',
        {
            "case_id": {**_STRING, "description": "Case id."},
            "direction": {"type": "string", "enum": list(DIRECTIONS)},
            "status": {"type": "string", "enum": list(_COMPASS_STATUSES)},
            "findings": {**_STRING, "description": "What the evidence shows, in one or two sentences."},
            "sources": {
                "type": "array",
                "items": _STRING,
                "description": "Where it came from: session ids, observation ids, quotes or file paths. At least one is required when status is found.",
            },
        },
        ["case_id", "direction", "status", "findings"],
    ),
    "lesson_draft": tool_definition(
        "Record a new lesson revision for the case; revision numbers increment and reset the holding streak. "
        'Example: {"case_id": "case_0123456789ab", "text": "Ask for the mismatch reason before proposing a fix."}',
        {
            "case_id": {**_STRING, "description": "Case id."},
            "text": {**_STRING, "description": "The current draft lesson text."},
        },
        ["case_id", "text"],
    ),
    "hypothetical_add": tool_definition(
        "Add a new hypothetical to the case, refusing beyond its max_hypotheticals budget. "
        'Example: {"case_id": "case_0123456789ab", "text": "What would you ask about a turn that failed silently?"}',
        {
            "case_id": {**_STRING, "description": "Case id."},
            "text": {**_STRING, "description": "The hypothetical question to pose later."},
        },
        ["case_id", "text"],
    ),
    "predictor_card": tool_definition(
        "Return only the current lesson text, revision, hypothetical text, and required prediction call shape "
        "for a fresh predictor subagent; never returns the account, answers, or other predictions. "
        'Example: {"hypothetical_id": "hyp_0123456789ab"}',
        {"hypothetical_id": {**_STRING, "description": "Hypothetical id to predict."}},
        ["hypothetical_id"],
    ),
    "prediction_add": tool_definition(
        "Record an independent predictor subagent's prediction for a hypothetical using the current lesson revision; "
        "refuses after an answer exists, on stale revisions, or on a second prediction. "
        'Example: {"hypothetical_id": "hyp_0123456789ab", "predictor": "predictor-a", '
        '"prediction": "They would ask for the log.", "lesson_revision": 1}',
        {
            "hypothetical_id": {**_STRING, "description": "Hypothetical id."},
            "predictor": {**_STRING, "description": "Independent predictor subagent name."},
            "prediction": {**_STRING, "description": "The predicted answer text."},
            "lesson_revision": {"type": "integer", "minimum": 1, "description": "Current lesson revision."},
        },
        ["hypothetical_id", "predictor", "prediction", "lesson_revision"],
    ),
    "hypothetical_answer": tool_definition(
        "Record the person's verbatim answer to a hypothetical; refuses without a recorded prediction unless "
        "without_prediction is true, and such a hypothetical never counts toward holding. "
        'Example: {"hypothetical_id": "hyp_0123456789ab", "text": "I would ask for the log."}',
        {
            "hypothetical_id": {**_STRING, "description": "Hypothetical id."},
            "text": {**_STRING, "description": "The person's answer verbatim."},
            "without_prediction": {
                "type": "boolean",
                "default": False,
                "description": "Allow recording the answer without a prior prediction.",
            },
        },
        ["hypothetical_id", "text"],
    ),
    "comparison_add": tool_definition(
        "Record an independent judge's comparison of a prediction against the person's answer; requires both "
        "and a judge distinct from the predictor. "
        'Example: {"hypothetical_id": "hyp_0123456789ab", "judge": "judge-a", '
        '"verdict": "matched", "reason": "Both ask for the log."}',
        {
            "hypothetical_id": {**_STRING, "description": "Hypothetical id."},
            "judge": {**_STRING, "description": "Independent judge subagent name."},
            "verdict": {"type": "string", "enum": ["matched", "missed"]},
            "reason": {**_STRING, "description": "Why the prediction matched or missed."},
        },
        ["hypothetical_id", "judge", "verdict", "reason"],
    ),
    "case_close": tool_definition(
        "Close a case as held, budget, or abandoned; held requires the computed verdict to hold or a person's "
        "override_reason and override_by, and stores the original computed verdict. "
        'Example: {"case_id": "case_0123456789ab", "outcome": "held"}',
        {
            "case_id": {**_STRING, "description": "Case id."},
            "outcome": {"type": "string", "enum": ["held", "budget", "abandoned"]},
            "override_reason": {**_STRING, "description": "Why a person overrides a non-holding verdict."},
            "override_by": {**_STRING, "description": "Person name overriding the verdict."},
        },
        ["case_id", "outcome"],
    ),
}


def handle_case_open(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    subject = require_nonempty(args["subject"], "subject")
    situation = require_nonempty(args["situation"], "situation")
    source = optional_nonempty(args.get("source"), "source")
    max_hypotheticals = _int_arg(args, "max_hypotheticals", 3, 1, 12)
    holds_after = _int_arg(args, "holds_after", 1, 1, 5)
    now = utc_now()
    case_id = new_id(state, "case", "cases")
    record = {
        "id": case_id,
        "directory": current_directory(),
        "subject": subject,
        "situation": situation,
        "source": source,
        "max_hypotheticals": max_hypotheticals,
        "holds_after": holds_after,
        "status": "open",
        "created_at": now,
        "updated_at": now,
        "closed_at": None,
        "outcome": None,
        "override_reason": None,
        "override_by": None,
        "original_verdict": None,
        "account": [],
        "lesson_revisions": [],
        "hypothetical_ids": [],
    }
    state["cases"][case_id] = record
    return _case_view(state, record)


def handle_case_list(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    cases = [
        _case_summary(state, row)
        for row in owned_records(state, "cases")
        if row.get("status") == "open"
    ]
    cases.sort(key=lambda row: (str(row.get("created_at") or ""), str(row.get("id") or "")))
    return {"cases": cases}


def handle_case_get(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    case = get_record(state, "cases", args["case_id"], "case")
    return _case_view(state, case)


def handle_case_account(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    case = _open_case(state, args["case_id"])
    text = require_nonempty(args["text"], "text")
    now = utc_now()
    entry = {"text": text, "created_at": now}
    case["account"].append(entry)
    _touch(case, now)
    return {"case_id": case["id"], "entry": snapshot(entry), "account": snapshot(case["account"])}


def handle_compass_set(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    case = _open_case(state, args["case_id"])
    direction = args["direction"]
    if direction not in DIRECTIONS:
        raise ToolError("direction must be north, west, east or south")
    status = args["status"]
    if status not in _COMPASS_STATUSES:
        raise ToolError("status must be found or none found")
    raw_sources = args.get("sources", [])
    if not isinstance(raw_sources, list) or any(not isinstance(item, str) or not item.strip() for item in raw_sources):
        raise ToolError("sources must be an array of non-empty strings")
    sources = [item.strip() for item in raw_sources]
    if status == "found" and not sources:
        raise ToolError("sources must contain at least one non-empty source when status is found")
    now = utc_now()
    entry = {
        "status": status,
        "findings": require_nonempty(args["findings"], "findings"),
        "sources": sources,
        "updated_at": now,
    }
    case.setdefault("compass", {})[direction] = entry
    _touch(case, now)
    return {"case_id": case["id"], "direction": direction, "entry": snapshot(entry), "verdict": _verdict(state, case)}


def handle_lesson_draft(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    case = _open_case(state, args["case_id"])
    text = require_nonempty(args["text"], "text")
    now = utc_now()
    revision = max(
        (item.get("revision", 0) for item in case["lesson_revisions"] if isinstance(item, dict)),
        default=0,
    ) + 1
    entry = {"revision": revision, "text": text, "created_at": now}
    case["lesson_revisions"].append(entry)
    _touch(case, now)
    return {"case_id": case["id"], "revision": revision, "lesson": snapshot(entry), "verdict": _verdict(state, case)}


def handle_hypothetical_add(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    case = _open_case(state, args["case_id"])
    text = require_nonempty(args["text"], "text")
    if len(_hypotheticals(state, case)) >= case["max_hypotheticals"]:
        raise ToolError(f"hypothetical limit reached ({case['max_hypotheticals']})")
    now = utc_now()
    hypothetical_id = new_id(state, "hyp", "hypotheticals")
    record = {
        "id": hypothetical_id,
        "case_id": case["id"],
        "text": text,
        "created_at": now,
        "prediction": None,
        "answer": None,
        "comparison": None,
    }
    state["hypotheticals"][hypothetical_id] = record
    case.setdefault("hypothetical_ids", []).append(hypothetical_id)
    _touch(case, now)
    return snapshot(record)


def handle_predictor_card(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    case, hypothetical = _case_for_hypothetical(state, args["hypothetical_id"])
    revision = _current_revision(case)
    if revision <= 0:
        raise ToolError("draft a lesson before requesting a predictor card")
    lesson = case["lesson_revisions"][-1]
    return {
        "hypothetical_id": hypothetical["id"],
        "hypothetical": hypothetical["text"],
        "lesson_text": lesson["text"],
        "lesson_revision": revision,
        "prediction_call": {
            "tool": "prediction_add",
            "arguments": {
                "hypothetical_id": hypothetical["id"],
                "predictor": "<predictor subagent name>",
                "prediction": "<your predicted answer>",
                "lesson_revision": revision,
            },
        },
    }


def handle_prediction_add(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    case, hypothetical = _case_for_hypothetical(state, args["hypothetical_id"])
    if case.get("status") != "open":
        raise ToolError(f"case is {case.get('status')}: {case['id']}")
    if hypothetical.get("answer") is not None:
        raise ToolError("an answer already exists for this hypothetical")
    current = _current_revision(case)
    revision = args["lesson_revision"]
    if type(revision) is not int or revision != current:
        raise ToolError(f"lesson_revision is stale: current revision is {current}")
    predictor = _actor(args["predictor"], "predictor")
    prediction = require_nonempty(args["prediction"], "prediction")
    if hypothetical.get("prediction") is not None:
        raise ToolError("this hypothetical already has a prediction")
    now = utc_now()
    entry = {
        "predictor": predictor,
        "prediction": prediction,
        "lesson_revision": revision,
        "created_at": now,
    }
    hypothetical["prediction"] = entry
    _touch(case, now)
    return snapshot(hypothetical)


def handle_hypothetical_answer(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    case, hypothetical = _case_for_hypothetical(state, args["hypothetical_id"])
    if case.get("status") != "open":
        raise ToolError(f"case is {case.get('status')}: {case['id']}")
    if hypothetical.get("answer") is not None:
        raise ToolError("this hypothetical already has an answer")
    without_prediction = args.get("without_prediction", False)
    if type(without_prediction) is not bool:
        raise ToolError("without_prediction must be a boolean")
    if hypothetical.get("prediction") is None and not without_prediction:
        raise ToolError(
            "record a prediction before the answer, or pass without_prediction: true"
        )
    text = require_nonempty(args["text"], "text")
    now = utc_now()
    entry = {
        "text": text,
        "created_at": now,
        "without_prediction": hypothetical.get("prediction") is None,
    }
    hypothetical["answer"] = entry
    _touch(case, now)
    return snapshot(hypothetical)


def handle_comparison_add(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    case, hypothetical = _case_for_hypothetical(state, args["hypothetical_id"])
    if case.get("status") != "open":
        raise ToolError(f"case is {case.get('status')}: {case['id']}")
    if hypothetical.get("answer") is None:
        raise ToolError("an answer is required before comparison")
    if hypothetical.get("prediction") is None:
        raise ToolError("a prediction is required before comparison")
    if hypothetical.get("comparison") is not None:
        raise ToolError("this hypothetical already has a comparison")
    judge = _actor(args["judge"], "judge")
    prediction = hypothetical["prediction"]
    if judge.casefold() == str(prediction.get("predictor", "")).strip().casefold():
        raise ToolError("the judge must differ from the predictor")
    verdict = args["verdict"]
    if verdict not in ("matched", "missed"):
        raise ToolError("verdict must be matched or missed")
    reason = require_nonempty(args["reason"], "reason")
    now = utc_now()
    entry = {
        "judge": judge,
        "verdict": verdict,
        "reason": reason,
        "created_at": now,
    }
    hypothetical["comparison"] = entry
    _touch(case, now)
    return snapshot(hypothetical)


def handle_case_close(state: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    case = get_record(state, "cases", args["case_id"], "case")
    if case.get("status") != "open":
        raise ToolError(f"case is {case.get('status')}: {case['id']}")
    outcome = args["outcome"]
    if outcome not in ("held", "budget", "abandoned"):
        raise ToolError("outcome must be held, budget, or abandoned")
    verdict = _verdict(state, case)
    override_reason = None
    override_by = None
    if outcome == "held" and not verdict["holds"]:
        reason = args.get("override_reason")
        person = args.get("override_by")
        if reason is None or person is None:
            raise ToolError(
                "cannot close as held: the lesson does not hold yet; "
                "pass override_reason and override_by to override"
            )
        override_reason = require_nonempty(reason, "override_reason")
        override_by = _actor(person, "override_by")
    now = utc_now()
    case["status"] = "closed"
    case["outcome"] = outcome
    case["closed_at"] = now
    case["updated_at"] = now
    case["override_reason"] = override_reason
    case["override_by"] = override_by
    case["original_verdict"] = verdict
    return _case_view(state, case)


HANDLERS = {
    "case_open": handle_case_open,
    "case_list": handle_case_list,
    "case_get": handle_case_get,
    "case_account": handle_case_account,
    "compass_set": handle_compass_set,
    "lesson_draft": handle_lesson_draft,
    "hypothetical_add": handle_hypothetical_add,
    "predictor_card": handle_predictor_card,
    "prediction_add": handle_prediction_add,
    "hypothetical_answer": handle_hypothetical_answer,
    "comparison_add": handle_comparison_add,
    "case_close": handle_case_close,
}
