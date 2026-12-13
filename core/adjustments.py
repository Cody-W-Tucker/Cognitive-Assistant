"""Append-only, independently authored corrections to compiled representations."""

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
from core.evidence import current_records as current_evidence
from core.predictions import MAIN_AGENT

TARGETS = ("profile", "soul", "posture", "skill", "tool", "spec")
SHARED_TARGETS = ("soul", "posture", "spec")
RULE_FIELDS = ("target", "rule", "when", "unless", "cause")
LEAK_SPAN = 32


def _contains_span(secret: str, candidate: str) -> bool:
    for start in range(len(secret) - LEAK_SPAN + 1):
        if secret[start:start + LEAK_SPAN] in candidate:
            return True
    return False


def _stored_batch(row: Any) -> list[Any]:
    if not isinstance(row, list) or not row:
        raise ValueError("stored adjustment ledger line must be a non-empty batch")
    for item in row:
        if not isinstance(item, dict):
            raise ValueError("stored adjustment record must be an object")
        _validate({k: v for k, v in item.items() if k not in ("id", "created_at")})
        _text(item.get("id"), "id")
        _text(item.get("created_at"), "created_at")
    return row


def ledger_path() -> Path:
    return paths.ca_home() / "ledger" / "adjustments.jsonl"


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _ids(value: Any, name: str) -> list[str]:
    if not isinstance(value, list) or not value:
        raise ValueError(f"{name} must be a non-empty list")
    items = [_text(item, name) for item in value]
    if len(set(items)) != len(items):
        raise ValueError(f"{name} contains duplicate IDs")
    return items


def _validate(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    retirement = record.get("retire", False)
    if not isinstance(retirement, bool) or ("retire" in record and not retirement):
        raise ValueError("retire must be true when present")
    common = {"profile", "run", "cases", "author", "evidence", "supersedes"}
    allowed = common | ({"retire", "reason"} if retirement else set(RULE_FIELDS))
    if set(record) - allowed:
        raise ValueError(f"unexpected fields: {', '.join(sorted(set(record) - allowed))}")
    row = {key: _text(record.get(key), key) for key in ("profile", "run", "author")}
    if row["profile"] not in list_profiles():
        raise ValueError("profile must be a registered profile")
    if row["author"].casefold() == MAIN_AGENT.casefold():
        raise ValueError("adjustments require an independent author, not the main agent")
    row["cases"] = _ids(record.get("cases"), "cases")
    row["evidence"] = _ids(record.get("evidence"), "evidence")
    if "supersedes" in record:
        row["supersedes"] = _text(record["supersedes"], "supersedes")
    if retirement:
        if "supersedes" not in row:
            raise ValueError("retirement requires supersedes")
        row["retire"] = True
        row["reason"] = _text(record.get("reason"), "reason")
    else:
        for key in RULE_FIELDS:
            row[key] = _text(record.get(key), key)
        if row["target"] not in TARGETS:
            raise ValueError(f"target must be one of {', '.join(TARGETS)}")
        if row["target"] == "tool" and row["profile"] != "operational":
            raise ValueError("tool adjustments require the operational profile")
    return row


def _records() -> list[dict[str, Any]]:
    path = ledger_path()
    if not path.exists():
        return []
    rows = []
    active_ids: set[str] = set()
    ids: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        local_rows = list(rows)
        local_ids = set(ids)
        local_active = set(active_ids)
        try:
            batch = json.loads(line)
            if not isinstance(batch, list) or not batch:
                raise ValueError("expected a non-empty adjustment batch")
            for item in batch:
                if not isinstance(item, dict):
                    raise ValueError("record must be an object")
                data = _validate({k: v for k, v in item.items() if k not in ("id", "created_at")})
                ident = _text(item.get("id"), "id")
                _text(item.get("created_at"), "created_at")
                if ident in local_ids:
                    raise ValueError("duplicate adjustment ID")
                previous = data.get("supersedes")
                if previous:
                    if previous not in local_active:
                        raise ValueError("supersedes is not active")
                    old = next((row for row in local_rows if row["id"] == previous), None)
                    if old is None or old["profile"] != data["profile"]:
                        raise ValueError("supersedes belongs to another profile")
                    local_active.remove(previous)
                local_ids.add(ident)
                if not data.get("retire"):
                    local_active.add(ident)
                local_rows.append({**data, "id": ident, "created_at": item["created_at"]})
        except (ValueError, TypeError):
            continue
        rows, ids, active_ids = local_rows, local_ids, local_active
    return rows


def active(profile: str) -> list[dict[str, Any]]:
    rows = _records()
    removed = {row.get("supersedes") for row in rows}
    return [row for row in rows if row["profile"] == profile and row["id"] not in removed and not row.get("retire")]


def covered(profile: str, run: str) -> set[str]:
    return {case for row in _records() if row["profile"] == profile and row["run"] == run for case in row["cases"]}


def render(profile: str, targets: tuple[str, ...] | None = None) -> str:
    rows = active(profile)
    if targets is not None:
        rows = [row for row in rows if row.get("target") in targets]
    return "\n".join(
        json.dumps({key: row[key] for key in ("id", "target", "rule", "when", "unless")}, sort_keys=True)
        for row in rows
    )


def fingerprint(profile: str) -> str:
    text = render(profile)
    return hashlib.sha256(text.encode("utf-8")).hexdigest() if text else ""


def _normalize_batch(record: Any) -> tuple[list[dict[str, Any]], str, str, str, list[str]]:
    inputs = record if isinstance(record, list) else [record]
    if not inputs:
        raise ValueError("adjustment batch must not be empty")
    batch = [_validate(item) for item in inputs]
    profile = batch[0]["profile"]
    run_id = batch[0]["run"]
    author = batch[0]["author"]
    if any((row["profile"], row["run"], row["author"]) != (profile, run_id, author) for row in batch):
        raise ValueError("all adjustments must have the same profile, run and author")
    case_ids = [case for row in batch for case in row["cases"]]
    if len(case_ids) != len(set(case_ids)):
        raise ValueError("each missed case must appear exactly once in the batch")
    return batch, profile, run_id, author, case_ids


def _require_recompile(profile: str, run_id: str, case_ids: list[str]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    from core import blind

    run = blind.current_run(profile)
    diagnosis = blind.diagnosis(run_id)
    if not run or run["id"] != run_id or not diagnosis or diagnosis.get("action") != "recompile":
        raise ValueError("run must be the current blind run diagnosed for recompile")
    cases = blind.cases(profile)
    misses = {case["id"]: case for case in cases if (case.get("judgment") or {}).get("soul") == "missed"}
    if not misses or set(case_ids) != set(misses):
        raise ValueError("batch must cover every missed case from the current run exactly once")
    if covered(profile, run_id):
        raise ValueError("this run has already been handled")
    return cases, diagnosis


def _require_independent_author(author: str, diagnosis: dict[str, Any], cases: list[dict[str, Any]]) -> None:
    authors = {diagnosis.get("author")}
    for case in cases:
        authors.update((case.get("author"), (case.get("judgment") or {}).get("author")))
        authors.update(prediction.get("author") for prediction in case.get("predictions", {}).values())
    if author.casefold() in {value.casefold() for value in authors if isinstance(value, str)}:
        raise ValueError("adjustment author must be independent of diagnosis and blind authors")


def _heldout_secrets(profile: str, cases: list[dict[str, Any]]) -> list[str]:
    from core import blind

    secrets = []
    for case in cases:
        secrets.append(case["hypothetical"])
        secrets.extend((case.get("answer") or "").splitlines())
    seen = {case["id"] for case in cases}
    rows = blind.records()
    arms: dict[str, dict[str, dict[str, Any]]] = {}
    for entry in rows:
        if entry.get("type") == "prediction" and isinstance(entry.get("case"), str) and isinstance(entry.get("arm"), str):
            arms.setdefault(entry["case"], {})[entry["arm"]] = entry
    for entry in rows:
        if entry["type"] != "case" or entry.get("profile") != profile or entry["id"] in seen:
            continue
        seen.add(entry["id"])
        if isinstance(entry.get("hypothetical"), str):
            secrets.append(entry["hypothetical"])
        try:
            resolved = blind.answer(profile, entry, arms.get(entry["id"], {}))
        except (ValueError, KeyError):
            resolved = None
        if resolved:
            secrets.extend(resolved.splitlines())
    return secrets


def _check_leak(row: dict[str, Any], secrets: list[str]) -> None:
    from core import blind

    fields = ("reason",) if row.get("retire") else RULE_FIELDS
    normalized = {key: " ".join(row[key].split()).casefold() for key in fields}
    for line in secrets:
        text = " ".join(line.lstrip("> ").split()).casefold()
        if len(text) >= blind.LEAK_QUOTE and any(text in normalized[key] for key in fields):
            raise ValueError("adjustments must not contain test questions or answers")
        if len(text) >= LEAK_SPAN and any(_contains_span(text, normalized[key]) for key in fields):
            raise ValueError("adjustments must not contain test questions or answers")


def _stage_row(
    row: dict[str, Any],
    current: list[dict[str, Any]],
    evidence_ids: set[str],
    secrets: list[str],
) -> dict[str, Any]:
    if not set(row["evidence"]) <= evidence_ids:
        raise ValueError("evidence must contain current evidence IDs for this profile")
    previous = row.get("supersedes")
    if previous:
        if previous not in {item["id"] for item in current}:
            raise ValueError("supersedes must identify an active adjustment in this profile")
        current[:] = [item for item in current if item["id"] != previous]
    if not row.get("retire") and any(
        all(item[key] == row[key] for key in ("target", "rule", "when", "unless")) for item in current
    ):
        raise ValueError("duplicate active adjustment")
    _check_leak(row, secrets)
    item = {**row, "id": str(uuid.uuid4()), "created_at": paths.utc_now()}
    if not item.get("retire"):
        current.append(item)
    return item


def add(record: Any) -> list[dict[str, Any]]:
    batch, profile, run_id, author, case_ids = _normalize_batch(record)
    with paths.ledger_lock(ledger_path()):
        current = active(profile)
        cases, diagnosis = _require_recompile(profile, run_id, case_ids)
        _require_independent_author(author, diagnosis, cases)
        evidence_ids = {item["id"] for item in current_evidence() if item.get("profile") in (None, profile)}
        secrets = _heldout_secrets(profile, cases)
        created = [_stage_row(row, current, evidence_ids, secrets) for row in batch]
        paths.append_jsonl(ledger_path(), [created])
    return created


def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("adjustment", help="Record independently reviewed representation corrections.")
    commands = parser.add_subparsers(dest="adjustment_command", required=True)
    command = commands.add_parser("add")
    command.add_argument("file", nargs="?", default="-")
    command.set_defaults(func=handle_add)
    command = commands.add_parser("review")
    command.add_argument("file", nargs="?", default="-")
    command.set_defaults(func=handle_review)
    command = commands.add_parser("list")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.add_argument("--json", action="store_true")
    command.set_defaults(func=handle_list)


def handle_add(args: argparse.Namespace) -> None:
    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    for row in add(json.loads(text)):
        print(row["id"])


def handle_review(args: argparse.Namespace) -> None:
    from core.adjustment_review import record

    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    print(record(json.loads(text)))


def handle_list(args: argparse.Namespace) -> None:
    rows = active(args.profile)
    print(json.dumps(rows, indent=2) if args.json else render(args.profile))
