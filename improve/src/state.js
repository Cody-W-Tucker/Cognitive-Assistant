import fs from "node:fs";
import path from "node:path";

import { sha256 } from "./util.js";

export function initStateDir(stateDir) {
  fs.mkdirSync(path.join(stateDir, "evidence"), { recursive: true });
  fs.mkdirSync(path.join(stateDir, "prompts"), { recursive: true });
}

export function writeJson(file, value) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, `${JSON.stringify(value, null, 2)}\n`, "utf8");
}


export function readJson(file) {
  let missing = false;
  let parsed;
  try {
    parsed = JSON.parse(fs.readFileSync(file, "utf8"));
  } catch (err) {
    if (err instanceof SyntaxError) {
      throw new Error(`stored state JSON is corrupt (${path.basename(file)}); restore or remove this file`);
    }
    if (err.code === "ENOENT") missing = true;
    else throw err;
  }
  if (missing) return null;
  return parsed;
}


export function timestampId(prefix, now = new Date()) {
  return `${prefix}-${now.toISOString().replace(/[-:.TZ]/g, "").slice(0, 14)}`;
}

export function shortHash(text) {
  return sha256(String(text)).slice(0, 12);
}

export function slugify(text) {
  return String(text || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "untitled";
}


function safeName(text) {
  return String(text || "unknown").replace(/[^a-zA-Z0-9._-]+/g, "_").slice(0, 80) || "unknown";
}


export function evidenceFile(stateDir, transcriptId, harness = null) {
  const name = harness == null
    ? String(transcriptId).replace(/[/\\]/g, "_")
    : `${encodeURIComponent(String(harness))}:${encodeURIComponent(String(transcriptId))}`;
  return path.join(stateDir, "evidence", `${name}.json`);
}


export function readSessionEvidence(stateDir, harness, transcriptId) {
  const qualified = readJson(evidenceFile(stateDir, transcriptId, harness));
  if (qualified?.status === "ok") return qualified;
  const legacy = readJson(evidenceFile(stateDir, transcriptId));
  if (legacy?.status === "ok" && String(legacy.harness) === String(harness) && String(legacy.transcriptId) === String(transcriptId)) return legacy;
  return qualified;
}


export function normalizeQuote(text) {
  return String(text ?? "").toLowerCase().replace(/\s+/g, " ").trim().slice(0, 300);
}


export function writeProposal(stateDir, proposal) {
  const file = path.join(stateDir, "proposal.json");
  const previous = readJson(file);
  if (previous && !previous.appliedAt && previous.id && previous.id !== proposal.id) {
    writeJson(path.join(stateDir, "proposals", `${safeName(previous.id)}.json`), previous);
  }
  writeJson(file, proposal);
}


export function persistPrompt(stateDir, { runId, name, prompt, meta = {} }) {
  const dir = path.join(stateDir, "prompts");
  fs.mkdirSync(dir, { recursive: true });
  const base = `${safeName(runId)}__${safeName(name)}`;
  const promptFile = path.join(dir, `${base}.md`);
  fs.writeFileSync(promptFile, prompt, { encoding: "utf8", mode: 0o600 });
  const sidecar = { version: 1, runId: String(runId), name: String(name), ...meta, promptFile: `${base}.md`, createdAt: new Date().toISOString() };
  fs.writeFileSync(path.join(dir, `${base}.json`), `${JSON.stringify(sidecar, null, 2)}\n`, { encoding: "utf8", mode: 0o600 });
  return promptFile;
}


export function ask(invoke, role, prompt, context, { stateDir, runId, name = role, meta = { stage: role } }) {
  persistPrompt(stateDir, { runId, name, prompt, meta });
  return invoke(role, prompt, context);
}


export function checkpointKey(transcript) {
  return `${String(transcript.harness)}:${String(transcript.id)}`;
}


export function readSessionCheckpoint(stateDir) {
  const cursor = readJson(path.join(stateDir, "cursor.json"));
  return cursor?.version === 2 && cursor.processed && typeof cursor.processed === "object" ? cursor.processed : {};
}


export function readEvidenceRecords(stateDir) {
  const dir = path.join(stateDir, "evidence");
  if (!fs.existsSync(dir)) return [];
  const records = fs
    .readdirSync(dir)
    .filter((name) => name.endsWith(".json"))
    .sort()
    .map((name) => readJson(path.join(dir, name)))
    .filter((record) => record?.status === "ok");
  const unique = new Map();
  for (const record of records) {
    const key = checkpointKey({ harness: record.harness, id: record.transcriptId });
    const qualified = readJson(evidenceFile(stateDir, record.transcriptId, record.harness));
    unique.set(key, qualified?.status === "ok" ? qualified : record);
  }
  return [...unique.values()];
}


export function readRejections(stateDir) {
  const file = path.join(stateDir, "rejections.jsonl");
  if (!fs.existsSync(file)) return [];
  const out = [];
  for (const line of fs.readFileSync(file, "utf8").split("\n")) {
    if (!line.trim()) continue;
    try {
      out.push(JSON.parse(line));
    } catch (err) {
      if (err instanceof SyntaxError) continue;
      throw err;
    }
  }
  return out;
}

export function assertMinGapEvidence(value, label = "minGapEvidence") {
  const n = Number(value);
  if (!Number.isInteger(n) || n < 2) {
    throw new Error(`${label} must be an integer >= 2 (got ${JSON.stringify(value)})`);
  }
  return n;
}
