import contextlib
import io
import json
import math
import runpy
import sys
from types import SimpleNamespace

module = runpy.run_path(sys.argv[1])
measure = module["measure"]
outcome = module["outcome"]


def deja_row(mode, output, **extra):
    row = {
        "name": "Tool: mcp__deja__deja",
        "type": "TOOL",
        "input": json.dumps({"mode": mode, "query": "walrus"}),
        "output": json.dumps([{"type": "text", "text": output}]),
        "latency": 0.25,
        "level": "DEFAULT",
    }
    row.update(extra)
    return row


def hindsight_row(mode, output, **extra):
    row = {
        "name": f"Tool: mcp__hindsight__hindsight_{mode}",
        "type": "TOOL",
        "input": json.dumps({"query": "walrus"}),
        "output": output if isinstance(output, str) else json.dumps(output),
        "latency": 0.5,
        "level": "DEFAULT",
    }
    row.update(extra)
    return row


deja_hit = deja_row("recall", "<deja-recall>\n1. [2026-01-01] fixed the walrus\n</deja-recall>")
deja_context_hit = deja_row("context", "<deja-recall>\n# deja context: walrus\n$ deja blame abc\n</deja-recall>")
deja_nearest_miss = deja_row(
    "recall",
    "<deja-recall>\nNo session is about this. Nothing matched the query.\n"
    "nearest by wording to \"walrus\" (2 of 10 ranked, none about it)\n1. [claude] proj - 2026-12-17\n</deja-recall>",
)
deja_miss_without_wording = deja_row(
    "recall",
    "<deja-recall>\nNo session is about this. Nothing matched the query.\n"
    "1. [claude] proj - 2026-12-17\n</deja-recall>",
)
deja_tmp_blame = deja_row(
    "blame",
    "No session on this machine mentions /tmp/opencode/scratch.py",
    input=json.dumps({"mode": "blame", "q": "/tmp/opencode/scratch.py"}),
)
deja_repo_blame = deja_row(
    "blame",
    "No session on this machine mentions langfuse/memory.py",
    input=json.dumps({"mode": "blame", "q": "langfuse/memory.py"}),
)
deja_empty = deja_row("search", "No results found for walrus")
deja_unknown = deja_row("recall", "<deja-recall>\nno confident match\n</deja-recall>")
hindsight_recall_hit = hindsight_row("recall", [{"type": "text", "text": "1. the walrus was fixed"}])
hindsight_hermes_hit = hindsight_row("recall", {"result": "1. User keeps notes in /data/knowledge"}, name="Tool: hindsight_recall")
hindsight_hermes_miss = hindsight_row("recall", {"result": "No relevant memories found."}, name="Tool: hindsight_recall")
hindsight_hermes_pages_miss = hindsight_row("search_pages", {"result": "No pages match."}, name="Tool: hindsight_search_pages")
hindsight_items_hit = hindsight_row("search_pages", {"items": [{"id": "p1"}]})
hindsight_items_empty = hindsight_row("search_pages", {"untrusted_external_context": {"items": []}})
hindsight_reflect_unknown = hindsight_row("reflect", "A prose reflection without a numbered hit.")
hindsight_page_hit = hindsight_row("read_page", {"body": "  page body  "})
hindsight_page_empty = hindsight_row("read_page", {"body": "   "})

measure_cases = [
    (deja_hit, "deja", {"memory_source": "deja", "memory_overhead": 0.25, "memory_retrieved": 1}),
    (deja_context_hit, "deja", {"memory_source": "deja", "memory_overhead": 0.25, "memory_retrieved": 1}),
    (deja_nearest_miss, "deja", {"memory_source": "deja", "memory_overhead": 0.25, "memory_retrieved": 0}),
    (deja_miss_without_wording, "deja", {"memory_source": "deja", "memory_overhead": 0.25, "memory_retrieved": 0}),
    (deja_tmp_blame, "deja", {"memory_source": "deja", "memory_overhead": 0.25}),
    (deja_repo_blame, "deja", {"memory_source": "deja", "memory_overhead": 0.25, "memory_retrieved": 0}),
    (deja_empty, "deja", {"memory_source": "deja", "memory_overhead": 0.25, "memory_retrieved": 0}),
    (deja_unknown, "deja", {"memory_source": "deja", "memory_overhead": 0.25}),
    (deja_row("recall", "<deja-recall>\n1. [x] hit\n</deja-recall>", level="ERROR"),
     "deja", {"memory_source": "deja", "memory_overhead": 0.25}),
    (deja_hit | {"statusMessage": "boom"}, "deja", {"memory_source": "deja", "memory_overhead": 0.25}),
    (deja_hit | {"latency": -1}, "deja", {"memory_source": "deja", "memory_retrieved": 1}),
    (deja_hit | {"latency": math.inf}, "deja", {"memory_source": "deja", "memory_retrieved": 1}),
    (deja_hit | {"type": "SPAN"}, "deja", {}),
    (deja_row("no_such_mode", "anything"), "deja", {}),
    (hindsight_recall_hit, "hindsight", {"memory_source": "hindsight", "memory_overhead": 0.5, "memory_retrieved": 1}),
    (hindsight_hermes_hit, "hindsight", {"memory_source": "hindsight", "memory_overhead": 0.5, "memory_retrieved": 1}),
    (hindsight_hermes_miss, "hindsight", {"memory_source": "hindsight", "memory_overhead": 0.5, "memory_retrieved": 0}),
    (hindsight_hermes_pages_miss, "hindsight", {"memory_source": "hindsight", "memory_overhead": 0.5, "memory_retrieved": 0}),
    (hindsight_items_hit, "hindsight", {"memory_source": "hindsight", "memory_overhead": 0.5, "memory_retrieved": 1}),
    (hindsight_items_empty, "hindsight", {"memory_source": "hindsight", "memory_overhead": 0.5, "memory_retrieved": 0}),
    (hindsight_reflect_unknown, "hindsight", {"memory_source": "hindsight", "memory_overhead": 0.5}),
    (hindsight_page_hit, "hindsight", {"memory_source": "hindsight", "memory_overhead": 0.5, "memory_retrieved": 1}),
    (hindsight_page_empty, "hindsight", {"memory_source": "hindsight", "memory_overhead": 0.5, "memory_retrieved": 0}),
    (hindsight_row("search_pages", {"isError": True, "items": [{"id": "p1"}]}),
     "hindsight", {"memory_source": "hindsight", "memory_overhead": 0.5}),
]
for row, source, expected in measure_cases:
    actual = measure(row, source)
    assert actual == expected, (row, actual, expected)

assert outcome("deja", "recall", "No command matched") is False
assert outcome("hindsight", "reflect", {"results": []}) is False
assert outcome("hindsight", "reflect", {"results": [{"id": 1}]}) is True
assert outcome("deja", "recall", "free text") is None

envelope207 = {
    "status": 207,
    "body": {"accepted": 2, "rejected": 1, "errors": [{"index": 2, "message": "bad category value"}]},
}
calls = []


def fake_run(command, **kwargs):
    calls.append(command)
    return SimpleNamespace(returncode=0, stdout=json.dumps(envelope207), stderr="")


original_run = module["subprocess"].run
module["subprocess"].run = fake_run
try:
    module["api"]("scores", "create", "--body-json", "[]")
    raise AssertionError("207 must abort")
except SystemExit as error:
    message = str(error)
finally:
    module["subprocess"].run = original_run
assert len(calls) == 1, calls
assert "207" in message and "bad category value" in message and '"accepted": 2' in message, message

configs = [
    {"id": "cfg-source", "name": "memory_source", "dataType": "CATEGORICAL", "isArchived": False,
     "categories": [{"label": "deja"}, {"label": "hindsight"}]},
    {"id": "cfg-overhead", "name": "memory_overhead", "dataType": "NUMERIC", "isArchived": False},
    {"id": "cfg-retrieved", "name": "memory_retrieved", "dataType": "BOOLEAN", "isArchived": False},
]
observations = {
    "deja": [deja_hit | {"id": "obs-deja-hit", "traceId": "trace-1"},
             deja_unknown | {"id": "obs-deja-unknown", "traceId": "trace-2"}],
    "hindsight": [hindsight_items_empty | {"id": "obs-hindsight-empty", "traceId": "trace-3"}],
}


def fake_rows(resource, *args):
    if resource == "score-configs":
        return configs
    if resource == "scores":
        return []
    source = json.loads(args[args.index("--filter") + 1])[0]["value"]
    return observations[source]


submitted = []
globals_ = module["main"].__globals__
globals_["rows"] = fake_rows
globals_["api"] = lambda resource, action, *args: submitted.append(
    (resource, action, json.loads(args[args.index("--body-json") + 1]))) or {}


def run_main(*argv):
    saved = sys.argv
    sys.argv = ["memory-observe", *argv]
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            module["main"]()
    finally:
        sys.argv = saved
    return out.getvalue()


submitted.clear()
text = run_main("--hours", "1")
assert "Dry run" in text and "missing scores: 8" in text and not submitted, text

submitted.clear()
text = run_main("--hours", "1", "--apply")
assert "Accepted 8 scores" in text, text
assert [(resource, action) for resource, action, _ in submitted] == [("scores", "create")]
payload = submitted[0][2]
assert all(set(score) == {"id", "traceId", "observationId", "name", "value", "dataType", "configId"}
           for score in payload), payload
assert len({score["id"] for score in payload}) == len(payload) == 8, payload
assert all(len(score["id"]) == 32 and all(c in "0123456789abcdef" for c in score["id"]) for score in payload)
expected = {
    ("trace-1", "obs-deja-hit", "memory_source", "deja", "CATEGORICAL", "cfg-source"),
    ("trace-1", "obs-deja-hit", "memory_overhead", 0.25, "NUMERIC", "cfg-overhead"),
    ("trace-1", "obs-deja-hit", "memory_retrieved", 1, "BOOLEAN", "cfg-retrieved"),
    ("trace-2", "obs-deja-unknown", "memory_source", "deja", "CATEGORICAL", "cfg-source"),
    ("trace-2", "obs-deja-unknown", "memory_overhead", 0.25, "NUMERIC", "cfg-overhead"),
    ("trace-3", "obs-hindsight-empty", "memory_source", "hindsight", "CATEGORICAL", "cfg-source"),
    ("trace-3", "obs-hindsight-empty", "memory_overhead", 0.5, "NUMERIC", "cfg-overhead"),
    ("trace-3", "obs-hindsight-empty", "memory_retrieved", 0, "BOOLEAN", "cfg-retrieved"),
}
actual = {(s["traceId"], s["observationId"], s["name"], s["value"], s["dataType"], s["configId"]) for s in payload}
assert actual == expected, (actual ^ expected)
