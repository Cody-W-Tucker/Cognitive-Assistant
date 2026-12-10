#!/usr/bin/env python3
"""Harness-native CLI for deterministic situation bookkeeping and diagnostics."""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from core.config import list_profiles
from core.situations import add_parsers as add_situation_parsers


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m core", description="Persona ledger and harness doctor."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    add_situation_parsers(subparsers)
    from core.doctor import add_parser

    add_parser(subparsers)
    profiles = subparsers.add_parser(
        "list-profiles", help="Print registered profile names."
    )
    profiles.set_defaults(func=None)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "situation":
        args.func(args)
        return 0
    if args.command == "doctor":
        from core.doctor import handle_doctor

        return handle_doctor(args)
    if args.command == "list-profiles":
        print("\n".join(list_profiles()))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
