"""Optional sibling extension loading for persona_tools.py and alignment_tools.py."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any, Callable

from interview.validation import validate_tool_definitions

EXTENSION_MODULES = ("persona_tools.py", "alignment_tools.py")


def _load_module(path: Path, filename: str) -> Any:
    module_name = f"interview._ext_{path.stem}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ValueError(f"cannot load extension {filename}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as error:  # noqa: BLE001 - report any extension import failure as a tool failure.
        raise ValueError(f"failed to load extension {filename}: {error}") from error
    return module


def load_extensions(
    base_dir: Path | None = None,
) -> tuple[dict[str, Any], dict[str, Callable[[str, dict[str, Any]], Any]]]:
    """Load optional sibling extensions and validate their schema contract."""
    base = base_dir or Path(__file__).resolve().parent
    base_text = str(base)
    if base_text not in sys.path:
        sys.path.insert(0, base_text)
    tools: dict[str, Any] = {}
    callers: dict[str, Callable[[str, dict[str, Any]], Any]] = {}
    for filename in EXTENSION_MODULES:
        path = base / filename
        if not path.is_file():
            continue
        module = _load_module(path, filename)
        definitions = validate_tool_definitions(getattr(module, "TOOLS", None), filename)
        call = getattr(module, "call", None)
        if not callable(call):
            raise ValueError(f"extension {filename} must export callable call(name, args)")
        for name in definitions:
            if name in tools:
                raise ValueError(f"duplicate extension tool name: {name}")
            tools[name] = definitions[name]
            callers[name] = call
    return tools, callers
