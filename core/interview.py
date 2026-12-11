"""Append-only coverage ledger for questionnaire rows."""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path
from typing import Any

from core import paths
from core.config import get_profile, list_profiles
from core.evidence import _local_source


def ledger_path() -> Path:
    return paths.ca_home() / "ledger" / "interview-coverage.jsonl"


def rows(profile: str) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    used: set[str] = set()
    with get_profile(profile).questions_csv.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            category = _field(row, "category")
            goal = _field(row, "goal")
            element = _field(row, "element")
            identifier = re.sub(r"[^a-z0-9]+", "-", f"{category}/{goal}".casefold()).strip("-")
            if not identifier or identifier in used:
                raise ValueError(f"question row id is empty or duplicated: {identifier}")
            used.add(identifier)
            item = {"id": identifier, "category": category, "goal": goal, "element": element}
            item.update({
                key.strip(): value.strip()
                for key, value in row.items()
                if key and re.fullmatch(r"question\s*\d+", key.strip(), re.I) and value and value.strip()
            })
            found.append(item)
    return found


def _field(row: dict[str, str], name: str) -> str:
    return next((value.strip() for key, value in row.items() if key and key.strip().casefold() == name and isinstance(value, str)), "")


def records() -> list[dict[str, Any]]:
    result = []
    for item in paths.read_jsonl(ledger_path()):
        if isinstance(item, dict) and isinstance(item.get("rows"), list) and item.get("profile") in list_profiles():
            result.append(item)
    return result


def covered(profile: str) -> set[str]:
    known = {row["id"] for row in rows(profile)}
    return {identifier for item in records() if item["profile"] == profile for identifier in item["rows"] if isinstance(identifier, str) and identifier in known}


def add(profile: str, source: str, identifiers: list[str]) -> None:
    known = {row["id"] for row in rows(profile)}
    if not identifiers or any(identifier not in known for identifier in identifiers):
        raise ValueError("at least one valid row id is required")
    local = _local_source(source)
    if local is None:
        raise ValueError("source must be a local notes path with a line range")
    source_path, first, last = local
    expected = (paths.REPO_ROOT / "workspaces" / profile / "data" / "persona-interview-notes.md").resolve()
    if source_path.resolve() != expected or first is None:
        raise ValueError("source must identify this profile's interview notes and include a line range")
    lines = source_path.read_text(encoding="utf-8").splitlines()
    final = last if last is not None else first
    if first < 1 or final < first or final > len(lines):
        raise ValueError("source line range is outside the notes file")
    paths.append_jsonl(ledger_path(), [{
        "profile": profile, "source": source, "rows": list(dict.fromkeys(identifiers)),
        "created_at": paths.utc_now(),
    }])


def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("interview")
    commands = parser.add_subparsers(dest="interview_command", required=True)
    command = commands.add_parser("rows")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.set_defaults(func=handle_rows)
    command = commands.add_parser("answered")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.add_argument("--source", required=True)
    command.add_argument("--row", action="append", required=True)
    command.set_defaults(func=handle_answered)


def handle_rows(args: argparse.Namespace) -> None:
    for row in rows(args.profile):
        print(f"{row['id']}\t{row['category']}\t{row['goal']}\t{row['element']}")


def handle_answered(args: argparse.Namespace) -> None:
    add(args.profile, args.source, args.row)
    print(f"Recorded {len(args.row)} covered row(s).")
