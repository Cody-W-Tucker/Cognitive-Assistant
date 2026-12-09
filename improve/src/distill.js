import { ATTACHED_MARKER, oneLine } from "./util.js";

const TOOL_INPUT_CHARS = 160;
const TOOL_OUTPUT_CHARS = 200;
const MESSAGE_CHARS = 6000;

function attachedSummary(attachment) {
  const chars = String(attachment ?? "").length;
  return `attached context (${chars} chars elided)`;
}

function splitAttachedContext(text) {
  const raw = String(text ?? "");
  const idx = raw.indexOf(ATTACHED_MARKER);
  if (idx === -1) return null;
  return {
    intent: raw.slice(0, idx).trim(),
    attachment: raw.slice(idx + ATTACHED_MARKER.length).trim(),
  };
}

function clampMessage(text) {
  const trimmed = String(text ?? "").trim();
  if (trimmed.length <= MESSAGE_CHARS) return trimmed;
  const head = trimmed.slice(0, MESSAGE_CHARS - 1200);
  const tail = trimmed.slice(-1000);
  return `${head}\n\n[... ${trimmed.length - MESSAGE_CHARS} chars elided ...]\n\n${tail}`;
}

function describeToolInput(input) {
  if (input === null || input === undefined) return "";
  if (typeof input === "string") return oneLine(input, TOOL_INPUT_CHARS);
  for (const key of ["command", "cmd", "file_path", "path", "pattern", "query", "url", "description"]) {
    if (typeof input[key] === "string" && input[key].trim()) {
      return oneLine(input[key], TOOL_INPUT_CHARS);
    }
  }
  try {
    return oneLine(JSON.stringify(input), TOOL_INPUT_CHARS);
  } catch (error) {
    if (error instanceof TypeError) return "[tool input omitted: not JSON-serializable]";
    throw error;
  }
}

const BOILERPLATE = [
  /^<system-reminder>/,
  /^<user_info>/,
  /^<recommended_plugins>/,
  /^<permissions instructions>/,
  /^<env>/,
  /^Caveat: The messages below were generated/,
];

function isBoilerplate(text) {
  const trimmed = String(text ?? "").trim();
  if (!trimmed) return true;
  return BOILERPLATE.some((re) => re.test(trimmed));
}

function messageLines(event) {
  if (event.role === "assistant" && !String(event.text ?? "").trim()) return [];
  const split = splitAttachedContext(event.text);
  const text = clampMessage(split ? split.intent : event.text);
  const lines = [];
  if (!isBoilerplate(text)) lines.push(`## ${event.role === "assistant" ? "agent" : "human"}`, text, "");
  if (split) lines.push(`- tool context: ${attachedSummary(split.attachment)}`);
  return lines;
}

function toolLine(event) {
  const input = describeToolInput(event.input);
  const result = event.result == null ? "" : oneLine(typeof event.result === "string" ? event.result : JSON.stringify(event.result), TOOL_OUTPUT_CHARS);
  return `- tool ${event.name || "unknown"}${input ? `: ${input}` : ""}${result ? ` => ${result}` : ""}`;
}

function eventLines(event) {
  if (!event || typeof event !== "object") return [];
  if (event.kind === "message") return messageLines(event);
  if (event.kind === "tool") return [toolLine(event)];
  return [];
}

export function distill(events, meta = {}) {
  const id = meta.id || "unknown";
  const lines = [`# session ${id} (${meta.harness || "unknown"})`];
  if (meta.cwd) lines.push(`cwd: ${meta.cwd}`);
  lines.push("");
  for (const event of events || []) lines.push(...eventLines(event));
  lines.push(`source: langfuse session ${id}`);
  const trace = lines.join("\n");
  if (trace.length <= 24000) return trace;
  const head = trace.slice(0, 16000);
  const tail = trace.slice(-7900);
  return `${head}\n\n[... ${trace.length - head.length - tail.length} chars elided ...]\n\n${tail}`;
}
