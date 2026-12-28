"""Measure something a person noticed against Langfuse, before and after a change."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import random
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from evidence import (
    GENERATION,
    OPENCODE_TURN,
    PI_TURN,
    TURNS,
    Failure,
    generation_answer,
    moment,
    now,
    observations,
    plain,
    prompt_versions as prompt_versions,
    versions_by_trace,
)

AUTOMATED_PI_MARKER = "/.no-mistakes/"
TEXT_FIELDS = ("noticed", "cause", "change", "expect")
VERDICTS = ("worked", "did not work", "inconclusive")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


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


def least(baseline: dict[str, int], direction: str) -> int:
    """Fewest later exchanges whose range can clear the baseline's, if every one goes as hoped."""
    low, high = interval(baseline["hits"], baseline["exchanges"])
    best = 0 if direction == "down" else 1
    size = 1
    while True:
        after = interval(best * size, size)
        if (after[1] < low) if direction == "down" else (after[0] > high):
            return size
        size += 1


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
    after = verdict.get("after") if verdict else None
    if after is not None and (not isinstance(after, dict) or any(
            type(after.get(key)) is not int for key in ("exchanges", "hits", "sessions", "sessions_hit"))):
        raise Failure(f"experiment {slug} needs a verdict after with exchange counts, or none")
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


def _otel_attr(key: str, value: Any) -> dict[str, Any]:
    return {"key": key, "value": {"stringValue": value if isinstance(value, str) else json.dumps(value)}}


def _post_json(url: str, auth: str, payload: dict[str, Any]) -> None:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", auth)
    with urllib.request.urlopen(req, timeout=15):
        pass


def sync_langfuse(record: dict[str, Any], after: dict[str, int] | None = None) -> None:
    base, public, secret = (os.environ.get(k) for k in ("LANGFUSE_BASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"))
    if not (base and public and secret):
        return
    auth = "Basic " + base64.b64encode(f"{public}:{secret}".encode()).decode()
    actual = after or (record["verdict"].get("after") if record.get("verdict") else None)
    base_url = base.rstrip("/")
    now_ns = str(time.time_ns())
    runs: list[tuple[str, dict[str, int]]] = [("before", record["baseline"])]
    if actual is not None:
        runs.append(("after", actual))
    try:
        for phase, counts in runs:
            if not counts["exchanges"]:
                continue
            exp_name = f"{record['id']}:{phase}"
            exp_id = hashlib.sha256(exp_name.encode()).hexdigest()[:24]
            trace_id = hashlib.sha256(exp_name.encode()).hexdigest()[:32]
            span_id = trace_id[:16]
            rate = counts["hits"] / counts["exchanges"]
            score_id = hashlib.sha256(f"experiment-score:hit_rate:{exp_name}:{trace_id}".encode()).hexdigest()[:32]
            attrs = [
                _otel_attr("langfuse.experiment.id", exp_id),
                _otel_attr("langfuse.experiment.name", exp_name),
                _otel_attr("langfuse.experiment.description", f"{record['noticed']} | expect: {record['expect']}"),
                _otel_attr("langfuse.experiment.item.id", record["id"]),
                _otel_attr("langfuse.experiment.item.root_observation_id", span_id),
                _otel_attr("langfuse.experiment.item.expected_output", record["expect"]),
                _otel_attr("langfuse.observation.input", {"prompt": record.get("prompt"), "change": record["change"], "phase": phase}),
                _otel_attr("langfuse.observation.output", {"summary": describe(counts), "counts": counts, "verdict": record.get("verdict")}),
            ]
            otel_payload = {
                "resourceSpans": [{
                    "resource": {"attributes": [_otel_attr("service.name", "cognitive-assistant-experiment")]},
                    "scopeSpans": [{
                        "scope": {"name": "cognitive-assistant.experiment"},
                        "spans": [{
                            "traceId": trace_id,
                            "spanId": span_id,
                            "name": exp_name,
                            "kind": 1,
                            "startTimeUnixNano": now_ns,
                            "endTimeUnixNano": now_ns,
                            "attributes": attrs,
                        }],
                    }],
                }]
            }
            _post_json(f"{base_url}/api/public/otel/v1/traces", auth, otel_payload)
            _post_json(f"{base_url}/api/public/scores", auth, {
                "id": score_id,
                "traceId": trace_id,
                "observationId": span_id,
                "name": "hit_rate",
                "value": round(rate, 4),
                "comment": describe(counts),
            })
    except urllib.error.URLError as error:
        print(f"warning: could not sync experiment {record['id']} to Langfuse: {error}", file=sys.stderr)
        return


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
    if record["direction"] == "up" and baseline["hits"] == baseline["exchanges"]:
        raise Failure("the pattern is in every exchange before the change, so its rate cannot go up")
    floor = least(baseline, record["direction"])
    if record["enough"] < floor:
        raise Failure(f"enough is {record['enough']}, but it takes at least {floor} exchanges after the change to tell "
                      f"a difference from {describe(baseline)}, even if every one goes as expected; raise enough, "
                      "or look for a project where the pattern is common")
    saved = {**record, "baseline": {**baseline, "since": since.isoformat(timespec="seconds")},
             "opened_at": now().isoformat(timespec="seconds"), "opened_by": session_id(), "verdict": None}
    save(path, saved)
    sync_langfuse(saved)
    print(f"{path}\nexpect: {saved['expect']}\nbefore: {describe(baseline)}")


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
            prompt = record.get("prompt")
            target = f" ({prompt['name']} v{prompt['version']})" if prompt else ""
            print(f"{record['id']}{target}: {record['noticed']}\n  expect: {record['expect']}\n  before: {describe(record['baseline'])}")
            if record["verdict"]:
                after = record["verdict"].get("after")
                if after:
                    print(f"  after:  {describe(after)}")
                print(f"  verdict: {record['verdict']['result']} - {record['verdict']['reason']}")
                sync_langfuse(record)
                continue
            count, state = measure(record)
            sync_langfuse(record, after=count)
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
    sync_langfuse(record, after=count)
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
