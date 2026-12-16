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


def turn(session, index, at, text):
    return {"traceId": f"{session}-{index}", "sessionId": session, "startTime": at.isoformat(),
            "input": json.dumps([{"role": "user", "content": [{"type": "text", "text": text}]}]),
            "output": json.dumps([{"role": "assistant", "content": [{"type": "reasoning", "text": "hidden"},
                                                                    {"type": "text", "text": "Ready to merge?"}]}])}


def conversation(session, at, reply):
    return [turn(session, 0, at, "Fix it."), turn(session, 1, at + timedelta(minutes=5), reply)]


def generation(trace, at, version):
    return {"traceId": trace, "startTime": at.isoformat(), "metadata": {"promptVersions.agents/root": version}}


before = [conversation(f"b{n}", START + timedelta(hours=n), "Merge it." if n < 30 else "Why?") for n in range(60)]
late = [conversation(f"o{n}", CHANGED + timedelta(hours=1, minutes=n), "Merge it.") for n in range(5)]
after = [conversation(f"a{n}", CHANGED + timedelta(hours=2, minutes=n), "Next, the docs.") for n in range(60)]
TURNS = [row for group in (*before, *late, *after) for row in group]
GENERATIONS = [generation(group[0]["traceId"], CHANGED + timedelta(hours=1), 1) for group in late]
GENERATIONS += [generation(group[0]["traceId"], CHANGED + timedelta(hours=2), 2) for group in after]


def fetch(query):
    name = json.loads(query["filter"])[0]["value"]
    rows = {"opencode.turn": TURNS, "opencode.generation": GENERATIONS}.get(name, [])
    since, until = (datetime.fromisoformat(query[key]) for key in ("fromStartTime", "toStartTime"))
    return {"data": [row for row in rows if since <= datetime.fromisoformat(row["startTime"]) < until]}


module = runpy.run_path(sys.argv[1])
module["main"].__globals__["fetch"] = fetch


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
    assert status == 0 and "35 of 125 exchanges" in text and "Ready to merge?" in text and "hidden" not in text, text
    status, text = run("start", "-", stdin=json.dumps(record))
    assert status == 0 and "35 of 65 exchanges" in text, text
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
