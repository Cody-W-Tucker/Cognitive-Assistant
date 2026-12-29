"""Independent coverage checks for the exact artifacts going to replay."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core import adjustments, blind, paths
from core.config import get_profile
from core.doctor import _compile_gate
from core.predictions import MAIN_AGENT


def ledger_path() -> Path:
    return paths.ca_home() / "ledger" / "adjustment-reviews.jsonl"


def _stored_record(row: Any) -> dict[str, Any]:
    if not isinstance(row, dict):
        raise ValueError("stored adjustment review must be an object")
    for key in ("profile", "snapshot", "created_at"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError(f"stored adjustment review requires string {key}")
    return row


def snapshot(profile: str) -> str:
    return f"{adjustments.fingerprint(profile)}:{blind.artifact_digest(profile)}"


def targets(profile: str) -> dict[str, str]:
    fixed = {
        paths.BOOTSTRAP_SOUL_PATH: "soul",
        paths.INTERACTION_POSTURE_PATH: "posture",
        paths.ALIGNMENT_SPEC_PATH: "spec",
        get_profile(profile).human_profile_path: "profile",
    }
    return {
        str(path.relative_to(paths.BUILD_ROOT)): fixed.get(path, "skill")
        for path in blind.artifacts(profile)
    }


def latest(profile: str) -> dict[str, Any] | None:
    fingerprint = adjustments.fingerprint(profile)
    for row in reversed(paths.read_jsonl(ledger_path())):
        if not isinstance(row, dict) or row.get("profile") != profile:
            continue
        rules, _, outputs = str(row.get("snapshot")).rpartition(":")
        if rules == fingerprint and blind.tested_outputs(profile, outputs):
            return row
    return None


def blocker(profile: str) -> str:
    if not adjustments.active(profile):
        return ""
    review = latest(profile)
    if not review or not review.get("checks"):
        return (review or {}).get("problem") or "Review adjustment coverage with the persona-interview skill before replay."
    return ""


def _verify_checks(profile: str, rules: dict[str, str], checks: Any) -> None:
    if not isinstance(checks, list):
        raise ValueError("checks must be a list")
    files = targets(profile)
    for check in checks:
        if not isinstance(check, dict) or not all(
            isinstance(check.get(key), str) and check[key].strip() for key in ("id", "path", "quote", "reason")
        ):
            raise ValueError("each check requires an adjustment id, path, quote and reason")
        target = rules.pop(check["id"], None)
        if not target or files.get(check["path"]) != target:
            raise ValueError("expected a unique active adjustment and its target artifact")
        if check["quote"] not in (paths.BUILD_ROOT / check["path"]).read_text(encoding="utf-8"):
            raise ValueError("quote is not in the cited artifact")
    if rules:
        raise ValueError("review every active adjustment")


def record(data: Any) -> str:
    if not isinstance(data, dict) or not all(
        isinstance(data.get(key), str) and data[key].strip() for key in ("profile", "author", "snapshot")
    ):
        raise ValueError("review requires profile, author and snapshot")
    profile = data["profile"]
    with paths.ledger_lock(ledger_path()):
        active = adjustments.active(profile)
        if not active or not _compile_gate([get_profile(profile)])[0]:
            raise ValueError("expected a current compile with active adjustments")
        if data["author"].strip().casefold() in {MAIN_AGENT.casefold(), *(str(row["author"]).strip().casefold() for row in active)}:
            raise ValueError("an independent reviewer is required")
        if latest(profile) or snapshot(profile) != data["snapshot"]:
            raise ValueError("stale or already reviewed adjustment snapshot")
        row = {key: data[key] for key in ("profile", "author", "snapshot")}
        if "problem" in data:
            if "checks" in data or not isinstance(data["problem"], str) or not data["problem"].strip():
                raise ValueError("give a nonempty problem instead of checks")
            row["problem"] = data["problem"]
        else:
            _verify_checks(profile, {rule["id"]: rule["target"] for rule in active}, data.get("checks"))
            row["checks"] = data["checks"]
        paths.append_jsonl(ledger_path(), [{**row, "created_at": paths.utc_now()}])
    return "review" if "problem" in row else "covered"
