"""Measure something a person noticed against Langfuse, before and after a change."""

from __future__ import annotations

import argparse
import base64
import json
import os
import random
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

TIMEOUT = 60
PAGE = 100
ATTEMPTS = 4
WINDOW = timedelta(days=1)
OBSERVATIONS = "/api/public/v2/observations"
OPENCODE_TURN = "opencode.turn"
PI_TURN = "Conversational Turn"
TURNS = (OPENCODE_TURN, "Hermes turn", PI_TURN)
GENERATION = "opencode.generation"
PROMPT_VERSIONS = "promptVersions"
AUTOMATED_PI_MARKER = "/.no-mistakes/"
TEXT_FIELDS = ("noticed", "cause", "change", "expect")
VERDICTS = ("worked", "did not work", "inconclusive")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class Failure(Exception):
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


def observations(since: datetime, fields: str, *conditions: tuple[str, str, str]) -> list[dict[str, Any]]:
    filters = [{"type": "string", "column": column, "operator": operator, "value": value}
               for column, operator, value in conditions]
    rows: list[dict[str, Any]] = []
    end = now()
    while since < end:
        until = min(since + WINDOW, end)
        query = {"limit": str(PAGE), "fields": fields, "fromStartTime": since.isoformat(),
                 "toStartTime": until.isoformat(), "filter": json.dumps(filters)}
        if "metadata" in fields.split(","):
            query["expandMetadata"] = PROMPT_VERSIONS
        while True:
            page = fetch(query)
            rows.extend(page["data"])
            cursor = (page.get("meta") or {}).get("cursor")
            if not cursor or not page["data"]:
                break
            query["cursor"] = cursor
        since = until
    return rows


def plain(value: Any) -> str:
    """The visible text of a message, without reasoning."""
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
        except ValueError:
            return value
        return plain(parsed) if isinstance(parsed, (dict, list)) else value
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


def versions_by_trace(since: datetime) -> dict[str, dict[str, int]]:
    found: dict[str, dict[str, int]] = {}
    rows = observations(since, "core,basic,metadata,prompt,trace_context", ("name", "=", GENERATION))
    for row in sorted(rows, key=lambda item: item.get("startTime") or ""):
        versions = prompt_versions(row.get("metadata"))
        name, version = row.get("promptName"), version_number(row.get("promptVersion"))
        if isinstance(name, str) and name and version is not None:
            versions.setdefault(name, version)
        if versions:
            found.setdefault(row["traceId"], {}).update(versions)
    return found


def generation_answer(trace_id: str, start_time: str) -> str:
    """Recover the final visible assistant text for an OpenCode trace whose root turn span lacked one."""
    start = moment(start_time)
    query: dict[str, str] = {
        "limit": str(PAGE),
        "fields": "core,basic,io",
        "traceId": trace_id,
        "fromStartTime": start.isoformat(),
        "toStartTime": (start + WINDOW).isoformat(),
        "filter": json.dumps([{"type": "string", "column": "name", "operator": "=", "value": GENERATION}]),
    }
    rows: list[dict[str, Any]] = []
    while True:
        page = fetch(query)
        rows.extend(row for row in page["data"] if row.get("traceId") == trace_id)
        cursor = (page.get("meta") or {}).get("cursor")
        if not cursor or not page["data"]:
            break
        query["cursor"] = cursor
    for row in sorted(rows, key=lambda item: item.get("startTime") or "", reverse=True):
        text = plain(row.get("output"))
        if text:
            return text
    return ""


def automated_pi_turn(name: str, row: dict[str, Any]) -> bool:
    if name != PI_TURN:
        return False
    cwd = str((row.get("metadata") or {}).get("cwd") or "")
    return AUTOMATED_PI_MARKER in cwd or cwd.endswith("/.no-mistakes")


def in_project(row: dict[str, Any], project_root: str, inside: set[str]) -> bool:
    if row["turn_name"] == PI_TURN:
        cwd = str((row.get("metadata") or {}).get("cwd") or "").rstrip("/")
        return cwd == project_root or cwd.startswith(f"{project_root}/")
    return row["traceId"] in inside


def exchanges(since: datetime, project: str | None, versions_since: datetime | None = None) -> list[dict[str, Any]]:
    """Each reply a person gave, with the answer it followed and the prompt versions behind that answer."""
    turns: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for name in TURNS:
        for row in observations(since, "core,basic,io,metadata,trace_context", ("name", "=", name)):
            if automated_pi_turn(name, row):
                continue
            text = plain(row.get("input"))
            session = row.get("sessionId") or row["traceId"]
            turns[(session, row["traceId"], row["startTime"], text)] = {**row, "text": text, "turn_name": name}
    project_root = project.rstrip("/") if project else None
    inside = None
    if project_root is not None:
        loaded = observations(since, "core,basic,trace_context", ("name", "=", GENERATION),
                              ("input", "matches", f"Instructions from: {project_root}/AGENTS.md"))
        inside = {row["traceId"] for row in loaded}
    versions = versions_by_trace(versions_since) if versions_since else {}
    answer_cache: dict[str, str] = {}
    sessions: dict[str, list[dict[str, Any]]] = {}
    for (session, _, _, _), row in turns.items():
        sessions.setdefault(session, []).append(row)
    pairs = []
    for session, rows in sessions.items():
        rows.sort(key=lambda row: row["startTime"])
        for before, after in zip(rows, rows[1:], strict=False):
            if inside is not None and project_root is not None and not in_project(before, project_root, inside):
                continue
            answer = plain(before.get("output"))
            if not answer and before["turn_name"] == OPENCODE_TURN:
                trace_id = before["traceId"]
                if trace_id not in answer_cache:
                    answer_cache[trace_id] = generation_answer(trace_id, before["startTime"])
                answer = answer_cache[trace_id]
            pairs.append({
                "session": session, "trace": after["traceId"], "at": after["startTime"], "opening": rows[0]["text"],
                "answer": answer, "reply": after["text"], "versions": versions.get(before["traceId"], {}),
            })
    return sorted(pairs, key=lambda pair: pair["at"])


def pattern(value: str | None, label: str) -> re.Pattern[str] | None:
    try:
        return re.compile(value, re.IGNORECASE) if value else None
    except re.error as error:
        raise Failure(f"{label} is not a valid pattern: {error}") from error


def detect(pairs: list[dict[str, Any]], detector: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The exchanges in scope, and those showing the pattern."""
    reply = pattern(detector.get("reply"), "reply")
    answer = pattern(detector.get("answer"), "answer")
    exclude = pattern(detector.get("exclude"), "exclude")
    if not reply and not answer:
        raise Failure("the detector needs a reply or an answer pattern")
    scope = [pair for pair in pairs if not (exclude and (exclude.search(pair["opening"].strip()) or exclude.search(pair["reply"].strip())))]
    hits = [pair for pair in scope
            if (not reply or reply.search(pair["reply"].strip())) and (not answer or answer.search(pair["answer"].strip()))]
    return scope, hits


def tally(pairs: list[dict[str, Any]], detector: dict[str, Any]) -> dict[str, int]:
    scope, hits = detect(pairs, detector)
    return {"exchanges": len(scope), "hits": len(hits), "sessions": len({pair["session"] for pair in scope}),
            "sessions_hit": len({pair["session"] for pair in hits})}


def interval(hits: int, total: int) -> tuple[float, float]:
    """Wilson 95% interval for a rate."""
    if not total:
        return 0.0, 1.0
    z, rate = 1.96, hits / total
    middle = rate + z * z / (2 * total)
    spread = z * ((rate * (1 - rate) + z * z / (4 * total)) / total) ** 0.5
    return (middle - spread) / (1 + z * z / total), (middle + spread) / (1 + z * z / total)


def describe(count: dict[str, int]) -> str:
    total, hits = count["exchanges"], count["hits"]
    if not total:
        return "no exchanges"
    low, high = interval(hits, total)
    return (f"{hits} of {total} exchanges ({hits / total:.1%}, 95% range {low:.1%} to {high:.1%}), "
            f"{count['sessions_hit']} of {count['sessions']} sessions")


def root() -> Path:
    return Path(os.environ.get("CA_REPO") or Path.cwd()).expanduser().resolve() / "experiments"


def session_id() -> str:
    return next((os.environ[name] for name in ("OPENCODE_SESSION_ID", "CLAUDE_SESSION_ID") if os.environ.get(name)), "")


def save(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        handle.write(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    os.chmod(handle.name, 0o644)
    os.replace(handle.name, path)


def load(slug: str) -> tuple[Path, dict[str, Any]]:
    if not SLUG.fullmatch(slug):
        raise Failure(f"{slug} must be a lowercase hyphenated name")
    path = root() / f"{slug}.json"
    try:
        record = validate(json.loads(path.read_text(encoding="utf-8")))
    except FileNotFoundError as error:
        raise Failure(f"no experiment {slug} in {root()}") from error
    if not isinstance(record.get("baseline"), dict) or any(
            type(record["baseline"].get(key)) is not int for key in ("exchanges", "hits", "sessions", "sessions_hit")):
        raise Failure(f"experiment {slug} needs a baseline with exchange counts")
    verdict = record.get("verdict")
    if verdict is not None and (not isinstance(verdict, dict) or "result" not in verdict or "reason" not in verdict):
        raise Failure(f"experiment {slug} needs a verdict with a result and a reason, or none")
    return path, record


def validate(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict) or not SLUG.fullmatch(str(record.get("id", ""))):
        raise Failure("id must be a lowercase hyphenated name")
    for field in TEXT_FIELDS:
        if not isinstance(record.get(field), str) or not record[field].strip():
            raise Failure(f"{field} must say something")
    if record.get("direction") not in ("down", "up"):
        raise Failure("direction must be down or up: which way the rate should move")
    if not isinstance(record.get("detector"), dict):
        raise Failure("detector must be an object with reply, answer, exclude or project")
    if type(record.get("enough")) is not int or record["enough"] < 1:
        raise Failure("enough must be the number of exchanges needed after the change")
    prompt = record.get("prompt")
    if prompt is not None and (not isinstance(prompt, dict) or not isinstance(prompt.get("name"), str)
                               or type(prompt.get("version")) is not int):
        raise Failure("prompt must name a Langfuse prompt and the first version with the change")
    moment(str(record.get("changed_at", "")))
    return record


def split(pairs: list[dict[str, Any]], record: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Exchanges before the change, and those whose answer ran with it."""
    changed, prompt = moment(record["changed_at"]), record.get("prompt")
    before, after = [], []
    for pair in pairs:
        if prompt and prompt["name"] in pair["versions"]:
            (after if pair["versions"][prompt["name"]] >= prompt["version"] else before).append(pair)
        elif moment(pair["at"]) < changed:
            before.append(pair)
        elif not prompt:
            after.append(pair)
    return before, after


def recorded(record: dict[str, Any], since: datetime) -> list[dict[str, Any]]:
    tagged = moment(record["changed_at"]) if record.get("prompt") else None
    return exchanges(since, record["detector"].get("project"), tagged)


def detector_from(args: argparse.Namespace) -> dict[str, str]:
    return {key: value for key in ("reply", "answer", "exclude", "project") if (value := getattr(args, key))}


def look(args: argparse.Namespace) -> None:
    detector = detector_from(args)
    pairs = exchanges(now() - timedelta(days=args.days), detector.get("project"))
    _, hits = detect(pairs, detector)
    print(describe(tally(pairs, detector)))
    for pair in random.sample(hits, min(args.sample, len(hits))):
        print(f"\n{pair['at'][:16]} {pair['trace']}\n  agent: ...{' '.join(pair['answer'].split())[-300:]}"
              f"\n  reply: {' '.join(pair['reply'].split())[:300]}")


def start(args: argparse.Namespace) -> None:
    record = validate(json.load(sys.stdin if args.file == "-" else open(args.file, encoding="utf-8")))
    path = root() / f"{record['id']}.json"
    if path.exists():
        raise Failure(f"{path} already exists")
    since = moment(record["changed_at"]) - timedelta(days=args.days)
    before, _ = split(recorded(record, since), record)
    baseline = tally(before, record["detector"])
    if not baseline["hits"]:
        raise Failure("the pattern does not occur before the change, so there is nothing to compare with")
    save(path, {**record, "baseline": {**baseline, "since": since.isoformat(timespec="seconds")}, "opened_at": now().isoformat(timespec="seconds"),
                "opened_by": session_id(), "verdict": None})
    print(f"{path}\nbefore: {describe(baseline)}")


def measure(record: dict[str, Any]) -> tuple[dict[str, int], str]:
    _, after = split(recorded(record, moment(record["changed_at"])), record)
    count = tally(after, record["detector"])
    if count["exchanges"] < record["enough"]:
        return count, f"waiting: {count['exchanges']} of {record['enough']} exchanges"
    old, new = (interval(item["hits"], item["exchanges"]) for item in (record["baseline"], count))
    if old[0] <= new[1] and new[0] <= old[1]:
        return count, "ready to judge: the ranges overlap, so the difference may be chance"
    moved = "down" if new[1] < old[0] else "up"
    return count, f"ready to judge: the rate went {moved}, {'as' if moved == record['direction'] else 'not as'} expected"


def check(args: argparse.Namespace) -> None:
    if args.id and not SLUG.fullmatch(args.id):
        raise Failure(f"{args.id} must be a lowercase hyphenated name")
    paths = [root() / f"{args.id}.json"] if args.id else sorted(root().glob("*.json"))
    if not paths:
        print(f"no experiments in {root()}")
    for path in paths:
        try:
            _, record = load(path.stem)
            print(f"{record['id']}: {record['noticed']}\n  before: {describe(record['baseline'])}")
            if record["verdict"]:
                print(f"  verdict: {record['verdict']['result']} - {record['verdict']['reason']}")
                continue
            count, state = measure(record)
            print(f"  after:  {describe(count)}\n  {state}")
        except (Failure, OSError, ValueError) as error:
            if args.id:
                raise
            print(f"{path.stem}: {error}")


def judge(args: argparse.Namespace) -> None:
    path, record = load(args.id)
    if record["verdict"]:
        raise Failure(f"{args.id} already has a verdict")
    if not session_id() or session_id() == record["opened_by"]:
        raise Failure("the session that opened an experiment cannot judge it; run this from a new session")
    count, state = measure(record)
    if state.startswith("waiting") and args.result != "inconclusive":
        raise Failure(f"{state}; only inconclusive can be recorded now")
    record["verdict"] = {"result": args.result, "reason": args.reason, "after": count, "judged_by": session_id(),
                         "judged_at": now().isoformat(timespec="seconds")}
    save(path, record)
    print(f"{args.id}: {args.result}")


def main() -> int:
    parser = argparse.ArgumentParser(prog="experiment", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("look", help="count a pattern and print examples to read")
    for name, text in (("reply", "pattern in the person's reply"), ("answer", "pattern in the answer before it"),
                       ("exclude", "leave out sessions opened by, or replies matching, this pattern"),
                       ("project", "only OpenCode (AGENTS.md) or Pi (cwd) work under this project")):
        command.add_argument(f"--{name}", help=text)
    command.add_argument("--days", type=int, default=30)
    command.add_argument("--sample", type=int, default=15)
    command.set_defaults(func=look)
    command = commands.add_parser("start", help="record an experiment and its baseline")
    command.add_argument("file", help="experiment JSON, or - for stdin")
    command.add_argument("--days", type=int, default=30, help="length of the baseline")
    command.set_defaults(func=start)
    command = commands.add_parser("check", help="measure open experiments")
    command.add_argument("id", nargs="?")
    command.set_defaults(func=check)
    command = commands.add_parser("judge", help="record a verdict, from another session")
    command.add_argument("id")
    command.add_argument("result", choices=VERDICTS)
    command.add_argument("reason")
    command.set_defaults(func=judge)
    args = parser.parse_args()
    try:
        args.func(args)
    except (Failure, OSError, ValueError) as error:
        print(f"experiment: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
