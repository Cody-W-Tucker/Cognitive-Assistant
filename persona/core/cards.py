"""Subagent cards kept under CA home, so the main agent dispatches an ID instead of a prompt."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core import paths

CLAIM_STALE_MINUTES = 30


def cards_dir() -> Path:
    return paths.ca_home() / "cards"


def card_id(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()[:12]


def _path(identifier: str) -> Path:
    return cards_dir() / f"{identifier}.json"


def load(identifier: str) -> dict[str, Any] | None:
    try:
        row = json.loads(_path(identifier).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return row if isinstance(row, dict) else None


def claim_age(claimed_at: Any) -> int | None:
    """Minutes since a card was claimed, or None when it is unclaimed or unreadable."""
    if not claimed_at or not isinstance(claimed_at, str):
        return None
    try:
        claimed = datetime.fromisoformat(claimed_at)
    except (ValueError, TypeError):
        return None
    if claimed.tzinfo is None:
        claimed = claimed.replace(tzinfo=timezone.utc)
    return max(0, int((datetime.now(timezone.utc) - claimed).total_seconds() // 60))


def stale_claim(claimed_at: Any) -> bool:
    """A claim with no result after CLAIM_STALE_MINUTES means its subagent most likely stopped."""
    age = claim_age(claimed_at)
    return age is not None and age >= CLAIM_STALE_MINUTES


def claim_running(claimed_at: Any) -> bool:
    """Whether a readable claim is still inside its lease."""
    age = claim_age(claimed_at)
    return age is not None and age < CLAIM_STALE_MINUTES


def rows() -> list[dict[str, Any]]:
    """Every readable card, without claiming or writing anything."""
    found = []
    directory = cards_dir()
    if not directory.is_dir():
        return found
    for path in sorted(directory.glob("*.json")):
        if not re.fullmatch(r"[0-9a-f]{12}", path.stem):
            continue
        row = load(path.stem)
        if row is not None and row.get("id") == path.stem:
            found.append(row)
    return found


def _body(row: dict[str, Any]) -> str:
    lines = []
    if row["author"]:
        lines += [f"Author: {row['author']}", "Set `author` to this value on every record you add.", ""]
    if row["commands"]:
        lines.append("Commands:")
        lines += [f"{index}. `{command}`" for index, command in enumerate(row["commands"], 1)]
        lines.append("")
    lines.append(row["prompt"])
    return "\n".join(lines)


def issue(
    key: str, role: str, profile: str, commands: list[str], prompt: str, recording: bool,
    *, scope: str | None = None, origin: str | None = None, refuse_changed_instructions: bool = False,
) -> dict[str, Any]:
    """Write the card for `key`, keeping its author once issued and its content once claimed."""
    identifier = card_id(key)
    with paths.ledger_lock(cards_dir() / "cards"):
        existing = load(identifier)
        if existing is not None and refuse_changed_instructions:
            existing_author = existing.get("author") or ""
            stored_commands = [
                command.replace("<your author>", existing_author) if existing_author else command
                for command in commands
            ]
            if existing.get("prompt") != prompt or existing.get("commands") != stored_commands:
                raise ValueError(
                    "this work already has a card with different instructions; "
                    "release it or use a new scope"
                )
        if existing is not None and existing.get("claimed_at"):
            return existing
        author = existing.get("author", "") if existing is not None else (f"dispatch-{uuid.uuid4()}" if recording else "")
        card_scope = scope if scope is not None else (existing.get("scope") if existing is not None else None)
        card_origin = origin if origin is not None else (existing.get("origin") if existing is not None else None)
        row = {
            "id": identifier, "key": key, "role": role, "profile": profile, "author": author,
            "commands": [command.replace("<your author>", author) for command in commands] if author else commands,
            "prompt": prompt,
            "issued_at": existing["issued_at"] if existing is not None else paths.utc_now(),
            "claimed_at": None,
        }
        if card_scope is not None:
            row["scope"] = card_scope
        if card_origin is not None:
            row["origin"] = card_origin
        paths.atomic_write(_path(identifier), json.dumps(row, indent=2) + "\n")
    return row


def claim(identifier: str) -> str:
    """Mark a card claimed; a stale claim is renewed, since its earlier subagent stopped."""
    with paths.ledger_lock(cards_dir() / "cards"):
        row = load(identifier)
        if row is None:
            raise ValueError(f"unknown card: {identifier}")
        if row.get("origin"):
            raise ValueError("use the issuing consumer to claim this card")
        if not row.get("claimed_at") or stale_claim(row["claimed_at"]):
            row["claimed_at"] = paths.utc_now()
            paths.atomic_write(_path(identifier), json.dumps(row, indent=2) + "\n")
    return _body(row)


def claim_exclusive(identifier: str, *, origin: str | None = None) -> tuple[dict[str, Any], str, bool]:
    """Claim one card for a single worker, recovering a stale or unreadable claim."""
    if not re.fullmatch(r"[0-9a-f]{12}", identifier):
        raise ValueError("invalid card ID")
    with paths.ledger_lock(cards_dir() / "cards"):
        row = load(identifier)
        if row is None:
            raise ValueError(f"unknown card: {identifier}")
        if row.get("origin") != origin:
            raise ValueError("card does not belong to this consumer")
        claimed_at = row.get("claimed_at")
        if claimed_at and claim_running(claimed_at):
            raise ValueError(f"card is already claimed: {identifier}")
        recovered = bool(claimed_at)
        row["claimed_at"] = paths.utc_now()
        row["claim_token"] = uuid.uuid4().hex
        paths.atomic_write(_path(identifier), json.dumps(row, indent=2) + "\n")
    return row, _body(row), recovered


def reserve(identifiers: list[str]) -> list[str]:
    reserved = []
    with paths.ledger_lock(cards_dir() / "cards"):
        for identifier in identifiers:
            if not re.fullmatch(r"[0-9a-f]{12}", identifier):
                raise ValueError(f"invalid card ID: {identifier}")
            row = load(identifier)
            if row is None:
                raise ValueError(f"unknown card: {identifier}")
            if row.get("origin"):
                raise ValueError("use the issuing consumer to claim this card")
            if row.get("claimed_at") and not stale_claim(row["claimed_at"]):
                continue
            row["claimed_at"] = paths.utc_now()
            paths.atomic_write(_path(identifier), json.dumps(row, indent=2) + "\n")
            reserved.append(identifier)
    return reserved


def release(identifier: str, *, token: str | None = None, origin: str | None = None) -> None:
    if not re.fullmatch(r"[0-9a-f]{12}", identifier):
        raise ValueError("invalid card ID")
    with paths.ledger_lock(cards_dir() / "cards"):
        row = load(identifier)
        if row is None:
            raise ValueError(f"unknown card: {identifier}")
        if row.get("origin") != origin:
            raise ValueError("card does not belong to this consumer")
        stored = row.get("claim_token")
        if isinstance(stored, str) and stored:
            if token != stored:
                raise ValueError(f"card claim token does not match: {identifier}")
        elif token is not None:
            raise ValueError(f"card is not claimed: {identifier}")
        row["claimed_at"] = None
        row.pop("claim_token", None)
        paths.atomic_write(_path(identifier), json.dumps(row, indent=2) + "\n")


def add_parser(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("card", help="Print a subagent card by ID and mark it claimed.")
    parser.add_argument("id")
    parser.set_defaults(func=handle_card)


def handle_card(args: argparse.Namespace) -> None:
    print(claim(args.id))
