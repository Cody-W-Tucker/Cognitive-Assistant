"""Explicit import of finished scored retired blind-test answers into evidence."""

from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from pathlib import Path
from typing import Any

from core import blind, evidence, interview, paths
from core.config import list_profiles

PROVENANCE_KIND = "retired-test-answer"
FIELDS = ("case", "claim", "quote", "author", "profile", "model")
HEADING = re.compile(
    r"^## .* - (?P<case>\S+) - Retired (?P<profile>\S+) test answer\s*$"
)
BLOCK = "\n".join


def template() -> dict[str, Any]:
    return {
        "case": "",
        "claim": "",
        "quote": "",
        "author": "",
        "profile": None,
        "model": "",
    }


def _notes_lines() -> list[str]:
    try:
        return paths.INTERVIEW_NOTES_PATH.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []


def _retired_entries(lines: list[str]) -> list[dict[str, Any]]:
    entries = []
    for first, last in interview.entry_ranges(lines):
        match = HEADING.match(lines[first - 1])
        if match:
            entries.append(
                {
                    "case": match.group("case"),
                    "profile": match.group("profile"),
                    "first": first,
                    "last": last,
                }
            )
    return entries


def _plain(line: str) -> str:
    text = line[1:]
    return text[1:] if text.startswith(" ") else text


def _block_parts(lines: list[str], first: int, last: int) -> dict[str, Any]:
    question: list[str] = []
    answer: list[str] = []
    mode = ""
    for line in lines[first:last]:
        if line.startswith("Hypothetical:"):
            question.append(line[len("Hypothetical:") :].strip())
            mode = "question"
        elif line.startswith("Answer (verbatim):"):
            mode = "before-answer"
        elif line.startswith("Tentative reading:"):
            mode = ""
        elif mode == "question" and line.strip():
            question.append(line.strip())
        elif mode == "question":
            mode = ""
        elif mode == "before-answer" and line.startswith(">"):
            answer.append(line)
            mode = "answer"
        elif mode == "answer":
            if line.startswith(">"):
                answer.append(line)
            else:
                break
    return {"question": " ".join(question).strip(), "answer": answer}


def _recorded_answer(entry: str | None) -> str | None:
    if not entry:
        return None
    quoted = [_plain(line) for line in entry.splitlines() if line.startswith(">")]
    if quoted:
        return " ".join(quoted)
    marker = "\nAnswer: "
    if marker in entry:
        return " ".join(
            line.strip()
            for line in entry.split(marker, 1)[1].splitlines()
            if line.strip()
        )
    return None


def _retired_entry(case_id: str, entries: list[dict[str, Any]]) -> dict[str, Any]:
    matching = [entry for entry in entries if entry["case"] == case_id]
    if not matching:
        raise ValueError(f"no retired interview notes entry for case {case_id}")
    if len(matching) > 1:
        raise ValueError(f"multiple retired interview notes entries for case {case_id}")
    return matching[0]


def _blind_case(case_id: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    cases = [
        row for row in rows if row.get("type") == "case" and row.get("id") == case_id
    ]
    if not cases:
        raise ValueError(f"blind case not found: {case_id}")
    if len(cases) > 1:
        raise ValueError(f"multiple blind cases share id {case_id}")
    case = cases[0]
    if case.get("origin") != "held-out":
        raise ValueError("retired answers must come from held-out blind cases")
    hypothetical = case.get("hypothetical")
    if not isinstance(hypothetical, str) or not hypothetical.strip():
        raise ValueError("blind case has no hypothetical")
    return case


def _blind_run(
    case_id: str, case: dict[str, Any], rows: list[dict[str, Any]]
) -> dict[str, Any]:
    run_id = case.get("run")
    runs = [row for row in rows if row.get("type") == "run" and row.get("id") == run_id]
    if not runs:
        raise ValueError(f"blind run not found for case {case_id}")
    if len(runs) > 1:
        raise ValueError(f"multiple blind runs share id {run_id}")
    run = runs[0]
    if run.get("profile") != case.get("profile"):
        raise ValueError("blind run profile does not match the case")
    return run


def _judgment(case_id: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    judgments = [
        row
        for row in rows
        if row.get("type") == "judgment" and row.get("case") == case_id
    ]
    if not judgments:
        raise ValueError("case has no judgment")
    if len(judgments) > 1:
        raise ValueError("case has multiple judgments")
    judgment = judgments[0]
    if any(judgment.get(arm) not in blind.VERDICTS for arm in blind.ARMS):
        raise ValueError("case judgment is malformed")
    if not isinstance(judgment.get("id"), str) or not judgment["id"].strip():
        raise ValueError("case judgment has no id")
    return judgment


def _finished_run(run_id: str, rows: list[dict[str, Any]]) -> None:
    held_out = [
        row
        for row in rows
        if row.get("type") == "case"
        and row.get("run") == run_id
        and row.get("origin") == "held-out"
        and isinstance(row.get("id"), str)
    ]
    if not held_out:
        raise ValueError("blind run has no held-out cases")
    held_ids = [row["id"] for row in held_out]
    if len(set(held_ids)) != len(held_ids):
        raise ValueError("blind run has duplicate held-out cases")
    judgments = []
    for case_id in held_ids:
        case_judgments = [
            row
            for row in rows
            if row.get("type") == "judgment" and row.get("case") == case_id
        ]
        if len(case_judgments) != 1:
            raise ValueError(f"blind run held-out case {case_id} does not have a single judgment")
        judgment = case_judgments[0]
        if any(judgment.get(arm) not in blind.VERDICTS for arm in blind.ARMS) or not isinstance(
            judgment.get("id"), str
        ) or not judgment["id"].strip():
            raise ValueError(f"blind run held-out case {case_id} judgment is malformed")
        judgments.append(judgment)
    if blind.held_out_verdict(judgments) is None:
        raise ValueError("blind run is still pending")


def _recorded_for_case(
    case_id: str, case: dict[str, Any], profile: str, rows: list[dict[str, Any]]
) -> str:
    arms = {
        row["arm"]: row
        for row in rows
        if row.get("type") == "prediction"
        and row.get("case") == case_id
        and isinstance(row.get("arm"), str)
    }
    try:
        recorded = _recorded_answer(blind.answer(profile, case, arms))
    except (KeyError, TypeError, ValueError):
        recorded = None
    if recorded is None:
        raise ValueError("recorded blind answer not found")
    return recorded


def _retired_parts(
    case_id: str,
    entry: dict[str, Any],
    case: dict[str, Any],
    lines: list[str],
    rows: list[dict[str, Any]],
    profile: str,
) -> tuple[list[str], list[str]]:
    parts = _block_parts(lines, entry["first"], entry["last"])
    if blind._normalized(parts["question"]) != blind._normalized(case["hypothetical"]):
        raise ValueError("retired entry question does not match the blind case")
    if not parts["answer"]:
        raise ValueError("retired entry has no quoted answer")
    plain = [_plain(line) for line in parts["answer"]]
    recorded = _recorded_for_case(case_id, case, profile, rows)
    if blind._normalized(" ".join(plain)) != blind._normalized(recorded):
        raise ValueError("retired answer does not match the recorded blind answer")
    return parts["answer"], plain


def _case_context(
    case_id: str,
    entries: list[dict[str, Any]],
    lines: list[str],
    rows: list[dict[str, Any]],
) -> dict[str, Any]:
    entry = _retired_entry(case_id, entries)
    case = _blind_case(case_id, rows)
    profile = case.get("profile")
    if profile not in list_profiles():
        raise ValueError("blind case has no registered profile")
    if entry["profile"] != profile:
        raise ValueError("retired entry profile does not match the blind case")
    run = _blind_run(case_id, case, rows)
    judgment = _judgment(case_id, rows)
    _finished_run(run["id"], rows)
    answer, plain = _retired_parts(case_id, entry, case, lines, rows, profile)
    return {
        "entry": entry,
        "case": case,
        "profile": profile,
        "run": run["id"],
        "judgment": judgment,
        "source": f"{paths.INTERVIEW_NOTES_SOURCE}:{entry['first']}-{entry['last']}",
        "answer": answer,
        "plain": plain,
        "provenance_judgment": {
            "id": judgment["id"],
            "soul": judgment["soul"],
            "control": judgment["control"],
        },
    }


def _strip_markers(text: str) -> str:
    lines = []
    for line in text.splitlines():
        if line.startswith(">"):
            line = _plain(line)
        lines.append(line)
    return "\n".join(lines)


def _stored_quote(context: dict[str, Any], quote: str | None) -> str:
    if quote is None:
        stored = BLOCK(context["answer"])
    else:
        if not isinstance(quote, str) or not quote.strip():
            raise ValueError("quote must be a non-empty string")
        plain_text = blind._normalized(" ".join(context["plain"]))
        target = blind._normalized(_strip_markers(quote))
        if not target or target not in plain_text:
            raise ValueError("quote must come from the retired answer")
        candidate = quote.strip()
        try:
            evidence.verify(context["source"], candidate)
            return candidate
        except ValueError:
            pass
        for start in range(len(context["plain"])):
            for end in range(start, len(context["plain"])):
                if target in blind._normalized(
                    " ".join(context["plain"][start : end + 1])
                ):
                    stored = BLOCK(context["answer"][start : end + 1])
                    evidence.verify(context["source"], stored)
                    return stored
        raise ValueError("quote must come from the retired answer")
    evidence.verify(context["source"], stored)
    return stored


def _provenance(context: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": PROVENANCE_KIND,
        "development": True,
        "case": context["case"]["id"],
        "run": context["run"],
        "blind_profile": context["profile"],
        "judgment": context["provenance_judgment"],
    }


def _same_provenance(value: Any, expected: dict[str, Any]) -> bool:
    return isinstance(value, dict) and value == expected


def _validate_input(
    record: Any,
    notes: list[str],
    entries: list[dict[str, Any]],
    rows: list[dict[str, Any]],
) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    extra = set(record) - set(FIELDS)
    if extra:
        raise ValueError(f"unexpected fields: {', '.join(sorted(extra))}")
    case_id = record.get("case")
    if not isinstance(case_id, str) or not case_id.strip():
        raise ValueError("case must be a non-empty string")
    case_id = case_id.strip()
    claim = record.get("claim")
    author = record.get("author")
    if not isinstance(claim, str) or not claim.strip():
        raise ValueError("claim must be a non-empty string")
    if not isinstance(author, str) or not author.strip():
        raise ValueError("author must be a non-empty string")
    profile = record.get("profile")
    if profile is not None and profile not in list_profiles():
        raise ValueError("profile must be a registered profile or null")
    model = record.get("model")
    if model is not None and (not isinstance(model, str) or not model.strip()):
        raise ValueError("model must be a non-empty string")
    context = _case_context(case_id, entries, notes, rows)
    quote = _stored_quote(context, record.get("quote"))
    row: dict[str, Any] = {
        "profile": profile,
        "claim": claim.strip(),
        "source": context["source"],
        "quote": quote,
        "author": author.strip(),
        "provenance": _provenance(context),
    }
    if model is not None:
        row["model"] = model.strip()
    evidence.validate(row)
    return row


def import_records(record: Any) -> list[tuple[dict[str, Any], bool]]:
    inputs = record if isinstance(record, list) else [record]
    if not inputs:
        raise ValueError("import requires at least one record")
    with (
        paths.ledger_lock(evidence.ledger_path()),
        paths.ledger_lock(blind.ledger_path()),
        paths.ledger_lock(paths.INTERVIEW_NOTES_PATH),
    ):
        notes = _notes_lines()
        entries = _retired_entries(notes)
        rows = blind.records()
        staged = [_validate_input(item, notes, entries, rows) for item in inputs]
        current = evidence.current_records()
        by_key = {(row["claim"], row["source"], row["quote"]): row for row in current}
        new_rows: list[dict[str, Any]] = []
        results: list[tuple[dict[str, Any], bool]] = []
        for row in staged:
            key = (row["claim"], row["source"], row["quote"])
            existing = by_key.get(key)
            if existing is not None:
                if not _same_provenance(existing.get("provenance"), row["provenance"]):
                    raise ValueError(
                        "current evidence already has this claim, source and quote without matching retired provenance: "
                        f"{existing['id']}"
                    )
                if (
                    existing.get("author") != row.get("author")
                    or existing.get("profile") != row.get("profile")
                    or existing.get("model") != row.get("model")
                ):
                    raise ValueError(
                        "already imported retired evidence has different author, profile or model"
                    )
                results.append((existing, False))
                continue
            created = {
                **row,
                "verified": evidence.verify(row["source"], row["quote"]),
                "id": str(uuid.uuid4()),
                "created_at": paths.utc_now(),
            }
            by_key[key] = created
            new_rows.append(created)
            results.append((created, True))
        if new_rows:
            paths.append_jsonl(evidence.ledger_path(), new_rows)
    return results


def list_retired(profile: str | None = None) -> list[dict[str, Any]]:
    lines = _notes_lines()
    entries = _retired_entries(lines)
    rows = blind.records()
    current = evidence.current_records()
    found = []
    for entry in entries:
        if profile is not None and entry["profile"] != profile:
            continue
        item: dict[str, Any] = {
            "case": entry["case"],
            "profile": entry["profile"],
            "source": f"{paths.INTERVIEW_NOTES_SOURCE}:{entry['first']}-{entry['last']}",
        }
        try:
            context = _case_context(entry["case"], entries, lines, rows)
        except ValueError as error:
            item.update({"status": "blocked", "reason": str(error)})
            found.append(item)
            continue
        expected = _provenance(context)
        imported = [
            row for row in current if _same_provenance(row.get("provenance"), expected)
        ]
        if imported:
            item.update(
                {
                    "status": "imported",
                    "run": context["run"],
                    "judgment": context["provenance_judgment"],
                    "evidence_ids": [row["id"] for row in imported],
                }
            )
        else:
            item.update(
                {
                    "status": "eligible",
                    "run": context["run"],
                    "judgment": context["provenance_judgment"],
                }
            )
        found.append(item)
    return found


def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser(
        "retired",
        help="Inspect and explicitly import finished scored retired blind-test answers as development evidence.",
    )
    commands = parser.add_subparsers(dest="retired_command", required=True)
    command = commands.add_parser("template", help="Print the import record fields.")
    command.set_defaults(func=handle_template)
    command = commands.add_parser(
        "list",
        help="List retired interview note entries and whether they can be imported.",
    )
    command.add_argument("--profile", choices=list_profiles())
    command.add_argument("--json", action="store_true")
    command.set_defaults(func=handle_list)
    command = commands.add_parser(
        "import",
        help="Import retired answers as evidence with provenance and idempotency.",
    )
    command.add_argument("file", nargs="?", default="-")
    command.set_defaults(func=handle_import)


def handle_template(_args: argparse.Namespace) -> None:
    print(json.dumps(template(), indent=2))


def handle_list(args: argparse.Namespace) -> None:
    rows = list_retired(args.profile)
    if args.json:
        print(json.dumps(rows, indent=2))
        return
    for row in rows:
        line = f"{row['case']} {row['profile']} {row['status']} {row['source']}"
        if row.get("reason"):
            line += f": {row['reason']}"
        if row.get("evidence_ids"):
            line += " evidence=" + ",".join(row["evidence_ids"])
        print(line)


def handle_import(args: argparse.Namespace) -> None:
    content = (
        sys.stdin.read()
        if args.file == "-"
        else Path(args.file).read_text(encoding="utf-8")
    )
    for row, created in import_records(json.loads(content)):
        suffix = "" if created else " existing=true"
        print(f"{row['id']} verified={str(row['verified']).lower()}{suffix}")
