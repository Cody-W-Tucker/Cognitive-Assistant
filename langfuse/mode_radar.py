"""Classify recent Langfuse turns with local Laya and score mode mismatches."""

import argparse
import hashlib
import json
import subprocess
import urllib.request
from datetime import UTC, datetime, timedelta
from typing import Any

TURN_NAMES = ("Hermes turn", "opencode.turn")
DEFAULT_CLASSIFIER = "ca-mode-radar"
DEFAULT_LAYA_URL = "http://127.0.0.1:18091"
MAX_TEXT_CHARS = 4000


def langfuse_api(resource: str, action: str, *args: str) -> dict[str, Any]:
    result = subprocess.run(
        ["langfuse", "api", resource, action, *args, "--json"],
        text=True,
        capture_output=True,
        timeout=120,
        check=False,
    )
    if result.returncode:
        raise SystemExit(f"Langfuse {resource} {action} failed: exit {result.returncode}")
    envelope = json.loads(result.stdout)
    if envelope["status"] not in (200, 201, 202):
        raise SystemExit(
            f"Langfuse {resource} {action}: HTTP {envelope['status']}: {json.dumps(envelope.get('body'))}"
        )
    return envelope["body"]


def fetch_turns(hours: int) -> list[dict[str, Any]]:
    since = (datetime.now(UTC) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    turns: list[dict[str, Any]] = []
    for name in TURN_NAMES:
        body = langfuse_api(
            "observations",
            "list",
            "--name",
            name,
            "--from-start-time",
            since,
            "--all",
            "--max-items",
            "2000",
        )
        turns.extend(body.get("data", []))
    return turns


def flatten_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return "\n".join(part for item in value if (part := flatten_text(item)))
    if isinstance(value, dict):
        for key in ("request", "text", "content", "output", "message"):
            if key in value and value[key] is not None:
                text = flatten_text(value[key])
                if text:
                    return text
        return json.dumps(value, ensure_ascii=True, sort_keys=True)
    return str(value).strip()


def build_state(observation: dict[str, Any]) -> str | None:
    user_text = flatten_text(observation.get("input"))[:MAX_TEXT_CHARS]
    assistant_text = flatten_text(observation.get("output"))[:MAX_TEXT_CHARS]
    if not user_text or not assistant_text:
        return None
    return f"USER:\n{user_text}\n\nASSISTANT:\n{assistant_text}"


def extract_label(answer: Any) -> str | None:
    if isinstance(answer, str):
        return answer.strip() or None
    if isinstance(answer, dict):
        for key in ("value", "label", "choice", "answer"):
            val = answer.get(key)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return None


def classify_turn(laya_url: str, classifier: str, state: str) -> tuple[str | None, str | None]:
    payload = json.dumps(
        {"model": "laya", "classifier": classifier, "state": state},
        ensure_ascii=True,
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{laya_url.rstrip('/')}/v1/systemone",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    answers = data.get("answers", {})
    return extract_label(answers.get("requested_mode")), extract_label(answers.get("delivered_mode"))


def score_id(observation_id: str, name: str) -> str:
    digest = hashlib.sha256(f"mode-radar:{observation_id}:{name}".encode()).hexdigest()[:24]
    return f"mr-{digest}"


def build_scores(
    observation: dict[str, Any],
    requested_mode: str,
    delivered_mode: str,
) -> list[dict[str, Any]]:
    obs_id = observation["id"]
    trace_id = observation.get("traceId")
    base: dict[str, Any] = {"observationId": obs_id}
    if trace_id:
        base["traceId"] = trace_id
    mismatch = 1 if requested_mode != delivered_mode else 0
    return [
        {
            **base,
            "id": score_id(obs_id, "requested_mode"),
            "name": "requested_mode",
            "dataType": "CATEGORICAL",
            "value": requested_mode,
        },
        {
            **base,
            "id": score_id(obs_id, "delivered_mode"),
            "name": "delivered_mode",
            "dataType": "CATEGORICAL",
            "value": delivered_mode,
        },
        {
            **base,
            "id": score_id(obs_id, "mode_mismatch"),
            "name": "mode_mismatch",
            "dataType": "BOOLEAN",
            "value": mismatch,
        },
    ]


def write_score(score: dict[str, Any]) -> None:
    langfuse_api("scores", "create", "--body-json", json.dumps(score, ensure_ascii=True))


def run(hours: int, laya_url: str, classifier: str, dry_run: bool) -> dict[str, int]:
    turns = fetch_turns(hours)
    scored = 0
    mismatches = 0
    skipped = 0
    for obs in turns:
        state = build_state(obs)
        if state is None:
            skipped += 1
            continue
        req_mode, del_mode = classify_turn(laya_url, classifier, state)
        if not req_mode or not del_mode:
            skipped += 1
            continue
        scores = build_scores(obs, req_mode, del_mode)
        if req_mode != del_mode:
            mismatches += 1
        if not dry_run:
            for item in scores:
                write_score(item)
        scored += 1
    return {"turns": len(turns), "scored": scored, "mismatches": mismatches, "skipped": skipped}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Score recent Langfuse turns with local Laya.")
    parser.add_argument("--hours", type=int, default=24, help="Lookback window in hours.")
    parser.add_argument("--laya-url", default=DEFAULT_LAYA_URL, help="Local Laya gateway URL.")
    parser.add_argument("--classifier", default=DEFAULT_CLASSIFIER, help="Laya classifier name.")
    parser.add_argument("--dry-run", action="store_true", help="Classify without writing scores.")
    args = parser.parse_args(argv)
    summary = run(args.hours, args.laya_url, args.classifier, args.dry_run)
    print(json.dumps(summary, ensure_ascii=True))


if __name__ == "__main__":
    main()
