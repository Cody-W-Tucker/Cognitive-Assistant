"""Append-only, quote-checked evidence ledger."""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path
from typing import Any

from core import paths
from core.config import list_profiles

def ledger_path() -> Path:
    return paths.ca_home() / "ledger" / "evidence.jsonl"

KINDS = ("observed", "self-report", "hypothetical")
HYPOTHETICAL_HEADING = re.compile(r"^## .*\(hypothetical\)\s*$")

def template() -> dict[str, Any]:
    return {"profile": None, "claim": "", "source": "", "quote": "", "kind": "", "author": "", "model": ""}

def _stored_record(row: dict[str, Any]) -> dict[str, Any]:
    validate(row)
    if not isinstance(row.get("id"), str) or not row["id"].strip():
        raise ValueError("stored record requires string id")
    if not isinstance(row.get("created_at"), str) or not row["created_at"].strip():
        raise ValueError("stored record requires string created_at")
    return row

def all_records() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in paths.read_jsonl(ledger_path()):
        if not isinstance(row, dict):
            continue
        try:
            _stored_record(row)
        except ValueError:
            continue
        rows.append(row)
    return rows

def current_records() -> list[dict[str, Any]]:
    rows = all_records()
    removed = {row.get("supersedes") for row in rows}
    return [row for row in rows if row["id"] not in removed]

def _local_source(source: str) -> tuple[Path, int | None, int | None] | None:
    if source.startswith(("http://", "https://")):
        return None
    match = re.fullmatch(r"(.+):(\d+)(?:-(\d+))?", source)
    path_text = match.group(1) if match else source
    path = Path(path_text).expanduser()
    if path.is_absolute():
        if not path.exists():
            return (path, None, None)
        return (path, int(match.group(2)) if match else None, int(match.group(3)) if match and match.group(3) else None)
    candidate = paths.REPO_ROOT / path
    if candidate.exists() or match or "/" in path_text or path_text.startswith(".") or bool(path.suffix):
        return (candidate, int(match.group(2)) if match else None, int(match.group(3)) if match and match.group(3) else None)
    return None

def verify(source: str, quote: str) -> bool:
    if not isinstance(quote, str) or not quote.strip():
        raise ValueError("quote must be a non-empty string")
    local = _local_source(source)
    if local is None:
        return False
    path, start, end = local
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise ValueError(f"local source does not exist or cannot be read: {path}") from error
    selected = lines[start - 1:start] if start is not None and end is None else (lines[max(0, (start or 1) - 1):end] if start is not None else lines)
    def normalize(value: str) -> str:
        return " ".join(value.split())
    if normalize(quote) not in normalize("\n".join(selected)):
        raise ValueError(f"quote not found verbatim in {source}")
    return True

def _hypothetical_entry(source: str) -> bool:
    local = _local_source(source)
    if local is None or local[1] is None:
        return False
    path, start, _end = local
    try:
        lines = path.read_text(encoding="utf-8").splitlines()[:start]
    except OSError:
        return False
    heading = next((line for line in reversed(lines) if line.startswith("## ")), "")
    return bool(HYPOTHETICAL_HEADING.match(heading))

def validate(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    if record.get("profile") not in (None, *list_profiles()):
        raise ValueError("profile must be a registered profile or null")
    claim = record.get("claim")
    if not isinstance(claim, str) or not claim.strip() or "\n" in claim or len(claim) > 300:
        raise ValueError("claim must be a non-empty single line of at most 300 characters")
    for key in ("source", "quote"):
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    for key in ("model", "author"):
        if key in record and (not isinstance(record[key], str) or not record[key].strip()):
            raise ValueError(f"{key} must be a non-empty string")
    if "kind" in record and record["kind"] not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}")
    if "supersedes" in record and (
        not isinstance(record["supersedes"], str) or not record["supersedes"].strip()
    ):
        raise ValueError("supersedes must be an id string")
    return record

def add(record: Any) -> list[dict[str, Any]]:
    inputs = record if isinstance(record, list) else [record]
    validated: list[tuple[dict[str, Any], bool]] = []
    for value in inputs:
        row = validate(value)
        missing = [key for key in ("kind", "author") if key not in row]
        if missing:
            raise ValueError(f"new evidence requires {', '.join(missing)}")
        if row["kind"] != "hypothetical" and _hypothetical_entry(row["source"]):
            raise ValueError("evidence from a (hypothetical) entry must have kind hypothetical")
        validated.append((row, verify(row["source"], row["quote"])))
    with paths.ledger_lock(ledger_path()):
        current = current_records()
        current_ids = {r["id"] for r in current}
        existing = {(r.get("claim"), r.get("source"), r.get("quote")) for r in current}
        created = []
        for row, verified in validated:
            replacement = row.get("supersedes")
            if replacement:
                if replacement not in current_ids:
                    raise ValueError(f"supersedes is not a current id: {replacement}")
                current_ids.remove(replacement)
            key = (row["claim"], row["source"], row["quote"])
            if key in existing:
                raise ValueError("duplicate current evidence")
            row = dict(row)
            row["verified"] = verified
            row["id"] = str(uuid.uuid4())
            row["created_at"] = paths.utc_now()
            created.append(row)
            existing.add(key)
        paths.append_jsonl(ledger_path(), created)
    return created

def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("evidence")
    commands = parser.add_subparsers(dest="evidence_command", required=True)
    commands.add_parser("template").set_defaults(func=handle_template)
    command = commands.add_parser("add")
    command.add_argument("file", nargs="?", default="-")
    command.set_defaults(func=handle_add)
    command = commands.add_parser("list")
    command.add_argument("--profile", choices=list_profiles())
    command.add_argument("--unlinked", action="store_true")
    command.add_argument("--json", action="store_true")
    command.set_defaults(func=handle_list)
    command = commands.add_parser("show")
    command.add_argument("id")
    command.set_defaults(func=handle_show)
    command = commands.add_parser("check", help="Read-only re-verification; corrections require a superseding evidence add", description="Re-verify quotes against their sources without changing the ledger (read-only). To correct a record, add a superseding evidence record.")
    command.add_argument("ids", nargs="*")
    command.set_defaults(func=handle_check)

def handle_template(_args: argparse.Namespace) -> None:
    print(json.dumps(template(), indent=2))

def handle_add(args: argparse.Namespace) -> None:
    try:
        content = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        for row in add(json.loads(content)):
            print(f"{row['id']} verified={str(row['verified']).lower()}")
    except (OSError, ValueError, json.JSONDecodeError) as error:
        raise SystemExit(f"evidence add: {error}") from error

def handle_list(args: argparse.Namespace) -> None:
    rows = current_records()
    if args.profile:
        rows = [row for row in rows if row.get("profile") in (None, args.profile)]
    if args.unlinked:
        from core.situations import DIRECTIONS, current_records as situation_records
        situations = situation_records()
        if args.profile:
            situations = [s for s in situations if s.get("profile") in (None, args.profile)]
        linked = {i for s in situations for d in DIRECTIONS for i in s["compass"][d]["evidence"]}
        rows = [row for row in rows if row["id"] not in linked]
    print(json.dumps(rows, indent=2) if args.json else "\n".join(f"{r['id']} {r.get('profile') or '-'} verified={r.get('verified')}: {r['claim']}" for r in rows))

def handle_show(args: argparse.Namespace) -> None:
    row = next((item for item in current_records() if item.get("id") == args.id), None)
    if row is None:
        raise SystemExit(f"evidence show: id not found: {args.id}")
    print(json.dumps(row, indent=2))

def handle_check(args: argparse.Namespace) -> None:
    selected = [row for row in current_records() if not args.ids or row["id"] in args.ids]
    failed = []
    for row in selected:
        try:
            result = verify(row["source"], row["quote"])
            print(f"{row['id']} verified={str(result).lower()}")
        except ValueError as error:
            failed.append(row["id"])
            print(f"{row['id']} FAILED: {error}")
    if failed:
        raise SystemExit(1)
