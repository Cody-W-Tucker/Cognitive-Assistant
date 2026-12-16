"""Instrument the standalone Hermes Langfuse plugin at package build time."""

import sys
from pathlib import Path

plugin = Path(sys.argv[1]) / "__init__.py"
source = plugin.read_text()
anchor = "    _end_observation(observation, output=safe_result_value,"
if source.count(anchor) != 1 or "_link_skill(" in source:
    raise SystemExit("Hermes Langfuse tool completion changed; review skill attribution")

hook = """    if tool_name == "skill_view" and status == "ok":
        with _failsafe("link skill version"):
            if _capture_mode() != "metadata":
                _link_skill(observation, args, result,
                            _secret("HERMES_LANGFUSE_PUBLIC_KEY") or _secret("LANGFUSE_PUBLIC_KEY"),
                            _secret("HERMES_LANGFUSE_BASE_URL") or _secret("LANGFUSE_BASE_URL")
                            or "https://cloud.langfuse.com")
"""
# Hermes can load the entry point without a package namespace.
patched = source.replace(anchor, hook + anchor) + "\n\n" + Path(__file__).with_name("hermes_versions.py").read_text()
compile(patched, str(plugin), "exec")
plugin.write_text(patched)
