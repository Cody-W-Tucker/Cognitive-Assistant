"""Append-only situation evidence ledger and downstream handoff.

Records contain id, created_at, profile, summary, translation, compass, grade,
grade_reason, reason, model, author, categories, hypothetical, and optional
set_aside and supersedes. A situation's stable identity is the root of its
supersedes chain.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path
from typing import Any

from core.config import list_profiles
from core.interview import seeds
from core.evidence import all_records as all_evidence, current_records as current_evidence, ledger_path as evidence_ledger_path
from core.paths import append_jsonl, atomic_write, ca_home, ledger_lock, read_jsonl, utc_now

DIRECTIONS = ("north", "west", "east", "south")
PROFILES = tuple(list_profiles())
PENDING = "pending compilation"
SETTLED_GRADE = 2
STUCK_MISSES = 2
STATES = ("hypothetical", "awaiting compile", "settled", "set aside")


def ledger_path() -> Path:
    return ca_home() / "ledger" / "situations.jsonl"


def template() -> dict[str, Any]:
    return {
        "profile": None,
        "summary": "",
        "translation": "",
        "compass": {
            direction: {"findings": "", "evidence": [], "status": "needs research"} for direction in DIRECTIONS
        },
        "grade": 0,
        "grade_reason": PENDING,
        "reason": "",
        "categories": [],
        "hypothetical": "",
        "author": "",
        "model": "",
    }


def _validate_compass(compass: Any, *, allow_superseded: bool) -> None:
    if not isinstance(compass, dict) or set(compass) != set(DIRECTIONS):
        raise ValueError("compass must contain exactly north, west, east, south")
    for direction in DIRECTIONS:
        value = compass[direction]
        if not isinstance(value, dict) or not isinstance(value.get("findings"), str):
            raise ValueError(f"{direction} must contain findings, evidence, and status")
        allowed = ("found", "none found", "needs research") if not allow_superseded else (None, "found", "none found", "needs research")
        if value.get("status") not in allowed:
            raise ValueError(f"{direction}.status must be found, none found, or needs research")
        if not allow_superseded and value.get("status") in ("found", "none found") and not value["findings"].strip():
            raise ValueError(f"{direction}.findings must be non-empty when status is {value['status']}")
        evidence = value.get("evidence")
        if not isinstance(evidence, list):
            raise ValueError(f"{direction}.evidence must be a list")
        if any(not isinstance(item, str) or not item.strip() for item in evidence):
            raise ValueError(f"{direction}.evidence must contain non-empty evidence ids")


def _validate_evidence_links(compass: dict[str, Any], known: set[str]) -> None:
    for direction in DIRECTIONS:
        for evidence_id in compass[direction]["evidence"]:
            if evidence_id not in known:
                raise ValueError(f"unknown current evidence id: {evidence_id}")


def _validate_grade(record: dict[str, Any], allow_legacy: bool) -> None:
    if allow_legacy and "grade_reason" not in record:
        return
    if not isinstance(record.get("grade"), int) or isinstance(record["grade"], bool) or record["grade"] not in range(4):
        raise ValueError("grade must be an integer from 0 to 3")
    if not allow_legacy and record["grade"] > 0 and record.get("grade_reason") == PENDING:
        raise ValueError('grade_reason "pending compilation" is reserved for ungraded records')
    if not isinstance(record.get("grade_reason"), str) or not record["grade_reason"].strip():
        raise ValueError("grade_reason must be a non-empty string")


def _validate_optional(record: dict[str, Any]) -> None:
    for field in ("supersedes", "author", "set_aside", "hypothetical"):
        if field in record and (not isinstance(record[field], str) or not record[field].strip()):
            raise ValueError(f"{field} must be a non-empty string")
    categories = record.get("categories", [])
    if not isinstance(categories, list) or any(not isinstance(item, str) or not item.strip() for item in categories):
        raise ValueError("categories must be a list of non-empty strings")


def validate(record: Any, *, allow_superseded: bool = False) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    required = ("profile", "summary", "translation", "compass", "reason", "model")
    missing = [field for field in required if field not in record]
    if missing:
        raise ValueError(f"missing required fields: {', '.join(missing)}")
    if record["profile"] not in (None, *PROFILES):
        raise ValueError(f"profile must be one of {', '.join(PROFILES)}, or null")
    for field in ("summary", "translation", "reason", "model"):
        if not isinstance(record[field], str) or not record[field].strip():
            raise ValueError(f"{field} must be a non-empty string")
    compass = record["compass"]
    _validate_compass(compass, allow_superseded=allow_superseded)
    if "skills" in record:
        skills = record["skills"]
        if (
            not isinstance(skills, list)
            or any(
                not isinstance(item, str)
                or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item)
                for item in skills
            )
        ):
            raise ValueError("skills must be a list of lowercase hyphenated skill slugs")
    known = {row["id"] for row in all_evidence()} if allow_superseded else {row["id"] for row in current_evidence()}
    _validate_evidence_links(compass, known)
    _validate_optional(record)
    if "grade" in record or "grade_reason" in record:
        _validate_grade(record, allow_superseded)
    elif not allow_superseded:
        raise ValueError("grade and grade_reason are required")
    if not allow_superseded and any("status" not in compass[direction] for direction in DIRECTIONS):
        raise ValueError("every direction requires a status")
    return record


def grade(record: dict[str, Any]) -> int:
    value = record.get("grade")
    reason = record.get("grade_reason")
    return value if isinstance(value, int) and not isinstance(value, bool) and isinstance(reason, str) and reason.strip() else -1


def is_pending(record: dict[str, Any]) -> bool:
    return record.get("grade_reason") == PENDING


def _complete(record: dict[str, Any]) -> bool:
    return all(
        record["compass"][direction].get("status") in ("found", "none found")
        and record["compass"][direction].get("findings", "").strip()
        for direction in DIRECTIONS
    )


def state(record: dict[str, Any], known: set[str], matched: dict[str, str]) -> str:
    if record.get("set_aside"):
        return "set aside"
    has_evidence = any(record["compass"][direction]["evidence"] for direction in DIRECTIONS)
    if stale_evidence_ids(record, known) or not record.get("hypothetical"):
        return "awaiting compile"
    if is_pending(record):
        return "awaiting compile" if has_evidence else "hypothetical"
    if grade(record) >= SETTLED_GRADE and _complete(record) and matched.get(record.get("root", "")) == record["hypothetical"]:
        return "settled"
    if not _complete(record):
        return "awaiting compile"
    return "hypothetical"


def matched_from(predictions: list[dict[str, Any]]) -> dict[str, str]:
    checked = sorted(
        (row for row in predictions if row.get("check") and row["check"]["verdict"] != "void"),
        key=lambda row: row["check"]["created_at"],
    )
    latest = {row["situation"]: row for row in checked}
    return {root: row["hypothetical"] for root, row in latest.items() if row["check"]["verdict"] == "matched"}


def matched_roots() -> dict[str, str]:
    from core.predictions import matched_roots as recorded

    return recorded()


def _prediction_authors(root: str) -> set[str]:
    from core.predictions import predictions

    return {row["author"] for row in predictions() if row["situation"] == root}


def missed_twice(predictions: list[dict[str, Any]], root: str, hypothetical: str) -> bool:
    checked = sorted(
        (row for row in predictions if row["situation"] == root and row["check"] and row["check"]["verdict"] != "void"),
        key=lambda row: row["check"]["created_at"],
    )[-STUCK_MISSES:]
    return len(checked) == STUCK_MISSES and all(
        row["check"]["verdict"] == "missed" and row["hypothetical"] == hypothetical for row in checked
    )


def root_id(record_id: str, rows: list[dict[str, Any]]) -> str:
    by_id = {row["id"]: row for row in rows}
    current = record_id
    seen: set[str] = set()
    while current in by_id and current not in seen:
        seen.add(current)
        parent = by_id[current].get("supersedes")
        if not isinstance(parent, str) or parent not in by_id:
            return current
        current = parent
    return current


def chain_authors(record_id: str, rows: list[dict[str, Any]]) -> set[str]:
    by_id = {row["id"]: row for row in rows}
    authors: set[str] = set()
    seen: set[str] = set()
    current: Any = record_id
    while isinstance(current, str) and current in by_id and current not in seen:
        seen.add(current)
        row = by_id[current]
        if isinstance(row.get("author"), str):
            authors.add(row["author"])
        current = row.get("supersedes")
    return authors


def _check_verifier(record: dict[str, Any], stored: list[dict[str, Any]], evidence: dict[str, dict[str, Any]]) -> None:
    if not record.get("supersedes"):
        raise ValueError("a graded or set-aside record must supersede the record it verifies")
    if record["author"] in chain_authors(record["supersedes"], stored):
        raise ValueError("the verifier wrote a record in this situation's supersedes chain; dispatch a different subagent")
    cited = {item for direction in DIRECTIONS for item in record["compass"][direction]["evidence"]}
    if record["author"] in {evidence[item].get("author") for item in cited if item in evidence}:
        raise ValueError("the verifier filed evidence this record cites; dispatch a different subagent")
    if record["author"] in _prediction_authors(root_id(record["supersedes"], stored)):
        raise ValueError("the verifier predicted this situation; dispatch a different subagent")


def _check_outcome(record: dict[str, Any], stored: list[dict[str, Any]]) -> None:
    if record.get("set_aside"):
        if is_pending(record) or record["grade"] != 0:
            raise ValueError("a set-aside record needs grade 0 and a non-pending grade_reason")
    elif not is_pending(record):
        if not _complete(record):
            raise ValueError("a compiled record needs every direction found or none found, with findings")
        from core.predictions import predictions

        if missed_twice(predictions(), root_id(record["supersedes"], stored), record["hypothetical"]):
            raise ValueError("the latest two predictions of this hypothetical missed; rewrite the hypothetical or set the situation aside")


def check_new(record: dict[str, Any], stored: list[dict[str, Any]], evidence: dict[str, dict[str, Any]]) -> None:
    if "author" not in record:
        raise ValueError("new situation records require author")
    if record["profile"] is None:
        raise ValueError("new situation records require a profile")
    for direction in DIRECTIONS:
        for item in record["compass"][direction]["evidence"]:
            row = evidence.get(item)
            if row is not None and row.get("profile") not in (None, record["profile"]):
                raise ValueError("a situation may only cite evidence for its own profile")
    if not record.get("hypothetical") and not record.get("set_aside"):
        raise ValueError("new situation records require a hypothetical question")
    if not record.get("categories"):
        raise ValueError("new situation records require at least one questionnaire category")
    known = set(seeds(record["profile"]))
    unknown = [item for item in record["categories"] if item not in known]
    if unknown:
        raise ValueError("unknown questionnaire categories: " + ", ".join(unknown))
    if record.get("set_aside") or not is_pending(record):
        _check_verifier(record, stored, evidence)
    _check_outcome(record, stored)


def stored_records() -> list[dict[str, Any]]:
    rows = []
    for row in read_jsonl(ledger_path()):
        if not isinstance(row, dict):
            continue
        try:
            _stored_record(row)
        except ValueError:
            continue
        rows.append(row)
    return rows


def stale_evidence_ids(row: dict[str, Any], known: set[str] | None = None) -> list[str]:
    ids = known if known is not None else {item["id"] for item in current_evidence()}
    return [item for direction in DIRECTIONS for item in row["compass"][direction]["evidence"] if item not in ids]


def _expanded(row: dict[str, Any]) -> dict[str, Any]:
    records = {item["id"]: item for item in current_evidence()}
    result = dict(row)
    result["compass"] = {
        direction: {
            **row["compass"][direction],
            "evidence": [records[item] if item in records else {"id": item, "missing_from_current_evidence": True} for item in row["compass"][direction]["evidence"]],
        } for direction in DIRECTIONS
    }
    return result


def _stored_record(row: dict[str, Any]) -> dict[str, Any]:
    validate(row, allow_superseded=True)
    if not isinstance(row.get("id"), str) or not row["id"].strip():
        raise ValueError("stored record requires string id")
    if not isinstance(row.get("created_at"), str) or not row["created_at"].strip():
        raise ValueError("stored record requires string created_at")
    return row


def current_records() -> list[dict[str, Any]]:
    rows = stored_records()
    superseded = {row["supersedes"] for row in rows if row.get("supersedes")}
    return [{**row, "root": root_id(row["id"], rows)} for row in rows if row.get("id") not in superseded]


def handle_template(_args: argparse.Namespace) -> None:
    print(json.dumps(template(), indent=2))


def handle_add(args: argparse.Namespace) -> None:
    try:
        text = (
            sys.stdin.read()
            if args.file == "-"
            else Path(args.file).read_text(encoding="utf-8")
        )
        record = validate(json.loads(text))
        with ledger_lock(evidence_ledger_path()):
            with ledger_lock(ledger_path()):
                evidence = {row["id"]: row for row in current_evidence()}
                _validate_evidence_links(record["compass"], set(evidence))
                check_new(record, stored_records(), {row["id"]: row for row in all_evidence()})
                if record.get("supersedes"):
                    previous = next((row for row in current_records() if row.get("id") == record["supersedes"]), None)
                    if previous is None:
                        raise ValueError(f"superseded id is not current: {record['supersedes']}")
                    if previous.get("profile") not in (None, record["profile"]):
                        raise ValueError("a record cannot supersede another profile's situation")
                record["id"] = str(uuid.uuid4())
                record["created_at"] = utc_now()
                append_jsonl(ledger_path(), [record])
        print(f"{record['id']} grade={record['grade']}")
    except (OSError, json.JSONDecodeError, ValueError) as error:
        raise SystemExit(f"situation add: {error}") from error


def _selected(args: argparse.Namespace) -> list[dict[str, Any]]:
    rows = current_records()
    if args.profile:
        rows = [row for row in rows if row.get("profile") in (None, args.profile)]
    if args.min_grade is not None:
        rows = [row for row in rows if grade(row) >= args.min_grade]
    if args.state:
        known = {row["id"] for row in current_evidence()}
        matched = matched_roots()
        rows = [row for row in rows if state(row, known, matched) == args.state]
    return sorted(rows, key=lambda row: row.get("created_at", ""), reverse=True)


def handle_list(args: argparse.Namespace) -> None:
    rows = _selected(args)
    if args.json:
        print(json.dumps(rows, indent=2))
        return
    known = {row["id"] for row in current_evidence()}
    matched = matched_roots()
    print("ID  ROOT  GRADE  STATE  PROFILE  SUMMARY")
    for row in rows:
        print(f"{row['id']}  {row['root']}  {grade(row)}  {state(row, known, matched)}  {row.get('profile') or '-'}  {row['summary']}")


def handle_show(args: argparse.Namespace) -> None:
    stored = stored_records()
    if not any(item.get("id") == args.id for item in stored):
        raise SystemExit(f"situation show: id not found: {args.id}")
    root = root_id(args.id, stored)
    row = next((item for item in current_records() if item["root"] == root), None)
    if row is None:
        raise SystemExit(f"situation show: no current record for root {root}")
    print(json.dumps(_expanded(row), indent=2))


def _handoff(args: argparse.Namespace) -> str:
    all_rows = current_records()
    if args.profile:
        all_rows = [row for row in all_rows if row.get("profile") in (None, args.profile)]
    known = {item["id"] for item in current_evidence()}
    fresh = [row for row in all_rows if not stale_evidence_ids(row, known)]
    stale = len(all_rows) - len(fresh)
    eligible = [row for row in fresh if grade(row) >= args.min_grade]
    excluded = len(fresh) - len(eligible)
    recurrence: dict[str, int] = {}
    for row in fresh:
        west = (
            row.get("compass", {})
            .get("west", {})
            .get("findings", "")
            .strip()
            .casefold()
        )
        if west:
            recurrence[west] = recurrence.get(west, 0) + 1
    eligible.sort(
        key=lambda row: (
            row.get("grade", 0),
            recurrence.get(
                row.get("compass", {})
                .get("west", {})
                .get("findings", "")
                .strip()
                .casefold(),
                0,
            ),
            row.get("created_at", ""),
        ),
        reverse=True,
    )
    eligible = eligible[: args.limit]
    lines = [
        "# Situation ledger handoff",
        f"Eligible items: {len(eligible)}; excluded below grade {args.min_grade}: {excluded}; stale (superseded evidence, supersede the situation): {stale}.",
        "Search for additional positive and negative examples with the available session and note tools.",
        "Use these translations as a positive decoding rubric; propose persona (SOUL/human_profile) edits only with cited ledger IDs.",
    ]
    for row in eligible:
        lines.extend(
            [
                "",
                f"## {row['id']} (grade {grade(row)})",
                f"Grade reason: {row['grade_reason']}",
                row["summary"],
                f"Translation: {row['translation']}",
                f"Why: {row['reason']}",
            ]
        )
        for direction in DIRECTIONS:
            section = row["compass"][direction]
            lines.extend(["", f"### {direction.title()}", section["findings"]])
            lines.extend(
                (f"- {item['source']}: {item['quote']}" if "source" in item else f"- {item.get('id', '?')}: missing from current evidence") for item in _expanded(row)["compass"][direction]["evidence"]
            )
    return "\n".join(lines) + "\n"


def handle_handoff(args: argparse.Namespace) -> None:
    content = _handoff(args)
    if args.output:
        atomic_write(Path(args.output), content)
    print(content, end="")


def _grade_value(text: str) -> int:
    value = int(text)
    if value < 0 or value > 3:
        raise argparse.ArgumentTypeError("--min-grade must be 0, 1, 2, or 3")
    return value


def _positive_int(text: str) -> int:
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("--limit must be a positive integer")
    return value


def add_parsers(subparsers: argparse._SubParsersAction) -> None:
    """Register `situation` and dispatch through argparse's `func` attribute."""
    parser = subparsers.add_parser(
        "situation",
        help="Record compass-graded situations and build the downstream handoff.",
    )
    commands = parser.add_subparsers(dest="situation_command", required=True)
    command = commands.add_parser("template")
    command.set_defaults(func=handle_template)
    command = commands.add_parser("add")
    command.add_argument("file", nargs="?", default="-")
    command.set_defaults(func=handle_add)
    command = commands.add_parser("list")
    command.add_argument("--min-grade", type=_grade_value)
    command.add_argument("--profile", choices=PROFILES)
    command.add_argument("--state", choices=STATES)
    command.add_argument("--json", action="store_true")
    command.set_defaults(func=handle_list)
    command = commands.add_parser("show", help="Print the current record of the situation any of its ids (root or version) belongs to.")
    command.add_argument("id")
    command.set_defaults(func=handle_show)
    command = commands.add_parser("handoff")
    command.add_argument("--min-grade", type=_grade_value, default=2)
    command.add_argument("--limit", type=_positive_int, default=20)
    command.add_argument("--profile", choices=PROFILES)
    command.add_argument("--output")
    command.set_defaults(func=handle_handoff)
