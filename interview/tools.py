"""Aggregate core tool definitions and handlers."""

from __future__ import annotations

from typing import Any, Callable

from interview import assessment, lifecycle, records, work
from interview.validation import validate_tool_definitions

_MODULES = (lifecycle, records, work, assessment)


def _merge() -> tuple[dict[str, Any], dict[str, Callable[[dict[str, Any], dict[str, Any]], Any]]]:
    definitions: dict[str, Any] = {}
    handlers: dict[str, Callable[[dict[str, Any], dict[str, Any]], Any]] = {}
    for module in _MODULES:
        for name, definition in module.TOOLS.items():
            if name in definitions:
                raise RuntimeError(f"duplicate core tool: {name}")
            definitions[name] = definition
        for name, handler in module.HANDLERS.items():
            if name in handlers:
                raise RuntimeError(f"duplicate core handler: {name}")
            handlers[name] = handler
    if set(definitions) != set(handlers):
        raise RuntimeError("core tool definitions and handlers do not match")
    return validate_tool_definitions(definitions, "core"), handlers


CORE_TOOLS, CORE_HANDLERS = _merge()
