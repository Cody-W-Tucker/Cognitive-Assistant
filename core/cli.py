#!/usr/bin/env python3
"""CLI entry point: ``python -m core [--profile <name>] <command>``; ``--help`` lists the commands.

Runtime state lives under CA home ($CA_HOME, default $XDG_DATA_HOME/cognitive-assistant).
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Awaitable, Callable, List, Sequence

from core.config import LayerProfile, get_profile, list_profiles
from core.situations import add_parsers as _add_situation_parsers


def _refuse(name: str, issues: List[str]) -> bool:
    """Print missing configuration; True when there was any."""
    if issues:
        print(f"Error: {name}: configuration issues found")
        for issue in issues:
            print(f"- {issue}")
    return bool(issues)


def _run_stage(name: str, issues: List[str], work: Callable[[], Awaitable[object]]) -> int:
    """Run one pipeline stage: refuse on missing configuration, report a failure as exit 1."""
    if _refuse(name, issues):
        return 1
    try:
        asyncio.run(work())
    except Exception as exc:
        print(f"Error: {name}: {exc}", file=sys.stderr)
        return 1
    return 0


def _profile_stage(command: str, profile: LayerProfile, args: argparse.Namespace) -> int:
    from core import ingest_corpus, prompt_creator, question_asker, skills_creator, tool_specs_creator

    stages = {
        "ingest-corpus": (ingest_corpus, {}),
        "ask-questions": (question_asker, {}),
        "build-prompts": (prompt_creator, {}),
        "build-skills": (skills_creator, {"bio_path": getattr(args, "bio", None)}),
        "build-tool-specs": (tool_specs_creator, {"bio_path": getattr(args, "bio", None)}),
    }
    module, options = stages[command]
    print(f"\n>>> {command} ({profile.name})")
    return _run_stage(command, module.requirements(profile), lambda: module.build(profile, **options))


def _cross_profile_stage(command: str) -> int:
    """build-translation-layer or build-alignment-spec (reads every profile)."""
    if command == "build-translation-layer":
        from core import translation_layer_creator as module
    else:
        from core import alignment_spec as module
    return _run_stage(command, module.requirements(), module.build)


def _update(args: argparse.Namespace) -> int:
    """Every per-profile build stage, then the cross-profile stages."""
    profiles = [get_profile(args.profile)] if args.profile else [get_profile(name) for name in list_profiles()]
    for profile in profiles:
        commands = ["build-skills"] if args.skip_prompts else ["build-prompts", "build-skills"]
        if profile.supported_tools and not args.skip_tool_specs:
            commands.append("build-tool-specs")
        for command in commands:
            code = _profile_stage(command, profile, args)
            if code:
                return code
    for command in ("build-translation-layer", "build-alignment-spec"):
        print(f"\n>>> {command}")
        code = _cross_profile_stage(command)
        if code:
            return code
    return 0


def _add_bootstrap_parsers(subparsers: argparse._SubParsersAction) -> None:
    subparsers.add_parser(
        "ingest-corpus",
        help="Normalize intake exports into ready/*.jsonl (operational profiles).",
    )

    subparsers.add_parser(
        "ask-questions",
        help="Answer the profile's questions.csv with QMD retrieval.",
    )
    subparsers.add_parser(
        "build-prompts",
        help="Generate profile artifacts for the active profile.",
    )

    skills_parser = subparsers.add_parser(
        "build-skills",
        help="Generate canonical skills from the latest human_profile.md.",
    )
    skills_parser.add_argument("--bio", type=Path, help="Path to a specific human_profile.md")

    skill_enhancer_parser = subparsers.add_parser(
        "enhance-skill",
        help="Enhance a skill from source material.",
    )
    skill_enhancer_parser.add_argument("--skill", help="Skill name to enhance (default: all workspace skills).")
    skill_enhancer_parser.add_argument(
        "--hermes-path",
        type=Path,
        help="Path to Hermes source material.",
    )
    skill_enhancer_parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply the LLM-backed enhancement after previewing the diff.",
    )

    tool_parser = subparsers.add_parser(
        "build-tool-specs",
        help="Generate tool_specs/ from the latest human_profile.md (gated).",
    )
    tool_parser.add_argument("--bio", type=Path, help="Path to a specific human_profile.md")

    update_parser = subparsers.add_parser(
        "update",
        help="Run build-prompts, build-skills and build-tool-specs for one or all profiles, then build-translation-layer and build-alignment-spec.",
    )
    update_parser.add_argument(
        "--skip-tool-specs",
        action="store_true",
        help="Skip tool-specs generation even if profile supports it.",
    )
    update_parser.add_argument(
        "--skip-prompts",
        action="store_true",
        help="Keep the existing human_profile.md (e.g. written by the persona-interview skill).",
    )

    subparsers.add_parser(
        "health-check",
        help="Validate prompts, paths, provider access, and QMD availability.",
    )

    subparsers.add_parser(
        "list-profiles",
        help="Print the registered profile names.",
    )

    subparsers.add_parser(
        "build-alignment-spec",
        help="Generate alignment verification spec from unified skills.",
    )

    subparsers.add_parser(
        "build-translation-layer",
        help="Generate INTERACTION_POSTURE.md and SOUL.md from both profile layers.",
    )


def _add_review_queue_parser(subparsers: argparse._SubParsersAction) -> None:
    review_parser = subparsers.add_parser(
        "review-queue",
        help="Refill the Langfuse CA routing review queue.",
    )
    review_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report candidates without creating queue items.",
    )

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m core",
        description="Unified pipeline for layer profiles.",
    )
    parser.add_argument(
        "--profile",
        help="Layer profile to operate on. Available: " + ", ".join(list_profiles()),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    _add_bootstrap_parsers(subparsers)
    _add_review_queue_parser(subparsers)
    _add_situation_parsers(subparsers)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.command == "situation":
        args.func(args)
        return 0

    if args.command == "review-queue":
        from core import langfuse_review

        return langfuse_review.run(dry_run=args.dry_run)

    if args.command == "list-profiles":
        for name in list_profiles():
            print(name)
        return 0

    from core.llm import load_environment

    load_environment()
    if args.command in ("build-translation-layer", "build-alignment-spec"):
        return _cross_profile_stage(args.command)

    if args.command == "enhance-skill":
        from core import skill_enhancer

        if _refuse("enhance-skill", skill_enhancer.requirements(args.apply)):
            return 1
        hermes_path = args.hermes_path.expanduser() if args.hermes_path else None
        return skill_enhancer.run(skill_name=args.skill, hermes_path=hermes_path, apply=args.apply)

    if args.command == "update":
        return _update(args)

    if not args.profile:
        raise SystemExit("Error: --profile is required. Available: " + ", ".join(list_profiles()))
    profile = get_profile(args.profile)

    if args.command == "health-check":
        from core import health_check

        return health_check.run(profile)

    return _profile_stage(args.command, profile, args)


if __name__ == "__main__":
    sys.exit(main())
