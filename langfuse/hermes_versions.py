import base64
import hashlib
import json
import os
import urllib.parse
from pathlib import Path
from typing import Any


def _skill_digest(data: bytes) -> str:
    return base64.b64encode(hashlib.sha256(data).digest()).decode()


def _manifest_base_url(base: str) -> str | None:
    try:
        parsed = urllib.parse.urlsplit(base)
        scheme = parsed.scheme.lower()
        if scheme not in ("http", "https") or not parsed.hostname:
            return None
        host = parsed.hostname.lower()
        if ":" in host:
            host = f"[{host}]"
        port = parsed.port
        if port and (scheme, port) not in (("http", 80), ("https", 443)):
            host += f":{port}"
        return urllib.parse.urlunsplit((scheme, host, parsed.path.rstrip("/"), "", ""))
    except ValueError:
        return None


def _link_skill(observation: Any, args: dict, result: str | dict, public_key: str, base_url: str) -> None:
    if args.get("file_path") or not public_key:
        return
    payload = json.loads(result) if isinstance(result, str) else result
    if payload.get("success") is not True or not payload.get("skill_dir"):
        return
    name = payload["name"]
    directory = Path(payload["skill_dir"])
    if not directory.is_absolute() or not name or name != args.get("name"):
        return

    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    default = cache / "cognitive-assistant" / "langfuse-versions.json"
    manifest = json.loads(Path(os.environ.get("HERMES_LANGFUSE_VERSIONS_FILE") or default).read_bytes())
    if _manifest_base_url(base_url) != manifest["baseUrl"] or manifest["project"] != _skill_digest(public_key.encode()):
        return
    entry = manifest["skills"].get(name)
    if not entry or type(entry["version"]) is not int or entry["version"] <= 0:
        return
    files = entry["files"]
    if "SKILL.md" not in files:
        return
    for relative, digest in files.items():
        if Path(relative).is_absolute() or ".." in Path(relative).parts:
            return
        if _skill_digest((directory / relative).read_bytes()) != digest:
            return

    # The packaged SDK predates skills_available. Langfuse extracts a load
    # from the tool name, its existing name argument and this span attribute.
    observation._otel_span.set_attribute(
        "langfuse.observation.skills_available", json.dumps([{"name": name, "version": entry["version"]}])
    )
    observation.update(name="skill")
