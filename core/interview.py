"""Questionnaire seeds, skipped interview entries, and suggested next hypotheticals."""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path
from typing import Any

from core import paths
from core.config import get_profile, list_profiles
from core.evidence import _local_source


def skip_ledger_path() -> Path:
    return paths.ca_home() / "ledger" / "interview-skips.jsonl"


def suggestion_ledger_path() -> Path:
    return paths.ca_home() / "ledger" / "interview-suggestions.jsonl"


def _field(row: dict[str, str], name: str) -> str:
    return next((value.strip() for key, value in row.items() if key and key.strip().casefold() == name and isinstance(value, str)), "")


def seeds(profile: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    with get_profile(profile).questions_csv.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            category = _field(row, "category")
            if not category:
                continue
            lines = found.setdefault(category, [])
            lines.append(f"{_field(row, 'goal')}: {_field(row, 'element')}")
            lines.extend(
                value.strip() for key, value in row.items()
                if key and re.fullmatch(r"question\s*\d+", key.strip(), re.I) and value and value.strip()
            )
    return found


def _stored_record(row: Any) -> dict[str, Any]:
    if not isinstance(row, dict):
        raise ValueError("record must be a JSON object")
    if row.get("profile") not in (None, *list_profiles()):
        raise ValueError("profile must be a registered profile or null")
    if not isinstance(row.get("source"), str) or not row["source"].strip():
        raise ValueError("source must be a non-empty string")
    if not isinstance(row.get("reason"), str) or not row["reason"].strip():
        raise ValueError("reason must be a non-empty string")
    if not isinstance(row.get("created_at"), str) or not row["created_at"].strip():
        raise ValueError("stored record requires string created_at")
    return row


def skips() -> list[dict[str, Any]]:
    rows = []
    for item in paths.read_jsonl(skip_ledger_path()):
        try:
            _stored_record(item)
        except ValueError:
            continue
        rows.append(item)
    return rows


def skip(source: str, reason: str) -> None:
    if not reason.strip():
        raise ValueError("--reason must be non-empty")
    local = _local_source(source)
    if local is None or local[1] is None:
        raise ValueError("source must be a local notes path with a line range")
    source_path, first, last = local
    if source_path.resolve() != paths.INTERVIEW_NOTES_PATH.resolve():
        raise ValueError(f"source must identify the interview notes ({paths.INTERVIEW_NOTES_SOURCE})")
    lines = source_path.read_text(encoding="utf-8").splitlines()
    final = last if last is not None else first
    if first < 1 or final < first or final > len(lines):
        raise ValueError("source line range is outside the notes file")
    paths.append_jsonl(skip_ledger_path(), [{"profile": None, "source": source, "reason": reason.strip(), "created_at": paths.utc_now()}])


def suggestions() -> list[dict[str, Any]]:
    return [
        row for row in paths.read_jsonl(suggestion_ledger_path())
        if isinstance(row, dict) and all(isinstance(row.get(key), str) and row[key].strip() for key in ("root", "reason", "author", "created_at"))
    ]


def suggest(root: str, reason: str, author: str) -> dict[str, Any]:
    from core.situations import current_records

    if not reason.strip() or not author.strip():
        raise ValueError("--reason and --author must be non-empty")
    situation = next((row for row in current_records() if root in (row["id"], row["root"])), None)
    if situation is None:
        raise ValueError(f"no current situation with id or root {root}")
    row = {"root": situation["root"], "profile": situation["profile"], "reason": reason.strip(), "author": author.strip(), "created_at": paths.utc_now()}
    paths.append_jsonl(suggestion_ledger_path(), [row])
    return row


def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("interview")
    commands = parser.add_subparsers(dest="interview_command", required=True)
    command = commands.add_parser("seeds", help="List questionnaire categories that seed situations.")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.set_defaults(func=handle_seeds)
    command = commands.add_parser("skip", help="Mark a notes entry that holds no evidence.")
    command.add_argument("--source", required=True)
    command.add_argument("--reason", required=True)
    command.set_defaults(func=handle_skip)
    command = commands.add_parser("suggest", help="Record the hypothetical the main agent should pose next.")
    command.add_argument("--root", required=True)
    command.add_argument("--reason", required=True)
    command.add_argument("--author", required=True)
    command.set_defaults(func=handle_suggest)


def handle_seeds(args: argparse.Namespace) -> None:
    for category, lines in seeds(args.profile).items():
        print(f"## {category}")
        print("\n".join(f"- {line}" for line in lines))


def handle_skip(args: argparse.Namespace) -> None:
    skip(args.source, args.reason)
    print("Recorded skipped entry.")


def handle_suggest(args: argparse.Namespace) -> None:
    row = suggest(args.root, args.reason, args.author)
    print(f"Recorded suggestion for {row['root']}.")
