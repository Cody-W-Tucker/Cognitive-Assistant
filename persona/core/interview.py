"""Questionnaire seeds, interview notes entries, skipped entries, and suggested next hypotheticals."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from core import paths
from core.config import get_profile, list_profiles
from core.evidence import _local_source, current_records as evidence_records


def note_lines() -> tuple[Path, list[str]] | None:
    note_path = paths.INTERVIEW_NOTES_PATH
    try:
        lines = note_path.read_text(encoding="utf-8", errors="replace").splitlines()
        resolved = note_path.resolve()
    except OSError:
        return None
    return (resolved, lines) if lines else None


def entry_ranges(lines: list[str]) -> list[tuple[int, int]]:
    starts = [index for index, line in enumerate(lines) if line.startswith("## ")] or [0]
    entries = []
    for start, boundary in zip(starts, [*starts[1:], len(lines)], strict=True):
        end = boundary - 1
        while end >= start and not lines[end].strip():
            end -= 1
        if end >= start:
            entries.append((start + 1, end + 1))
    return entries


def _source_bounds(source: str, resolved_notes: Path) -> tuple[int, int] | None:
    match = re.fullmatch(r"(.*):(\d+)(?:-(\d+))?", source)
    if not match:
        return None
    try:
        if (paths.PERSONA_ROOT / match[1]).resolve() != resolved_notes:
            return None
    except OSError:
        return None
    first = int(match[2])
    return first, int(match[3]) if match[3] else first


def uncovered_ranges() -> list[tuple[int, int]]:
    loaded = note_lines()
    if loaded is None:
        return []
    resolved, lines = loaded
    filed = [
        bounds for row in (*evidence_records(), *skips())
        if (bounds := _source_bounds(row.get("source", ""), resolved)) is not None
    ]
    return [
        (start, end) for start, end in entry_ranges(lines)
        if not any(first <= end and last >= start for first, last in filed)
    ]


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


def _situation_roots(names: list[str]) -> list[str]:
    from core.situations import current_records

    records = current_records()
    roots = []
    for name in names:
        situation = next((row for row in records if name in (row["id"], row["root"])), None)
        if situation is None:
            raise ValueError(f"no current situation with id or root {name}")
        if situation["root"] not in roots:
            roots.append(situation["root"])
    return roots


def _awaiting_prediction(roots: list[str]) -> list[str]:
    from core import cards
    from core.predictions import predictions
    from core.situations import current_records

    ids = {row["id"]: row["root"] for row in current_records() if row["root"] in roots}
    issued: dict[str, str] = {}
    for item in filter(None, (cards.load(path.stem) for path in cards.cards_dir().glob("*.json"))):
        key = str(item.get("key", ""))
        parts = key.split(":")
        if len(parts) > 1 and parts[0] == "predict" and parts[1] in ids:
            root = ids[parts[1]]
            issued[root] = max(issued.get(root, ""), str(item.get("issued_at") or ""))
    recorded: dict[str, str] = {}
    for row in predictions():
        recorded[row["situation"]] = max(recorded.get(row["situation"], ""), row["created_at"])
    return [root for root in roots if root in issued and recorded.get(root, "") < issued[root]]


def _block(question: str, answer: str, reading: str) -> list[str]:
    for name, value in (("--question", question), ("--reading", reading)):
        if any(line.startswith("##") for line in value.strip().splitlines()):
            raise ValueError(f"{name} must not contain a '##' heading line")
    quoted = [f"> {line.rstrip()}" if line.strip() else ">" for line in answer.strip().splitlines()]
    return [f"Question: {question.strip()}", "", "Answer (verbatim):", "", *quoted, "", f"Tentative reading: {reading.strip()}"]


def _append_notes(lines: list[str]) -> int:
    note_path = paths.INTERVIEW_NOTES_PATH
    text = note_path.read_text(encoding="utf-8") if note_path.exists() else ""
    existing = text.splitlines()
    separator = ("" if text.endswith("\n") else "\n") + ("\n" if existing and existing[-1].strip() else "") if existing else ""
    note_path.parent.mkdir(parents=True, exist_ok=True)
    with open(note_path, "a", encoding="utf-8") as handle:
        handle.write(separator + "\n".join(lines) + "\n")
    return len(note_path.read_text(encoding="utf-8").splitlines())


def add_entry(
    roots: list[str], title: str, question: str, answer: str, reading: str,
    without_prediction: bool = False, *, receipt: str | None = None,
) -> str:
    for name, value in (("--title", title), ("--question", question), ("--answer", answer), ("--reading", reading)):
        if not value.strip():
            raise ValueError(f"{name} must be non-empty")
    with paths.ledger_lock(paths.INTERVIEW_NOTES_PATH):
        found = _situation_roots(roots)
        heading = " - ".join(part for part in (datetime.now().date().isoformat(), ", ".join(found), " ".join(title.split())) if part)
        body = ["", *_block(question, answer, reading)]
        if receipt:
            existing = _receipted_entry(receipt, body)
            if existing is not None:
                return existing
            heading += f" [workflow:{receipt}]"
        waiting = [] if without_prediction else _awaiting_prediction(found)
        if waiting:
            raise ValueError(
                f"the prediction for {', '.join(waiting)} is not recorded yet; hold the answer and add it once the predictor returns, "
                "or pass --without-prediction if the predictor returned without recording one"
            )
        entry = [f"## {heading}", *body]
        last = _append_notes(entry)
        return f"{paths.INTERVIEW_NOTES_SOURCE}:{last - len(entry) + 1}-{last}"


def _receipted_entry(receipt: str, body: list[str]) -> str | None:
    try:
        lines = paths.INTERVIEW_NOTES_PATH.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return None
    marker = f" [workflow:{receipt}]"
    for index, line in enumerate(lines):
        if not line.startswith("## ") or not line.endswith(marker):
            continue
        end = index + 1 + len(body)
        if lines[index + 1:end] != body:
            raise ValueError("a different answer was already filed for this question")
        return f"{paths.INTERVIEW_NOTES_SOURCE}:{index + 1}-{end}"
    return None


def add_follow_up(question: str, answer: str, reading: str) -> str:
    from core.predictions import predictions

    for name, value in (("--question", question), ("--answer", answer), ("--reading", reading)):
        if not value.strip():
            raise ValueError(f"{name} must be non-empty")
    with paths.ledger_lock(paths.INTERVIEW_NOTES_PATH):
        lines = paths.INTERVIEW_NOTES_PATH.read_text(encoding="utf-8").splitlines() if paths.INTERVIEW_NOTES_PATH.exists() else []
        entries = [entry for entry in entry_ranges(lines) if lines[entry[0] - 1].startswith("## ")]
        if not entries:
            raise ValueError("the notes hold no entry to follow up; add one with `interview add`")
        last = entries[-1]
        try:
            resolved = paths.INTERVIEW_NOTES_PATH.resolve()
        except OSError:
            resolved = None
        compared = False
        if resolved is not None:
            for row in predictions():
                check = row.get("check")
                source = check.get("source") if isinstance(check, dict) else None
                bounds = _source_bounds(source, resolved) if isinstance(source, str) else None
                if bounds is not None and bounds[0] <= last[1] and last[0] <= bounds[1]:
                    compared = True
                    break
        if last not in uncovered_ranges() or compared:
            raise ValueError("the last entry is already filed or compared; add the follow-up as a new entry with `interview add`")
        return f"{paths.INTERVIEW_NOTES_SOURCE}:{last[0]}-{_append_notes(['### Follow-up', '', *_block(question, answer, reading)])}"


def _text(value: str) -> str:
    return sys.stdin.read() if value == "-" else value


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
    command = commands.add_parser("add", help="Append an answer as a new notes entry and print its source range.")
    command.add_argument("--root", action="append", default=[], help="A situation root the question tested; repeat for each.")
    command.add_argument("--title", required=True)
    command.add_argument("--question", required=True)
    command.add_argument("--answer", required=True, help="The person's words verbatim; '-' reads them from stdin.")
    command.add_argument("--reading", required=True)
    command.add_argument("--without-prediction", action="store_true", help="Append even though a predictor returned without recording.")
    command.set_defaults(func=handle_add)
    command = commands.add_parser("follow-up", help="Append a follow-up to the last notes entry and print its source range.")
    command.add_argument("--question", required=True)
    command.add_argument("--answer", required=True, help="The person's words verbatim; '-' reads them from stdin.")
    command.add_argument("--reading", required=True)
    command.set_defaults(func=handle_follow_up)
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


def handle_add(args: argparse.Namespace) -> None:
    print(add_entry(args.root, args.title, args.question, _text(args.answer), args.reading, args.without_prediction))


def handle_follow_up(args: argparse.Namespace) -> None:
    print(add_follow_up(args.question, _text(args.answer), args.reading))


def handle_skip(args: argparse.Namespace) -> None:
    skip(args.source, args.reason)
    print("Recorded skipped entry.")


def handle_suggest(args: argparse.Namespace) -> None:
    row = suggest(args.root, args.reason, args.author)
    print(f"Recorded suggestion for {row['root']}.")
