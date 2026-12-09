import path from "node:path";

import { headHasSelfSentinel } from "./sentinel.js";
import { checkpointKey, readSessionCheckpoint } from "./state.js";
import { sha256 } from "./util.js";


export const ROOT_NAMES = { hermes: "Hermes turn", claude: "Conversational Turn", opencode: "opencode.turn" };

export const SUPPORTED_HARNESSES = Object.keys(ROOT_NAMES);


const EXCLUDED_HARNESSES = {
  pi: "Pi sessions are machine/automation work and must not be analyzed.",
  codex: "Codex is not traced to Langfuse.",
  grok: "Grok is not traced to Langfuse.",
  cursor: "Cursor is not traced to Langfuse.",
  "cursor-ide": "Cursor IDE is not traced to Langfuse.",
};


const EVALUATOR_ENVIRONMENT = "langfuse-llm-as-a-judge";

export function cutoffMs(since, now = Date.now()) {
  if (!since || since === "all") return 0;
  const match = /^(\d+)([hdw])$/.exec(String(since).trim());
  if (!match) throw new Error(`--since: expected like 30d, 12h, 2w, or all (got "${since}")`);
  return now - Number(match[1]) * { h: 3600_000, d: 86400_000, w: 7 * 86400_000 }[match[2]];
}

function isUnder(child, parent) {
  if (!child || !parent) return false;
  const rel = path.relative(path.resolve(parent), path.resolve(child));
  return rel === "" || (!rel.startsWith("..") && !path.isAbsolute(rel));
}

const ms = (value) => {
  const parsed = Date.parse(value);
  return Number.isFinite(parsed) ? parsed : null;
};


function harnessOf(observation) {
  if (!observation?.sessionId || observation.environment === EVALUATOR_ENVIRONMENT) return null;
  const harness = SUPPORTED_HARNESSES.find((h) => ROOT_NAMES[h] === observation.name) ?? null;

  if (harness === "claude" && observation.metadata?.source !== "claude-code") return null;
  return harness;
}

function byStart(a, b) {
  return (ms(a.startTime) ?? 0) - (ms(b.startTime) ?? 0) || String(a.id).localeCompare(String(b.id));
}


function rootsRevision(harness, id, roots) {
  if (!roots.length) return null;
  const entries = [...roots].sort(byStart).map((root) => [root.id, root.endTime ?? null]);
  return { version: 3, source: "langfuse", harness, id, sha256: sha256(JSON.stringify(entries)) };
}


export function isLangfuseRevision(revision) {
  return revision?.source === "langfuse" && revision.version === 3;
}


function sessionFromRoots(harness, id, roots) {
  const sorted = [...roots].sort(byStart);
  const starts = sorted.map((root) => ms(root.startTime)).filter((v) => v !== null);
  const ends = sorted.map((root) => ms(root.endTime) ?? ms(root.startTime)).filter((v) => v !== null);
  const metas = sorted.map((root) => root.metadata || {});
  const cwdMeta = metas.find((meta) => typeof meta.cwd === "string" && path.isAbsolute(meta.cwd));
  const platformMeta = metas.find((meta) => typeof meta.platform === "string");
  const cwd = harness === "claude" ? cwdMeta?.cwd ?? null : null;
  return {
    harness,
    id,
    cwd,
    startedAtMs: starts.length ? Math.min(...starts) : null,

    mtimeMs: ends.length ? Math.max(...ends) : null,
    source: harness === "hermes" ? platformMeta?.platform ?? null : null,
    revision: rootsRevision(harness, id, sorted),
  };
}

const parse = (value) => {
  if (typeof value !== "string") return value;
  try { return JSON.parse(value); } catch { return value; }
};


function textOf(value, depth = 0) {
  if (depth > 4 || value === null || value === undefined) return "";
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value.map((part) => textOf(part, depth + 1)).filter(Boolean).join("\n");
  if (typeof value === "object") {
    if (typeof value.text === "string") return value.text;
    if ("content" in value) return textOf(value.content, depth + 1);
  }
  return "";
}


function roleText(io, role) {
  const value = parse(io);
  if (typeof value === "string") return value;
  const messages = Array.isArray(value) && value.some((m) => m && typeof m === "object" && "role" in m) ? value : [value];
  return messages.filter((m) => !(m && typeof m === "object" && "role" in m) || m.role === role).map((m) => textOf(m)).filter(Boolean).join("\n");
}

function toolResult(output) {
  const value = parse(output);
  if (value === null || value === undefined) return undefined;
  if (typeof value === "string") return value;
  for (const key of ["content", "output", "result", "error"]) if (typeof value[key] === "string") return value[key];
  return JSON.stringify(value);
}


export function observationsToEvents(harness, observations) {
  const roots = [...observations].filter((o) => o.isRootObservation && harnessOf(o) === harness).sort(byStart);
  const turnOf = new Map(roots.map((root, index) => [root.id, index]));
  const seqOf = (o) => {
    if (o.isRootObservation) return turnOf.get(o.id) ?? 0;
    if (o.parentObservationId !== undefined && turnOf.has(o.parentObservationId)) return turnOf.get(o.parentObservationId);
    return roots.length;
  };
  const timed = [];
  for (const observation of [...observations].sort(byStart)) {
    timed.push(...observationEvents(observation, harness, seqOf(observation)));
  }
  return timed.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]).map(([, , , event]) => event);
}

function observationEvents(observation, harness, seq) {
  const start = ms(observation.startTime) ?? 0;
  if (observation.isRootObservation && harnessOf(observation) === harness) {
    const events = [];
    const user = roleText(observation.input, "user").trim();
    const assistant = roleText(observation.output, "assistant").trim();
    if (user) events.push([start, seq, 0, { kind: "message", role: "user", text: user }]);
    if (assistant) events.push([ms(observation.endTime) ?? start, seq, 2, { kind: "message", role: "assistant", text: assistant }]);
    return events;
  }
  if (observation.type !== "TOOL") return [];
  const result = toolResult(observation.output);
  return [[start, seq, 1, {
    kind: "tool",
    name: String(observation.name || "tool").replace(/^Tool:\s*/, ""),
    input: parse(observation.input),
    ...(result !== undefined ? { result } : {}),
  }]];
}


export async function readTranscript(transcript, { client }) {
  const observations = (await client.observations({ sessionId: transcript.id, fields: "core,basic,io,metadata" })).sort(byStart);
  const roots = observations.filter((o) => o.isRootObservation && harnessOf(o) === transcript.harness);
  if (!roots.length) throw new Error(`session ${transcript.harness}:${transcript.id} not found in Langfuse`);
  const firstInput = roots[0].input;
  return {
    events: observationsToEvents(transcript.harness, observations),
    revision: rootsRevision(transcript.harness, transcript.id, roots),
    self: headHasSelfSentinel(roleText(firstInput, "user").trimStart()) || (typeof firstInput === "string" && headHasSelfSentinel(firstInput)),
  };
}


export async function transcriptRevision(transcript, { client }) {
  const roots = (await client.observations({ sessionId: transcript.id, isRootObservation: true, fields: "core,basic,metadata" }))
    .filter((o) => harnessOf(o) === transcript.harness);
  return rootsRevision(transcript.harness, transcript.id, roots);
}


function validateHarnessSelection(selected, idleHours) {
  if (!Number.isFinite(idleHours) || idleHours < 0) throw new Error("idleHours must be a non-negative number");
  for (const harness of selected) {
    if (EXCLUDED_HARNESSES[harness]) throw new Error(`harness "${harness}" is excluded: ${EXCLUDED_HARNESSES[harness]}`);
    if (!ROOT_NAMES[harness]) throw new Error(`unknown harness "${harness}" (supported: ${SUPPORTED_HARNESSES.join(", ")})`);
  }
}

function groupRoots(harness, roots) {
  const sessions = new Map();
  for (const root of roots) {
    if (harnessOf(root) !== harness) continue;
    if (!sessions.has(root.sessionId)) sessions.set(root.sessionId, []);
    sessions.get(root.sessionId).push(root);
  }
  return sessions;
}

async function sessionForGroup(harness, id, group, context, stats) {
  const { client, cutoff, now, idleHours, stateDir, processed, includeCheckpointed } = context;
  stats.scanned += 1;
  if (cutoff) {
    const windowed = sessionFromRoots(harness, id, group);
    if (windowed.mtimeMs !== null && now - windowed.mtimeMs <= idleHours * 3600_000) {
      stats.open += 1;
      return null;
    }
  }
  let roots = group;
  if (cutoff) {
    roots = (await client.observations({ sessionId: id, isRootObservation: true, fields: "core,basic,metadata" }))
      .filter((o) => harnessOf(o) === harness);
    if (!roots.length) return null;
  }
  const session = sessionFromRoots(harness, id, roots);
  if (isUnder(session.cwd, stateDir)) {
    stats.self += 1;
    return null;
  }
  if (session.mtimeMs === null || now - session.mtimeMs <= idleHours * 3600_000) {
    stats.open += 1;
    return null;
  }
  const prior = processed[checkpointKey(session)];
  if (prior !== undefined && (prior === null || prior === session.mtimeMs) && !includeCheckpointed?.(session)) return null;
  stats.matched += 1;
  return session;
}

async function discoverHarness(harness, context) {
  const { client, cutoff } = context;
  const stats = { scanned: 0, matched: 0, self: 0, open: 0 };
  const roots = await client.observations({
    isRootObservation: true,
    name: ROOT_NAMES[harness],
    fields: "core,basic,metadata",
    ...(cutoff ? { fromStartTime: new Date(cutoff).toISOString() } : {}),
  });
  const sessions = groupRoots(harness, roots);
  const transcripts = [];
  for (const [id, group] of sessions) {
    const session = await sessionForGroup(harness, id, group, context, stats);
    if (session) transcripts.push(session);
  }
  return { stats, transcripts };
}

export async function discoverTranscripts({ client, stateDir = null, since = "30d", harnesses = null, idleHours = 12, now = Date.now(), includeCheckpointed = null, ignoreCheckpoint = false }) {
  const selected = harnesses || SUPPORTED_HARNESSES;
  validateHarnessSelection(selected, idleHours);
  const cutoff = cutoffMs(since, now);
  const processed = stateDir && !ignoreCheckpoint ? readSessionCheckpoint(stateDir) : {};
  const context = { client, cutoff, now, idleHours, stateDir, processed, includeCheckpointed };
  const transcripts = [];
  const perHarness = {};
  for (const harness of selected) {
    const discovered = await discoverHarness(harness, context);
    perHarness[harness] = discovered.stats;
    transcripts.push(...discovered.transcripts);
  }
  transcripts.sort((a, b) => String(a.id).localeCompare(String(b.id)));
  return { transcripts, perHarness };
}
