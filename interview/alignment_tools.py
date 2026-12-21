"""Langfuse alignment review tools for the generic interview CLI."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any

DEFAULT_QUEUE = "CA routing review"
TURN_NAMES = ("Hermes turn", "opencode.turn", "Conversational Turn")
SERVED_SCORE = "ca_served_request"
CANDIDATE_SCORE = "ca_dataset_candidate"
CORRECTION_SCORE = "output"
CORRECTION_DATA_TYPE = "CORRECTION"
SERVED_VALUES = ("yes", "no", "uncertain")
CANDIDATE_VALUES = ("keep", "skip", "needs_context")
SCORE_NAMES = (SERVED_SCORE, CANDIDATE_SCORE)
PROVENANCE = "human_confirmed_interview"
AGENT_PROVENANCE = "agent_triage"
REVIEWER_VALUES = ("person", "agent")
LEARNING_KINDS = ("person_learning", "routing_gap", "working_preference", "none")
MAX_ITEMS = 5000
MAX_TEXT = 4000
SNIPPET = 600
MAX_COMMENT = 5000
MAX_ATTRIBUTION = 8000
MAX_LEARNING = 8000
MAX_CORRECTED = 100000
MAX_LESSON = 8000
METADATA_MATCH_KEYS = (
    "provenance",
    "recorded_via",
    "human_confirmed",
    "pushback_attribution",
    "interview_id",
    "learning",
    "lesson",
    "holds",
    "streak",
    "case_id",
    "accepted_without_holding",
)
BOOL_ATTRIBUTION_KEYS = (
    "user_pushback",
    "mode_related",
    "agent_at_fault",
    "recovered",
    "mistaken_user",
    "later_reversal",
    "independent",
)
STR_ATTRIBUTION_KEYS = (
    "target_observation_id",
    "target_trace_id",
    "correction_type",
    "evidence",
    "source",
)


def _load_sibling(name: str) -> ModuleType:
    path = Path(__file__).resolve().parent.parent / "langfuse" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"ca_alignment_{name}", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load sibling module {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mode_radar = _load_sibling("mode_radar")


def _api(resource: str, action: str, *args: str) -> dict[str, Any]:
    try:
        return mode_radar.langfuse_api(resource, action, *args)
    except SystemExit as error:
        raise RuntimeError(str(error)) from error
    except (subprocess.SubprocessError, OSError) as error:
        raise RuntimeError(f"Langfuse {resource} {action} failed: {error}") from error


def _api_pages(
    resource: str, action: str, *args: str, max_items: int = MAX_ITEMS
) -> list[dict[str, Any]]:
    body = _api(resource, action, *args, "--all", "--max-items", str(max_items))
    data = body.get("data") if isinstance(body, dict) else None
    if not isinstance(data, list):
        raise ValueError(f"Langfuse {resource} {action} needs a data array")
    meta = body.get("meta") if isinstance(body, dict) else None
    truncated = isinstance(meta, dict) and (
        meta.get("truncated") is True or bool(meta.get("cursor"))
    )
    if truncated or len(data) > max_items:
        raise ValueError(f"Too many {resource} rows; narrow the query")
    return [row for row in data if isinstance(row, dict)]


def _time_key(value: Any) -> tuple[int, str]:
    if not isinstance(value, str) or not value:
        return (1, "")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return (0, value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return (0, parsed.astimezone(timezone.utc).isoformat())


def _string_arg(args: dict[str, Any], key: str, *, default: str | None = None) -> str | None:
    value = args.get(key, default)
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")
    return value.strip()


def _required_string(args: dict[str, Any], key: str) -> str:
    value = _string_arg(args, key)
    if value is None:
        raise ValueError(f"{key} is required")
    return value


def _int_arg(args: dict[str, Any], key: str, default: int, low: int, high: int) -> int:
    value = args.get(key, default)
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{key} must be an integer between {low} and {high}")
    return value


def _bool_arg(args: dict[str, Any], key: str, default: bool) -> bool:
    value = args.get(key, default)
    if type(value) is not bool:
        raise ValueError(f"{key} must be a boolean")
    return value


def _enum_arg(
    args: dict[str, Any], key: str, allowed: tuple[str, ...], *, default: str | None = None
) -> str:
    value = args.get(key, default)
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"{key} must be one of: {', '.join(allowed)}")
    return value


def _required_text(args: dict[str, Any], key: str, *, max_len: int) -> str:
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")
    if len(value) > max_len:
        raise ValueError(f"{key} exceeds {max_len} characters")
    return value




def _confirmed_reviewer(args: dict[str, Any]) -> str:
    reviewer = _enum_arg(args, "reviewer", REVIEWER_VALUES, default="person")
    confirmed = args.get("confirmed")
    if reviewer == "person":
        if confirmed is not True:
            raise ValueError("confirmed must be true after explicit person confirmation")
    elif confirmed is not None and confirmed is not False:
        raise ValueError("confirmed must be omitted or false when reviewer is agent")
    return reviewer


def _write_scores(writes: list[dict[str, Any]]) -> None:
    if writes:
        _api("scores", "create", "--body-json", json.dumps(writes, ensure_ascii=True))


def _complete_queue_item(
    queue: dict[str, Any], item: dict[str, Any] | None, complete: bool
) -> tuple[dict[str, Any] | None, bool]:
    completed_now = False
    final_item = item
    if item and complete and item.get("status") != "COMPLETED":
        item_id = str(item.get("id") or "")
        _api(
            "annotation-queues",
            "update-item",
            queue["id"],
            item_id,
            "--body-json",
            json.dumps({"status": "COMPLETED"}),
        )
        verified = _api("annotation-queues", "get-item", queue["id"], item_id)
        if not isinstance(verified, dict) or verified.get("status") != "COMPLETED":
            raise RuntimeError("Langfuse queue item did not complete")
        final_item = verified
        completed_now = True
    return final_item, completed_now


def _find_queue(name: str) -> dict[str, Any]:
    queues = _api_pages("annotation-queues", "list", max_items=1000)
    matches = [queue for queue in queues if queue.get("name") == name]
    if len(matches) != 1:
        raise ValueError(f"expected one Langfuse annotation queue named {name!r}; found {len(matches)}")
    queue = matches[0]
    if not isinstance(queue.get("id"), str) or not queue["id"]:
        raise ValueError(f"Langfuse annotation queue {name!r} has no id")
    return queue


def _queue_items(
    queue_id: str, *, status: str | None = None, max_items: int = 1000
) -> list[dict[str, Any]]:
    args = [queue_id]
    if status:
        args.extend(["--status", status])
    return _api_pages("annotation-queues", "list-items", *args, max_items=max_items)


def _preferred_item(items: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not items:
        return None
    pending = [item for item in items if item.get("status") == "PENDING"]
    if pending:
        return pending[0]
    completed = [item for item in items if item.get("status") == "COMPLETED"]
    if completed:
        return completed[0]
    return items[0]


def _queued_status(items: list[dict[str, Any]]) -> str | None:
    if not items:
        return None
    if any(item.get("status") == "PENDING" for item in items):
        return "pending"
    if any(item.get("status") == "COMPLETED" for item in items):
        return "completed"
    status = items[0].get("status")
    return status.lower() if isinstance(status, str) and status else None


def _item_view(item: dict[str, Any] | None) -> dict[str, Any] | None:
    if item is None:
        return None
    return {
        "id": item.get("id"),
        "queue_id": item.get("queueId"),
        "observation_id": item.get("objectId"),
        "object_type": item.get("objectType"),
        "status": item.get("status"),
        "created_at": item.get("createdAt"),
        "completed_at": item.get("completedAt"),
        "updated_at": item.get("updatedAt"),
    }


def _fetch_observations(observation_ids: list[str]) -> dict[str, dict[str, Any]]:
    unique = list(dict.fromkeys(observation_ids))
    if not unique:
        return {}
    found: dict[str, dict[str, Any]] = {}
    for start in range(0, len(unique), 100):
        chunk = unique[start:start + 100]
        filt = json.dumps(
            [{"type": "stringOptions", "column": "id", "operator": "any of", "value": chunk}]
        )
        rows = _api_pages(
            "observations",
            "list",
            "--filter",
            filt,
            "--fields",
            "core,basic,io,metadata,trace_context",
            "--limit",
            str(len(chunk)),
            max_items=len(chunk),
        )
        for row in rows:
            observation_id = row.get("id")
            if isinstance(observation_id, str) and observation_id in chunk:
                found[observation_id] = row
    missing = [observation_id for observation_id in unique if observation_id not in found]
    if len(missing) == 1:
        raise ValueError(f"observation {missing[0]!r} not found")
    if missing:
        raise ValueError(f"observations not found: {', '.join(repr(item) for item in missing)}")
    return found


def _fetch_observation(observation_id: str) -> dict[str, Any]:
    return _fetch_observations([observation_id])[observation_id]


def _visible(value: Any) -> str:
    try:
        return mode_radar.visible_text(value)
    except RecursionError:
        return ""


def _generation_answer(trace_id: str, since: str) -> str:
    rows = _api_pages(
        "observations",
        "list",
        "--name",
        mode_radar.GENERATION_NAME,
        "--trace-id",
        trace_id,
        "--from-start-time",
        since,
        "--fields",
        "core,basic,io",
        max_items=1000,
    )
    for row in sorted(rows, key=lambda item: _time_key(item.get("startTime")), reverse=True):
        if row.get("traceId") != trace_id:
            continue
        text = _visible(row.get("output")).strip()
        if text:
            return text
    return ""


def _request_text(row: dict[str, Any]) -> str:
    request = _visible(row.get("input")).strip()
    if row.get("name") == "Hermes turn":
        request = request.partition("\n<memory-context>")[0].rstrip()
    return request


def _turn_text(row: dict[str, Any]) -> tuple[str, str]:
    reply = _visible(row.get("output")).strip()
    if row.get("name") == "Hermes turn" and reply == "NO_REPLY":
        reply = ""
    if not reply and row.get("name") == "opencode.turn":
        trace_id = row.get("traceId")
        start = row.get("startTime")
        if isinstance(trace_id, str) and trace_id and isinstance(start, str) and start:
            try:
                reply = _generation_answer(trace_id, start).strip()
            except (
                ValueError,
                OSError,
                KeyError,
                TypeError,
                RuntimeError,
                subprocess.SubprocessError,
            ):
                reply = ""
    return _request_text(row), reply


def _is_human_turn(row: dict[str, Any], request: str) -> bool:
    if row.get("name") not in TURN_NAMES:
        return False
    metadata = row.get("metadata")
    if isinstance(metadata, dict):
        if metadata.get("parentSessionID"):
            return False
        if metadata.get("attributes.langfuse.internal.is_app_root") is False:
            return False
    text = request.lstrip()
    if not text:
        return False
    return not text.startswith(
        (
            "You are a subagent spawned", "Review the conversation above", "[IMPORTANT:",
            "[ASYNC DELEGATION BATCH COMPLETE", "<background-result", "<system-update>",
            "The project's end-of-turn check (",
        )
    )


def _turn_view(
    row: dict[str, Any], request: str, reply: str, *, snippet: int | None = None
) -> dict[str, Any]:
    limit = MAX_TEXT if snippet is None else snippet
    return {
        "observation_id": row.get("id"),
        "trace_id": row.get("traceId"),
        "session_id": row.get("sessionId"),
        "name": row.get("name"),
        "time": row.get("startTime"),
        "request": mode_radar.truncate_middle(request, limit) if request else "",
        "reply": mode_radar.truncate_middle(reply, limit) if reply else "",
    }


def _session_turns(session_id: str) -> list[dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for name in TURN_NAMES:
        rows = _api_pages(
            "observations",
            "list",
            "--session-id",
            session_id,
            "--name",
            name,
            "--fields",
            "core,basic,io,metadata,trace_context",
            max_items=MAX_ITEMS,
        )
        for row in rows:
            observation_id = row.get("id")
            if isinstance(observation_id, str) and observation_id:
                found[observation_id] = row
    return sorted(
        found.values(),
        key=lambda row: (
            _time_key(row.get("startTime")),
            str(row.get("traceId") or ""),
            str(row.get("id") or ""),
        ),
    )


def _observation_scores(observation_id: str, trace_id: str | None) -> list[dict[str, Any]]:
    args = ["--fields", "details,subject,annotation"]
    if isinstance(trace_id, str) and trace_id:
        args.extend(["--trace-id", trace_id, "--observation-id", observation_id])
    rows = _api_pages("scores", "list", *args, max_items=2000)
    found: list[dict[str, Any]] = []
    for row in rows:
        subject = row.get("subject")
        if isinstance(subject, dict):
            if subject.get("kind") == "observation" and subject.get("id") == observation_id:
                found.append(row)
        elif row.get("observationId") == observation_id:
            found.append(row)
    return found


def _provenance(source: Any, metadata: Any) -> str:
    if source == "ANNOTATION":
        return "human_annotation"
    if source == "EVAL":
        return "evaluator"
    if isinstance(metadata, dict) and metadata.get("provenance") == PROVENANCE:
        return "human_confirmed_via_api"
    if isinstance(metadata, dict) and metadata.get("provenance") == AGENT_PROVENANCE:
        return "agent_triage"
    return "api"


def _score_view(score: dict[str, Any]) -> dict[str, Any]:
    metadata = score.get("metadata") if isinstance(score.get("metadata"), dict) else {}
    source = score.get("source")
    provenance = _provenance(source, metadata)
    return {
        "id": score.get("id"),
        "name": score.get("name"),
        "value": score.get("value"),
        "data_type": score.get("dataType"),
        "source": source,
        "provenance": provenance,
        "human_confirmed": provenance in ("human_annotation", "human_confirmed_via_api"),
        "timestamp": score.get("timestamp"),
        "comment": score.get("comment"),
        "metadata": metadata,
        "config_id": score.get("configId"),
        "queue_id": score.get("queueId"),
        "author_user_id": score.get("authorUserId"),
    }


def review_pending(args: dict[str, Any]) -> dict[str, Any]:
    queue_name = _string_arg(args, "queue", default=DEFAULT_QUEUE) or DEFAULT_QUEUE
    limit = _int_arg(args, "limit", 20, 1, 100)
    queue = _find_queue(queue_name)
    items = _queue_items(queue["id"], status="PENDING")
    items.sort(
        key=lambda item: (_time_key(item.get("createdAt")), str(item.get("id") or "")),
        reverse=True,
    )
    page = items[:limit]
    return {
        "queue": {"id": queue["id"], "name": queue["name"]},
        "pending": len(items),
        "returned": len(page),
        "items": [_item_view(item) for item in page],
    }


def discover_mismatches(args: dict[str, Any]) -> dict[str, Any]:
    queue_name = _string_arg(args, "queue", default=DEFAULT_QUEUE) or DEFAULT_QUEUE
    limit = _int_arg(args, "limit", 10, 1, 25)
    include_queued = _bool_arg(args, "include_queued", False)
    queue = _find_queue(queue_name)
    items = _queue_items(queue["id"])
    by_observation: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        observation_id = item.get("objectId")
        if item.get("objectType") == "OBSERVATION" and isinstance(observation_id, str):
            by_observation.setdefault(observation_id, []).append(item)
    scores = _api_pages(
        "scores",
        "list",
        "--name",
        "mode_mismatch",
        "--data-type",
        "BOOLEAN",
        "--value",
        "true",
        "--fields",
        "details,subject,annotation",
        max_items=2000,
    )
    scores.sort(
        key=lambda score: (_time_key(score.get("timestamp")), str(score.get("id") or "")),
        reverse=True,
    )
    picked: list[tuple[str, dict[str, Any], list[dict[str, Any]]]] = []
    seen: set[str] = set()
    for score in scores:
        subject = score.get("subject")
        if not isinstance(subject, dict) or subject.get("kind") != "observation":
            continue
        observation_id = subject.get("id")
        if not isinstance(observation_id, str) or not observation_id or observation_id in seen:
            continue
        seen.add(observation_id)
        queued = by_observation.get(observation_id, [])
        if queued and not include_queued:
            continue
        picked.append((observation_id, score, queued))
        if len(picked) >= limit:
            break
    fetched = _fetch_observations([observation_id for observation_id, _, _ in picked])
    candidates = []
    for observation_id, score, queued in picked:
        row = fetched[observation_id]
        request, reply = _turn_text(row)
        item = _preferred_item(queued)
        candidates.append(
            {
                "observation_id": observation_id,
                "trace_id": row.get("traceId"),
                "session_id": row.get("sessionId"),
                "name": row.get("name"),
                "time": row.get("startTime"),
                "human_turn": _is_human_turn(row, request),
                "request": mode_radar.truncate_middle(request, SNIPPET) if request else "",
                "reply": mode_radar.truncate_middle(reply, SNIPPET) if reply else "",
                "queue_status": _queued_status(queued),
                "queue_item_id": item.get("id") if item else None,
                "mode_mismatch": True,
                "score_id": score.get("id"),
                "score_source": score.get("source"),
                "score_timestamp": score.get("timestamp"),
            }
        )
    return {
        "queue": {"id": queue["id"], "name": queue["name"]},
        "returned": len(candidates),
        "candidates": candidates,
    }


def read_context(args: dict[str, Any]) -> dict[str, Any]:
    observation_id = _required_string(args, "observation_id")
    queue_name = _string_arg(args, "queue", default=DEFAULT_QUEUE) or DEFAULT_QUEUE
    max_followups = _int_arg(args, "max_followups", 10, 1, 50)
    blind = _bool_arg(args, "blind", False)
    row = _fetch_observation(observation_id)
    trace_id = row.get("traceId")
    session_id = row.get("sessionId")
    if not isinstance(session_id, str) or not session_id:
        session_id = trace_id
    request, reply = _turn_text(row)
    candidate = _turn_view(row, request, reply)
    candidate["human_turn"] = _is_human_turn(row, request)
    prior: list[dict[str, Any]] = []
    followups: list[dict[str, Any]] = []
    followup_count = 0
    truncated = False
    if isinstance(session_id, str) and session_id:
        rows = _session_turns(session_id)
        if not any(item.get("id") == observation_id for item in rows):
            rows.append(row)
        rows.sort(
            key=lambda item: (
                _time_key(item.get("startTime")),
                str(item.get("traceId") or ""),
                str(item.get("id") or ""),
            )
        )
        index = next(i for i, item in enumerate(rows) if item.get("id") == observation_id)
        before = [item for item in rows[:index] if _is_human_turn(item, _request_text(item))]
        after = [item for item in rows[index + 1:] if _is_human_turn(item, _request_text(item))]
        prior = [_turn_view(item, *_turn_text(item)) for item in before[-2:]]
        followup_count = len(after)
        truncated = followup_count > max_followups
        followups = [_turn_view(item, *_turn_text(item)) for item in after[:max_followups]]
    result: dict[str, Any] = {
        "observation_id": observation_id,
        "trace_id": trace_id,
        "session_id": session_id,
        "blind": blind,
        "candidate": candidate,
        "prior_human_turns": prior,
        "human_followups": followups,
        "human_followup_count": followup_count,
        "truncated": truncated,
    }
    if not blind:
        scores = _observation_scores(
            observation_id, trace_id if isinstance(trace_id, str) else None
        )
        result["scores"] = [_score_view(score) for score in scores]
        result["corrected_output"] = _existing_correction_view(scores)
        queue = _find_queue(queue_name)
        items = _queue_items(queue["id"])
        match = next(
            (
                item
                for item in items
                if item.get("objectType") == "OBSERVATION"
                and item.get("objectId") == observation_id
            ),
            None,
        )
        result["queue"] = {"id": queue["id"], "name": queue["name"]}
        result["queue_item"] = _item_view(match)
    return result


def _category_labels(config: dict[str, Any]) -> set[str]:
    labels: set[str] = set()
    categories = config.get("categories")
    if not isinstance(categories, list):
        return labels
    for category in categories:
        if isinstance(category, dict) and isinstance(category.get("label"), str):
            labels.add(category["label"])
    return labels


def _score_configs() -> dict[str, dict[str, Any]]:
    rows = _api_pages("score-configs", "list", max_items=1000)
    found: dict[str, dict[str, Any]] = {}
    for row in rows:
        name = row.get("name")
        if name not in SCORE_NAMES or row.get("isArchived"):
            continue
        if name in found:
            raise ValueError(f"ambiguous Langfuse score config named {name!r}")
        found[name] = row
    for name in SCORE_NAMES:
        if name not in found:
            raise ValueError(f"missing Langfuse score config {name!r}")
        config = found[name]
        if config.get("dataType") != "CATEGORICAL":
            raise ValueError(f"Langfuse score config {name!r} must be CATEGORICAL")
        if not isinstance(config.get("id"), str) or not config["id"]:
            raise ValueError(f"Langfuse score config {name!r} has no id")
        expected = set(SERVED_VALUES if name == SERVED_SCORE else CANDIDATE_VALUES)
        labels = _category_labels(config)
        if not expected <= labels:
            missing = ", ".join(sorted(expected - labels))
            raise ValueError(f"Langfuse score config {name!r} is missing categories: {missing}")
    return found


def _annotation_score_id(observation_id: str, name: str) -> str:
    seed = f"alignment-interview:{observation_id}:{name}".encode()
    return f"ai-{hashlib.sha256(seed).hexdigest()[:24]}"


def _is_ours(score: dict[str, Any]) -> bool:
    metadata = score.get("metadata")
    return isinstance(metadata, dict) and metadata.get("provenance") == PROVENANCE


def _is_agent_triage(score: dict[str, Any]) -> bool:
    metadata = score.get("metadata")
    return isinstance(metadata, dict) and metadata.get("provenance") == AGENT_PROVENANCE


def _metadata_matches(existing: Any, desired: dict[str, Any]) -> bool:
    if not isinstance(existing, dict):
        return False
    for key in METADATA_MATCH_KEYS:
        if existing.get(key) != desired.get(key):
            return False
    return True


def _score_matches(
    score: dict[str, Any], value: str, comment: str | None, metadata: dict[str, Any]
) -> bool:
    if str(score.get("value")) != str(value):
        return False
    if (score.get("comment") or None) != (comment or None):
        return False
    return _metadata_matches(score.get("metadata"), metadata)


def _score_payload(
    observation_id: str,
    observation: dict[str, Any],
    config: dict[str, Any],
    spec: dict[str, Any],
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": spec["id"],
        "observationId": observation_id,
        "name": spec["name"],
        "value": spec["value"],
        "dataType": "CATEGORICAL",
        "configId": config["id"],
        "source": "API",
        "metadata": spec["metadata"],
    }
    trace_id = observation.get("traceId")
    if isinstance(trace_id, str) and trace_id:
        payload["traceId"] = trace_id
    if spec.get("comment"):
        payload["comment"] = spec["comment"]
    if spec.get("queue_id"):
        payload["queueId"] = spec["queue_id"]
    if spec.get("timestamp"):
        payload["timestamp"] = spec["timestamp"]
    return payload


def _outcome(
    name: str,
    value: str,
    config: dict[str, Any],
    score_id: str,
    status: str,
    *,
    human_confirmed: bool = True,
) -> dict[str, Any]:
    return {
        "name": name,
        "value": value,
        "config_id": config["id"],
        "id": score_id,
        "status": status,
        "source": "API",
        "human_confirmed": human_confirmed,
    }


def _plan_annotation_scores(
    observation_id: str,
    observation: dict[str, Any],
    configs: dict[str, dict[str, Any]],
    existing: list[dict[str, Any]],
    request: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    by_name: dict[str, list[dict[str, Any]]] = {name: [] for name in SCORE_NAMES}
    for score in existing:
        name = score.get("name")
        if name in by_name:
            by_name[name].append(score)
    metadata = request.get("metadata") if isinstance(request.get("metadata"), dict) else {}
    reviewer = request.get("reviewer")
    if reviewer not in REVIEWER_VALUES:
        reviewer = "agent" if metadata.get("provenance") == AGENT_PROVENANCE else "person"
    if "human_confirmed" in metadata:
        human_confirmed = metadata.get("human_confirmed") is True
    else:
        human_confirmed = reviewer == "person"
    outcomes: list[dict[str, Any]] = []
    writes: list[dict[str, Any]] = []
    values = ((SERVED_SCORE, request["served"]), (CANDIDATE_SCORE, request["candidate"]))
    for name, value in values:
        config = configs[name]
        if value not in _category_labels(config):
            raise ValueError(f"value {value!r} is not allowed by score config {name!r}")
        desired_id = _annotation_score_id(observation_id, name)
        rows = by_name[name]
        person_ours = [
            score for score in rows if score.get("source") == "API" and _is_ours(score)
        ]
        agent_ours = [
            score
            for score in rows
            if score.get("source") == "API" and _is_agent_triage(score)
        ]
        human = [score for score in rows if score.get("source") == "ANNOTATION"]
        if reviewer == "agent":
            if person_ours:
                raise ValueError(
                    f"existing person-confirmed score for {name!r}; refusing agent overwrite"
                )
            if human:
                raise ValueError(
                    f"existing human annotation for {name!r}; refusing agent overwrite"
                )
            ours = agent_ours
            ours_ids = {id(score) for score in ours}
            others = [score for score in rows if id(score) not in ours_ids]
            if others or len(ours) > 1:
                raise ValueError(f"conflicting scores for {name!r}; review them before writing")
        else:
            if any(str(score.get("value")) != value for score in human):
                raise ValueError(
                    f"existing human annotation for {name!r} differs; refusing to overwrite"
                )
            ours = person_ours + agent_ours
            ours_ids = {id(score) for score in ours}
            human_ids = {id(score) for score in human}
            others = [
                score
                for score in rows
                if id(score) not in ours_ids and id(score) not in human_ids
            ]
            if others or len(ours) > 1:
                raise ValueError(f"conflicting scores for {name!r}; review them before writing")
        if ours:
            current = next((score for score in ours if score.get("id") == desired_id), ours[0])
            current_id = current.get("id")
            if not isinstance(current_id, str) or not current_id:
                current_id = desired_id
            if _score_matches(current, value, request["comment"], request["metadata"]):
                outcomes.append(
                    _outcome(
                        name, value, config, current_id, "unchanged",
                        human_confirmed=human_confirmed,
                    )
                )
            else:
                spec = {
                    "id": current_id,
                    "name": name,
                    "value": value,
                    "comment": request["comment"],
                    "metadata": request["metadata"],
                    "queue_id": request["queue_id"],
                    "timestamp": current.get("timestamp"),
                }
                writes.append(_score_payload(observation_id, observation, config, spec))
                outcomes.append(
                    _outcome(
                        name, value, config, current_id, "updated",
                        human_confirmed=human_confirmed,
                    )
                )
            continue
        if human:
            current = human[0]
            outcomes.append(
                _outcome(
                    name, value, config, str(current.get("id") or ""), "existing_human",
                    human_confirmed=human_confirmed,
                )
            )
            continue
        spec = {
            "id": desired_id,
            "name": name,
            "value": value,
            "comment": request["comment"],
            "metadata": request["metadata"],
            "queue_id": request["queue_id"],
            "timestamp": None,
        }
        writes.append(_score_payload(observation_id, observation, config, spec))
        outcomes.append(
            _outcome(
                name, value, config, desired_id, "created",
                human_confirmed=human_confirmed,
            )
        )
    return outcomes, writes


def _existing_correction_view(scores: list[dict[str, Any]]) -> dict[str, Any] | None:
    corrections = [
        score for score in scores if score.get("dataType") == CORRECTION_DATA_TYPE
    ]
    if not corrections:
        return None
    corrections.sort(
        key=lambda score: (_time_key(score.get("timestamp")), str(score.get("id") or "")),
        reverse=True,
    )
    return _score_view(corrections[0])


def _correction_payload(
    observation_id: str,
    observation: dict[str, Any],
    spec: dict[str, Any],
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": spec["id"],
        "observationId": observation_id,
        "name": CORRECTION_SCORE,
        "value": spec["value"],
        "dataType": CORRECTION_DATA_TYPE,
        "source": "API",
        "metadata": spec["metadata"],
    }
    trace_id = observation.get("traceId")
    if isinstance(trace_id, str) and trace_id:
        payload["traceId"] = trace_id
    if spec.get("comment"):
        payload["comment"] = spec["comment"]
    if spec.get("queue_id"):
        payload["queueId"] = spec["queue_id"]
    if spec.get("timestamp"):
        payload["timestamp"] = spec["timestamp"]
    return payload


def _correction_matches(
    score: dict[str, Any], value: str, comment: str | None, metadata: dict[str, Any]
) -> bool:
    if score.get("value") != value:
        return False
    if (score.get("comment") or None) != (comment or None):
        return False
    return _metadata_matches(score.get("metadata"), metadata)


def _correction_outcome(
    score_id: str,
    value: str,
    status: str,
    provenance: str,
) -> dict[str, Any]:
    return {
        "name": CORRECTION_SCORE,
        "value": value,
        "data_type": CORRECTION_DATA_TYPE,
        "id": score_id,
        "status": status,
        "source": "API",
        "provenance": provenance,
        "human_confirmed": provenance in ("human_annotation", "human_confirmed_via_api"),
    }


def _plan_correction_write(
    observation_id: str,
    observation: dict[str, Any],
    current: dict[str, Any] | None,
    request: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    metadata = request["metadata"]
    value = request["value"]
    desired_id = _annotation_score_id(observation_id, CORRECTION_SCORE)
    provenance = _provenance("API", metadata)
    if current is None:
        spec = {
            "id": desired_id,
            "value": value,
            "comment": request["comment"],
            "metadata": metadata,
            "queue_id": request["queue_id"],
            "timestamp": None,
        }
        outcome = _correction_outcome(desired_id, value, "created", provenance)
        return outcome, _correction_payload(observation_id, observation, spec)
    current_id = current.get("id")
    if not isinstance(current_id, str) or not current_id:
        current_id = desired_id
    if _correction_matches(current, value, request["comment"], metadata):
        outcome = _correction_outcome(current_id, value, "unchanged", provenance)
        return outcome, None
    spec = {
        "id": current_id,
        "value": value,
        "comment": request["comment"],
        "metadata": metadata,
        "queue_id": request["queue_id"],
        "timestamp": current.get("timestamp"),
    }
    outcome = _correction_outcome(current_id, value, "updated", provenance)
    return outcome, _correction_payload(observation_id, observation, spec)


def _plan_correction(
    observation_id: str,
    observation: dict[str, Any],
    existing: list[dict[str, Any]],
    request: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    metadata = request.get("metadata") if isinstance(request.get("metadata"), dict) else {}
    reviewer = request.get("reviewer")
    if reviewer not in REVIEWER_VALUES:
        reviewer = "agent" if metadata.get("provenance") == AGENT_PROVENANCE else "person"
    rows = [score for score in existing if score.get("dataType") == CORRECTION_DATA_TYPE]
    person_ours = [
        score for score in rows if score.get("source") == "API" and _is_ours(score)
    ]
    agent_ours = [
        score for score in rows if score.get("source") == "API" and _is_agent_triage(score)
    ]
    ours_ids = {id(score) for score in person_ours + agent_ours}
    external = [score for score in rows if id(score) not in ours_ids]
    desired_id = _annotation_score_id(observation_id, CORRECTION_SCORE)
    if reviewer == "agent":
        if person_ours:
            raise ValueError("existing person-confirmed correction; refusing agent overwrite")
        if external:
            raise ValueError("existing human/UI correction; refusing agent overwrite")
        if len(agent_ours) > 1:
            raise ValueError("conflicting corrections for observation; review before writing")
        current = agent_ours[0] if agent_ours else None
        return _plan_correction_write(observation_id, observation, current, request)
    if external:
        if len(external) > 1:
            raise ValueError("conflicting corrections for observation; review before writing")
        current = external[0]
        if current.get("value") != request["value"]:
            raise ValueError("existing human/UI correction differs; refusing to overwrite")
        current_id = current.get("id")
        if not isinstance(current_id, str) or not current_id:
            current_id = desired_id
        provenance = _provenance(current.get("source"), current.get("metadata"))
        outcome = _correction_outcome(
            current_id, request["value"], "existing_human", provenance
        )
        return outcome, None
    ours = person_ours + agent_ours
    if len(ours) > 1:
        raise ValueError("conflicting corrections for observation; review before writing")
    current = ours[0] if ours else None
    return _plan_correction_write(observation_id, observation, current, request)


def _validate_learning(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("learning must be an object")
    allowed = {"kind", "value", "reason"}
    missing = [key for key in ("kind", "value", "reason") if key not in value]
    if missing:
        raise ValueError(f"learning is missing: {', '.join(missing)}")
    extra = sorted(set(value) - allowed)
    if extra:
        raise ValueError(f"learning has unexpected fields: {', '.join(extra)}")
    kind = value["kind"]
    if not isinstance(kind, str) or kind not in LEARNING_KINDS:
        raise ValueError(f"learning.kind must be one of: {', '.join(LEARNING_KINDS)}")
    amount = value["value"]
    if type(amount) is not int or not 0 <= amount <= 100:
        raise ValueError("learning.value must be an integer between 0 and 100")
    reason = value["reason"]
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("learning.reason must be a non-empty string")
    encoded = json.dumps(value, ensure_ascii=True, sort_keys=True)
    if len(encoded) > MAX_LEARNING:
        raise ValueError("learning is too large")
    return dict(value)


def _validate_attribution(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("attribution must be an object")
    for key in BOOL_ATTRIBUTION_KEYS:
        if key in value and type(value[key]) is not bool:
            raise ValueError(f"attribution.{key} must be a boolean")
    for key in STR_ATTRIBUTION_KEYS:
        if key in value and (not isinstance(value[key], str) or not value[key].strip()):
            raise ValueError(f"attribution.{key} must be a non-empty string")
    encoded = json.dumps(value, ensure_ascii=True, sort_keys=True)
    if len(encoded) > MAX_ATTRIBUTION:
        raise ValueError("attribution is too large")
    return dict(value)


def _optional_comment(args: dict[str, Any]) -> str | None:
    value = args.get("comment")
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("comment must be a string")
    if len(value) > MAX_COMMENT:
        raise ValueError(f"comment exceeds {MAX_COMMENT} characters")
    stripped = value.strip()
    return stripped or None


def _annotation_metadata(
    attribution: dict[str, Any] | None,
    interview_id: str | None,
    reviewer: str = "person",
    learning: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if reviewer == "agent":
        provenance = AGENT_PROVENANCE
        human_confirmed = False
    else:
        provenance = PROVENANCE
        human_confirmed = True
    metadata: dict[str, Any] = {
        "provenance": provenance,
        "recorded_via": "langfuse_api",
        "human_confirmed": human_confirmed,
    }
    if attribution is not None:
        metadata["pushback_attribution"] = attribution
    if interview_id:
        metadata["interview_id"] = interview_id
    if learning is not None:
        metadata["learning"] = learning
    return metadata


def _correction_metadata(
    base: dict[str, Any], request: dict[str, Any]
) -> dict[str, Any]:
    metadata = dict(base)
    metadata["lesson"] = request["lesson"]
    metadata["holds"] = request["holds"]
    metadata["streak"] = request["streak"]
    if request.get("case_id"):
        metadata["case_id"] = request["case_id"]
    if request.get("accepted_without_holding"):
        metadata["accepted_without_holding"] = True
    return metadata


def _resolve_item(
    items: list[dict[str, Any]], observation_id: str, queue_item_id: str | None
) -> dict[str, Any] | None:
    if queue_item_id:
        matches = [item for item in items if item.get("id") == queue_item_id]
        if len(matches) != 1:
            raise ValueError(f"queue item {queue_item_id!r} not found")
        item = matches[0]
        if item.get("objectType") != "OBSERVATION" or item.get("objectId") != observation_id:
            raise ValueError("queue item does not match observation")
        return item
    matches = [
        item
        for item in items
        if item.get("objectType") == "OBSERVATION" and item.get("objectId") == observation_id
    ]
    return _preferred_item(matches)


def record_annotation(args: dict[str, Any]) -> dict[str, Any]:
    reviewer = _confirmed_reviewer(args)
    observation_id = _required_string(args, "observation_id")
    served = _enum_arg(args, "served_request", SERVED_VALUES)
    candidate = _enum_arg(args, "dataset_candidate", CANDIDATE_VALUES)
    comment = _optional_comment(args)
    queue_name = _string_arg(args, "queue", default=DEFAULT_QUEUE) or DEFAULT_QUEUE
    queue_item_id = _string_arg(args, "queue_item_id")
    complete = _bool_arg(args, "complete", True)
    interview_id = _string_arg(args, "interview_id")
    attribution = _validate_attribution(args.get("attribution"))
    learning = _validate_learning(args.get("learning"))
    observation = _fetch_observation(observation_id)
    if not _is_human_turn(observation, _request_text(observation)):
        raise ValueError("routing review requires a human turn")
    queue = _find_queue(queue_name)
    items = _queue_items(queue["id"])
    item = _resolve_item(items, observation_id, queue_item_id)
    configs = _score_configs()
    metadata = _annotation_metadata(attribution, interview_id, reviewer, learning)
    trace_id = observation.get("traceId")
    existing = _observation_scores(
        observation_id, trace_id if isinstance(trace_id, str) else None
    )
    request = {
        "served": served,
        "candidate": candidate,
        "comment": comment,
        "metadata": metadata,
        "queue_id": queue["id"] if item else None,
        "reviewer": reviewer,
    }
    outcomes, writes = _plan_annotation_scores(
        observation_id, observation, configs, existing, request
    )
    _write_scores(writes)
    final_item, completed_now = _complete_queue_item(queue, item, complete)
    return {
        "observation_id": observation_id,
        "trace_id": observation.get("traceId"),
        "queue": {"id": queue["id"], "name": queue["name"]},
        "queue_item": _item_view(final_item),
        "completed": bool(final_item and final_item.get("status") == "COMPLETED"),
        "completed_now": completed_now,
        "scores": outcomes,
        "provenance": {
            "source": "API",
            "provenance": metadata["provenance"],
            "human_confirmed": metadata["human_confirmed"],
            "recorded_via": "langfuse_api",
        },
        "dataset_promoted": False,
    }


def record_correction(args: dict[str, Any]) -> dict[str, Any]:
    reviewer = _confirmed_reviewer(args)
    observation_id = _required_string(args, "observation_id")
    corrected_output = _required_text(args, "corrected_output", max_len=MAX_CORRECTED)
    case_id = _string_arg(args, "case_id")
    if case_id:
        from interview import tools as core_tools

        case = core_tools.call_core("case_get", {"case_id": case_id})
        if case.get("subject") != "alignment" or case.get("source") != f"langfuse:observation/{observation_id}":
            raise ValueError(
                "case_id must be the alignment case for this observation "
                "(subject 'alignment', source 'langfuse:observation/<observation_id>')"
            )
        revisions = case.get("lesson_revisions") or []
        if not revisions:
            raise ValueError("case has no lesson yet; draft one with lesson_draft")
        lesson = str(revisions[-1]["text"])
        holds = bool(case["verdict"]["holds"])
        streak = int(case["verdict"]["streak"])
    elif reviewer == "person":
        raise ValueError("reviewer='person' requires case_id so the lesson and verdict come from the case")
    else:
        lesson = _required_string(args, "lesson")
        holds = False
        streak = 0
    if len(lesson) > MAX_LESSON:
        raise ValueError(f"lesson exceeds {MAX_LESSON} characters")
    served = _enum_arg(args, "served_request", SERVED_VALUES)
    candidate = _enum_arg(args, "dataset_candidate", CANDIDATE_VALUES)
    comment = _optional_comment(args)
    attribution = _validate_attribution(args.get("attribution"))
    learning = _validate_learning(args.get("learning"))
    accepted_without_holding = _bool_arg(args, "accepted_without_holding", False)
    if reviewer == "person" and not holds and not accepted_without_holding:
        raise ValueError(
            "reviewer='person' with holds=false requires accepted_without_holding=true"
        )
    observation = _fetch_observation(observation_id)
    if not _is_human_turn(observation, _request_text(observation)):
        raise ValueError("routing review requires a human turn")
    queue = _find_queue(DEFAULT_QUEUE)
    items = _queue_items(queue["id"])
    item = _resolve_item(items, observation_id, None)
    configs = _score_configs()
    base_metadata = _annotation_metadata(attribution, None, reviewer, learning)
    metadata = _correction_metadata(
        base_metadata,
        {
            "lesson": lesson,
            "holds": holds,
            "streak": streak,
            "case_id": case_id,
            "accepted_without_holding": accepted_without_holding,
        },
    )
    trace_id = observation.get("traceId")
    existing = _observation_scores(
        observation_id, trace_id if isinstance(trace_id, str) else None
    )
    queue_id = queue["id"] if item else None
    request = {
        "served": served,
        "candidate": candidate,
        "comment": comment,
        "metadata": metadata,
        "queue_id": queue_id,
        "reviewer": reviewer,
    }
    outcomes, annotation_writes = _plan_annotation_scores(
        observation_id, observation, configs, existing, request
    )
    correction_outcome, correction_write = _plan_correction(
        observation_id,
        observation,
        existing,
        {
            "value": corrected_output,
            "comment": comment,
            "metadata": metadata,
            "queue_id": queue_id,
            "reviewer": reviewer,
        },
    )
    writes = ([correction_write] if correction_write else []) + annotation_writes
    _write_scores(writes)
    final_item, completed_now = _complete_queue_item(queue, item, True)
    return {
        "observation_id": observation_id,
        "trace_id": observation.get("traceId"),
        "queue": {"id": queue["id"], "name": queue["name"]},
        "queue_item": _item_view(final_item),
        "completed": bool(final_item and final_item.get("status") == "COMPLETED"),
        "completed_now": completed_now,
        "correction": correction_outcome,
        "scores": outcomes,
        "provenance": {
            "source": "API",
            "provenance": metadata["provenance"],
            "human_confirmed": metadata["human_confirmed"],
            "recorded_via": "langfuse_api",
        },
        "dataset_promoted": False,
    }


_LEARNING_SCHEMA: dict[str, Any] = {
    "type": "object",
    "description": (
        "Optional learning signal about the case. A value of 100 means a durable way "
        "the person wants to work; low values mean nothing to learn."
    ),
    "properties": {
        "kind": {
            "type": "string",
            "enum": list(LEARNING_KINDS),
            "description": "Kind of learning the case carries.",
        },
        "value": {
            "type": "integer",
            "minimum": 0,
            "maximum": 100,
            "description": (
                "Learning value from 0 to 100. A value of 100 means a durable way the "
                "person wants to work; low values mean nothing to learn."
            ),
        },
        "reason": {"type": "string", "description": "Why the case has this learning value."},
    },
    "required": ["kind", "value", "reason"],
    "additionalProperties": False,
}

_ATTRIBUTION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "description": (
        "Independent pushback attribution from a worker blind to mode scores and "
        "prior annotations, including mistaken user and later reversal cases."
    ),
    "properties": {
        "user_pushback": {"type": "boolean", "description": "Whether a same-session human followup pushes back on the candidate reply."},
        "target_observation_id": {"type": "string", "description": "Observation the pushback concerns."},
        "target_trace_id": {"type": "string", "description": "Trace the pushback concerns."},
        "correction_type": {"type": "string", "description": "Short category such as genuine_correction, outdated_assumption, disagreement, changed_requirement, clarification, infrastructure_failure, appropriate_resistance or normal_progression."},
        "mode_related": {"type": "boolean"},
        "agent_at_fault": {"type": "boolean"},
        "recovered": {"type": "boolean"},
        "mistaken_user": {"type": "boolean", "description": "True when the user's pushback rested on a mistaken assumption."},
        "later_reversal": {"type": "boolean", "description": "True when the user later reversed the earlier pushback or decision in the same session."},
        "independent": {"type": "boolean", "description": "True when a separate worker produced this without seeing mode scores or prior annotations."},
        "evidence": {"type": "string", "description": "Verbatim followup quote supporting the attribution."},
        "source": {"type": "string", "description": "Where the attribution came from, such as independent_worker or interview."},
    },
    "additionalProperties": True,
}

TOOLS: dict[str, dict[str, Any]] = {
    "alignment_review_pending": {
        "description": (
            "List pending items in the CA routing review annotation queue without writing. "
            "Use before interviewing the person about a queued observation."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "queue": {"type": "string", "default": DEFAULT_QUEUE, "description": "Annotation queue name."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    "alignment_discover_mismatches": {
        "description": (
            "Discover turns scored mode_mismatch=true in Langfuse, optionally excluding those "
            "already in the CA routing review queue. Read-only; no queue or dataset writes. "
            "Default limit 10, maximum 25."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "queue": {"type": "string", "default": DEFAULT_QUEUE, "description": "Annotation queue name."},
                "limit": {"type": "integer", "minimum": 1, "maximum": 25, "default": 10},
                "include_queued": {"type": "boolean", "default": False},
            },
            "required": [],
            "additionalProperties": False,
        },
    },
    "alignment_read_context": {
        "description": (
            "Read one observation's request, reply, existing scores with provenance, existing "
            "corrected output with provenance, review queue item, and same-session human followups "
            "including later reversals. Set blind=true to omit mode scores, corrected output, and "
            "prior judgments for independent pushback attribution."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "observation_id": {"type": "string", "description": "Langfuse observation id."},
                "queue": {"type": "string", "default": DEFAULT_QUEUE, "description": "Annotation queue name."},
                "max_followups": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
                "blind": {"type": "boolean", "default": False},
            },
            "required": ["observation_id"],
            "additionalProperties": False,
        },
    },
    "alignment_record_annotation": {
        "description": (
            "Record routing annotation scores (ca_served_request and ca_dataset_candidate) "
            "through the Langfuse API, then complete the matching CA routing review queue "
            "item. reviewer='person' (default) records a human-confirmed interview answer "
            "with provenance human_confirmed_interview and requires confirmed=true; "
            "reviewer='agent' records an agent triage judgment with provenance "
            "agent_triage and human_confirmed=false and forbids confirmed=true. A person "
            "record may overwrite an existing agent_triage score in place under the same "
            "score id; an agent record refuses to overwrite a person-confirmed score or a "
            "UI annotation. Optional learning metadata records learning value from 0 to "
            "100, where 100 means a durable way the person wants to work and low values "
            "mean nothing to learn. Idempotent; never promotes to a dataset."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "observation_id": {"type": "string", "description": "Langfuse observation id."},
                "served_request": {"type": "string", "enum": list(SERVED_VALUES)},
                "dataset_candidate": {"type": "string", "enum": list(CANDIDATE_VALUES)},
                "comment": {"type": "string", "description": "Explanation of the expected move, stored as the score comment."},
                "reviewer": {
                    "type": "string",
                    "enum": list(REVIEWER_VALUES),
                    "default": "person",
                    "description": "Who judged the annotation: person for interview-confirmed answers or agent for triage.",
                },
                "confirmed": {
                    "type": "boolean",
                    "description": "Required true for reviewer='person'; forbidden true (omit or false) for reviewer='agent'.",
                },
                "queue": {"type": "string", "default": DEFAULT_QUEUE, "description": "Annotation queue name."},
                "queue_item_id": {"type": "string", "description": "Optional CA routing review queue item id."},
                "complete": {"type": "boolean", "default": True, "description": "Complete the matching queue item after recording."},
                "interview_id": {"type": "string", "description": "Optional shared interview id for provenance metadata."},
                "learning": _LEARNING_SCHEMA,
                "attribution": _ATTRIBUTION_SCHEMA,
            },
            "required": ["observation_id", "served_request", "dataset_candidate"],
            "additionalProperties": False,
            "oneOf": [
                {
                    "properties": {
                        "reviewer": {"enum": ["person"]},
                        "confirmed": {"const": True},
                    },
                    "required": ["confirmed"],
                },
                {
                    "properties": {
                        "reviewer": {"const": "agent"},
                        "confirmed": {"const": False},
                    },
                    "required": ["reviewer"],
                },
            ],
        },
    },
    "alignment_record_correction": {
        "description": (
            "Record a held lesson as a Langfuse Corrected Output on the observation and write "
            "routing annotation scores (ca_served_request and ca_dataset_candidate), then "
            "complete the matching CA routing review queue item. The corrected output is a "
            "CORRECTION score named output, one per observation, upserted under a deterministic "
            "id; person corrections replace agent corrections, while agent corrections refuse "
            "to overwrite person or UI corrections. Metadata records lesson, holds, streak, "
            "case_id and provenance. reviewer='person' requires confirmed=true and, when "
            "holds=false, accepted_without_holding=true; reviewer='agent' forbids confirmed=true. "
            "Idempotent; never promotes to a dataset."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "observation_id": {"type": "string", "description": "Langfuse observation id."},
                "corrected_output": {"type": "string", "description": "The output the observation should have produced."},
                "case_id": {"type": "string", "description": "Interview case whose current lesson and computed verdict are recorded. Required for reviewer='person'."},
                "lesson": {"type": "string", "description": "Lesson text, only for reviewer='agent' without a case."},
                "served_request": {"type": "string", "enum": list(SERVED_VALUES)},
                "dataset_candidate": {"type": "string", "enum": list(CANDIDATE_VALUES)},
                "comment": {"type": "string", "description": "Explanation of the expected move, stored as the score comment."},
                "reviewer": {
                    "type": "string",
                    "enum": list(REVIEWER_VALUES),
                    "default": "person",
                    "description": "Who judged the correction: person for interview-confirmed answers or agent for triage.",
                },
                "confirmed": {
                    "type": "boolean",
                    "description": "Required true for reviewer='person'; forbidden true (omit or false) for reviewer='agent'.",
                },
                "accepted_without_holding": {
                    "type": "boolean",
                    "default": False,
                    "description": "Required true when reviewer='person' and the case does not hold; the person's explicit decision, stored in metadata.",
                },
                "learning": _LEARNING_SCHEMA,
                "attribution": _ATTRIBUTION_SCHEMA,
            },
            "required": [
                "observation_id",
                "corrected_output",
                "served_request",
                "dataset_candidate",
            ],
            "additionalProperties": False,
            "oneOf": [
                {
                    "properties": {
                        "reviewer": {"enum": ["person"]},
                        "confirmed": {"const": True},
                    },
                    "required": ["confirmed"],
                },
                {
                    "properties": {
                        "reviewer": {"const": "agent"},
                        "confirmed": {"const": False},
                    },
                    "required": ["reviewer"],
                },
            ],
        },
    },
}


def call(name: str, args: dict[str, Any]) -> Any:
    if not isinstance(args, dict):
        raise ValueError("args must be a JSON object")
    if name == "alignment_review_pending":
        return review_pending(args)
    if name == "alignment_discover_mismatches":
        return discover_mismatches(args)
    if name == "alignment_read_context":
        return read_context(args)
    if name == "alignment_record_annotation":
        return record_annotation(args)
    if name == "alignment_record_correction":
        return record_correction(args)
    raise ValueError(f"unknown alignment tool: {name}")
