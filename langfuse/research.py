"""Prepare research evidence and check decisions. All documents are JSON."""

import argparse
import json
import re
import sys
from datetime import UTC, datetime, timedelta
from typing import Any

import calibrate
import evidence
import freeze
import frontier
import methods
import opportunities
import optimize
import protocol


APPLICATIONS = {
    "boundary": "Compare a stalled and a successful handoff. Design independently selectable crossings.",
    "capability": "Find demonstrated components one intervention away from a new end-to-end outcome.",
}
FIELDS = ("limit", "mechanism", "action", "unlock", "verification", "uncertainty")


def validate(document: dict[str, Any], application: str) -> dict[str, Any]:
    """Structural checks only. Semantic validity requires independent review."""
    options = document.get("options")
    if not isinstance(options, list):
        raise ValueError("expected an options array")
    reason = document.get("reason")
    if not options and not (isinstance(reason, str) and reason.strip()):
        raise ValueError("explain why no crossing is supported in reason")
    actions = set()
    for index, option in enumerate(options, 1):
        if not isinstance(option, dict):
            raise ValueError(f"option {index} must be an object")
        for key in FIELDS:
            if not isinstance(option.get(key), str) or not option[key].strip():
                raise ValueError(f"option {index} needs {key}")
        ids = option.get("evidence")
        if not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i.strip() for i in ids):
            raise ValueError(f"option {index} needs evidence IDs")
        action = option["action"].strip().casefold()
        if action in actions:
            raise ValueError(f"duplicate action in option {index}")
        actions.add(action)
    return {"application": application, "count": len(options), "structure": "valid", "review": "pending"}


def discover(args: argparse.Namespace) -> dict[str, Any]:
    if not re.fullmatch(r"[1-9][0-9]{0,2}d", args.window):
        raise ValueError("--window must be a positive number of days, e.g. 30d")
    if not 1 <= args.sample <= 100:
        raise ValueError("--sample must be between 1 and 100")
    end = datetime.fromisoformat(args.until) if args.until else datetime.now(UTC)
    if not end.tzinfo:
        raise ValueError("--until needs an explicit timezone")
    end = end.astimezone(UTC)
    start = end - timedelta(days=int(args.window[:-1]))
    packet = protocol.sample(evidence.sessions(start, end), args)
    packet["window"] = {"start": start.isoformat(), "end": end.isoformat()}
    if args.application:
        packet["application"] = args.application
        packet["task"] = APPLICATIONS[args.application]
    return packet


def run(args: argparse.Namespace) -> dict[str, Any]:
    if args.command == "discover":
        return discover(args)
    limit = 16 * 1024 * 1024
    data = sys.stdin.buffer.read(limit + 1)
    if len(data) > limit:
        raise ValueError("document exceeds 16 MiB")
    document = json.loads(data)
    if not isinstance(document, dict):
        raise ValueError("expected a JSON object")
    if args.command == "contrast":
        return methods.contrast(document, args.candidate)
    if args.command == "alternatives":
        return protocol.alternatives(document)
    if args.command == "match":
        return opportunities.match(document)
    if args.command == "frontier":
        return frontier.update(document)
    if args.command == "calibrate":
        return calibrate.evaluate(document)
    if args.command == "validate":
        return validate(document, args.application)
    if args.command == "freeze":
        return freeze.freeze(document, publish=args.publish)
    if args.command == "inputs":
        packet = freeze.verify_packet(document.get("packet"), args.sha256)
        return {
            "packet_sha256": args.sha256,
            "split": args.split,
            "cases": [{"id": item["id"], "input": item["input"]}
                      for item in packet["cases"] if item["split"] == args.split],
        }
    return optimize.evaluate(document)


def main() -> None:
    parser = argparse.ArgumentParser(prog="ca-research", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("discover", help="sample Langfuse sessions")
    scan.add_argument("--application", choices=APPLICATIONS)
    scan.add_argument("--window", default="7d")
    scan.add_argument("--until", help="exclusive ISO timestamp with offset")
    scan.add_argument("--sample", type=int, default=10)
    scan.add_argument("--seed", type=int, default=42)
    scan.add_argument("--clue", help="separate enrichment term")
    scan.add_argument("--population", choices=("requests", "all"), default="requests",
                      help="requests excludes sessions with only known automation or empty inputs")
    scan.add_argument("--harness", action="append", help="repeat to allow multiple harnesses")
    scan.add_argument("--stratify", action="store_true", help="balance samples across harness combinations")
    scan.add_argument("--clue-scope", choices=("request", "all"), default="request",
                      help="match request excerpts or full inputs and outputs")
    commands.add_parser("match", help="find candidate single abilities and pairs for observed needs",
                        description="Provide needs and capabilities arrays. Each row has id and evidence IDs, "
                        "plus requires (needs) or provides (capabilities) as arrays of exact task labels.")
    commands.add_parser("frontier", help="merge dated updates into downstream research questions",
                        description="Provide questions and updates arrays. Each entry has id, question, date, "
                        "evidence and rejected arrays, uncertainty, next_action, stop_rule, status (open or resolved).")
    commands.add_parser("alternatives", help="review matches and generate unranked intervention probes",
                        description="Supply contrast output under contrast, decisions keyed by control ID "
                        "with include (boolean) and reason, plus actor, recipient, output and goal (verb phrase).")
    commands.add_parser("contrast", help="compare a session against packet on stdin").add_argument("--candidate", required=True)
    commands.add_parser("validate", help="check options on stdin").add_argument("--application", choices=APPLICATIONS, required=True)
    manifest = commands.add_parser("freeze", help="preview replay manifest on stdin",
                                   description="JSON: name, baseline and cases. Each case needs a unique id, family, "
                                   "split (search or held_out), input and expected objects. Supply both splits "
                                   "with disjoint families. Output contains private answers; keep with evaluator.")
    manifest.add_argument("--publish", action="store_true", help="create or verify an approved Langfuse dataset")
    inputs = commands.add_parser("inputs", help="verify freeze output and emit only one split's replay inputs")
    inputs.add_argument("--sha256", required=True, help="packet_sha256 from the trusted freeze record")
    inputs.add_argument("--split", choices=freeze.SPLITS, default="search")
    commands.add_parser("evaluate", help="evaluate paired replay scores on stdin",
                        description=optimize.__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands.add_parser("calibrate", help="calibrate a binary or categorical detector against human labels on stdin",
                        description="JSON: name, kind (binary or categorical), cases ([{id, human, predicted, "
                        "optional stratum, optional resolved}]), optional labels, thresholds, and population.")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args), allow_nan=False, ensure_ascii=False))
    except (freeze.Failure, ValueError, RuntimeError, OSError, KeyError, TypeError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
