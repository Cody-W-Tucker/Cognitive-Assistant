"""Append-only predictions of the person's answers and the main agent's checks."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path
from typing import Any

from core import paths
from core.config import list_profiles
from core.evidence import _local_source, current_records as current_evidence
from core.interview import entry_ranges, note_lines
from core.situations import current_records as current_situations, matched_from, state

VERDICTS = ("matched", "missed", "void")
MAIN_AGENT = "main agent"


def _stored_header(row: Any) -> str:
    if not isinstance(row, dict):
        raise ValueError("record must be a JSON object")
    kind = row.get("type")
    if kind not in ("prediction", "check"):
        raise ValueError("type must be prediction or check")
    if not isinstance(row.get("id"), str) or not row["id"].strip():
        raise ValueError("stored record requires string id")
    if not isinstance(row.get("created_at"), str) or not row["created_at"].strip():
        raise ValueError("stored record requires string created_at")
    return kind


def _stored_prediction(row: dict[str, Any]) -> dict[str, Any]:
    if row.get("profile") not in (None, *list_profiles()):
        raise ValueError("profile must be a registered profile or null")
    for key in ("situation", "hypothetical", "prediction", "author"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    if not isinstance(row.get("notes_lines"), int):
        raise ValueError("notes_lines must be an int")
    return row


def _stored_check(row: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(row.get("prediction"), str) or not row["prediction"].strip():
        raise ValueError("check requires a prediction id")
    if not isinstance(row.get("situation"), str) or not row["situation"].strip():
        raise ValueError("check requires a situation root")
    if row.get("verdict") not in VERDICTS:
        raise ValueError(f"verdict must be one of {', '.join(VERDICTS)}")
    if not isinstance(row.get("learning"), str) or not row["learning"].strip():
        raise ValueError("learning must be non-empty")
    if not isinstance(row.get("author"), str) or not row["author"].strip():
        raise ValueError("author must be a non-empty string")
    source = row.get("source")
    if not isinstance(source, str):
        raise ValueError("source must be a string")
    if row.get("verdict") != "void" and not source.strip():
        raise ValueError("source must be a non-empty string unless the verdict is void")
    return row


def _stored_record(row: Any) -> dict[str, Any]:
    kind = _stored_header(row)
    if kind == "prediction":
        return _stored_prediction(row)
    return _stored_check(row)


def ledger_path() -> Path:
    return paths.ca_home() / "ledger" / "predictions.jsonl"


def template() -> dict[str, Any]:
    return {"profile": None, "situation": "", "prediction": "", "author": "", "model": ""}


def records() -> list[dict[str, Any]]:
    rows = []
    for row in paths.read_jsonl(ledger_path()):
        try:
            _stored_record(row)
        except ValueError:
            continue
        rows.append(row)
    return rows


def predictions(profile: str | None = None) -> list[dict[str, Any]]:
    rows = records()
    checks = {row["prediction"]: row for row in rows if row["type"] == "check"}
    return [
        {**row, "check": checks.get(row["id"])}
        for row in rows
        if row["type"] == "prediction" and (profile is None or row.get("profile") == profile)
    ]


def matched_roots() -> dict[str, str]:
    return matched_from(predictions())


def open_prediction(root: str) -> dict[str, Any] | None:
    return next((row for row in predictions() if row["situation"] == root and row["check"] is None), None)


def answer_entry(prediction: dict[str, Any]) -> tuple[int, int] | None:
    loaded = note_lines()
    if loaded is None:
        return None
    _, lines = loaded
    root = prediction["situation"]
    used = {row["check"]["source"] for row in predictions() if row["check"] and row["situation"] == root}
    return next((
        (start, end) for start, end in reversed(entry_ranges(lines))
        if start > prediction.get("notes_lines", 0)
        and root in lines[start - 1]
        and f"{paths.INTERVIEW_NOTES_SOURCE}:{start}-{end}" not in used
    ), None)


def add(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    if record.get("profile") not in (None, *list_profiles()):
        raise ValueError("profile must be a registered profile or null")
    for key in ("situation", "prediction", "author"):
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    if record["author"].strip() == MAIN_AGENT:
        raise ValueError("a prediction comes from a predictor subagent, not the main agent")
    with paths.ledger_lock(ledger_path()):
        known = {row["id"] for row in current_evidence()}
        situation = next((row for row in current_situations() if record["situation"] in (row["id"], row["root"])), None)
        if situation is None or record.get("profile") not in (None, situation.get("profile")):
            raise ValueError("situation must be a current situation of this profile")
        if state(situation, known, matched_roots()) in ("settled", "set aside"):
            raise ValueError("a settled or set-aside situation cannot be predicted")
        if open_prediction(situation["root"]):
            raise ValueError("this situation already has an unchecked prediction")
        row = {
            "type": "prediction", "id": str(uuid.uuid4()), "created_at": paths.utc_now(),
            "profile": situation["profile"], "situation": situation["root"],
            "hypothetical": situation["hypothetical"], "prediction": record["prediction"].strip(),
            "notes_lines": notes_lines(),
            "author": record["author"].strip(), **({"model": record["model"]} if record.get("model") else {}),
        }
        paths.append_jsonl(ledger_path(), [row])
    return row


def notes_lines() -> int:
    try:
        return len(paths.INTERVIEW_NOTES_PATH.read_text(encoding="utf-8").splitlines())
    except FileNotFoundError:
        return 0


def _entry_heading(source: str) -> str:
    local = _local_source(source)
    if local is None or local[1] is None:
        raise ValueError("source must be a notes path with a line range")
    path, first, _last = local
    if path.resolve() != paths.INTERVIEW_NOTES_PATH.resolve():
        raise ValueError(f"source must identify the interview notes ({paths.INTERVIEW_NOTES_SOURCE})")
    lines = path.read_text(encoding="utf-8").splitlines()[:first]
    return next((line for line in reversed(lines) if line.startswith("## ")), "")


def check(prediction_id: str, source: str | None, verdict: str, learning: str, author: str = MAIN_AGENT) -> dict[str, Any]:
    if verdict not in VERDICTS:
        raise ValueError(f"verdict must be one of {', '.join(VERDICTS)}")
    if not learning.strip():
        raise ValueError("learning must be non-empty")
    if not author.strip():
        raise ValueError("author must be non-empty")
    if source is None or not source.strip():
        if verdict != "void":
            raise ValueError("source is required unless the verdict is void with no answer entry")
        source = ""
    with paths.ledger_lock(ledger_path()):
        prediction = next((row for row in predictions() if row["id"] == prediction_id), None)
        if prediction is None:
            raise ValueError(f"unknown prediction: {prediction_id}")
        if prediction["check"] is not None:
            raise ValueError("prediction already checked")
        if author.strip() == prediction["author"].strip():
            raise ValueError("the predictor cannot check its own prediction")
        if source:
            if prediction["situation"] not in _entry_heading(source):
                raise ValueError("the answer entry heading must name the situation root id")
            local = _local_source(source)
            if verdict != "void" and (local is None or local[1] is None or local[1] <= prediction.get("notes_lines", 0)):
                raise ValueError("the answer entry was written before the prediction; record --verdict void")
        row = {
            "type": "check", "id": str(uuid.uuid4()), "created_at": paths.utc_now(),
            "prediction": prediction_id, "situation": prediction["situation"], "source": source,
            "verdict": verdict, "learning": learning.strip(), "author": author.strip(),
        }
        paths.append_jsonl(ledger_path(), [row])
    return row


def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("prediction", help="Record predictions of the person's answers and their checks.")
    commands = parser.add_subparsers(dest="prediction_command", required=True)
    commands.add_parser("template").set_defaults(func=handle_template)
    command = commands.add_parser("add")
    command.add_argument("file", nargs="?", default="-")
    command.set_defaults(func=handle_add)
    command = commands.add_parser("check")
    command.add_argument("id")
    command.add_argument("--source", required=False, default=None)
    command.add_argument("--verdict", required=True, choices=VERDICTS)
    command.add_argument("--learning", required=True)
    command.add_argument("--author", default=MAIN_AGENT, help="The comparing subagent's author ID from its card.")
    command.set_defaults(func=handle_check)
    command = commands.add_parser("list")
    command.add_argument("--profile", choices=list_profiles())
    command.add_argument("--json", action="store_true")
    command.set_defaults(func=handle_list)


def handle_template(_args: argparse.Namespace) -> None:
    print(json.dumps(template(), indent=2))


def handle_add(args: argparse.Namespace) -> None:
    try:
        text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        row = add(json.loads(text))
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(f"prediction add: {error}") from error
    print(f"{row['id']} situation={row['situation']}")


def handle_check(args: argparse.Namespace) -> None:
    try:
        row = check(args.id, args.source, args.verdict, args.learning, args.author)
    except ValueError as error:
        raise SystemExit(f"prediction check: {error}") from error
    print(f"{row['id']} verdict={row['verdict']}")


def handle_list(args: argparse.Namespace) -> None:
    rows = predictions(args.profile)
    if args.json:
        print(json.dumps(rows, indent=2))
        return
    for row in rows:
        verdict = row["check"]["verdict"] if row["check"] else "unchecked"
        print(f"{row['id']}  {row['situation']}  {verdict}  {row['hypothetical']}")
