"""Explicit consumer selection for optional bundled interview extensions."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Callable

from interview.validation import validate_tool_definitions

CONSUMERS_ENV = "CA_INTERVIEW_CONSUMERS"
MANIFEST_PATH = Path(".interviews") / "consumers.json"
_BUNDLED_DIR = Path(__file__).resolve().parent
_NAME_PATTERN = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
_SUFFIX = "_tools.py"


def _reject_constant(value: str) -> Any:
    raise ValueError(f"invalid JSON constant: {value}")


def _validate_name(value: Any, source: str) -> str:
    if not isinstance(value, str) or not _NAME_PATTERN.fullmatch(value):
        raise ValueError(f"{source}: invalid consumer name: {value!r}")
    return value


def _validate_names(values: Any, source: str) -> list[str]:
    if not isinstance(values, list):
        raise ValueError(f"{source}: consumer selection must be an array of names")
    names: list[str] = []
    seen: set[str] = set()
    for value in values:
        name = _validate_name(value, source)
        if name in seen:
            raise ValueError(f"{source}: duplicate consumer name: {name}")
        seen.add(name)
        names.append(name)
    return names


def _parse_env(raw: str) -> list[str]:
    if not raw.strip():
        return []
    values: list[str] = []
    for part in raw.split(","):
        name = part.strip()
        if not name:
            raise ValueError(f"{CONSUMERS_ENV}: empty consumer name")
        values.append(name)
    return _validate_names(values, CONSUMERS_ENV)


def _read_manifest(project_dir: Path) -> list[str]:
    path = project_dir / MANIFEST_PATH
    if not path.exists():
        return []
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise ValueError(f"cannot read consumer manifest {path}: {error}") from error
    try:
        parsed = json.loads(raw, parse_constant=_reject_constant)
    except ValueError as error:
        raise ValueError(f"invalid consumer manifest {path}: {error}") from error
    return _validate_names(parsed, str(path))


def selected_consumers(project_dir: Path | None = None) -> list[str]:
    """Return selected consumer names from the environment or project manifest."""
    if CONSUMERS_ENV in os.environ:
        return _parse_env(os.environ[CONSUMERS_ENV])
    return _read_manifest(project_dir or Path.cwd())


def _bundled_module(name: str) -> Path:
    filename = f"{name}{_SUFFIX}"
    path = _BUNDLED_DIR / filename
    try:
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise ValueError(f"consumer {name!r} is not bundled as {filename}") from error
    if not resolved.is_file() or resolved.parent != _BUNDLED_DIR:
        raise ValueError(f"consumer {name!r} is not a bundled sibling {filename}")
    return resolved


def _load_module(path: Path, name: str) -> Any:
    filename = path.name
    module_name = f"interview._ext_{name}_tools"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot load extension {filename}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as error:  # noqa: BLE001 - report any extension import failure as a tool failure.
        sys.modules.pop(module_name, None)
        raise ValueError(f"failed to load extension {filename}: {error}") from error
    return module


def load_extensions(
    project_dir: Path | None = None,
) -> tuple[dict[str, Any], dict[str, Callable[[str, dict[str, Any]], Any]]]:
    """Load explicitly selected bundled consumer modules and validate their contract."""
    tools: dict[str, Any] = {}
    callers: dict[str, Callable[[str, dict[str, Any]], Any]] = {}
    for name in selected_consumers(project_dir):
        path = _bundled_module(name)
        module = _load_module(path, name)
        definitions = validate_tool_definitions(getattr(module, "TOOLS", None), path.name)
        call = getattr(module, "call", None)
        if not callable(call):
            raise ValueError(f"extension {path.name} must export callable call(name, args)")
        for tool_name in definitions:
            if tool_name in tools:
                raise ValueError(f"duplicate extension tool name: {tool_name}")
            tools[tool_name] = definitions[tool_name]
            callers[tool_name] = call
    return tools, callers
