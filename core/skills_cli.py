"""Inspection commands for shipped skills."""

from __future__ import annotations

import argparse
import difflib
from datetime import datetime
from pathlib import Path
from typing import Any

from core import skill_engine
from core.evidence import current_records
from core.situations import current_records as situations

def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("skill")
    commands = parser.add_subparsers(dest="skill_command", required=True)
    command = commands.add_parser("list")
    command.add_argument("--json", action="store_true")
    command.set_defaults(func=handle_list)
    command = commands.add_parser("review")
    command.add_argument("slug")
    command.set_defaults(func=handle_review)
    command = commands.add_parser("diff")
    command.add_argument("slug")
    command.add_argument("file")
    command.set_defaults(func=handle_diff)

def metadata(path: Path) -> dict[str, str]:
    content = path.read_text(encoding="utf-8")
    return {"slug": path.parent.name, "group": path.parent.parent.name,
            "invocation": skill_engine.extract_frontmatter_value(content, "invocation") or "agent",
            "tool": skill_engine.extract_frontmatter_value(content, "tool") or ""}

def handle_list(args: argparse.Namespace) -> None:
    import json
    rows = [metadata(path) for path in skill_engine.iter_skills()]
    print(json.dumps(rows, indent=2) if args.json else "\n".join(f"{r['slug']} {r['group']} {r['invocation']} {r['tool']}" for r in rows))

def handle_review(args: argparse.Namespace) -> None:
    path = skill_engine.find_skill(args.slug)
    if path is None:
        raise SystemExit(f"skill not found: {args.slug}")
    content = path.read_text(encoding="utf-8")
    try:
        skill_engine.validate_skill_document(args.slug, content)
        validation_error = None
    except ValueError as error:
        validation_error = error
    if validation_error is None:
        print("Validation: PASS")
    else:
        print(f"Validation: FAIL: {validation_error}")
    print(content)
    linked: set[str] = set()
    for row in situations():
        if args.slug in row.get("skills", []):
            linked.update(item for direction in row["compass"].values() for item in direction["evidence"])
            try:
                timestamp = datetime.fromisoformat(row["created_at"]).timestamp()
                newer = timestamp > path.stat().st_mtime
            except (ValueError, OSError):
                newer = False
            print(f"Situation: {row['id']} {row['summary']} newer_than_skill={str(newer).lower()}")
    for row in current_records():
        if row["id"] in linked:
            print(f"Evidence: {row['id']} {row['claim']} [{row['source']}]")
    if validation_error is not None:
        raise SystemExit(f"Validation: FAIL: {validation_error}")

def handle_diff(args: argparse.Namespace) -> None:
    path = skill_engine.find_skill(args.slug)
    if path is None:
        raise SystemExit(f"skill not found: {args.slug}")
    proposed = Path(args.file).read_text(encoding="utf-8")
    skill_engine.validate_skill_document(args.slug, proposed, label="Proposed skill")
    print("".join(difflib.unified_diff(path.read_text(encoding="utf-8").splitlines(True), proposed.splitlines(True), fromfile=str(path), tofile=args.file)), end="")
