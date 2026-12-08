# Node improvement scenarios

These offline scenarios exercise the public `ca-improve` CLI with a frozen
synthetic Langfuse response over loopback HTTP, including the Python operator
commands that invoke the runtime. They use the mock analyzer,
dummy Langfuse credentials, and temporary state outside the repository. No real
Langfuse, model provider, credentials, or spend is involved.

## Full run, checkpoint rerun, and recovery

Run from the repository root in the project development environment:

```bash
node --input-type=module <<'NODE'
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";

const exec = promisify(execFile);
const root = process.cwd();
const temp = fs.mkdtempSync(path.join(os.tmpdir(), "ca-node-scenario-"));
const stateDir = path.join(temp, "improve");
const soulPath = path.join(root, "workspaces/alignment/artifacts/SOUL.md");
const observations = JSON.parse(fs.readFileSync("docs/decisions/node-scenario-observations.json", "utf8"));
const sessionFields = {
  sessionId: (row, value) => row.sessionId === value,
  name: (row, value) => row.name === value,
  traceId: (row, value) => row.traceId === value,
  isRootObservation: (row, value) => String(row.isRootObservation) === value,
  fromStartTime: (row, value) => Date.parse(row.startTime) >= Date.parse(value)
};
const server = http.createServer((request, response) => {
  const url = new URL(request.url, "http://localhost");
  if (request.method !== "GET" || url.pathname !== "/api/public/v2/observations") {
    response.writeHead(404).end();
    return;
  }
  const rows = observations.filter(row => Object.entries(sessionFields).every(
    ([key, matches]) => !url.searchParams.has(key) || matches(row, url.searchParams.get(key))
  )).sort((a, b) => Date.parse(b.startTime) - Date.parse(a.startTime));
  const offset = Number(url.searchParams.get("cursor") ?? 0);
  const next = offset + 2;
  response.writeHead(200, { "content-type": "application/json" }).end(JSON.stringify({
    data: rows.slice(offset, next),
    meta: next < rows.length ? { cursor: String(next) } : {}
  }));
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const cli = path.join(root, "improve/bin/ca-improve.js");
const env = {
  PATH: process.env.PATH, HOME: temp, TMPDIR: temp,
  LANGFUSE_BASE_URL: `http://127.0.0.1:${server.address().port}`,
  LANGFUSE_PUBLIC_KEY: "local-only", LANGFUSE_SECRET_KEY: "local-only",
  CA_HOME: temp, XDG_DATA_HOME: temp
};
const args = ["improve-run", "--headless", "--analyzer", "mock", "--since", "all", "--harness", "claude"];
const ca = (...args) => exec("python", ["-m", "core", ...args], { cwd: root, env, encoding: "utf8" });
try {
  const first = JSON.parse((await ca(...args)).stdout);
  const second = JSON.parse((await ca(...args)).stdout);
  const savedProposal = fs.readFileSync(path.join(stateDir, "proposal.json"), "utf8");
  const recovery = {};
  try {
    await exec(process.execPath, [cli, "synthesize", "--state-dir", stateDir,
      "--soul-path", soulPath], {
      cwd: root, env: { ...env, CA_LLM_BASE_URL: "" }, encoding: "utf8"
    });
  } catch (error) {
    recovery.synthesizeWithoutModel = {
      exit: error.code,
      stdoutEmpty: error.stdout === "",
      namesMissingModelConfig: error.stderr.includes("CA_LLM_BASE_URL is not set"),
      proposalUnchanged: fs.readFileSync(path.join(stateDir, "proposal.json"), "utf8") === savedProposal
    };
  }
  try {
    await exec(process.execPath, [cli, "run", "--headless", "--state-dir", stateDir,
      "--soul-path", soulPath, "--analyzer", "mock"], {
      cwd: root, env: { ...env, LANGFUSE_PUBLIC_KEY: "", LANGFUSE_SECRET_KEY: "", LANGFUSE_BASE_URL: "" }
    });
  } catch (error) {
    recovery.missingLangfuse = {
      exit: error.code,
      stdoutEmpty: error.stdout === "",
      namesMissingLangfuseConfig: error.stderr.includes("LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL not set")
    };
  }
  try {
    await exec(process.execPath, [cli, "run"], { cwd: root, env, encoding: "utf8" });
  } catch (error) {
    recovery.invalidInvocation = {
      exit: error.code,
      stdoutEmpty: error.stdout === "",
      printsUsage: error.stderr.includes("usage:")
    };
  }
  try {
    await exec(process.execPath, [cli, "synthesize", "--state-dir", path.join(temp, "empty-state"),
      "--soul-path", soulPath], { cwd: root, env, encoding: "utf8" });
  } catch (error) {
    recovery.resumeWithoutState = {
      exit: error.code,
      stdoutEmpty: error.stdout === "",
      namesRecoveryCommand: error.stderr.includes("improve-run")
    };
  }
  console.log(JSON.stringify({
    firstRun: {
      stats: first.stats,
      edits: first.edits.map((edit) => ({
        id: edit.id, title: edit.record.title, verdict: edit.annotation.verdict, sources: edit.record.sources
      })),
      proposalSaved: fs.existsSync(path.join(stateDir, "proposal.json"))
    },
    rerun: { stats: second.stats, edits: second.edits.length },
    recovery
  }, null, 2));
  const decisions = second.edits.map(({ id }, index) => `${id}=${index === 0 ? "accepted" : "deferred"}`).join(" ");
  for (const command of [
    ["improve-apply", "--proposal", second.id, "--decisions", decisions],
    ["soul", "status"],
    ["journal-compact"],
    ["improve-outcome", "--since", "all", "--analyzer", "mock", "--mature-days", "1", "--rescore", "--dry-run"]
  ]) {
    console.log((await ca(...command)).stdout.trim());
  }
} finally {
  await new Promise(resolve => server.close(resolve));
}
NODE
```

Expected behavior:

- First run: 2 transcripts analyzed, 0 skipped/failed, 1 cluster eligible, and
  one `keep` proposal sourced by `frozen-session-a` and `frozen-session-b`.
- Rerun: 0 new transcripts analyzed; prior evidence still supports the same
  single proposal.
- Missing model configuration: synthesize exits 1, writes nothing to stdout,
  names `CA_LLM_BASE_URL`, and leaves the saved proposal unchanged.
- Missing Langfuse configuration: run exits 1, writes nothing to stdout, and
  names the three required `LANGFUSE_*` variables.
- Invalid run invocation: exits 2, writes nothing to stdout, and prints usage.
- Resume without saved state: exits 1, writes nothing to stdout, and points to
  `improve-run` as the command that creates the missing state.
- Applying the latest proposal accepts one record and activates a living SOUL
  generation. Status shows that generation, journal compaction reports the
  lifecycle events, and outcome preview reports two scored sessions without
  writing scores to the evidence corpus.

The synthetic input has two Claude sessions at a fixed date, each with a user
turn and read/search/test tool observations. Temporary CA state stays under
the system temporary directory; the user's CA home is not read or changed.
The scenario checks the workflow and its visible output, not model quality,
other harness formats, malformed protocol payloads, or real-provider behavior.
