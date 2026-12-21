"""Model-chosen worker cards exposed to the shared interview CLI."""

from __future__ import annotations

import json
import os
from typing import Any

from interview import persona_path  # noqa: F401

from core import cards  # noqa: E402
from core.config import list_profiles  # noqa: E402

PROFILES = list_profiles()


def _origin() -> str:
    return f"persona_worker:{os.path.realpath(os.getcwd())}"


def _required(args: dict[str, Any], key: str) -> str:
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")
    return value


def _profile(args: dict[str, Any]) -> str | None:
    value = args.get("profile")
    if value is None:
        return None
    if value not in PROFILES:
        raise ValueError(f"profile must be one of {', '.join(PROFILES)}")
    return value


def _commands(args: dict[str, Any]) -> list[str]:
    value = args.get("commands", [])
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise ValueError("commands must be an array of non-empty strings")
    return value


def _status(row: dict[str, Any]) -> str:
    claimed_at = row.get("claimed_at")
    if not claimed_at:
        return "unclaimed"
    return "claimed" if cards.claim_running(claimed_at) else "stale"


def _view(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row.get("id", ""),
        "role": row.get("role", ""),
        "scope": row.get("scope", ""),
        "profile": row.get("profile") or None,
        "author": row.get("author", ""),
        "issued_at": row.get("issued_at"),
        "claimed_at": row.get("claimed_at"),
        "status": _status(row),
    }


def _list(args: dict[str, Any]) -> dict[str, Any]:
    role = args.get("role")
    if role is not None and (not isinstance(role, str) or not role.strip()):
        raise ValueError("role must be a non-empty string")
    scope = args.get("scope")
    if scope is not None and (not isinstance(scope, str) or not scope.strip()):
        raise ValueError("scope must be a non-empty string")
    profile = _profile(args)
    selected = [row for row in cards.rows() if row.get("origin") == _origin()]
    if role is not None:
        selected = [row for row in selected if row.get("role") == role.strip()]
    if scope is not None:
        selected = [row for row in selected if row.get("scope") == scope.strip()]
    if profile is not None:
        selected = [row for row in selected if row.get("profile") in (None, "", profile)]
    selected.sort(key=lambda row: (str(row.get("issued_at") or ""), str(row.get("id") or "")))
    return {"cards": [_view(row) for row in selected]}


def _issue(args: dict[str, Any]) -> dict[str, Any]:
    role = _required(args, "role").strip()
    prompt = _required(args, "prompt").strip()
    scope = _required(args, "scope").strip()
    profile = _profile(args)
    commands = _commands(args)
    key = json.dumps([_origin(), profile, role, scope])
    existing = cards.load(cards.card_id(key))
    if existing is not None:
        author = existing.get("author") or ""
        stored_commands = [command.replace("<your author>", author) if author else command for command in commands]
        if existing.get("prompt") != prompt or existing.get("commands") != stored_commands:
            raise ValueError(
                "this work already has a card with different instructions; "
                "release it or use a new scope"
            )
    row = cards.issue(
        key, role, profile or "", commands, prompt, True,
        scope=scope, origin=_origin(),
    )
    return _view(row)


def _claim(args: dict[str, Any]) -> dict[str, Any]:
    identifier = _required(args, "id").strip()
    row, body, recovered = cards.claim_exclusive(identifier, origin=_origin())
    return {
        "id": identifier,
        "author": row.get("author", ""),
        "role": row.get("role", ""),
        "scope": row.get("scope", ""),
        "profile": row.get("profile") or None,
        "body": body,
        "token": row["claim_token"],
        "recovered": recovered,
    }


def _release(args: dict[str, Any]) -> dict[str, Any]:
    identifier = _required(args, "id").strip()
    token = _required(args, "token").strip()
    cards.release(identifier, token=token, origin=_origin())
    return {"released": identifier}


def worker(args: dict[str, Any]) -> dict[str, Any]:
    """Inspect, issue, claim, or release model-chosen independent worker cards."""
    if not isinstance(args, dict):
        raise ValueError("arguments must be a JSON object")
    action = _required(args, "action").strip()
    if action == "list":
        return _list(args)
    if action == "issue":
        return _issue(args)
    if action == "claim":
        return _claim(args)
    if action == "release":
        return _release(args)
    raise ValueError("action must be list, issue, claim, or release")


WORKER_TOOL: dict[str, Any] = {
    "description": (
        "Inspect existing model-issued worker cards, issue a scoped independent worker card with an "
        "explicit role and self-contained prompt, claim one card yourself and keep its token (give "
        "the returned body to a fresh subagent; an un-released claim recovers as stale after 30 "
        "minutes), or release a stopped claim with the token from your claim."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["list", "issue", "claim", "release"]},
            "id": {"type": "string", "description": "Card ID for claim or release."},
            "role": {"type": "string", "description": "Worker role for issue or a list filter."},
            "prompt": {"type": "string", "description": "Complete self-contained worker instructions for issue."},
            "scope": {"type": "string", "description": "Work scope identifying the card for issue or a list filter."},
            "profile": {"type": "string", "enum": PROFILES, "description": "Optional profile for issue or a list filter."},
            "commands": {"type": "array", "items": {"type": "string"}, "description": "Optional CLI commands printed with the issued card."},
            "token": {
                "type": "string",
                "description": "Claim token kept from claim, required to release a stopped card.",
            },
        },
        "required": ["action"],
        "oneOf": [
            {"properties": {"action": {"enum": ["list"]}}},
            {"properties": {"action": {"enum": ["issue"]}}, "required": ["role", "scope", "prompt"]},
            {"properties": {"action": {"enum": ["claim"]}}, "required": ["id"]},
            {"properties": {"action": {"enum": ["release"]}}, "required": ["id", "token"]},
        ],
        "additionalProperties": False,
    },
}
