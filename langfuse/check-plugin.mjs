import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { gunzipSync } from "node:zlib";

const pluginSource = resolve(process.argv[2]);
const consumerRelease = process.env.LANGFUSE_CHECK_RELEASE;
const revision = "0123456789abcdef0123456789abcdef01234567";
const release = `cognitive-assistant-langfuse-opencode@${revision}`;
const root = await mkdtemp(join(tmpdir(), "langfuse-plugin-"));
const bodies = [];
const server = createServer(async (request, response) => {
  const chunks = [];
  for await (const chunk of request) chunks.push(chunk);
  const body = Buffer.concat(chunks);
  bodies.push((request.headers["content-encoding"] === "gzip" ? gunzipSync(body) : body).toString("latin1"));
  response.setHeader("content-type", "application/json");
  response.end("{}");
});
await new Promise(ready => server.listen(0, "127.0.0.1", ready));
delete process.env.LANGFUSE_RELEASE;
if (consumerRelease) process.env.LANGFUSE_RELEASE = consumerRelease;
Object.assign(process.env, {
  HOME: root,
  XDG_CACHE_HOME: root,
  LANGFUSE_BASE_URL: `http://127.0.0.1:${server.address().port}`,
  LANGFUSE_PUBLIC_KEY: "public",
  LANGFUSE_SECRET_KEY: "secret",
});

const hash = value => createHash("sha256").update(value).digest("base64");
const rules = join(root, "AGENTS.md");
await writeFile(rules, "# Rules\n");
await mkdir(join(root, "cognitive-assistant"));
await writeFile(join(root, "cognitive-assistant", "langfuse-versions.json"), JSON.stringify({
  baseUrl: process.env.LANGFUSE_BASE_URL,
  project: hash("public"),
  skills: {},
  prompts: { "agents/root": { version: 4, sha256: hash("# Rules\n") } },
}));
const plugin = join(root, "plugin");
execFileSync("cp", ["-R", pluginSource, plugin], { timeout: 10_000 });
execFileSync("chmod", ["-R", "u+w", plugin], { timeout: 10_000 });
await writeFile(join(plugin, "CA_REVISION"), `${revision}\n`);

const { default: pluginModule } = await import(pathToFileURL(join(plugin, "index.mjs")));
const created = Date.now();
const step = { sessionID: "session", assistantMessageID: "message" };
const events = [
  { type: "session.step.started", created, data: { ...step, agent: "build", model: { id: "model", providerID: "provider" } } },
  { type: "session.step.ended", created: created + 1, data: {
    ...step, finish: "stop", cost: 0, tokens: { input: 1, output: 1, reasoning: 0, cache: { read: 0, write: 0 } },
  } },
  { type: "session.execution.succeeded", created: created + 2, data: { sessionID: "session" } },
];

const locations = 3;
let drained = 0;
const stored = new Map();
let start;
const started = new Promise(next => { start = next; });
const context = hooks => ({
  app: { version: "0.0.0" },
  options: {},
  storage: { get: async key => stored.get(key), set: async (key, value) => { stored.set(key, value); } },
  session: { hook: hooks.add, get: async () => ({}) },
  tool: { hook: hooks.add },
  skill: { list: async () => ({ data: [] }) },
  event: { async *subscribe() {
    await started;
    yield* events;
    drained += 1;
  } },
});

try {
  const hooks = Array.from({ length: locations }, () => {
    const named = {};
    return { named, add: async (name, run) => {
      named[name] = run;
      return { dispose: async () => {} };
    } };
  });
  const stops = [];
  for (const location of hooks) stops.push(await pluginModule.setup(context(location)));
  const owner = hooks.at(-1).named;
  await owner.prompt({ sessionID: "session", messageID: "user", prompt: { text: "Hello" } });
  await owner.context({
    sessionID: "session",
    system: [{ type: "text", text: `Instructions from: ${rules}\n# Rules\n` }],
    messages: [],
    tools: {},
  });
  start();
  const deadline = Date.now() + 10_000;
  const records = () => bodies.join("").split("opencode.generation").length - 1;
  while (Date.now() < deadline && (drained < locations || !records())) await new Promise(next => setTimeout(next, 50));
  await Promise.all(stops.map(stop => stop?.()));
  await new Promise(next => setTimeout(next, 500));
  const payload = bodies.join("");
  assert.equal(drained, locations, "Every location must hear the events");
  assert.equal(records(), 1, "One model call must be recorded once, however many locations are open");
  assert.ok(payload.includes("langfuse.observation.prompt.name"), "The call must carry its prompt version");
  assert.ok(payload.includes("langfuse.observation.metadata.cognitiveAssistantRevision"),
    "The call must attribute the deployed library revision on observations");
  assert.ok(payload.includes("langfuse.trace.metadata.cognitiveAssistantRevision"),
    "The call must attribute the deployed library revision on traces");
  assert.ok(payload.includes(revision), "The call must carry the exact bundled revision");
  if (consumerRelease) {
    assert.ok(payload.includes(consumerRelease), "The consumer release must be emitted");
    assert.ok(!payload.includes(release), "The library fallback must not replace the consumer release");
  } else {
    assert.ok(payload.includes(release), "The library revision must supply a release fallback");
  }
  if (!consumerRelease) {
    execFileSync(process.execPath, [resolve(process.argv[1]), pluginSource], {
      env: { ...process.env, LANGFUSE_CHECK_RELEASE: "consumer-release-1" },
      stdio: "inherit",
      timeout: 60_000,
    });
  }
} finally {
  server.closeAllConnections();
  server.close();
  await rm(root, { recursive: true, force: true });
}
process.exit(0);
