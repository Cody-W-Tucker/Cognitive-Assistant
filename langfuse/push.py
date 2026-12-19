import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

SKILL_ROOTS = {
    ".agents/skills/": "root",
    "hermes/skills/": "persona",
}
BOTS = "bots"
SOUL = "SOUL.md"
PERSONA_SOUL = "hermes/SOUL.md"
HERMES_SUFFIX = "hermes/soul-suffix.md"
PROMPT_ROOTS = {
    "persona/profiles": "persona/prompts",
    "persona/worker-prompts": "persona/prompts/workflow",
    "hermes/prefix": "hermes/prefix",
    "hermes/suffix": "hermes/suffix",
}
FIXTURE = "langfuse/fixture"
HARNESS_CONTEXT = "harness/context"
CONTEXTS = ("harness/context.json", "context.json")
HARNESS_INTENT = "harness/intent"
LIBRARY = "library"
SCOPES = ("universal", "personal", "project")
TIMEOUT = 30


class Failure(Exception):
    pass


class Unreachable(Failure):
    pass


@dataclass(frozen=True)
class Artifact:
    kind: str
    name: str
    layer: str
    files: dict[str, str]
    sources: tuple[str, ...]
    scope: str | None = None
    intents: tuple[str, ...] = ()


def git(root: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            check=False,
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired as error:
        raise Failure(f"git {args[0]} did not finish in {TIMEOUT} seconds") from error
    if result.returncode:
        raise Failure(f"git {args[0]} failed: {result.stderr.strip()}")
    return result.stdout


def tracked_files(root: Path) -> tuple[set[str], set[str]]:
    regular, links = set(), set()
    for entry in git(root, "ls-files", "-s", "-z").split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            (links if meta.startswith("120000 ") else regular).add(path)
    return regular, links


def read(root: Path, path: str) -> str:
    try:
        return (root / path).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise Failure(f"cannot read {path}: {error}") from error


def bot_path(path: str) -> tuple[str, str] | None:
    """A bot's name and the path inside its directory, for a file under ``bots/<name>/``."""
    parts = path.split("/", 2)
    return (parts[1], parts[2]) if len(parts) == 3 and parts[0] == BOTS else None


def layer_of(path: str) -> str:
    if path == PERSONA_SOUL:
        return "persona"
    if bot_path(path):
        return "bot"
    top = path.split("/", 1)[0]
    return top if top in ("persona", "playbook", "harness", "hermes") else "root"


def skill_sources(root: Path, directory: str, regular: set[str], links: set[str]) -> dict[str, str]:
    prefix = f"{directory}/"
    files = {path.removeprefix(prefix): path for path in regular if path.startswith(prefix)}
    top = root.resolve()
    for link in sorted(path for path in links if path.startswith(prefix)):
        target = (root / link).resolve()
        if not target.is_relative_to(top):
            continue
        inside = target.relative_to(top).as_posix()
        name = link.removeprefix(prefix)
        if inside in regular:
            files[name] = inside
        for path in regular:
            if path.startswith(f"{inside}/"):
                files[f"{name}/{path.removeprefix(f'{inside}/')}"] = path
    return dict(sorted(files.items()))


def skill_layer(path: str) -> str | None:
    if bot := bot_path(path):
        return "bot" if bot[1].startswith("skills/") else None
    return next((layer for base, layer in SKILL_ROOTS.items() if path.startswith(base)), None)


def internal_skill(content: str) -> bool:
    lines = content.splitlines()
    if not lines or lines[0].removeprefix("\ufeff").strip() != "---":
        return False
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if not line or line[0] in " \t":
            continue
        key, separator, value = line.partition(":")
        value = value.split(" #", 1)[0].split("\t#", 1)[0]
        if separator and key.strip() == "internal" and value.strip().lower() == "true":
            return True
    return False


def discover_skills(root: Path, regular: set[str], links: set[str]) -> list[Artifact]:
    found = []
    for path in sorted(regular):
        layer = skill_layer(path)
        if layer and PurePosixPath(path).name == "SKILL.md":
            directory = str(PurePosixPath(path).parent)
            sources = skill_sources(root, directory, regular, links)
            files = {name: read(root, source) for name, source in sources.items()}
            if internal_skill(files["SKILL.md"]):
                continue
            name = PurePosixPath(directory).name
            found.append(Artifact("skill", name, layer, files, tuple(sources.values())))
    return found


def prompt_name(path: str, source: str) -> str | None:
    parts = PurePosixPath(path)
    if parts.name == "AGENTS.md":
        if parts.is_relative_to(FIXTURE):
            return None
        parent = str(parts.parent)
        if parent == "." and source != LIBRARY:
            return f"agents/{source}"
        return f"agents/{'root' if parent == '.' else parent}"
    if parts.suffix != ".md":
        return None
    if path == PERSONA_SOUL:
        return "persona/alignment/SOUL"
    if path == HERMES_SUFFIX:
        return "hermes/soul-suffix"
    if (bot := bot_path(path)) and bot[1] == SOUL:
        return f"{BOTS}/{bot[0]}/SOUL"
    if parts.name == "README.md":
        return None
    for source, published in PROMPT_ROOTS.items():
        if parts.is_relative_to(source):
            return f"{published}/{parts.relative_to(source).with_suffix('')}"
    return None


def context_intents(root: Path, declared: str, regular: set[str] | None = None) -> tuple[dict, dict[str, str], dict[str, str]]:
    """A context declaration with the path and text of each intent beside it."""
    def source(path: str) -> str:
        if regular is not None and path not in regular:
            raise Failure(f"missing tracked harness context: {path}")
        return path

    try:
        context = json.loads(read(root, source(declared)))
    except json.JSONDecodeError as error:
        raise Failure(f"{declared}: invalid JSON: {error}") from error
    if not isinstance(context, dict) or not isinstance(context.get("intents"), dict):
        raise Failure(f"{declared}: missing or invalid 'intents': expected an object")
    for name, intent in context["intents"].items():
        if not isinstance(intent, dict) or intent.get("scope") not in SCOPES:
            scope = intent.get("scope") if isinstance(intent, dict) else intent
            raise Failure(f"{declared}: {name} has scope {scope}; use {', '.join(SCOPES)}")
    directory = declared.removesuffix(".json")
    files = {name: source(f"{directory}/{name}.md") for name in context["intents"]}
    return context, files, {name: read(root, path) for name, path in files.items()}


def intent_prompts(context: dict, files: dict[str, str], texts: dict[str, str]) -> list[Artifact]:
    return [
        Artifact("prompt", f"{HARNESS_INTENT}/{name}", "harness", {files[name]: texts[name]}, (files[name],),
                 scope=intent["scope"])
        for name, intent in context["intents"].items()
    ]


def composed_prompts(root: Path, regular: set[str], declared: str) -> list[Artifact]:
    """A prompts repository's intents, and each client's prompt composed from them."""
    context, files, texts = context_intents(root, declared, regular)
    if not isinstance(context.get("prompts"), dict):
        raise Failure(f"{declared}: missing or invalid 'prompts': expected an object")
    artifacts = intent_prompts(context, files, texts)
    used: set[str] = set()
    for name, intents in context["prompts"].items():
        if not isinstance(intents, list) or any(not isinstance(item, str) for item in intents):
            raise Failure(f"{declared}: {name} has invalid intents: expected a list of intent names")
        unknown = sorted(set(intents) - set(texts))
        if unknown:
            raise Failure(f"{declared}: {name} uses undeclared intents: {', '.join(unknown)}")
        used.update(intents)
        text = "".join(f"{texts[intent]}\n" for intent in intents)
        sources = (declared, *(files[intent] for intent in intents))
        artifacts.append(
            Artifact("prompt", f"{HARNESS_CONTEXT}/{name}", "harness", {declared: text}, sources,
                     intents=tuple(f"{HARNESS_INTENT}/{intent}" for intent in intents))
        )
    if unused := sorted(set(texts) - used):
        raise Failure(f"{declared}: no prompt uses {', '.join(unused)}")
    return artifacts


def read_harness_manifest(path: str) -> dict:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise Failure(f"cannot read harness manifest {path}: {error}") from error
    try:
        manifest = json.loads(text)
    except json.JSONDecodeError as error:
        raise Failure(f"{path}: invalid JSON: {error}") from error
    if not isinstance(manifest, dict):
        raise Failure(f"{path}: expected an object")
    return manifest


def validate_harness_manifest(manifest: dict, path: str) -> tuple[dict, dict, dict]:
    intents = manifest.get("intents")
    if not isinstance(intents, dict):
        raise Failure(f"{path}: missing or invalid 'intents': expected an object")
    for name, intent in intents.items():
        if not isinstance(intent, dict) or intent.get("scope") not in SCOPES:
            scope = intent.get("scope") if isinstance(intent, dict) else intent
            raise Failure(f"{path}: {name} has scope {scope}; use {', '.join(SCOPES)}")
    prompts = manifest.get("prompts")
    if not isinstance(prompts, dict):
        raise Failure(f"{path}: missing or invalid 'prompts': expected an object")
    composed = manifest.get("composed")
    if not isinstance(composed, dict):
        raise Failure(f"{path}: missing or invalid 'composed': expected an object")
    return intents, prompts, composed


def manifest_prompts(root: Path, regular: set[str], path: str) -> list[Artifact]:
    intents, prompts, composed = validate_harness_manifest(read_harness_manifest(path), path)
    try:
        manifest_source = Path(path).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        manifest_source = path
    files, texts = {}, {}
    for name in intents:
        source = f"{HARNESS_CONTEXT}/{name}.md"
        if source not in regular:
            raise Failure(f"missing tracked harness context: {source}")
        files[name] = source
        texts[name] = read(root, source)
    artifacts = intent_prompts({"intents": intents}, files, texts)
    if missing := sorted(set(prompts) - set(composed)):
        raise Failure(f"{path}: composed is missing prompts: {', '.join(missing)}")
    if extra := sorted(set(composed) - set(prompts)):
        raise Failure(f"{path}: composed has unknown prompts: {', '.join(extra)}")
    used: set[str] = set()
    for name, names in prompts.items():
        if not isinstance(names, list) or any(not isinstance(item, str) for item in names):
            raise Failure(f"{path}: {name} has invalid intents: expected a list of intent names")
        unknown = sorted(set(names) - set(texts))
        if unknown:
            raise Failure(f"{path}: {name} uses undeclared intents: {', '.join(unknown)}")
        if not isinstance(composed[name], str):
            raise Failure(f"{path}: composed {name} must be a string")
        used.update(names)
        artifacts.append(
            Artifact("prompt", f"{HARNESS_CONTEXT}/{name}", "harness", {manifest_source: composed[name]},
                     (manifest_source, *(files[intent] for intent in names)),
                     intents=tuple(f"{HARNESS_INTENT}/{intent}" for intent in names))
        )
    if unused := sorted(set(texts) - used):
        raise Failure(f"{path}: no prompt uses {', '.join(unused)}")
    return artifacts


def discover(root: Path, source: str = LIBRARY, harness_manifest: str | None = None) -> list[Artifact]:
    regular, links = tracked_files(root)
    artifacts = discover_skills(root, regular, links)
    if harness_manifest is not None:
        artifacts.extend(manifest_prompts(root, regular, harness_manifest))
    else:
        declared = next((path for path in CONTEXTS if path in regular), None)
        if declared:
            artifacts.extend(composed_prompts(root, regular, declared))
    for path in sorted(regular):
        name = prompt_name(path, source)
        if name:
            artifacts.append(Artifact("prompt", name, layer_of(path), {path: read(root, path)}, (path,)))
    seen: set[tuple[str, str]] = set()
    for artifact in artifacts:
        key = (artifact.kind, artifact.name)
        if key in seen:
            raise Failure(f"duplicate {artifact.kind} name: {artifact.name}")
        seen.add(key)
    return sorted(artifacts, key=lambda item: (item.kind, item.name))


class Client:
    def __init__(self) -> None:
        names = ("LANGFUSE_BASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")
        missing = [name for name in names if not os.environ.get(name)]
        if missing:
            raise Failure(f"set {', '.join(missing)}")
        base, public, secret = (os.environ[name] for name in names)
        self.base = base.rstrip("/")
        self.project = sha256(public)
        self.authorization = "Basic " + base64.b64encode(f"{public}:{secret}".encode()).decode()

    def request(
        self,
        method: str,
        path: str,
        query: dict[str, str] | None = None,
        body: dict | None = None,
        missing_ok: bool = False,
    ) -> dict | None:
        url = self.base + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        request = urllib.request.Request(url, method=method)
        request.add_header("Authorization", self.authorization)
        if body is not None:
            request.data = json.dumps(body).encode()
            request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404 and missing_ok and is_not_found(error):
                return None
            raise Failure(f"{method} {path}: HTTP {error.code}") from error
        except json.JSONDecodeError as error:
            raise Failure(f"{method} {path}: the response is not JSON") from error
        except OSError as error:
            raise Unreachable(f"{method} {path}: {error}") from error


def is_not_found(error: urllib.error.HTTPError) -> bool:
    try:
        return json.load(error).get("error") == "LangfuseNotFoundError"
    except (ValueError, AttributeError):
        return False


def segment(name: str) -> str:
    return urllib.parse.quote(name, safe="")


def current(client: Client, path: str, label: str) -> tuple[dict | None, str]:
    extra = {"resolve": "false"} if "/prompts/" in path else {}
    for candidate in dict.fromkeys((label, "production")):
        found = client.request("GET", path, {"label": candidate, **extra}, missing_ok=True)
        if found is not None:
            return found, candidate
    return None, label


def sha256(content: str) -> str:
    return base64.b64encode(hashlib.sha256(content.encode()).digest()).decode()


def differs(artifact: Artifact, remote: dict) -> bool:
    if artifact.kind == "prompt":
        return remote.get("prompt") != next(iter(artifact.files.values()))
    local = {path: sha256(content) for path, content in artifact.files.items()}
    return local != {file["path"]: file["sha256Hash"] for file in remote["files"]}


def merged_tags(remote: dict | None, artifact: Artifact) -> list[str]:
    tags = {tag for tag in (remote or {}).get("tags", []) if not tag.startswith("scope:")}
    scope = {f"scope:{artifact.scope}"} if artifact.scope else set()
    return sorted({artifact.layer, *scope, *tags})


def push_prompt(client: Client, artifact: Artifact, remote: dict | None, label: str, message: str) -> dict:
    return client.request(
        "POST",
        "/api/public/v2/prompts",
        body={
            "type": "text",
            "name": artifact.name,
            "prompt": next(iter(artifact.files.values())),
            "labels": [label],
            "tags": merged_tags(remote, artifact),
            "commitMessage": message,
        },
    )


def push_skill(client: Client, artifact: Artifact, label: str, message: str) -> dict:
    created = client.request(
        "POST",
        "/api/public/skills",
        body={
            "files": [{"path": path, "content": content} for path, content in artifact.files.items()],
            "commitMessage": message,
        },
    )
    skill = f"/api/public/skills/{segment(artifact.name)}"
    client.request("PATCH", skill, body={"tags": merged_tags(created, artifact)})
    client.request("PATCH", f"{skill}/versions/{created['version']}", body={"labels": [label]})
    return created


def sync(client: Client, artifact: Artifact, label: str, message: str, dry_run: bool) -> tuple[str, dict | None]:
    base = "/api/public/v2/prompts" if artifact.kind == "prompt" else "/api/public/skills"
    remote, found = current(client, f"{base}/{segment(artifact.name)}", label)
    if remote is not None and not differs(artifact, remote):
        return "unchanged", remote
    state = "new" if remote is None else f"changed from {found} v{remote['version']}"
    if dry_run:
        print(f"would push {artifact.kind} {artifact.name} ({state})")
        return "would push", None
    if artifact.kind == "prompt":
        result = push_prompt(client, artifact, remote, label, message)
    else:
        result = push_skill(client, artifact, label, message)
    print(f"pushed {artifact.kind} {artifact.name} ({state})")
    return "pushed", result


def manifest_base_url(base: str) -> str:
    try:
        parsed = urllib.parse.urlsplit(base)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname:
            raise ValueError("expected an HTTP server URL")
        host = parsed.hostname.lower()
        if ":" in host:
            host = f"[{host}]"
        port = parsed.port
        if port and (parsed.scheme.lower(), port) not in (("http", 80), ("https", 443)):
            host += f":{port}"
        return urllib.parse.urlunsplit((parsed.scheme.lower(), host, parsed.path.rstrip("/"), "", ""))
    except ValueError as error:
        raise Failure(f"invalid Langfuse base URL: {error}") from error


def other_sources(path: Path, identity: dict[str, str], source: str) -> dict[str, dict]:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        raise Failure(f"cannot read Langfuse versions manifest {path}: {error}") from error
    if any(manifest.get(key) != value for key, value in identity.items()):
        return {}
    return {
        kind: {name: entry for name, entry in manifest.get(kind, {}).items() if entry.get("source", LIBRARY) != source}
        for kind in ("skills", "prompts")
    }


def write_manifest(client: Client, entries: dict[str, dict], source: str) -> None:
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    directory = cache / "cognitive-assistant"
    temporary = None
    try:
        directory.mkdir(parents=True, exist_ok=True)
        identity = {"baseUrl": manifest_base_url(client.base), "project": client.project}
        others = other_sources(directory / "langfuse-versions.json", identity, source)
        merged = {
            kind: {**others.get(kind, {}), **{name: {**entry, "source": source} for name, entry in rows.items()}}
            for kind, rows in entries.items()
        }
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as handle:
            temporary = Path(handle.name)
            json.dump({**identity, **merged}, handle, sort_keys=True)
            handle.write("\n")
        os.replace(temporary, directory / "langfuse-versions.json")
    except OSError as error:
        raise Failure(f"cannot write Langfuse versions manifest: {error}") from error
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def require_merged(root: Path) -> None:
    try:
        ref = git(root, "symbolic-ref", "refs/remotes/origin/HEAD").strip()
    except Failure:
        ref = "refs/remotes/origin/main"
    default = ref.removeprefix("refs/remotes/origin/")
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    refusal = "refusing to push as production"
    advice = "use --label dev for experiments"
    if branch != default:
        where = "a detached HEAD" if branch == "HEAD" else branch
        raise Failure(f"{refusal}: the checkout is on {where}, not the default branch {default}; {advice}")
    try:
        remote = git(root, "rev-parse", "--verify", f"{ref}^{{commit}}")
    except Failure as error:
        raise Failure(f"{refusal}: there is no origin/{default} to compare with; fetch origin, or {advice}") from error
    if git(root, "rev-parse", "HEAD") != remote:
        raise Failure(f"{refusal}: {default} differs from origin/{default}; pull the merged commit, or {advice}")


def require_committed(root: Path, artifacts: list[Artifact]) -> None:
    sources = {path for artifact in artifacts for path in artifact.sources}
    changed = set(git(root, "diff", "--name-only", "-z", "HEAD").split("\0"))
    changed |= set(git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0"))
    candidates = sorted(
        path for path in sources if not Path(path).is_absolute() and ".." not in Path(path).parts
    )
    if candidates:
        ignored = git(
            root, "ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--",
            *(f":(literal){path}" for path in candidates),
        )
        changed |= set(ignored.split("\0"))
    dirty = sorted(changed & sources)
    if dirty:
        raise Failure(f"commit these before pushing as production, or use --label dev: {', '.join(dirty)}")


def record_entry(entries: dict[str, dict], artifact: Artifact, response: dict | None) -> None:
    version = response.get("version") if isinstance(response, dict) else None
    if type(version) is not int:
        raise Failure("server response has no integer version")
    if artifact.kind == "skill":
        entries["skills"][artifact.name] = {
            "version": version,
            "files": {path: sha256(content) for path, content in artifact.files.items()},
        }
    else:
        entries["prompts"][artifact.name] = {
            "version": version,
            "sha256": sha256(next(iter(artifact.files.values()))),
            **({"intents": list(artifact.intents)} if artifact.intents else {}),
        }


def run(client: Client, artifacts: list[Artifact], label: str, message: str, dry_run: bool, source: str) -> int:
    counts: dict[str, int] = {}
    failed = []
    unavailable = set()
    entries: dict[str, dict] = {"skills": {}, "prompts": {}}
    for kind, path in (("prompt", "/api/public/v2/prompts"), ("skill", "/api/public/skills")):
        try:
            client.request("GET", path, {"limit": "1"})
        except Unreachable:
            raise
        except Failure as error:
            unavailable.add(kind)
            hint = " (skill management needs Langfuse 4.73.0 or newer)" if kind == "skill" else ""
            failed.append(f"the {kind} API is unavailable{hint}: {error}")
    for artifact in artifacts:
        if artifact.kind in unavailable:
            counts["skipped"] = counts.get("skipped", 0) + 1
            continue
        try:
            outcome, response = sync(client, artifact, label, message, dry_run)
            if label == "production" and not dry_run:
                record_entry(entries, artifact, response)
        except Unreachable:
            raise
        except Failure as error:
            outcome = "failed"
            failed.append(f"{artifact.kind} {artifact.name}: {error}")
        counts[outcome] = counts.get(outcome, 0) + 1
    print(f"label {label}: " + ", ".join(f"{count} {outcome}" for outcome, count in sorted(counts.items())))
    for failure in failed:
        print(f"FAILED {failure}", file=sys.stderr)
    if not failed and label == "production" and not dry_run:
        write_manifest(client, entries, source)
    return int(bool(failed))


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="langfuse-push",
        description="Push the checkout's tracked prompts and skills to Langfuse as new versions.",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="print the artifacts found; no network")
    mode.add_argument("--dry-run", action="store_true", help="compare with the server without writing")
    parser.add_argument("--label", default="production", help="label to compare and assign")
    parser.add_argument(
        "--source", default=LIBRARY, help="name of the repository being pushed, when it is not the library itself"
    )
    parser.add_argument(
        "--harness-manifest", metavar="PATH", help="Nix-generated JSON with harness intents, prompts and composed text"
    )
    args = parser.parse_args()
    try:
        root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").rstrip("\n"))
        artifacts = discover(root, args.source, args.harness_manifest)
        if args.list:
            for artifact in artifacts:
                print(artifact.kind, artifact.name, artifact.layer, ",".join(artifact.sources), sep="\t")
            return 0
        client = Client()
        message = ""
        if not args.dry_run:
            if args.label == "production":
                require_merged(root)
                require_committed(root, artifacts)
            message = git(root, "log", "-1", "--format=%h %s").strip()[:500]
        return run(client, artifacts, args.label, message, args.dry_run, args.source)
    except Failure as error:
        print(f"langfuse-push: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
