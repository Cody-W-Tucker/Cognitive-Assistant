#!/usr/bin/env python3
import json
import os
import re
import subprocess
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote


def git(root, *args):
    return os.fsdecode(subprocess.check_output(["git", "-C", str(root), *args], timeout=120))


def categories(name):
    path = Path(name.lower())
    if path.suffix in {".md", ".mdx", ".markdown", ".mdc"}:
        yield "markdown"
    if {"rules", ".cursor", ".windsurf", ".vscode", ".idea", ".claude", ".codex"}.intersection(path.parts) or path.name in {
        ".editorconfig", ".cursorrules", ".windsurfrules", ".clinerules", ".aider.conf.yml"
    }:
        yield "editor-rules"
    if "skills" in path.parts or path.name == "skill.md":
        yield "skill"
    if re.search(r"(^|[/_.-])(plans?|archives?)([/_.-]|$)", str(path)):
        yield "plan-archive"
    if path.suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif"}:
        yield "image"


def dates(root):
    result = {}
    records = iter(git(root, "log", "--format=%x00%cI", "--name-only", "-z").split("\0"))
    for record in records:
        if not record:
            date = next(records, None)
        else:
            result.setdefault(record.removeprefix("\n"), date)
    return result


def main():
    root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
    paths = sorted(git(root, "ls-files", "-z").split("\0"))
    paths = [p for p in paths if p]
    targets = {p for p in paths if any(categories(p))}
    entries = []
    references = defaultdict(set)
    modified = dates(root)
    for name in paths:
        path = root / name
        if path.is_symlink() or not path.is_file():
            continue
        kinds = list(categories(name))
        with path.open("rb") as stream:
            binary = b"\0" in stream.read(8192)
        lines = 0
        if not binary:
            with path.open(errors="replace") as stream:
                for line in stream:
                    lines += 1
                    for ref in re.findall(r"""\]\(([^)]+)\)|`([^`]+)`|(?<![.\w/-])([.\w/-]+\.[\w-]+)""", line):
                        target = unquote(next(filter(bool, ref)).split("#")[0]).strip("<>")
                        for candidate in (target.lstrip("/"), os.path.join(os.path.dirname(name), target)):
                            resolved = os.path.normpath(candidate)
                            if resolved != name and resolved in targets:
                                references[resolved].add(name)
        if kinds:
            entries.append({"path": name, "categories": kinds, "loc": lines,
                            "bytes": path.stat().st_size, "last_git_date": modified.get(name)})
    for item in entries:
        item["incoming_refs"] = sorted(references[item["path"]])
    print(json.dumps({"root": str(root), "files": entries,
                      "totals": {"files": len(entries), "loc": sum(x["loc"] for x in entries),
                                 "bytes": sum(x["bytes"] for x in entries)}},
                     indent=2))


if __name__ == "__main__":
    main()
