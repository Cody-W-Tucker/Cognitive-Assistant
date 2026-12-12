"""Append-only viability verdicts recorded by a verifier subagent."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import uuid
from pathlib import Path
from typing import Any

from core import paths
from core.config import list_profiles
from core.evidence import all_records as all_evidence, current_records as current_evidence, ledger_path as evidence_ledger
from core.predictions import MAIN_AGENT, matched_roots, notes_lines, predictions, records as prediction_records
from core.situations import current_records as current_situations, ledger_path as situation_ledger, state, stored_records

VERDICTS = ("viable", "not_yet")


def ledger_path() -> Path:
    return paths.ca_home() / "ledger" / "viability.jsonl"


def template() -> dict[str, Any]:
    return {"profile": None, "verdict": "", "reason": "", "gaps": [], "author": "", "model": ""}


def _mine(row: dict[str, Any], profile: str) -> bool:
    return row.get("profile") in (None, profile)


def fingerprint(profile: str) -> str:
    parts = sorted(f"e:{row['id']}" for row in current_evidence() if _mine(row, profile))
    parts += sorted(f"s:{row['id']}" for row in current_situations() if _mine(row, profile))
    roots = {row["root"] for row in current_situations() if _mine(row, profile)}
    parts += sorted(f"p:{row['id']}" for row in prediction_records() if row["situation"] in roots)
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:12]


def producers(profile: str) -> set[str]:
    rows = [row for row in all_evidence() if _mine(row, profile)]
    rows += [row for row in stored_records() if _mine(row, profile)]
    rows += [row for row in prediction_records() if row.get("profile") == profile]
    return {row["author"] for row in rows if isinstance(row.get("author"), str)} | {MAIN_AGENT}


def _stored_record(row: Any) -> dict[str, Any]:
    validated = validate(row)
    if not isinstance(row.get("fingerprint"), str) or not row["fingerprint"].strip():
        raise ValueError("stored record requires string fingerprint")
    if not isinstance(row.get("id"), str) or not row["id"].strip():
        raise ValueError("stored record requires string id")
    if not isinstance(row.get("created_at"), str) or not row["created_at"].strip():
        raise ValueError("stored record requires string created_at")
    return validated


def _records(profile: str) -> list[dict[str, Any]]:
    rows = []
    for row in paths.read_jsonl(ledger_path()):
        try:
            _stored_record(row)
        except ValueError:
            continue
        if row.get("profile") == profile:
            rows.append(row)
    return rows


def latest(profile: str) -> dict[str, Any] | None:
    rows = _records(profile)
    return rows[-1] if rows else None


def blocked_reviews(profile: str) -> int:
    count = 0
    for row in reversed(_records(profile)):
        if row["verdict"] == "viable" or not row.get("readiness"):
            break
        count += 1
    return count


def current(profile: str) -> dict[str, Any] | None:
    row = latest(profile)
    return row if row is not None and row["fingerprint"] == fingerprint(profile) else None


def status(profile: str) -> str:
    row = latest(profile)
    if row is None:
        return "no verdict"
    if row["fingerprint"] != fingerprint(profile):
        return f"stale {row['verdict']}"
    return row["verdict"]


def validate(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    if record.get("profile") not in list_profiles():
        raise ValueError("profile must be a registered profile")
    if record.get("verdict") not in VERDICTS:
        raise ValueError(f"verdict must be one of {', '.join(VERDICTS)}")
    for key in ("reason", "author"):
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    gaps = record.get("gaps", [])
    if not isinstance(gaps, list) or any(not isinstance(item, str) or not item.strip() for item in gaps):
        raise ValueError("gaps must be a list of non-empty strings")
    if record["verdict"] == "not_yet" and not gaps:
        raise ValueError("a not_yet verdict must list gaps")
    return record


def add(record: Any) -> dict[str, Any]:
    row = dict(validate(record))
    if row["verdict"] == "not_yet" and (len(row["gaps"]) != 1 or not row["gaps"][0].strip().endswith("?")):
        raise ValueError("give one targeted question ending in '?' and explain the decision it changes in reason")
    profile = row["profile"]
    with paths.ledger_lock(evidence_ledger()), paths.ledger_lock(situation_ledger()), paths.ledger_lock(ledger_path()):
        if row["author"] in producers(profile):
            raise ValueError("the verifier produced evidence or situations for this profile; dispatch a different subagent")
        if row["verdict"] == "viable":
            known = {item["id"] for item in current_evidence()}
            matched = matched_roots()
            states = [state(item, known, matched) for item in current_situations() if _mine(item, profile)]
            if "settled" not in states or "awaiting compile" in states:
                raise ValueError("viable requires at least one settled situation and none awaiting compile")
            from core.next_step import _answer_entry

            if any(item["check"] is None and _answer_entry(item) for item in predictions(profile)):
                raise ValueError("compare the answered predictions before recording viable")
        row["readiness"] = True
        row["notes_lines"] = notes_lines()
        row["fingerprint"] = fingerprint(profile)
        row["id"] = str(uuid.uuid4())
        row["created_at"] = paths.utc_now()
        paths.append_jsonl(ledger_path(), [row])
    return row


def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("viability", help="Record and show viability verdicts.")
    commands = parser.add_subparsers(dest="viability_command", required=True)
    commands.add_parser("template").set_defaults(func=handle_template)
    command = commands.add_parser("add")
    command.add_argument("file", nargs="?", default="-")
    command.set_defaults(func=handle_add)
    command = commands.add_parser("show")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.add_argument("--json", action="store_true")
    command.set_defaults(func=handle_show)


def handle_template(_args: argparse.Namespace) -> None:
    print(json.dumps(template(), indent=2))


def handle_add(args: argparse.Namespace) -> None:
    try:
        text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        row = add(json.loads(text))
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(f"viability add: {error}") from error
    print(f"{row['id']} verdict={row['verdict']} fingerprint={row['fingerprint']}")


def handle_show(args: argparse.Namespace) -> None:
    row = latest(args.profile)
    result = {"status": status(args.profile), "fingerprint": fingerprint(args.profile), "latest": row}
    if args.json:
        print(json.dumps(result, indent=2))
        return
    print(f"status: {result['status']} (inputs {result['fingerprint']})")
    if row:
        print(f"verdict: {row['verdict']} - {row['reason']}")
        print("\n".join(f"- gap: {gap}" for gap in row.get("gaps", [])))
