#!/usr/bin/env node
import { readFileSync } from "node:fs";
import { createInterface } from "node:readline";
import { createWorkflow } from "./host.mjs";

const kind = process.argv[2] ?? "plan";
const readsInput = ["propose", "reply", "retry"].includes(kind);
const commands = ["plan", "propose", "reply", "retry", "restart"];

function request(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) throw Error("Expected a JSON object.");
  if (!commands.includes(value.kind)) throw Error(`Expected one of: ${commands.join(", ")}.`);
  return value;
}

async function serve(workflow) {
  const lines = createInterface({ input: process.stdin, crlfDelay: Infinity });
  for await (const line of lines) {
    try {
      console.log(JSON.stringify({ ok: true, event: await workflow.execute(request(JSON.parse(line))) }));
    } catch (error) {
      console.log(JSON.stringify({ ok: false, error: error.message }));
    }
  }
}

try {
  if (![...commands, "serve"].includes(kind) || process.argv.length > 3) {
    throw Error("Usage: ca-workflow [plan|propose|reply|retry|restart|serve]. Propose, reply and retry read JSON from stdin.");
  }
  const data = readsInput ? JSON.parse(readFileSync(0, "utf8")) : {};
  if (!data || typeof data !== "object" || Array.isArray(data)) throw Error("Expected a JSON object.");
  const workflow = createWorkflow();
  try {
    if (kind === "serve") await serve(workflow);
    else console.log(JSON.stringify(await workflow.execute({ ...data, kind })));
  } finally {
    await workflow.close();
  }
} catch (error) {
  console.error(`workflow: ${error.message}`);
  process.exitCode = 1;
}
