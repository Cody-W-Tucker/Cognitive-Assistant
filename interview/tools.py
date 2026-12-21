"""Aggregate core tool definitions and handlers."""

from __future__ import annotations

from typing import Any, Callable

from interview import loop, store
from interview.validation import validate_tool_definitions

_MODULES = (loop,)

CORE_READS = frozenset({
    "case_list",
    "case_get",
    "predictor_card",
})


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
    if not CORE_READS <= set(handlers):
        raise RuntimeError("core read tools must name handlers")
    return validate_tool_definitions(definitions, "core"), handlers


CORE_TOOLS, CORE_HANDLERS = _merge()


def call_core(name: str, args: dict[str, Any]) -> Any:
    """Run one core tool with a read-only or atomic write lock as needed."""
    handler = CORE_HANDLERS.get(name)
    if handler is None:
        raise RuntimeError(f"unknown core handler: {name}")
    context = store.read if name in CORE_READS else store.transaction
    with context() as state:
        return handler(state, args)
