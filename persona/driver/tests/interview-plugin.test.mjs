import assert from "node:assert/strict";
import { chmod, mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { setupInterviewPlugin } from "../interview-plugin.mjs";
import {
  createInterviewService,
  resolveInterviewBinary,
  validateSchema,
} from "../interview-runtime.mjs";

const STUB_SCHEMA = {
  interview_start: {
    description: "Start a new interview session for a subject.",
    inputSchema: {
      type: "object",
      properties: { subject: { type: "string" } },
      required: ["subject"],
      additionalProperties: false,
    },
  },
  interview_echo: {
    description: "Echo arguments back for inspection.",
    inputSchema: { type: "object", additionalProperties: true },
  },
  interview_fail: {
    description: "Always fail to test CLI errors.",
    inputSchema: { type: "object" },
  },
  interview_slow: {
    description: "Wait before returning to test timeouts.",
    inputSchema: { type: "object", properties: { ms: { type: "integer" } } },
  },
  interview_noisy: {
    description: "Write many bytes to test output limits.",
    inputSchema: { type: "object", properties: { bytes: { type: "integer" } } },
  },
  persona_record: {
    description: "Record a persona answer verbatim.",
    inputSchema: {
      type: "object",
      properties: { answer: { type: "string" } },
      required: ["answer"],
    },
  },
  alignment_show: {
    description: "Show the alignment specification.",
    inputSchema: { type: "object" },
  },
};

function stubSource(schema) {
  return `#!${process.execPath}
import { appendFileSync, readFileSync } from "node:fs";
const schema = ${JSON.stringify(schema)};
const [command, name] = process.argv.slice(2);
const logPath = process.env.STUB_LOG;
const record = (entry) => {
  if (logPath) appendFileSync(logPath, JSON.stringify(entry) + "\\n");
};
if (command === "schema") {
  record({ kind: "schema", cwd: process.cwd(), env: { STUB_HOME: process.env.CA_STUB_HOME ?? null } });
  process.stdout.write(JSON.stringify(schema));
  process.exit(0);
}
if (command === "call") {
  const raw = readFileSync(0, "utf8");
  const args = raw.trim() === "" ? {} : JSON.parse(raw);
  record({ kind: "call", name, args, cwd: process.cwd(), env: { STUB_HOME: process.env.CA_STUB_HOME ?? null } });
  if (name === "interview_fail") {
    process.stderr.write("stub failure detail\\n");
    process.exit(7);
  }
  if (name === "interview_slow") await new Promise((resolve) => setTimeout(resolve, Number(args.ms ?? 1000)));
  if (name === "interview_noisy") {
    process.stdout.write("x".repeat(Number(args.bytes ?? 100000)));
    process.exit(0);
  }
  process.stdout.write(JSON.stringify({ operation: name, args, cwd: process.cwd(), home: process.env.CA_STUB_HOME ?? null }));
  process.exit(0);
}
process.stderr.write("unknown command\\n");
process.exit(2);
`;
}

async function createFixture(t, { schema = STUB_SCHEMA } = {}) {
  const root = await mkdtemp(join(tmpdir(), "interview-plugin-test-"));
  const project = join(root, "project");
  const binary = join(root, "stub-interview.mjs");
  const log = join(root, "stub.log");
  await mkdir(project, { recursive: true });
  await writeFile(binary, stubSource(schema), "utf8");
  await chmod(binary, 0o755);
  await writeFile(log, "", "utf8");
  t.after(async () => {
    await rm(root, { recursive: true, force: true });
  });
  const env = {
    ...process.env,
    CA_INTERVIEW_BIN: binary,
    STUB_LOG: log,
    CA_STUB_HOME: "stub-home",
  };
  async function logEntries() {
    const text = await readFile(log, "utf8");
    return text
      .split("\n")
      .map((line) => line.trim())
      .filter((line) => line !== "")
      .map((line) => JSON.parse(line));
  }
  return { root, project, binary, log, env, logEntries };
}

function createPluginHarness(fixture, { denyAction } = {}) {
  const added = [];
  const namespaces = [];
  const calls = [];
  let disposed = 0;
  const ctx = {
    location: {
      directory: fixture.project,
      project: { directory: fixture.project, canonical: fixture.project },
    },
    permission: {
      assert: async (request) => {
        calls.push(request);
        if (denyAction !== undefined && request.action === denyAction) {
          throw new Error(`denied ${request.action}`);
        }
      },
    },
    tool: {
      transform: async (callback) => {
        callback({
          namespace: (namespace) => namespaces.push(namespace),
          add: (tool) => added.push(tool),
        });
        return {
          dispose: async () => {
            disposed += 1;
          },
        };
      },
    },
  };
  return { ctx, added, namespaces, calls, disposed: () => disposed };
}

test("registers search and execute as direct interview tools with usage examples", async (t) => {
  const fixture = await createFixture(t);
  const harness = createPluginHarness(fixture);
  const cleanup = await setupInterviewPlugin(harness.ctx);
  assert.equal(harness.namespaces.length, 1);
  assert.equal(harness.namespaces[0].name, "interview");
  assert.deepEqual(harness.added.map((tool) => tool.name), ["search", "execute"]);
  for (const tool of harness.added) {
    assert.equal(tool.options.namespace, "interview");
    assert.equal(tool.options.codemode, false);
    assert.equal(tool.input.type, "object");
    assert.equal(tool.input.additionalProperties, false);
  }
  assert.match(harness.added[0].description, /interview_start/);
  assert.match(harness.added[0].description, /query/);
  assert.match(harness.added[1].description, /tools\.interview_start/);
  assert.match(harness.added[1].description, /await call/);
  assert.match(harness.added[1].description, /No shell/);
  await cleanup();
  assert.equal(harness.disposed(), 1);
});

test("search discovers operations by exact name and description", async (t) => {
  const fixture = await createFixture(t);
  const service = createInterviewService({ cwd: fixture.project, env: fixture.env });
  const exact = await service.search({ name: "interview_start" });
  assert.equal(exact.total, 1);
  assert.equal(exact.operations[0].name, "interview_start");
  assert.equal(exact.operations[0].inputSchema.required[0], "subject");
  const byDescription = await service.search({ query: "persona answer" });
  assert.deepEqual(byDescription.operations.map((operation) => operation.name), ["persona_record"]);
  const limited = await service.search({ query: "interview", limit: 2 });
  assert.equal(limited.returned, 2);
  assert.ok(limited.total > 2);
  assert.equal(limited.truncated, true);
  const missing = await service.search({ name: "not_real" });
  assert.deepEqual(missing.operations, []);
  await assert.rejects(service.search({ limit: 0 }), /limit must be an integer/);
  await assert.rejects(service.search({ query: 7 }), /query must be a string/);
  const logs = await fixture.logEntries();
  assert.equal(logs.filter((entry) => entry.kind === "schema").length, 1);
  assert.equal(logs[0].cwd, fixture.project);
  assert.equal(logs[0].env.STUB_HOME, "stub-home");
});

test("execute runs CLI operations through confined PsychoScript in project cwd", async (t) => {
  const fixture = await createFixture(t);
  const service = createInterviewService({ cwd: fixture.project, env: fixture.env });
  const authorized = [];
  const result = await service.execute({
    code: 'const started = await tools.interview_start({ subject: "brand" }); const echoed = await call("interview_echo", { value: 42 }); return { started, echoed };',
    authorize: async (operation) => {
      authorized.push(operation);
    },
  });
  assert.deepEqual(authorized, ["interview_start", "interview_echo"]);
  assert.equal(result.value.started.operation, "interview_start");
  assert.equal(result.value.started.cwd, fixture.project);
  assert.equal(result.value.started.home, "stub-home");
  assert.deepEqual(result.value.echoed.args, { value: 42 });
  assert.deepEqual(result.logs, []);
  assert.deepEqual(result.warnings, []);
  const confined = await service.execute({
    code: 'let blocked = false; try { await import("node:fs"); } catch (error) { blocked = true; } return [typeof process, typeof fetch, typeof setTimeout, typeof File, blocked];',
  });
  assert.deepEqual(confined.value, ["undefined", "undefined", "undefined", "undefined", true]);
  const calls = (await fixture.logEntries()).filter((entry) => entry.kind === "call");
  assert.deepEqual(
    calls.map((entry) => [entry.name, entry.cwd, entry.env.STUB_HOME]),
    [
      ["interview_start", fixture.project, "stub-home"],
      ["interview_echo", fixture.project, "stub-home"],
    ],
  );
});

test("execute reports unknown operations, invalid arguments, CLI failures, and permission denials", async (t) => {
  const fixture = await createFixture(t);
  const service = createInterviewService({ cwd: fixture.project, env: fixture.env });
  await assert.rejects(service.execute({ code: 'return await call("interview_missing", {});' }), /UnknownOperation/);
  const missingTool = await service.execute({ code: "return typeof tools.interview_missing;" });
  assert.equal(missingTool.value, "undefined");
  await assert.rejects(service.execute({ code: 'return await tools.interview_echo("bad");' }), /InvalidArguments/);
  await assert.rejects(service.execute({ code: "return await tools.interview_fail({});" }), (error) => {
    assert.match(error.message, /stub failure detail/);
    assert.match(error.message, /exit code 7/);
    return true;
  });
  const denied = new Error("permission denied for interview_echo");
  await assert.rejects(
    service.execute({
      code: 'try { await tools.interview_echo({ value: 1 }); } catch (error) { return "swallowed"; }',
      authorize: async (operation) => {
        if (operation === "interview_echo") throw denied;
      },
    }),
    (error) => error === denied,
  );
  const calls = (await fixture.logEntries()).filter((entry) => entry.kind === "call");
  assert.equal(calls.filter((entry) => entry.name === "interview_echo").length, 0);
  await assert.rejects(
    service.execute({
      code: 'try { await call("interview_echo", { value: 1 }); } catch (error) { return "swallowed"; }',
      authorize: async () => {
        throw denied;
      },
    }),
    (error) => error === denied,
  );
  const after = (await fixture.logEntries()).filter((entry) => entry.kind === "call");
  assert.equal(after.filter((entry) => entry.name === "interview_echo").length, 0);
});

test("bounds execution time, CLI calls, concurrency, and output", async (t) => {
  const fixture = await createFixture(t);
  const timeoutService = createInterviewService({
    cwd: fixture.project,
    env: fixture.env,
    limits: { executionTimeoutMs: 150, callTimeoutMs: 1000 },
  });
  await assert.rejects(timeoutService.execute({ code: "while(true){}" }), /TimeoutExceeded/);
  await assert.rejects(
    timeoutService.execute({ code: "return await tools.interview_slow({ ms: 2000 });" }),
    /TimeoutExceeded/,
  );
  const callTimeoutService = createInterviewService({
    cwd: fixture.project,
    env: fixture.env,
    limits: { executionTimeoutMs: 2000, callTimeoutMs: 100 },
  });
  await assert.rejects(
    callTimeoutService.execute({ code: "return await tools.interview_slow({ ms: 500 });" }),
    /timed out after 100ms/,
  );
  const limitService = createInterviewService({
    cwd: fixture.project,
    env: fixture.env,
    limits: { maxCalls: 2 },
  });
  await assert.rejects(
    limitService.execute({
      code: "await tools.interview_echo({ n: 1 }); await tools.interview_echo({ n: 2 }); await tools.interview_echo({ n: 3 });",
    }),
    /CallLimitExceeded/,
  );
  const outputService = createInterviewService({
    cwd: fixture.project,
    env: fixture.env,
    limits: { cliOutputBytes: 2048, callTimeoutMs: 2000 },
  });
  await assert.rejects(
    outputService.execute({ code: "return await tools.interview_noisy({ bytes: 20000 });" }),
    /output exceeded 2048 bytes/,
  );
  const concurrencyService = createInterviewService({
    cwd: fixture.project,
    env: fixture.env,
    limits: { maxConcurrent: 1 },
  });
  const concurrent = await concurrencyService.execute({
    code: "const values = await Promise.all([tools.interview_echo({ n: 1 }), tools.interview_echo({ n: 2 })]); return values.map((value) => value.args.n);",
  });
  assert.deepEqual(concurrent.value, [1, 2]);
});

test("validates schema, resolves the binary, and reports a missing CLI clearly", async (t) => {
  assert.equal(resolveInterviewBinary({}), "interview");
  assert.equal(resolveInterviewBinary({ CA_INTERVIEW_BIN: "/opt/interview" }), "/opt/interview");
  assert.equal(resolveInterviewBinary({ CA_INTERVIEW_BIN: "  " }), "interview");
  assert.throws(() => validateSchema([]), /JSON object/);
  assert.throws(
    () => validateSchema({ "bad name": { description: "Bad.", inputSchema: {} } }),
    /Invalid interview operation name/,
  );
  assert.throws(
    () => validateSchema({ interview_x: { description: "", inputSchema: {} } }),
    /non-empty description/,
  );
  assert.throws(() => validateSchema({ interview_x: { description: "Missing schema." } }), /inputSchema/);
  const fixture = await createFixture(t);
  const missingService = createInterviewService({
    cwd: fixture.project,
    env: { ...fixture.env, CA_INTERVIEW_BIN: join(fixture.root, "missing-interview") },
  });
  await assert.rejects(missingService.search({}), /Cannot start interview CLI/);
  const invalidFixture = await createFixture(t, {
    schema: { interview_bad: { description: "Bad entry." } },
  });
  const invalidService = createInterviewService({
    cwd: invalidFixture.project,
    env: invalidFixture.env,
  });
  await assert.rejects(invalidService.search({}), /requires a JSON Schema object inputSchema/);
});

test("plugin tools check permissions and execute discovered operations", async (t) => {
  const fixture = await createFixture(t);
  const previous = {
    bin: process.env.CA_INTERVIEW_BIN,
    log: process.env.STUB_LOG,
    home: process.env.CA_STUB_HOME,
  };
  process.env.CA_INTERVIEW_BIN = fixture.binary;
  process.env.STUB_LOG = fixture.log;
  process.env.CA_STUB_HOME = "plugin-home";
  t.after(() => {
    if (previous.bin === undefined) delete process.env.CA_INTERVIEW_BIN;
    else process.env.CA_INTERVIEW_BIN = previous.bin;
    if (previous.log === undefined) delete process.env.STUB_LOG;
    else process.env.STUB_LOG = previous.log;
    if (previous.home === undefined) delete process.env.CA_STUB_HOME;
    else process.env.CA_STUB_HOME = previous.home;
  });
  const harness = createPluginHarness(fixture, { denyAction: "interview_echo" });
  const cleanup = await setupInterviewPlugin(harness.ctx);
  const search = harness.added.find((tool) => tool.name === "search");
  const execute = harness.added.find((tool) => tool.name === "execute");
  const context = {
    sessionID: "ses_1",
    agent: "build",
    messageID: "msg_1",
    id: "call_1",
    signal: new AbortController().signal,
  };
  const searched = await search.execute({ query: "start" }, context);
  const parsedSearch = JSON.parse(searched.content);
  assert.deepEqual(parsedSearch.operations.map((operation) => operation.name), ["interview_start"]);
  assert.equal(harness.calls[0].action, "interview_search");
  assert.deepEqual(harness.calls[0].resources, ["*"]);
  assert.deepEqual(harness.calls[0].save, ["*"]);
  assert.equal(harness.calls[0].sessionID, "ses_1");
  assert.equal(harness.calls[0].agent, "build");
  assert.deepEqual(harness.calls[0].source, { type: "tool", messageID: "msg_1", id: "call_1" });
  const executed = await execute.execute(
    { code: 'return await tools.interview_start({ subject: "brand" });' },
    context,
  );
  const parsedExecute = JSON.parse(executed.content);
  assert.equal(parsedExecute.ok, true);
  assert.equal(parsedExecute.value.operation, "interview_start");
  assert.equal(parsedExecute.value.cwd, fixture.project);
  assert.equal(parsedExecute.value.home, "plugin-home");
  assert.deepEqual(
    harness.calls.map((call) => call.action),
    ["interview_search", "interview_execute", "interview_start"],
  );
  await assert.rejects(
    execute.execute(
      { code: 'try { await tools.interview_echo({}); } catch (error) { return "swallowed"; }' },
      context,
    ),
    /denied interview_echo/,
  );
  const calls = (await fixture.logEntries()).filter((entry) => entry.kind === "call");
  assert.equal(calls.filter((entry) => entry.name === "interview_echo").length, 0);
  await cleanup();
  assert.equal(harness.disposed(), 1);
});
