import contextlib
import io
import json
import os
import runpy
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

START = datetime.now(timezone.utc) - timedelta(days=10)
CHANGED = START + timedelta(days=5)


def turn(session, index, at, text, output=None):
    default_output = json.dumps([{"role": "assistant", "content": [{"type": "reasoning", "text": "hidden"},
                                                                   {"type": "text", "text": "Ready to merge?"}]}])
    return {"traceId": f"{session}-{index}", "sessionId": session, "startTime": at.isoformat(),
            "input": json.dumps([{"role": "user", "content": [{"type": "text", "text": text}]}]),
            "output": default_output if output is None else output}


def pi_turn(session, index, at, text, answer, cwd):
    return {"traceId": f"{session}-{index}", "sessionId": session, "startTime": at.isoformat(),
            "metadata": {"cwd": cwd},
            "input": json.dumps({"role": "user", "content": text}),
            "output": json.dumps({"role": "assistant", "content": answer})}


def conversation(session, at, reply):
    return [turn(session, 0, at, "Fix it."), turn(session, 1, at + timedelta(minutes=5), reply)]


def generation(trace, at, version=None, output=None, metadata=None, prompt=None):
    row = {"traceId": trace, "startTime": at.isoformat(), "metadata": dict(metadata or {})}
    if version is not None:
        row["metadata"]["promptVersions.agents/root"] = version
    if prompt is not None:
        row["promptName"], row["promptVersion"] = prompt
    if output is not None:
        row["output"] = output
    return row


before = [conversation(f"b{n}", START + timedelta(hours=n), "Merge it." if n < 30 else "Why?") for n in range(60)]
late = [conversation(f"o{n}", CHANGED + timedelta(hours=1, minutes=n), "Merge it.") for n in range(5)]
after = [conversation(f"a{n}", CHANGED + timedelta(hours=2, minutes=n), "Next, the docs.") for n in range(60)]
tool_only = json.dumps([{"role": "assistant", "content": [{"type": "tool-call", "input": {"command": "ls"}}]}])
recovered_turns = [
    turn("rec-empty", 0, START + timedelta(hours=61), "Preview it.", output=""),
    turn("rec-empty", 1, START + timedelta(hours=61, minutes=5), "Looks good."),
    turn("rec-tool", 0, START + timedelta(hours=62), "Preview it.", output=tool_only),
    turn("rec-tool", 1, START + timedelta(hours=62, minutes=5), "Looks good."),
    turn("rec-silent", 0, START + timedelta(hours=63), "Check it.", output=""),
    turn("rec-silent", 1, START + timedelta(hours=63, minutes=5), "Still there?"),
]
pi_turns = [
    pi_turn("pi-proj", 0, START + timedelta(hours=64), "Dedup list.", "Pi merged list.", "/tmp/demo-project/sub"),
    pi_turn("pi-proj", 1, START + timedelta(hours=64, minutes=5), "Pi follow-up.", "Done.", "/tmp/demo-project/sub"),
    pi_turn("pi-nm", 0, START + timedelta(hours=65), "Auto review.", "Automated finding.", "/home/codyt/.no-mistakes/worktrees/abc/01"),
    pi_turn("pi-nm", 1, START + timedelta(hours=65, minutes=5), "Pi follow-up.", "Done.", "/home/codyt/.no-mistakes/worktrees/abc/01"),
]
truncated = [conversation("trunc", CHANGED + timedelta(hours=3), "Next, the docs.")]
TURNS = [row for group in (*before, *late, *after, *truncated) for row in group] + recovered_turns
GENERATIONS = [generation(group[0]["traceId"], CHANGED + timedelta(hours=1), 1) for group in late]
GENERATIONS += [
    generation(
        group[0]["traceId"],
        CHANGED + timedelta(hours=2, minutes=index),
        version=2 if index % 4 == 0 else None,
        metadata={"promptVersions": {"agents/root": 2}} if index % 4 == 1 else
                  {"promptVersions": json.dumps({"agents/root": 2})} if index % 4 == 2 else None,
        prompt=("agents/root", 2) if index % 4 == 3 else None,
    )
    for index, group in enumerate(after)
]
GENERATIONS.append(generation("trunc-0", CHANGED + timedelta(hours=3),
                              metadata={"promptVersions": '{"agents/root":2,"harness/intent/harne'}))
GENERATIONS += [
    generation("order-meta", CHANGED + timedelta(hours=4, minutes=1), 2),
    generation("order-meta", CHANGED + timedelta(hours=4), 1),
    generation("order-prompt", CHANGED + timedelta(hours=4, minutes=1), prompt=("agents/root", 2)),
    generation("order-prompt", CHANGED + timedelta(hours=4), prompt=("agents/root", 1)),
]
GENERATIONS += [
    generation("rec-empty-0", START + timedelta(hours=61, minutes=1), output=tool_only),
    generation("rec-empty-0", START + timedelta(hours=61, minutes=2),
               output=json.dumps([{"role": "assistant", "content": [{"type": "text", "text": "Recovered from empty turn."}]}])),
    generation("rec-tool-0", START + timedelta(hours=62, minutes=1), output=tool_only),
    generation("rec-tool-0", START + timedelta(hours=62, minutes=2),
               output=json.dumps([{"role": "assistant", "content": [{"type": "reasoning", "text": "hidden"},
                                                                   {"type": "text", "text": "Recovered from tool-call turn."}]}])),
    generation("rec-silent-0", START + timedelta(hours=63, minutes=1), output=""),
]


QUERIES = []


def fetch(query):
    QUERIES.append(dict(query))
    filters = json.loads(query["filter"])
    name = filters[0]["value"]
    rows = {"opencode.turn": TURNS, "opencode.generation": GENERATIONS, "Conversational Turn": pi_turns}.get(name, [])
    trace_id = query.get("traceId")
    since, until = (datetime.fromisoformat(query[key]) for key in ("fromStartTime", "toStartTime"))
    matched = [row for row in rows
               if since <= datetime.fromisoformat(row["startTime"]) < until
               and (not trace_id or row.get("traceId") == trace_id)]
    if len(filters) > 1 and filters[1].get("column") == "input":
        return {"data": []}
    return {"data": matched}


module = runpy.run_path(sys.argv[1])
module["main"].__globals__["fetch"] = fetch
parse = module["prompt_versions"]
assert parse({"promptVersions.agents/root": "3", "promptVersions.other": 0}) == {"agents/root": 3, "other": 0}
assert parse({"promptVersions": {"agents/root": 2}}) == {"agents/root": 2}
assert parse({"promptVersions": '{"agents/root": 2}'}) == {"agents/root": 2}
assert parse({"promptVersions": '{"agents/root":2,"harness/intent/harne'}) == {}
assert parse({"promptVersions": '{"agents/root":2'}) == {}
assert parse({"promptVersions": "not json"}) == {}
by_trace = module["versions_by_trace"](START)
assert by_trace["order-meta"] == {"agents/root": 2}, by_trace["order-meta"]
assert by_trace["order-prompt"] == {"agents/root": 2}, by_trace["order-prompt"]


def run(*args, stdin="", session="maker"):
    os.environ["OPENCODE_SESSION_ID"] = session
    out = io.StringIO()
    sys.argv, sys.stdin = ["experiment", *args], io.StringIO(stdin)
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        status = module["main"]()
    return status, out.getvalue()


record = {"id": "merge-approvals", "noticed": "n", "cause": "c", "change": "c", "expect": "e", "direction": "down",
          "changed_at": CHANGED.isoformat(), "enough": 50, "detector": {"reply": r"^merge it\.$"},
          "prompt": {"name": "agents/root", "version": 2}}

with tempfile.TemporaryDirectory() as repository:
    os.environ["CA_REPO"] = repository
    status, text = run("look", "--reply", r"^merge it\.$", "--days", "11", "--sample", "1")
    assert status == 0 and "35 of 130 exchanges" in text and "Ready to merge?" in text and "hidden" not in text, text
    assert all(query.get("expandMetadata") == "promptVersions" for query in QUERIES
               if "metadata" in query.get("fields", "").split(",")), QUERIES
    status, text = run("look", "--answer", r"Recovered from (empty|tool-call) turn\.", "--days", "11", "--sample", "5")
    assert status == 0 and "2 of 130 exchanges" in text and "Recovered from empty turn." in text and "Recovered from tool-call turn." in text, text
    status, text = run("look", "--reply", r"^Still there\?$", "--days", "11", "--sample", "5")
    assert status == 0 and "1 of 130 exchanges" in text, text
    status, text = run("look", "--reply", r"^Pi follow-up\.$", "--days", "11", "--sample", "5")
    assert status == 0 and "1 of 130 exchanges" in text and "Pi merged list." in text and "Automated finding." not in text, text
    status, text = run("look", "--reply", r"^Pi follow-up\.$", "--project", "/tmp/demo-project", "--days", "11", "--sample", "5")
    assert status == 0 and "1 of 1 exchanges" in text and "Pi merged list." in text, text
    status, text = run("start", "-", stdin=json.dumps(record))
    assert status == 0 and "35 of 69 exchanges" in text, text
    status, text = run("check")
    assert "0 of 60 exchanges" in text and "went down, as expected" in text, text
    status, text = run("judge", "merge-approvals", "worked", "r")
    assert status == 1 and "cannot judge it" in text, text
    status, text = run("judge", "merge-approvals", "worked", "r", session="judge")
    assert status == 0, text
    saved = json.loads((Path(repository) / "experiments/merge-approvals.json").read_text())
    assert saved["verdict"]["result"] == "worked" and "Merge it" not in json.dumps(saved)
    status, text = run("start", "-", stdin=json.dumps({**record, "id": "scarce", "enough": 500}))
    status, text = run("judge", "scarce", "worked", "r", session="judge")
    assert status == 1 and "waiting: 60 of 500" in text, text
