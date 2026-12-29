#!/usr/bin/env python3
"""Standalone interview CLI: `schema`, `call NAME` and `mcp` over JSON stdin/stdout."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any, Callable, Sequence

_INTERVIEW_DIR = Path(__file__).resolve().parent


def _install_bundled_package() -> None:
    init = _INTERVIEW_DIR / "__init__.py"
    spec = importlib.util.spec_from_file_location(
        "interview", init, submodule_search_locations=[str(_INTERVIEW_DIR)]
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load bundled interview package from {_INTERVIEW_DIR}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["interview"] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop("interview", None)
        raise


def _load_tools() -> tuple[
    dict[str, Any], dict[str, Callable[[str, dict[str, Any]], Any]]
]:
    from interview import extensions, tools

    extension_tools, extension_callers = extensions.load_extensions()
    overlap = set(tools.CORE_TOOLS) & set(extension_tools)
    if overlap:
        raise ValueError(f"extension tools conflict with core tools: {', '.join(sorted(overlap))}")
    return {**tools.CORE_TOOLS, **extension_tools}, extension_callers


def _json_safe(value: Any, label: str) -> Any:
    try:
        json.dumps(value, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{label} is not valid JSON: {error}") from error
    return value


def _reject_constant(value: str) -> Any:
    raise ValueError(f"invalid JSON constant: {value}")


def _parse_args(raw: str) -> dict[str, Any]:
    try:
        parsed = json.loads(raw, parse_constant=_reject_constant)
    except ValueError as error:
        raise ValueError(f"invalid JSON arguments: {error}") from error
    if not isinstance(parsed, dict):
        raise ValueError("tool arguments must be a JSON object")
    return parsed


def _dispatch(name: str, args: dict[str, Any]) -> Any:
    from interview import tools, validation

    all_tools, extension_callers = _load_tools()
    validation.validate_tool_call(all_tools, name, args)
    if name in tools.CORE_HANDLERS:
        result = tools.call_core(name, args)
    else:
        caller = extension_callers[name]
        try:
            result = caller(name, args)
        except (ValueError, OSError, TypeError, KeyError, RuntimeError) as error:
            raise ValueError(f"extension tool {name} failed: {error}") from error
    return _json_safe(result, f"tool {name} result")


def _print_schema() -> int:
    all_tools, _callers = _load_tools()
    print(json.dumps(all_tools, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
    return 0


def _serve_mcp(without: Sequence[str]) -> int:
    from interview import mcp

    all_tools, _callers = _load_tools()
    unknown = sorted(set(without) - set(all_tools))
    if unknown:
        raise ValueError(f"--without names unknown operations: {', '.join(unknown)}")

    def operations() -> dict[str, Any]:
        tools, _ = _load_tools()
        return {name: definition for name, definition in tools.items() if name not in without}

    return mcp.serve(sys.stdin.buffer, sys.stdout.buffer, operations, _dispatch)


def main(argv: Sequence[str] | None = None) -> int:
    if __package__ in (None, ""):
        _install_bundled_package()
    from interview import persona_path

    persona_path.ensure_persona_path()
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        if arguments == ["schema"]:
            return _print_schema()
        if len(arguments) == 2 and arguments[0] == "call":
            args = _parse_args(sys.stdin.read())
            result = _dispatch(arguments[1], args)
            print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False))
            return 0
        if arguments == ["mcp"]:
            return _serve_mcp(())
        if len(arguments) == 3 and arguments[:2] == ["mcp", "--without"]:
            return _serve_mcp(arguments[2].split(","))
        raise ValueError(
            "usage: cli.py schema | cli.py call NAME  (JSON arguments on stdin) | cli.py mcp [--without NAME,NAME]"
        )
    except (ValueError, OSError, TypeError, KeyError, RuntimeError, ImportError, SyntaxError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
