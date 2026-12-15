import { spawn } from "node:child_process";
import { readFile } from "node:fs/promises";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";
import { Host, Runtime } from "psychoscript";

const source = await readFile(new URL("./driver.js", import.meta.url), "utf8");
const persona = fileURLToPath(new URL("../", import.meta.url));
const checkout = fileURLToPath(new URL("../../", import.meta.url));
const methods = {
  status: "status",
  perform: "action",
  currentOffer: "pending",
  offer: "offer",
  reply: "reply",
  reserve: "reserve",
  release: "release",
  finish: "finish",
  restart: "restart",
};

export function createWorkflow({ python = "python3", env = process.env } = {}) {
  const core = env.CA_WORKFLOW_CORE ?? persona;
  const repo = env.CA_REPO ?? (env.CA_WORKFLOW_CORE ? process.cwd() : checkout);
  const child = spawn(python, ["-m", "core", "workflow-tools"], {
    cwd: core,
    env: { ...env, CA_REPO: repo, PYTHONDONTWRITEBYTECODE: "1" },
    stdio: ["pipe", "pipe", "inherit"],
  });
  const closed = new Promise(resolve => child.once("close", resolve));
  let failure;
  child.on("error", error => { failure = error; });
  child.stdin.on("error", error => { failure ??= error; });
  const lines = createInterface({ input: child.stdout })[Symbol.asyncIterator]();
  let command;
  let busy = false;

  async function call(method, args = {}) {
    if (failure) throw failure;
    const request = JSON.stringify({ method, args }) + "\n";
    await new Promise((resolve, reject) => {
      child.stdin.write(request, error => error ? reject(error) : resolve());
    });
    const { value, done } = await lines.next();
    if (done) throw failure ?? Error("Cognitive-Assistant's Python worker stopped.");
    const response = JSON.parse(value);
    if (!response.ok) throw Error(response.error);
    return response.value;
  }

  const globals = Object.fromEntries(Object.entries(methods).map(([name, method]) => [
    name, Host.fn(([args]) => call(method, args), { type: "async" }),
  ]));
  const runtime = Runtime.make({
    limits: { timeoutMs: 30_000 },
    globals: () => ({ ...globals, input: Host.fn(() => command) }),
  });
  return {
    async execute(input) {
      if (busy) throw Error("A workflow action is already running.");
      busy = true;
      command = input;
      try {
        const result = await runtime.execute(source);
        if (!result.ok) throw Error(result.error.message);
        return result.value;
      } finally {
        busy = false;
        command = undefined;
      }
    },
    async close() {
      child.stdin.end();
      await closed;
    },
  };
}
