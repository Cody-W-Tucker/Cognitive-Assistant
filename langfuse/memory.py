"""Measure retrieval calls, not the relevance or use of their results."""

import argparse
import hashlib
import json
import math
import re
import subprocess
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import Any

TYPES = {
    "memory_source": "CATEGORICAL",
    "memory_overhead": "NUMERIC",
    "memory_retrieved": "BOOLEAN",
}
MODES = {
    "deja": {"recall", "context", "context_search", "search", "blame", "how", "fix", "wip", "trail"},
    "hindsight": {"search_pages", "reflect", "read_page", "recall"},
}


def api(resource: str, action: str, *args: str) -> dict:
    result = subprocess.run(
        ["langfuse", "api", resource, action, *args, "--json"],
        text=True, capture_output=True, timeout=120,
    )
    if result.returncode:
        raise SystemExit(f"Langfuse {resource} {action} failed: exit {result.returncode}")
    envelope = json.loads(result.stdout)
    if envelope["status"] not in (200, 201, 202):
        suffix = "; check partial writes" if envelope["status"] == 207 else ""
        raise SystemExit(
            f"Langfuse {resource} {action}: HTTP {envelope['status']}{suffix}: {json.dumps(envelope.get('body'))}"
        )
    return envelope["body"]


def rows(resource: str, *args: str) -> list[dict]:
    body = api(resource, "list", *args, "--all", "--max-items", "10000")
    if len(body["data"]) >= 10000 or body.get("meta", {}).get("cursor"):
        raise SystemExit(f"Too many {resource}; reduce --hours")
    return body["data"]


def decode(value: Any) -> Any:
    for _ in range(4):
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except ValueError:
                break
        elif isinstance(value, dict) and (value.get("isError") or value.get("error")):
            return None
        elif isinstance(value, dict) and ("content" in value or "result" in value):
            value = value["content"] if "content" in value else value["result"]
        elif isinstance(value, list) and len(value) == 1 and isinstance(value[0], dict):
            value = value[0].get("text")
        else:
            break
    return value


def outcome(source: str, mode: str, value: Any) -> bool | None:
    if isinstance(value, dict):
        value = value.get("untrusted_external_context", value)
        if isinstance(value, dict):
            for key in ("items", "pages", "results"):
                if isinstance(value.get(key), list):
                    return bool(value[key])
            if mode == "read_page" and isinstance(value.get("body"), str):
                return bool(value["body"].strip())
    if isinstance(value, str):
        if source == "deja" and "<deja-recall>" in value:
            if re.search(r"(?m)^(?:No session is about this\.|nearest by wording to .*, none about it\))$", value):
                return False
            if re.search(r"(?m)^(?:\d+\. \[|\$ |# deja context:)", value):
                return True
        if source == "hindsight" and mode == "recall" and re.search(r"(?m)^1\. ", value):
            return True
        if re.match(r"(?i)^no (?:relevant )?(?:session|command|results?|matches?|memories|pages)\b", value.strip()):
            return False
    return None


def ephemeral_blame(source: str, mode: str | None, params: Any) -> bool:
    if source != "deja" or mode != "blame" or not isinstance(params, dict):
        return False
    target = str(params.get("q") or params.get("query") or "").strip()
    return target.startswith("/tmp/")


def measure(row: dict, source: str) -> dict:
    tool = row["name"].removeprefix("Tool: ").removeprefix(f"mcp__{source}__")
    mode = tool.removeprefix(f"{source}_")
    params = decode(row.get("input"))
    if mode == "deja":
        mode = params.get("mode") if isinstance(params, dict) else None
    if row["type"] != "TOOL" or mode not in MODES[source]:
        return {}
    values = {"memory_source": source}
    seconds = row.get("latency")
    if isinstance(seconds, (int, float)) and math.isfinite(seconds) and seconds >= 0:
        values["memory_overhead"] = seconds
    if row.get("level") != "ERROR" and not row.get("statusMessage") and not ephemeral_blame(source, mode, params):
        retrieved = outcome(source, mode, decode(row.get("output")))
        if retrieved is not None:
            values["memory_retrieved"] = int(retrieved)
    return values


def score_configs() -> dict[str, str]:
    configs: dict[str, str] = {}
    for config in rows("score-configs"):
        name = config["name"]
        if name not in TYPES or config.get("isArchived"):
            continue
        if name in configs or config["dataType"] != TYPES[name]:
            raise SystemExit(f"Ambiguous or incompatible score config: {name}")
        if name == "memory_source" and not MODES.keys() <= {c["label"] for c in config["categories"]}:
            raise SystemExit("memory_source requires deja and hindsight categories")
        configs[name] = config["id"]
    if TYPES.keys() != configs.keys():
        raise SystemExit(f"Missing score configs: {TYPES.keys() - configs.keys()}")
    return configs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hours", type=int, default=24, choices=range(1, 169), metavar="1..168")
    parser.add_argument("--apply", action="store_true", help="write missing observation scores")
    args = parser.parse_args()
    end = datetime.now(UTC)
    start = (end - timedelta(hours=args.hours)).isoformat()
    configs = score_configs()
    existing = {
        (s["subject"].get("traceId"), s["subject"]["id"], s["name"])
        for s in rows("scores", "--name", ",".join(TYPES), "--fields", "subject", "--from-timestamp", start)
        if s["subject"]["kind"] == "observation"
    }
    pending = []
    counts = Counter()
    for source in MODES:
        filters = [{"type": "string", "column": "name", "operator": "contains", "value": source}]
        for row in rows(
            "observations", "--type", "TOOL", "--fields", "core,basic,io,metrics",
            "--filter", json.dumps(filters), "--from-start-time", start, "--to-start-time", end.isoformat(),
        ):
            values = measure(row, source)
            if not values or not row.get("traceId"):
                continue
            counts[source] += 1
            counts[{1: "hits", 0: "empty", None: "unknown"}[values.get("memory_retrieved")]] += 1
            for name, value in values.items():
                key = (row["traceId"], row["id"], name)
                if key in existing:
                    continue
                existing.add(key)
                seed = "memory-observation-v1:" + ":".join(key)
                pending.append({
                    "id": hashlib.sha256(seed.encode()).hexdigest()[:32],
                    "traceId": row["traceId"], "observationId": row["id"],
                    "name": name, "value": value, "dataType": TYPES[name], "configId": configs[name],
                })
    print(f"Since {start}: {dict(counts)}; missing scores: {len(pending)}")
    if args.apply:
        for offset in range(0, len(pending), 100):
            api("scores", "create", "--body-json", json.dumps(pending[offset:offset + 100]))
        print(f"Accepted {len(pending)} scores")
    else:
        print("Dry run; pass --apply to submit scores")


if __name__ == "__main__":
    main()
