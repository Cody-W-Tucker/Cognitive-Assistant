"""Read Langfuse observations deterministically as visible evidence."""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any

TIMEOUT = 60
PAGE = 100
ATTEMPTS = 4
WINDOW = timedelta(days=1)
MAX_PAGES = 200
MAX_ROWS = 20_000
MAX_RANGE = timedelta(days=90)
MAX_RECOVERIES = 500
OBSERVATIONS = "/api/public/v2/observations"
OPENCODE_TURN = "opencode.turn"
PI_TURN = "Conversational Turn"
TURNS = (OPENCODE_TURN, "Hermes turn", PI_TURN)
GENERATION = "opencode.generation"
GENERATION_TYPE = "GENERATION"
PROMPT_VERSIONS = "promptVersions"
HARNESSES = {OPENCODE_TURN: "opencode", "Hermes turn": "hermes", PI_TURN: "pi"}
MESSAGE_KEYS = ("role", "type", "content", "text")
ROOT_FIELDS = "core,basic,io,metadata,prompt,trace_context"
VERSION_FIELDS = "core,basic,metadata,prompt,trace_context"


class Failure(RuntimeError):
    pass


def now() -> datetime:
    return datetime.now(timezone.utc)


def moment(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise Failure(f"{value} needs a timezone")
    return parsed


def fetch(query: dict[str, str]) -> dict[str, Any]:
    names = ("LANGFUSE_BASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        raise Failure(f"set {', '.join(missing)}")
    base, public, secret = (os.environ[name] for name in names)
    request = urllib.request.Request(f"{base.rstrip('/')}{OBSERVATIONS}?{urllib.parse.urlencode(query)}")
    request.add_header("Authorization", "Basic " + base64.b64encode(f"{public}:{secret}".encode()).decode())
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == ATTEMPTS:
                raise Failure(f"Langfuse returned HTTP {error.code} for {OBSERVATIONS}") from error
        except (OSError, json.JSONDecodeError) as error:
            if attempt == ATTEMPTS:
                raise Failure(f"cannot read {OBSERVATIONS}: {error}") from error
        time.sleep(2**attempt)
    raise Failure(f"cannot read {OBSERVATIONS}")


def all_pages(query: dict[str, str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    current = dict(query)
    seen: set[str] = set()
    pages = 0
    while True:
        if pages >= MAX_PAGES:
            raise Failure(f"Langfuse pagination exceeded {MAX_PAGES} pages; narrow the query")
        pages += 1
        page = fetch(current)
        if not isinstance(page, dict) or not isinstance(page.get("data"), list):
            raise Failure("Langfuse observation page needs a data array")
        rows.extend(page["data"])
        if len(rows) > MAX_ROWS:
            raise Failure(f"Langfuse returned more than {MAX_ROWS} observations; narrow the query")
        cursor = (page.get("meta") or {}).get("cursor")
        if not cursor:
            return rows
        if cursor in seen:
            raise Failure("Langfuse returned a repeated pagination cursor")
        seen.add(cursor)
        current["cursor"] = cursor


def observations(since: datetime, fields: str, *conditions: tuple[str, str, Any],
                 end: datetime | None = None) -> list[dict[str, Any]]:
    filters = [
        {"type": "boolean" if type(value) is bool else "string",
         "column": column, "operator": operator, "value": value}
        for column, operator, value in conditions
    ]
    rows: list[dict[str, Any]] = []
    stop = now() if end is None else end
    while since < stop:
        until = min(since + WINDOW, stop)
        query = {"limit": str(PAGE), "fields": fields, "fromStartTime": since.isoformat(),
                 "toStartTime": until.isoformat(), "filter": json.dumps(filters)}
        if "metadata" in fields.split(","):
            query["expandMetadata"] = PROMPT_VERSIONS
        rows.extend(all_pages(query))
        if len(rows) > MAX_ROWS:
            raise Failure(f"Langfuse returned more than {MAX_ROWS} observations; narrow the query")
        since = until
    return rows


def _message(value: Any) -> bool:
    return isinstance(value, dict) and any(key in value for key in MESSAGE_KEYS)


def plain(value: Any) -> str:
    """The visible text of a message, without reasoning."""
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except ValueError:
            return value
        if _message(parsed):
            return plain(parsed)
        if isinstance(parsed, list) and (any(_message(item) for item in parsed)
                                         or all(isinstance(item, str) for item in parsed)):
            return plain(parsed)
        return value
    if isinstance(value, list):
        return "\n".join(text for text in map(plain, value) if text)
    if isinstance(value, dict) and value.get("type") != "reasoning":
        return next((plain(value[key]) for key in ("content", "text") if value.get(key)), "")
    return ""


def version_number(value: Any) -> int | None:
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and value.isdecimal():
        return int(value)
    return None


def prompt_versions(metadata: Any) -> dict[str, int]:
    found: dict[str, int] = {}
    if not isinstance(metadata, dict):
        return found
    for key, value in metadata.items():
        if isinstance(key, str) and key.startswith(f"{PROMPT_VERSIONS}."):
            name = key.removeprefix(f"{PROMPT_VERSIONS}.")
            version = version_number(value)
            if name and version is not None:
                found[name] = version
    entries = metadata.get(PROMPT_VERSIONS)
    if isinstance(entries, str):
        try:
            entries = json.loads(entries)
        except ValueError:
            entries = None
    if isinstance(entries, dict):
        for name, value in entries.items():
            version = version_number(value)
            if isinstance(name, str) and name and version is not None:
                found[name] = version
    return found


def row_versions(row: dict[str, Any]) -> dict[str, int]:
    versions = prompt_versions(row.get("metadata"))
    name, version = row.get("promptName"), version_number(row.get("promptVersion"))
    if isinstance(name, str) and name and version is not None:
        versions.setdefault(name, version)
    return versions


def _is_generation(row: dict[str, Any]) -> bool:
    return row.get("type") == GENERATION_TYPE or row.get("name") == GENERATION


def versions_by_trace(since: datetime, end: datetime | None = None) -> dict[str, dict[str, int]]:
    found: dict[str, dict[str, int]] = {}
    stop = end or now()
    while since < stop:
        until = min(since + WINDOW, stop)
        fetched = observations(since, VERSION_FIELDS, ("type", "=", GENERATION_TYPE), end=until)
        fetched += observations(since, VERSION_FIELDS, ("name", "=", GENERATION), end=until)
        seen_ids: set[str] = set()
        rows = []
        for row in fetched:
            obs_id = row.get("id")
            if isinstance(obs_id, str) and obs_id:
                if obs_id in seen_ids:
                    continue
                seen_ids.add(obs_id)
            rows.append(row)
        for row in sorted((r for r in rows if _is_generation(r)), key=lambda item: item.get("startTime") or ""):
            versions = row_versions(row)
            if versions:
                found.setdefault(row["traceId"], {}).update(versions)
                if len(found) > MAX_ROWS:
                    raise Failure("Too many versioned traces; narrow the window")
        since = until
    return found


def generation_answer(trace_id: str, start_time: str, end: datetime | None = None) -> str:
    """Recover the final visible assistant text for an OpenCode trace whose root turn span lacked one."""
    start = moment(start_time)
    query: dict[str, str] = {
        "limit": str(PAGE),
        "fields": "core,basic,io",
        "traceId": trace_id,
        "fromStartTime": start.isoformat(),
        "toStartTime": min(start + WINDOW, end or start + WINDOW).isoformat(),
    }
    rows = [row for row in all_pages(query) if row.get("traceId") == trace_id and _is_generation(row)]
    for row in sorted(rows, key=lambda item: item.get("startTime") or "", reverse=True):
        text = plain(row.get("output"))
        if text:
            return text
    return ""


def _window(start: datetime, end: datetime) -> None:
    if start.tzinfo is None or start.utcoffset() is None or end.tzinfo is None or end.utcoffset() is None:
        raise Failure("start and end need a timezone")
    if end <= start:
        raise Failure("end must be after start")
    if end - start > MAX_RANGE:
        raise Failure(f"window exceeds {MAX_RANGE.days} days; narrow it")


def _source_harness(row: dict[str, Any]) -> str | None:
    """Explicit producer source from span attributes, when present.

    A backfilled trace may name its root span after the ask, so the name may
    not identify the harness; the importer stamps the source instead.
    """
    metadata = row.get("metadata")
    if isinstance(metadata, dict):
        source = metadata.get("attributes.asq.source")
        if isinstance(source, str) and source.strip():
            return source.strip()
    return None


def _turn(row: dict[str, Any], generation_versions: dict[str, dict[str, int]],
          answers: dict[str, str], end: datetime) -> tuple[str, dict[str, Any], list[dict[str, str]]]:
    trace_id, time = row.get("traceId"), row.get("startTime")
    if not isinstance(trace_id, str) or not trace_id or not isinstance(time, str) or not time:
        raise Failure("root observation needs traceId and startTime")
    session_id = row.get("sessionId")
    missing_session = not isinstance(session_id, str) or not session_id
    if missing_session:
        session_id = trace_id
    input_text, output_text = plain(row.get("input")), plain(row.get("output"))
    if output_text.strip() == "NO_REPLY" and (row.get("name") == "Hermes turn" or _source_harness(row) == "hermes"):
        output_text = ""
    recovered = False
    if not output_text and (row.get("name") == OPENCODE_TURN or _source_harness(row) == "opencode"):
        if trace_id not in answers:
            if len(answers) >= MAX_RECOVERIES:
                raise Failure(f"more than {MAX_RECOVERIES} generation lookups; narrow the window")
            answers[trace_id] = generation_answer(trace_id, time, end)
        output_text = answers[trace_id]
        recovered = bool(output_text)
    gaps = []
    if missing_session:
        gaps.append({"trace_id": trace_id, "field": "session", "reason": "missing session id; using trace id"})
    if not input_text:
        gaps.append({"trace_id": trace_id, "field": "input", "reason": "no visible input"})
    if not output_text:
        gaps.append({"trace_id": trace_id, "field": "output", "reason": "no visible output"})
    versions = dict(generation_versions.get(trace_id, {}))
    versions.update(row_versions(row))
    name = str(row.get("name") or "")
    turn = {
        "trace_id": trace_id,
        "time": time,
        "input": input_text,
        "output": output_text,
        "name": name,
        "harness": _source_harness(row) or HARNESSES.get(name, name),
        "versions": versions,
        "release": str(row.get("release") or ""),
        "recovered": recovered,
    }
    return session_id, turn, gaps


def sessions(start: datetime, end: datetime) -> list[dict[str, Any]]:
    """Reconstruct root observations into chronological sessions of visible exchanges."""
    _window(start, end)
    rows = observations(start, ROOT_FIELDS, ("isRootObservation", "=", True), end=end)
    generation_versions = versions_by_trace(start, end)
    answers: dict[str, str] = {}
    grouped: dict[str, list[dict[str, Any]]] = {}
    session_gaps: dict[str, list[dict[str, str]]] = {}
    seen: set[str] = set()
    for row in rows:
        if row.get("isRootObservation") is False:
            continue
        observation_id = row.get("id")
        if isinstance(observation_id, str) and observation_id:
            if observation_id in seen:
                continue
            seen.add(observation_id)
        session_id, turn, gaps = _turn(row, generation_versions, answers, end)
        grouped.setdefault(session_id, []).append(turn)
        session_gaps.setdefault(session_id, []).extend(gaps)
    result: list[dict[str, Any]] = []
    for session_id, turns in grouped.items():
        turns.sort(key=lambda item: (moment(item["time"]), item["trace_id"]))
        versions: dict[str, int] = {}
        for turn in turns:
            versions.update(turn["versions"])
        result.append({"id": session_id, "turns": turns, "versions": versions,
                       "harnesses": sorted({turn["harness"] for turn in turns}),
                       "gaps": session_gaps.get(session_id, [])})
    result.sort(key=lambda session: (moment(session["turns"][0]["time"]), session["id"]))
    return result
