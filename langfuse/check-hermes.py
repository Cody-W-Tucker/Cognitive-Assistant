import base64
import hashlib
import json
import os
import runpy
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock

from hermes_versions import _link_skill


def digest(data: bytes) -> str:
    return base64.b64encode(hashlib.sha256(data).digest()).decode()


def check(directory: Path) -> None:
    manifest = directory / "versions.json"
    os.environ.update(HERMES_LANGFUSE_VERSIONS_FILE=str(manifest), HERMES_LANGFUSE_PUBLIC_KEY="pk-lf-test",
                      HERMES_LANGFUSE_BASE_URL="https://EXAMPLE.org:443/", HERMES_LANGFUSE_CAPTURE="sanitized")
    files = {"SKILL.md": b"guide", "extra.md": b"reference"}
    for path, content in files.items():
        (directory / path).write_bytes(content)
    manifest.write_text(json.dumps({
        "baseUrl": "https://example.org", "project": digest(b"pk-lf-test"),
        "skills": {"guide": {"version": 3, "files": {k: digest(v) for k, v in files.items()}}},
    }))
    args = {"name": "guide"}
    result = json.dumps({"success": True, "name": "guide", "skill_dir": str(directory)})

    if len(sys.argv) > 1:
        plugin = shutil.copyfile(Path(sys.argv[1]) / "__init__.py", directory / "__init__.py")
        subprocess.run([sys.executable, Path(__file__).with_name("patch-hermes.py"), directory], check=True, timeout=30)
        module = runpy.run_path(str(plugin))

    def load() -> Mock:
        span = Mock()
        if len(sys.argv) == 1:
            _link_skill(span, args, result, os.environ["HERMES_LANGFUSE_PUBLIC_KEY"], "https://EXAMPLE.org:443/")
        else:
            key = module["_trace_key"]("t", "s")
            module["_TRACE_STATE"][key] = SimpleNamespace(pending_tools_by_name={"skill_view": [span]})
            module["on_post_tool_call"](task_id="t", session_id="s", tool_name="skill_view",
                                        args=args, status="ok", result=result)
            span.end.assert_called_once()
        return span

    span = load()
    span.update.assert_any_call(name="skill")
    attribute, value = span._otel_span.set_attribute.call_args.args
    assert attribute == "langfuse.observation.skills_available"
    assert json.loads(value) == [{"name": "guide", "version": 3}]
    os.environ["HERMES_LANGFUSE_PUBLIC_KEY"] = "pk-lf-other"
    load()._otel_span.set_attribute.assert_not_called()
    os.environ["HERMES_LANGFUSE_PUBLIC_KEY"] = "pk-lf-test"
    (directory / "extra.md").write_text("changed")
    load()._otel_span.set_attribute.assert_not_called()
    if len(sys.argv) > 1:
        manifest.unlink()
        load()._otel_span.set_attribute.assert_not_called()


with TemporaryDirectory() as temp:
    check(Path(temp))
