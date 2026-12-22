"""Classify recent Langfuse turns with local Laya and score mode mismatches."""

import argparse
import hashlib
import json
import subprocess
import urllib.request
from datetime import UTC, datetime, timedelta
from typing import Any

TURN_NAMES = ("Hermes turn", "opencode.turn")
GENERATION_NAME = "opencode.generation"
OPENCODE_TURN = "opencode.turn"
HERMES_TURN = "Hermes turn"
DEFAULT_CLASSIFIER = "ca-mode-radar"
DEFAULT_LAYA_URL = "http://127.0.0.1:18091"
MAX_TEXT_CHARS = 4000
MAX_PAGES = 200
MAX_ROWS = 20000
MAX_RECOVERIES = 500
MODES = frozenset({"execution", "scaffolding", "diagnosis", "support"})
SCORE_NAMES = ("requested_mode", "delivered_mode", "mode_mismatch")
GENERATION_TYPE = "GENERATION"
BACKFILL_SOURCES = ("opencode", "hermes")
SOURCE_KEY = "attributes.asq.source"


def langfuse_api(resource: str, action: str, *args: str) -> dict[str, Any]:
    result = subprocess.run(
        ["langfuse", "api", resource, action, *args, "--json"],
        text=True,
        capture_output=True,
        timeout=120,
        check=False,
    )
    if result.returncode:
        raise SystemExit(f"Langfuse {resource} {action} failed: exit {result.returncode}")
    envelope = json.loads(result.stdout)
    if envelope["status"] not in (200, 201, 202):
        suffix = "; check partial writes" if envelope["status"] == 207 else ""
        raise SystemExit(
            f"Langfuse {resource} {action}: HTTP {envelope['status']}{suffix}: {json.dumps(envelope.get('body'))}"
        )
    return envelope["body"]


def window_start(hours: int) -> str:
    if hours < 1:
        raise ValueError("--hours must be at least 1")
    return (datetime.now(UTC) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def list_paginated(resource: str, *args: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    cursor: str | None = None
    seen: set[str] = set()
    pages = 0
    while True:
        if pages >= MAX_PAGES:
            raise SystemExit(f"Langfuse pagination exceeded {MAX_PAGES} pages for {resource}; reduce --hours")
        pages += 1
        extra = ["--limit", "100"] + (["--cursor", cursor] if cursor else [])
        body = langfuse_api(resource, "list", *args, *extra)
        data = body.get("data", [])
        if not isinstance(data, list):
            raise SystemExit(f"Langfuse {resource} list needs a data array")
        rows.extend(data)
        if len(rows) > MAX_ROWS:
            raise SystemExit(f"Too many {resource}; reduce --hours")
        cursor = (body.get("meta") or {}).get("cursor")
        if not cursor:
            return rows
        if cursor in seen:
            raise SystemExit(f"Repeated pagination cursor for {resource}")
        seen.add(cursor)


def output_visible(value: Any) -> bool:
    try:
        return bool(visible_text(value))
    except RecursionError:
        return True


def source_of(observation: dict[str, Any]) -> str | None:
    metadata = observation.get("metadata")
    if isinstance(metadata, dict):
        source = metadata.get(SOURCE_KEY)
        if isinstance(source, str) and source.strip():
            return source.strip()
    return None


def generation_answer(trace_id: str, since: str) -> str:
    rows = list_paginated(
        "observations",
        "--trace-id",
        trace_id,
        "--from-start-time",
        since,
        "--fields",
        "core,basic,io",
    )
    for row in sorted(rows, key=lambda item: item.get("startTime") or "", reverse=True):
        if row.get("traceId") != trace_id:
            continue
        if row.get("type") != GENERATION_TYPE and row.get("name") != GENERATION_NAME:
            continue
        text = visible_text(row.get("output"))
        if text:
            return text
    return ""


def fetch_turns(
    hours: int, fetch_failures: list[int] | None = None, since: str | None = None
) -> list[dict[str, Any]]:
    since = since or window_start(hours)
    turns: list[dict[str, Any]] = []
    for name in TURN_NAMES:
        turns.extend(
            list_paginated(
                "observations",
                "--name",
                name,
                "--from-start-time",
                since,
                "--fields",
                "core,basic,io",
            )
        )
    for source in BACKFILL_SOURCES:
        filters = [
            {"type": "boolean", "column": "isRootObservation", "operator": "=", "value": True},
            {"type": "stringObject", "column": "metadata", "key": SOURCE_KEY, "operator": "=", "value": source},
        ]
        turns.extend(
            list_paginated(
                "observations",
                "--filter",
                json.dumps(filters),
                "--from-start-time",
                since,
                "--fields",
                "core,basic,io,metadata",
            )
        )
    seen_ids: set[str] = set()
    unique_turns: list[dict[str, Any]] = []
    for obs in turns:
        obs_id = obs.get("id")
        if isinstance(obs_id, str) and obs_id:
            if obs_id in seen_ids:
                continue
            seen_ids.add(obs_id)
        unique_turns.append(obs)
    turns = unique_turns
    missing = [
        obs
        for obs in turns
        if (obs.get("name") == OPENCODE_TURN or source_of(obs) == "opencode")
        and obs.get("traceId")
        and not output_visible(obs.get("output"))
    ]
    answers: dict[str, str] = {}
    failures = 0
    for index, obs in enumerate(missing):
        trace_id = obs["traceId"]
        if trace_id not in answers:
            if len(answers) >= MAX_RECOVERIES:
                failures += len(
                    {item["traceId"] for item in missing[index:] if item["traceId"] not in answers}
                )
                break
            try:
                answers[trace_id] = generation_answer(trace_id, since)
            except (Exception, SystemExit):
                answers[trace_id] = ""
                failures += 1
        if answers[trace_id]:
            obs["output"] = answers[trace_id]
    if fetch_failures is not None:
        fetch_failures.append(failures)
    return turns


def fetch_existing_scores(hours: int, since: str | None = None) -> set[Any]:
    rows = list_paginated(
        "scores",
        "--name",
        ",".join(SCORE_NAMES),
        "--fields",
        "subject",
        "--from-timestamp",
        since or window_start(hours),
    )
    existing: set[Any] = set()
    for row in rows:
        if row.get("id"):
            existing.add(row["id"])
        subject = row.get("subject")
        if isinstance(subject, dict) and subject.get("kind") == "observation" and subject.get("id"):
            existing.add((subject["id"], row.get("name")))
    return existing


def visible_text(value: Any) -> str:
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except ValueError:
            return value.strip()
        if isinstance(parsed, (dict, list)):
            return visible_text(parsed)
        return value.strip()
    if isinstance(value, list):
        return "\n".join(text for text in map(visible_text, value) if text)
    if isinstance(value, dict):
        if value.get("type") == "reasoning":
            return ""
        for key in ("content", "text"):
            if value.get(key):
                text = visible_text(value[key])
                if text:
                    return text
        return ""
    return ""


def truncate_middle(text: str, limit: int = MAX_TEXT_CHARS) -> str:
    if len(text) <= limit:
        return text
    marker = "\n[... truncated ...]\n"
    head = limit // 2
    tail = limit - head - len(marker)
    return text[:head] + marker + text[-tail:]


def build_state(observation: dict[str, Any]) -> str | None:
    user_text = truncate_middle(visible_text(observation.get("input")))
    assistant_text = visible_text(observation.get("output"))
    if (observation.get("name") == HERMES_TURN or source_of(observation) == "hermes") and assistant_text.strip() == "NO_REPLY":
        assistant_text = ""
    assistant_text = truncate_middle(assistant_text)
    if not user_text or not assistant_text:
        return None
    return f"USER:\n{user_text}\n\nASSISTANT:\n{assistant_text}"


def extract_label(answer: Any) -> str | None:
    if isinstance(answer, str):
        return answer.strip() or None
    if isinstance(answer, dict):
        for key in ("value", "label", "choice", "answer"):
            val = answer.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return None


def normalize_label(answer: Any) -> str | None:
    label = extract_label(answer)
    if label is None:
        return None
    normalized = label.strip().lower()
    return normalized if normalized in MODES else None


def classify_turn(laya_url: str, classifier: str, state: str) -> tuple[str | None, str | None]:
    payload = json.dumps(
        {"model": "laya", "classifier": classifier, "state": state},
        ensure_ascii=True,
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{laya_url.rstrip('/')}/v1/systemone",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    answers = data.get("answers", {})
    return normalize_label(answers.get("requested_mode")), normalize_label(answers.get("delivered_mode"))


def score_id(observation_id: str, name: str) -> str:
    digest = hashlib.sha256(f"mode-radar:{observation_id}:{name}".encode()).hexdigest()[:24]
    return f"mr-{digest}"


def existing_score_names(observation_id: str, existing: set[Any]) -> set[str]:
    return {
        name
        for name in SCORE_NAMES
        if score_id(observation_id, name) in existing or (observation_id, name) in existing
    }


def build_scores(
    observation: dict[str, Any],
    requested_mode: str,
    delivered_mode: str,
) -> list[dict[str, Any]]:
    requested = normalize_label(requested_mode)
    delivered = normalize_label(delivered_mode)
    if requested is None or delivered is None:
        raise ValueError(f"invalid mode label(s): {requested_mode!r}, {delivered_mode!r}")
    obs_id = observation["id"]
    trace_id = observation.get("traceId")
    base: dict[str, Any] = {"observationId": obs_id}
    if trace_id:
        base["traceId"] = trace_id
    mismatch = 1 if requested != delivered else 0
    return [
        {
            **base,
            "id": score_id(obs_id, "requested_mode"),
            "name": "requested_mode",
            "dataType": "CATEGORICAL",
            "value": requested,
        },
        {
            **base,
            "id": score_id(obs_id, "delivered_mode"),
            "name": "delivered_mode",
            "dataType": "CATEGORICAL",
            "value": delivered,
        },
        {
            **base,
            "id": score_id(obs_id, "mode_mismatch"),
            "name": "mode_mismatch",
            "dataType": "BOOLEAN",
            "value": mismatch,
        },
    ]


def write_scores(scores: list[dict[str, Any]]) -> None:
    langfuse_api("scores", "create", "--body-json", json.dumps(scores, ensure_ascii=True))


def run(hours: int, laya_url: str, classifier: str, dry_run: bool) -> dict[str, int]:
    fetch_failures: list[int] = []
    since = window_start(hours)
    turns = fetch_turns(hours, fetch_failures, since)
    existing = fetch_existing_scores(hours, since)
    scored = 0
    mismatches = 0
    skipped = 0
    failed = sum(fetch_failures)
    already_scored = 0
    for obs in turns:
        present = existing_score_names(obs.get("id", ""), existing)
        if len(present) == len(SCORE_NAMES):
            already_scored += 1
            continue
        try:
            state = build_state(obs)
            if state is None:
                skipped += 1
                continue
            raw_req, raw_del = classify_turn(laya_url, classifier, state)
            req_mode, del_mode = normalize_label(raw_req), normalize_label(raw_del)
            if not req_mode or not del_mode:
                skipped += 1
                continue
            scores = build_scores(obs, req_mode, del_mode)
            if not dry_run:
                write_scores(scores)
                existing.update(score["id"] for score in scores)
        except (Exception, SystemExit):
            failed += 1
            continue
        if req_mode != del_mode:
            mismatches += 1
        scored += 1
    return {
        "turns": len(turns),
        "scored": scored,
        "mismatches": mismatches,
        "skipped": skipped,
        "failed": failed,
        "already_scored": already_scored,
    }


def positive_hours(value: str) -> int:
    hours = int(value)
    if hours < 1:
        raise argparse.ArgumentTypeError("--hours must be at least 1")
    return hours


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Score recent Langfuse turns with local Laya.")
    parser.add_argument("--hours", type=positive_hours, default=24, help="Lookback window in hours.")
    parser.add_argument("--laya-url", default=DEFAULT_LAYA_URL, help="Local Laya gateway URL.")
    parser.add_argument("--classifier", default=DEFAULT_CLASSIFIER, help="Laya classifier name.")
    parser.add_argument("--dry-run", action="store_true", help="Classify without writing scores.")
    args = parser.parse_args(argv)
    summary = run(args.hours, args.laya_url, args.classifier, args.dry_run)
    print(json.dumps(summary, ensure_ascii=True))
    if summary["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
