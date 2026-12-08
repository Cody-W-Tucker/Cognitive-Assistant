# Python workflow scenarios

These copy/paste scenarios drive the public `python -m core` CLI dispatcher
using only temporary directories and local fixtures. They do not use the
test suite or its helpers, external services, provider/model calls, real
credentials, or the default live CA home. Run commands from the repository root
in its development environment. Do not load `.envrc`.

## Local corpus intake

Use a snapshot of the checked-out CLI and profiles so ingestion writes only
to disposable workspace data. The one-line OpenCode export contains two
identical user messages and one empty message.

```sh
sample=$(mktemp -d "${TMPDIR:-/tmp}/ca-ingest.XXXXXX")
git archive HEAD core profiles | tar -x -C "$sample"
(
  cd "$sample" || exit 1
  export CA_HOME="$sample/state"
  data=workspaces/operational/data
  mkdir -p "$data/intake"
  cat > "$data/intake/opencode_conversations_local.jsonl" <<'JSON'
{"messages":[{"role":"user","content":"local example"},{"role":"user","content":""},{"role":"user","content":"local example"}]}
JSON
  python -m core --profile operational ingest-corpus &&
    cat "$data"/ready/opencode/interactions_*.jsonl &&
    ls "$data"/ready/preprocessing_manifest_*.json
)
```

Expect one normalized record with `user_text: "local example"` and
`repeated: 2`, and a preprocessing manifest in `ready/`.

## Review queue dry-run over local HTTP

The following disposable HTTP fixture implements the Langfuse read endpoints
used by `review-queue`. It serves one synthetic low-fit route mismatch. Dummy
keys satisfy the CLI's non-empty check only; the request target is the loopback
server. The handler rejects writes, and the CLI is explicitly given
`--dry-run`.

```sh
python - <<'PY'
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

scores = []
for name, value in [
    ("requested_mode", "explore"),
    ("delivered_mode", "diagnose"),
    ("route_fit", 0.2),
    ("route_gap", "synthetic fixture mismatch"),
]:
    scores.append({
        "name": name,
        "value": value,
        "metadata": {"job_execution_id": "local-job"},
        "subject": {"id": "local-observation"},
    })
observation = {
    "id": "local-observation",
    "type": "CHAIN",
    "name": "Hermes turn",
    "input": {"messages": [{"role": "user", "content": "synthetic local question"}]},
    "output": {"content": "synthetic local answer"},
}
state = {"writes": 0}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def send_json(self, payload):
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/public/v3/scores":
            return self.send_json({"data": scores, "meta": {}})
        if path == "/api/public/v2/observations":
            return self.send_json({"data": [observation]})
        if path == "/api/public/annotation-queues":
            return self.send_json({"data": [{"id": "local-queue", "name": "CA routing review"}],
                                   "meta": {"totalPages": 1}})
        if path == "/api/public/annotation-queues/local-queue/items":
            return self.send_json({"data": [], "meta": {"totalPages": 1}})
        self.send_error(404)

    def do_POST(self):
        state["writes"] += 1
        self.send_error(405, "writes are disabled in this fixture")

server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
try:
    env = os.environ.copy()
    env.update({
        "LANGFUSE_BASE_URL": f"http://127.0.0.1:{server.server_port}",
        "LANGFUSE_PUBLIC_KEY": "local-only",
        "LANGFUSE_SECRET_KEY": "local-only",
    })
    result = subprocess.run(
        [sys.executable, "-m", "core", "review-queue", "--dry-run"],
        env=env, text=True, capture_output=True, check=False,
    )
    print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, file=sys.stderr, end="")
    print(f"Queue write attempts: {state['writes']}")
finally:
    server.shutdown()
    server.server_close()
    thread.join()
raise SystemExit(result.returncode)
PY
```

Expect `Dry-run candidates: 1 observation(s)` and `Queue write attempts: 0`.
Real queue writes are not part of offline verification.

## Improvement, apply, SOUL, journal, and outcomes

The [improvement replay](node-scenarios.md) runs these Python CLI commands
against the same loopback fixture and disposable CA home. It reviews a mock
proposal, applies one edit, inspects the resulting SOUL generation and
journal, and previews outcome scores without changing evidence. To inspect
Hermes linking and rollback independently of the improvement pass, use
[SOUL recovery](soul-recovery-scenario.md).
