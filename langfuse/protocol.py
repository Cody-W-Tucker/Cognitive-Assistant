"""Population selection and reviewable, outcome-neutral intervention search."""

import json
import re
from argparse import Namespace
from collections import Counter

import methods


NIGHTLY_PREFIX = "ses_nightly_"
SCHEDULED = ("[IMPORTANT: You are running as a scheduled",
             "You are running as a scheduled")
AUTOMATION = SCHEDULED + (
    "Workspace boundary (important):", "CONTEXT:", "[ASYNC DELEGATION",
    "[Background process ", "Review the conversation above and consider saving to memory",
    "[IMPORTANT: The user has invoked", "<background-result", "<system-update>",
    "<!-- backpass:", "You are a subagent spawned by another session", "<subagent sessionID=",
    "You are working autonomously towards an objective given below")
INJECTED_TAGS = ("memory-context|deja-recall|hindsight_pages|hindsight_page_refresh|hindsight_memory|"
                 "hindsight_memories|conversation-checkpoint")
INJECTION = re.compile(rf"<({INJECTED_TAGS})>.*?</\1>", re.S)
SHELL_PROBE = re.compile(
    r"^(?:"
    r"Run exactly this shell command\b"
    r"|Run these [^\n]{0,40}?shell commands, one tool call each\b"
    r"|Run the shell command: [^\n]+?\. Then tell me exactly what happened\.?$"
    r"|Reply with exactly: \S+\.?$"
    r"|Load (?:the )?[\w-]+ skill with the skill tool, then run [^\n]+? in the shell, "
    r"then reply with the single word [\w-]+\.?$"
    r")",
    re.I,
)


def _visible(text: str) -> str:
    """Unwrap the observed JSON state.input envelope, if present."""
    current = text
    for _ in range(3):
        stripped = current.strip()
        if not stripped.startswith("{"):
            break
        try:
            parsed = json.loads(stripped)
        except ValueError:
            break
        if not isinstance(parsed, dict):
            break
        state = parsed.get("state")
        if not isinstance(state, dict) or "input" not in state:
            break
        payload = state["input"]
        if isinstance(payload, str):
            current = payload
        elif isinstance(payload, list) and payload and all(
            isinstance(item, dict) and item.get("type") == "input_text"
            and isinstance(item.get("text"), str) for item in payload
        ):
            current = "\n".join(item["text"] for item in payload)
        else:
            break
    return current


def signal(text: str) -> tuple[str, str | None]:
    """Return the request excerpt and an observable exclusion reason when empty."""
    visible = INJECTION.sub("", _visible(text)).strip()
    if visible.startswith(SCHEDULED):
        return "", "scheduled_envelope"
    if visible.startswith(AUTOMATION):
        return "", "automation_envelope"
    excerpt = re.split(rf"<(?:{INJECTED_TAGS})>|"
                       r"\n\[Note: this (?:message is a delegation|is a voice)", visible, maxsplit=1)[0].strip()
    if SHELL_PROBE.match(excerpt):
        return "", "shell_probe"
    return excerpt, None if excerpt else "empty"


def request(text: str) -> str:
    return signal(text)[0]


def sample(rows: list[dict], args: Namespace) -> dict:
    selected = []
    excluded = Counter()
    strata = Counter()
    for session in rows:
        if args.harness and not set(session["harnesses"]).issubset(args.harness):
            excluded["outside_harnesses"] += 1
            continue
        if (args.population == "requests" and isinstance(session.get("id"), str)
                and session["id"].startswith(NIGHTLY_PREFIX)):
            excluded["nightly_session"] += 1
            continue
        turns = []
        reasons = set()
        for turn in session["turns"]:
            excerpt, reason = signal(turn["input"])
            if turn.get("name", "").startswith(("experiment-item-run", "Execute evaluator:")):
                excerpt, reason = "", "evaluation"
            turns.append({**turn, "request": excerpt})
            if reason:
                reasons.add(reason)
        if args.population == "requests" and not any(t["request"] for t in turns):
            if "evaluation" in reasons:
                excluded["evaluation"] += 1
            elif "shell_probe" in reasons:
                excluded["shell_probe"] += 1
            elif "scheduled_envelope" in reasons:
                excluded["scheduled_envelope"] += 1
            else:
                excluded["no_request_signal"] += 1
            continue
        selected.append({**session, "turns": turns})
        strata[tuple(session["harnesses"])] += 1
    packet = methods.discover(selected, args.sample, args.seed, args.clue,
                              balanced=args.stratify, scope=args.clue_scope)
    packet["population"] = {
        "source_sessions": len(rows), "excluded": dict(excluded), "mode": args.population,
        "harnesses": sorted(set(args.harness or [])),
        "strata": [{"harnesses": list(k), "eligible": n} for k, n in sorted(strata.items())],
        "signal": ("Nonempty request after known automation/context markers; excludes "
                   "ses_nightly_ session ids, scheduled envelopes and explicit shell probes in "
                   "requests mode; audit all mode includes them; author unverified."),
    }
    return packet


def alternatives(document: dict) -> dict:
    """Require a relevance disposition for each proposed match before generating alternatives."""
    contrast = document["contrast"]
    controls = contrast["positive_controls"] + contrast["negative_controls"]
    ids = {c["id"] for c in controls}
    decisions = document["decisions"]
    if not isinstance(decisions, dict) or set(decisions) != ids:
        raise ValueError("decide every comparison ID exactly once")
    included = []
    for sid, decision in decisions.items():
        if not isinstance(decision, dict) or type(decision.get("include")) is not bool:
            raise ValueError(f"{sid}: include must be boolean")
        if not isinstance(decision.get("reason"), str) or not decision["reason"].strip():
            raise ValueError(f"{sid}: explain relevance or exclusion")
        if decision["include"]:
            included.append(sid)
    actor, recipient, output, goal = (document[k] for k in ("actor", "recipient", "output", "goal"))
    if not all(isinstance(x, str) and x.strip() for x in (actor, recipient, output, goal)):
        raise ValueError("name actor, recipient, output and goal")
    routes = {
        "baseline": f"Keep the current handoff. Can {recipient} already {goal}? Identify any protective stop.",
        "translation": f"Have {actor} recast {output} as one worked example. Can {recipient} use it unaided to {goal}?",
        "feedback": f"Ask {recipient} to demonstrate a failed attempt to {goal}. Have {actor} revise {output} and retry.",
        "bypass": f"With permissions intact, try to {goal} without producing {output}. Compare with the current handoff.",
    }
    for sid in included:
        routes[f"transfer:{sid}"] = f"Identify one transferable condition from {sid}. Change only that condition for {recipient} and retry: {goal}."
    return {"candidate": contrast["candidate"], "decisions": decisions, "included": included,
            "comparison": "provisional" if included else "no relevant comparison",
            "unranked_probes": routes}
