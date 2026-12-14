import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { copyFile, mkdir, mkdtemp, readFile, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { Host, Runtime } from "psychoscript";
import { fixture } from "./fixture.mjs";

const checkout = resolve(process.argv[2] ?? process.cwd());
const options = new Set(process.argv.slice(3));
try {
  execFileSync("python3", ["--version"], { stdio: "ignore" });
} catch (error) {
  throw new Error("The spike needs a working python3 on PATH.", { cause: error });
}
const sandbox = await mkdtemp(join(tmpdir(), "ca-psychoscript-e2e-"));
const home = join(sandbox, "home");
const repo = join(sandbox, "repo");
await mkdir(home);
await mkdir(repo);
const trackedInputs = execFileSync("git", ["ls-files", "-z", "--", "profiles", "workspaces/skills"], { cwd: checkout });
for (const file of trackedInputs.toString().split("\0").filter(Boolean)) {
  const target = join(repo, file);
  await mkdir(dirname(target), { recursive: true });
  await copyFile(join(checkout, file), target);
}

const caseFailure = options.has("--fail-case") ? 0 : -1;
const forceBudgetBlock = options.has("--budget-block");
const selfVerify = options.has("--self-verify");
const { tools, statistics, answerFor, close } = fixture({
  checkout, repo, home, failCase: caseFailure, concurrency: options.has("--serial") ? 1 : 4,
  warm: !options.has("--cold"), selfVerify,
});
if (forceBudgetBlock) {
  tools.checkReadiness = async () => ({ ready: false, validationBatches: 5, details: ["Fixture: independent readiness review needs another answer."] });
}
const code = await readFile(new URL("./driver.js", import.meta.url), "utf8");
let state = { phase: "start", messages: 0 };
const transcript = [];
const started = performance.now();
try {
  for (;;) {
    const runtime = Runtime.make({
      limits: { timeoutMs: 30_000 },
      globals: () => ({
        ...Object.fromEntries(Object.entries(tools).map(([name, tool]) => [
          name, Host.fn(args => tool(...args), { type: "async" }),
        ])),
        input: Host.fn(() => state),
      }),
    });
    const result = await runtime.execute(code);
    assert.equal(result.ok, true, JSON.stringify(result.error));
    const event = result.value;
    transcript.push({ from: "assistant", text: event.text });
    console.log(`${event.messages}: ${event.text}`);
    if (event.kind === "question") {
      const answer = answerFor(event.pending, event.phase);
      transcript.push({ from: "participant", text: answer });
      state = { phase: event.phase, messages: event.messages + 1, pending: event.pending, answer };
      assert.ok(state.messages < 15);
    } else {
      state = event;
      break;
    }
  }
} finally {
  close();
}
const elapsed = performance.now() - started;
await writeFile(join(sandbox, "result.json"), JSON.stringify({ state, transcript, statistics, elapsed }, null, 2));
assert.equal(state.kind, caseFailure === 0 || forceBudgetBlock || selfVerify ? "blocked" : "complete", JSON.stringify(state.details));
if (selfVerify) assert.match(state.details.join(), /verifier wrote a record/);
assert.equal(state.messages, transcript.length);
assert.ok(state.messages <= 15);
console.log(JSON.stringify({
  state: state.kind, messages: state.messages, elapsedMs: Math.round(elapsed), ...statistics, sandbox,
  soul: join(repo, "workspaces/alignment/artifacts/SOUL.md"),
  result: join(sandbox, "result.json"),
}));
