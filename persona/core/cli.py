#!/usr/bin/env python3
"""Harness-native CLI for deterministic situation bookkeeping and diagnostics."""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from core.config import list_profiles
from core.situations import add_parsers as add_situation_parsers
from core.evidence import add_parsers as add_evidence_parsers
from core.compile import add_parsers as add_compile_parsers
from core.alignment_spec import add_parsers as add_alignment_parsers
from core.skills_cli import add_parsers as add_skill_parsers
from core.interview import add_parsers as add_interview_parsers
from core.viability import add_parsers as add_viability_parsers
from core.predictions import add_parsers as add_prediction_parsers
from core.blind import add_parsers as add_blind_parsers
from core.confirmation import add_parsers as add_confirmation_parsers
from core.adjustments import add_parsers as add_adjustment_parsers
from core.retired import add_parsers as add_retired_parsers


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m core", description="Persona ledger and harness doctor."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    add_situation_parsers(subparsers)
    add_evidence_parsers(subparsers)
    add_interview_parsers(subparsers)
    add_viability_parsers(subparsers)
    add_prediction_parsers(subparsers)
    add_blind_parsers(subparsers)
    add_confirmation_parsers(subparsers)
    add_adjustment_parsers(subparsers)
    add_retired_parsers(subparsers)
    add_compile_parsers(subparsers)
    add_alignment_parsers(subparsers)
    add_skill_parsers(subparsers)
    from core.doctor import add_parser

    add_parser(subparsers)
    profiles = subparsers.add_parser(
        "list-profiles", help="Print registered profile names."
    )
    profiles.set_defaults(func=None)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command in {
        "situation",
        "evidence",
        "interview",
        "viability",
        "prediction",
        "blind",
        "confirmation",
        "adjustment",
        "retired",
        "compile",
        "alignment-spec",
        "skill",
    }:
        try:
            args.func(args)
        except (OSError, ValueError) as error:
            raise SystemExit(f"{args.command}: {error}") from error
        return 0
    if args.command == "doctor":
        from core.doctor import handle_doctor

        try:
            return handle_doctor(args)
        except (OSError, ValueError) as error:
            raise SystemExit(f"{args.command}: {error}") from error
    if args.command == "list-profiles":
        print("\n".join(list_profiles()))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
