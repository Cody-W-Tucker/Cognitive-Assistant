"""Population selection and reviewable, outcome-neutral intervention search."""

import re
from argparse import Namespace
from collections import Counter

import methods


# These are observable envelope markers, not a claim of human authorship.
AUTOMATION = ("Workspace boundary (important):", "CONTEXT:", "[ASYNC DELEGATION",
              "[Background process ", "[IMPORTANT: You are running as a scheduled",
              "Review the conversation above and consider saving to memory",
              "[IMPORTANT: The user has invoked", "<background-result", "<system-update>")
INJECTION = re.compile(r"<(memory-context|deja-recall|hindsight_pages|hindsight_page_refresh)>.*?</\1>", re.S)


def request(text: str) -> str:
    visible = INJECTION.sub("", text).strip()
    if visible.startswith(AUTOMATION):
        return ""
    return re.split(r"<(?:memory-context|deja-recall|hindsight_pages|hindsight_page_refresh)>|"
                    r"\n\[Note: this (?:message is a delegation|is a voice)", visible, maxsplit=1)[0].strip()


def sample(rows: list[dict], args: Namespace) -> dict:
    selected = []
    excluded = Counter()
    strata = Counter()
    for session in rows:
        if args.harness and not set(session["harnesses"]).issubset(args.harness):
            excluded["outside_harnesses"] += 1
            continue
        turns = [{**t, "request": request(t["input"])} for t in session["turns"]]
        if args.population == "requests" and not any(t["request"] for t in turns):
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
        "signal": "Nonempty input after known automation/context markers; author unverified.",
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
