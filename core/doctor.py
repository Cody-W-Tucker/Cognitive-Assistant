"""Deterministic checks for the harness-native persona workflow."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from core import paths, skill_engine
from core.config import LayerProfile, all_profiles, get_profile, list_profiles
from core.situations import DIRECTIONS, current_records, grade, ledger_path, validate

STAMP_RE = re.compile(
    r"<!-- ca-compiled: existential=([a-f0-9]{12}|none) operational=([a-f0-9]{12}|none) ledger=([a-f0-9]{12}|none) -->"
)
HANDOFF_GRADE = 2


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def current_stamp() -> str:
    """Compute the canonical compile stamp from current profiles and ledger."""
    profile_hashes = []
    for profile in all_profiles():
        try:
            digest = _digest(profile.human_profile_path.read_bytes())
        except OSError:
            digest = "none"
        profile_hashes.append((profile.name, digest))
    ids = sorted(
        str(row["id"]) for row in current_records() if grade(row) >= HANDOFF_GRADE
    )
    ledger_hash = _digest("\n".join(ids).encode()) if ids else "none"
    values = dict(profile_hashes)
    return (
        "<!-- ca-compiled: "
        f"existential={values.get('existential', 'none')} "
        f"operational={values.get('operational', 'none')} "
        f"ledger={ledger_hash} -->"
    )


def _finding(
    findings: list[dict[str, str]],
    area: str,
    status: str,
    detail: str,
    next_step: str = "",
) -> None:
    findings.append(
        {"area": area, "status": status, "detail": detail, "next": next_step}
    )


def _heading_bodies(content: str) -> dict[str, str]:
    bodies: dict[str, list[str]] = {}
    current: str | None = None
    for line in content.splitlines():
        match = re.match(r"^##\s+(.+?)\s*#*\s*$", line)
        if match:
            current = match.group(1)
            bodies.setdefault(current, [])
        elif current is not None:
            bodies[current].append(line)
    return {heading: "\n".join(lines).strip() for heading, lines in bodies.items()}


def _open_or_empty(body: str) -> bool:
    normalized = re.sub(r"[\W_]+", " ", body.casefold()).strip()
    return not normalized or all(
        word in {"open", "todo", "tbd", "unknown", "pending"}
        for word in normalized.split()
    )


def _writable_parent(path: Path) -> Path:
    candidate = path
    while not candidate.exists() and candidate != candidate.parent:
        candidate = candidate.parent
    return candidate


def _profile_checks(profile: LayerProfile, findings: list[dict[str, str]]) -> None:
    path = profile.human_profile_path
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, ValueError):
        content = ""
    if not content.strip():
        _finding(
            findings,
            profile.name,
            "MISSING",
            f"Human profile absent or empty: {path}",
            f"Run persona-interview for {profile.name}.",
        )
        bodies: dict[str, str] = {}
    else:
        bodies = _heading_bodies(content)
        missing = [
            heading for heading in profile.required_headings if heading not in bodies
        ]
        empty = [
            heading
            for heading in profile.required_headings
            if heading in bodies and _open_or_empty(bodies[heading])
        ]
        if missing:
            _finding(
                findings,
                profile.name,
                "MISSING",
                "Missing required headings: " + ", ".join(missing),
                f"Run persona-interview for {profile.name}.",
            )
        if empty:
            _finding(
                findings,
                profile.name,
                "MISSING",
                "Empty/open required sections: " + ", ".join(empty),
                f"Run persona-interview for {profile.name}.",
            )
        if not missing and not empty:
            _finding(
                findings,
                profile.name,
                "OK",
                "Human profile exists with required sections.",
            )
    notes = profile.data_dir / "persona-interview-notes.md"
    _finding(
        findings,
        f"{profile.name} interview notes",
        "INFO",
        "Present." if notes.is_file() else "Not present.",
    )
    for tool in profile.supported_tools:
        spec = profile.artifacts_dir / "tool_specs" / f"{tool}.md"
        _finding(
            findings,
            f"{profile.name} tool spec",
            "OK" if spec.is_file() else "MISSING",
            f"Found {spec.name}." if spec.is_file() else f"Missing {spec}.",
            ""
            if spec.is_file()
            else f"Create the {tool} tool spec from the operational tool-spec skill.",
        )


def _unreadable_lines(path: Path) -> int:
    """Non-blank ledger lines that do not parse as a valid stored record."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    bad = 0
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            validate(row)
        except ValueError:
            bad += 1
            continue
        if not isinstance(row.get("id"), str):
            bad += 1
    return bad


def _ledger_checks(findings: list[dict[str, str]]) -> None:
    current = current_records()
    raw = paths.read_jsonl(ledger_path())
    valid_rows = []
    for row in raw:
        if not isinstance(row, dict):
            continue
        try:
            validate(row)
        except ValueError:
            continue
        if isinstance(row.get("id"), str):
            valid_rows.append(row)
    bad_lines = _unreadable_lines(ledger_path()) if ledger_path().exists() else 0
    if bad_lines:
        _finding(
            findings,
            "ledger",
            "MISSING",
            f"{bad_lines} ledger line(s) in {ledger_path()} are corrupt or invalid and are ignored.",
            "Repair or remove those lines by hand (the ledger is append-only; never rewrite valid rows).",
        )
    superseded_ids = {row["supersedes"] for row in valid_rows if row.get("supersedes")}
    superseded_count = sum(row.get("id") in superseded_ids for row in valid_rows)
    counts = {value: sum(grade(row) == value for row in current) for value in range(4)}
    eligible = [row for row in current if grade(row) >= HANDOFF_GRADE]
    thin = [
        f"{row['id']} ({','.join(direction for direction in DIRECTIONS if not row['compass'][direction]['evidence'])})"
        for row in current
        if any(not row["compass"][direction]["evidence"] for direction in DIRECTIONS)
    ]
    _finding(
        findings,
        "ledger",
        "INFO",
        f"Current by grade: {counts}; at/above handoff bar ({HANDOFF_GRADE}): {len(eligible)}; superseded: {superseded_count}; thin directions: {('; '.join(thin) if thin else 'none')}.",
        "Run situation-compass and add evidence." if not current else "",
    )
    if not current:
        _finding(
            findings,
            "ledger handoff",
            "INFO",
            "No current situations.",
            "Run situation-compass.",
        )


def run_doctor(profile_name: str | None = None) -> tuple[list[dict[str, str]], str]:
    findings: list[dict[str, str]] = []
    stamp = current_stamp()
    root = paths.REPO_ROOT
    _finding(
        findings,
        "checkout",
        "OK" if (root / "workspaces").is_dir() else "MISSING",
        f"Repository root: {root}"
        if (root / "workspaces").is_dir()
        else f"No workspaces/ at {root}.",
        ""
        if (root / "workspaces").is_dir()
        else "Set CA_REPO to a checkout containing workspaces/.",
    )
    home = paths.ca_home()
    parent = _writable_parent(home)
    writable = parent.is_dir() and os.access(parent, os.W_OK)
    _finding(
        findings,
        "CA_HOME",
        "OK" if writable else "MISSING",
        f"{home} (nearest existing parent writable: {parent})"
        if writable
        else f"Cannot resolve a writable parent for {home}.",
        "" if writable else "Set CA_HOME to a writable location.",
    )
    profiles = [get_profile(profile_name)] if profile_name else all_profiles()
    for item in profiles:
        _profile_checks(item, findings)
    alignment = paths.ALIGNMENT_ARTIFACTS_DIR
    for filename in ("SOUL.md", "INTERACTION_POSTURE.md", "alignment_spec.md"):
        target = alignment / filename
        if not target.is_file():
            _finding(
                findings,
                "compiled artifacts",
                "MISSING",
                f"Missing {target}.",
                "Run persona-compile.",
            )
            continue
        try:
            text = target.read_text(encoding="utf-8")
        except (OSError, ValueError):
            text = ""
        matches = list(STAMP_RE.finditer(text))
        match = matches[-1] if matches else None
        status = "OK" if match and match.group(0) == stamp else "STALE"
        _finding(
            findings,
            "compiled artifacts",
            status,
            f"{filename} compile stamp "
            + (
                "matches current inputs."
                if status == "OK"
                else "is missing or differs from current inputs."
            ),
            ""
            if status == "OK"
            else "Run persona-compile to replay current profiles and ledger.",
        )
    invalid = []
    for skill in skill_engine.iter_skills():
        slug = skill.parent.name
        try:
            skill_engine.validate_skill_document(
                slug, skill.read_text(encoding="utf-8")
            )
        except (OSError, ValueError) as error:
            invalid.append(f"{skill}: {error}")
    _finding(
        findings,
        "skill store",
        "OK" if not invalid else "MISSING",
        "All stored skills validate."
        if not invalid
        else "Invalid skills: " + "; ".join(invalid),
        ""
        if not invalid
        else "Fix each listed SKILL.md to satisfy the skill contract.",
    )
    _ledger_checks(findings)
    eligible_count = sum(grade(row) >= HANDOFF_GRADE for row in current_records())
    compiled_contents = []
    for name in ("SOUL.md", "INTERACTION_POSTURE.md", "alignment_spec.md"):
        target = paths.ALIGNMENT_ARTIFACTS_DIR.joinpath(name)
        if not target.is_file():
            continue
        try:
            compiled_contents.append(target.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    is_replayed = any(
        match.group(0) == stamp
        for content in compiled_contents
        for match in STAMP_RE.finditer(content)
    )
    if eligible_count and not is_replayed:
        _finding(
            findings,
            "ledger replay",
            "STALE",
            f"{eligible_count} eligible record(s) are not reflected in compiled artifacts.",
            "Run persona-compile (replay), then situation handoff for the downstream loop.",
        )
    return findings, stamp


def _print_report(findings: list[dict[str, str]]) -> None:
    last_area = None
    for finding in findings:
        if finding["area"] != last_area:
            print(f"\n{finding['area']}:")
            last_area = finding["area"]
        print(f"  {finding['status']}: {finding['detail']}")
        if finding["next"]:
            print(f"    Next: {finding['next']}")
    failing = [
        finding for finding in findings if finding["status"] in {"MISSING", "STALE"}
    ]
    print("\nSuggested next steps:")
    for index, item in enumerate(
        dict.fromkeys(f["next"] for f in failing if f["next"]), 1
    ):
        print(f"  {index}. {item}")
    if not failing:
        print("  All checks passed.")


def add_parser(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser(
        "doctor", help="Check persona inputs, compiled artifacts, skills, and ledger."
    )
    parser.add_argument("--profile", choices=list_profiles())
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--stamp", action="store_true")


def handle_doctor(args: argparse.Namespace) -> int:
    findings, stamp = run_doctor(args.profile)
    ok = not any(item["status"] in {"MISSING", "STALE"} for item in findings)
    if args.stamp:
        print(stamp)
    elif args.json:
        print(json.dumps({"ok": ok, "findings": findings, "stamp": stamp}, indent=2))
    else:
        _print_report(findings)
    return 0 if ok else 1
