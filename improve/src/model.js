import fs from "node:fs";
import path from "node:path";

import { mockInvoke } from "./mock.js";
import { sha256 } from "./util.js";

const ROLES = {
  analysis: { timeoutSec: 180, maxTokens: 4000 },
  outcome: { timeoutSec: 180, maxTokens: 4000 },
  consolidate: { timeoutSec: 180, maxTokens: 4000 },
  synthesis: { timeoutSec: 300, maxTokens: 6000 },
  annotate: { timeoutSec: 300, maxTokens: 8000 },
};


export function modelConfig(role, env = process.env) {
  if (!ROLES[role]) throw new Error(`unknown model role: ${role}`);
  const baseUrl = String(env.CA_LLM_BASE_URL || "").replace(/\/+$/, "");
  const model = env[`CA_LLM_MODEL_${role.toUpperCase()}`] || env.CA_LLM_MODEL || "";
  if (!baseUrl) throw new Error("CA_LLM_BASE_URL is not set (OpenAI-compatible endpoint, e.g. http://host:8080/v1)");
  if (!model) throw new Error(`no model for role ${role}: set CA_LLM_MODEL or CA_LLM_MODEL_${role.toUpperCase()}`);
  return { baseUrl, model, apiKeyFile: env.CA_LLM_API_KEY_FILE || null };
}


export function assertModelConfigured(env = process.env) {
  try {
    for (const role of Object.keys(ROLES)) modelConfig(role, env);
  } catch (err) {
    throw new Error(`${err.message}. No traces were analyzed and no evidence was written.`);
  }
  if (env.CA_LLM_API_KEY_FILE) {
    try {
      fs.accessSync(env.CA_LLM_API_KEY_FILE, fs.constants.R_OK);
    } catch {
      throw new Error(`CA_LLM_API_KEY_FILE is not readable: ${env.CA_LLM_API_KEY_FILE}`);
    }
  }
}


export function resolveInvoke({ invoke = null, analyzer = "model", stateDir, role }) {
  if (invoke) return { invoke, model: "custom" };
  if (analyzer === "mock") return { invoke: mockInvoke, model: "mock" };
  assertModelConfigured();
  return { invoke: modelInvoke(stateDir), model: modelConfig(role).model };
}


export function buildChatRequest({ role, model, prompt }) {
  return {
    model,
    messages: [{ role: "user", content: String(prompt) }],
    temperature: 0,
    seed: 0,
    max_tokens: ROLES[role].maxTokens,
    response_format: { type: "json_object" },
    stream: false,
  };
}


function jsonForms(raw) {
  const candidate = raw.trim();
  const forms = [candidate];
  const first = candidate.indexOf("{");
  const last = candidate.lastIndexOf("}");
  if (first !== -1 && last > first) forms.push(candidate.slice(first, last + 1));
  return forms;
}

function parseObjectForms(forms) {
  for (const form of forms) {
    try {
      const parsed = JSON.parse(form);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) return parsed;
    } catch (err) {
      if (!(err instanceof SyntaxError)) throw err;
    }
  }
  return null;
}

export function extractFinalJson(text) {
  if (typeof text !== "string") return null;
  const body = (text.charCodeAt(0) === 0xfeff ? text.slice(1) : text).trim();
  if (!body) return null;
  const fenced = /```(?:json)?\s*([\s\S]*?)```/i.exec(body);
  const rawCandidates = fenced ? [fenced[1], body] : [body];
  return parseObjectForms(rawCandidates.flatMap(jsonForms));
}

function parseStageReply(role, text) {
  if (role !== "synthesis") return extractFinalJson(text);
  const parsed = JSON.parse(text);
  return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : null;
}

function retryDelays() {
  return String(process.env.CA_LLM_RETRY_DELAYS_MS ?? "5000,20000")
    .split(",")
    .filter((part) => part.trim())
    .map(Number)
    .filter((ms) => Number.isFinite(ms) && ms >= 0);
}

async function pauseBeforeRetry(delays, attempt, deadline) {
  const delay = delays[attempt];
  if (delay === undefined || Date.now() + delay >= deadline) return false;
  await new Promise((resolve) => setTimeout(resolve, delay));
  return true;
}

async function postWithRetry(url, init, deadline) {
  const delays = retryDelays();
  let lastError = null;
  for (let attempt = 0; attempt <= delays.length; attempt += 1) {
    const remaining = deadline - Date.now();
    if (remaining <= 0) break;
    try {
      const response = await fetch(url, { ...init, signal: AbortSignal.timeout(remaining) });
      const text = await response.text();
      const retryable = response.status === 429 || response.status >= 500;
      if (!retryable || attempt === delays.length) return { status: response.status, text };
      lastError = new Error(`HTTP ${response.status}`);
    } catch (err) {
      lastError = err;
      if (err?.name === "TimeoutError") break;
    }
    if (!(await pauseBeforeRetry(delays, attempt, deadline))) break;
  }
  throw new Error(`model endpoint unreachable: ${lastError?.cause?.code || lastError?.message || "deadline exceeded"}`);
}

function cacheRead(cacheFile, role, validate) {
  if (!cacheFile) return null;
  let cached;
  try {
    cached = parseStageReply(role, fs.readFileSync(cacheFile, "utf8"));
  } catch (err) {
    if (err.code !== "ENOENT" && !(err instanceof SyntaxError)) throw err;
  }
  return cached && (!validate || validate(cached)) ? cached : null;
}

function cacheWrite(cacheDir, cacheFile, content) {
  try {
    fs.mkdirSync(cacheDir, { recursive: true, mode: 0o700 });
    fs.writeFileSync(cacheFile, content, { encoding: "utf8", mode: 0o600 });
  } catch (err) {
    if (!["EACCES", "EROFS", "ENOSPC"].includes(err.code)) throw err;
  }
}

function extractContent(text) {
  return JSON.parse(text)?.choices?.[0]?.message?.content;
}

async function requestStage(role, config, body, cacheDir, cacheFile, validate) {
  const headers = { "content-type": "application/json" };
  if (config.apiKeyFile) headers.authorization = `Bearer ${fs.readFileSync(config.apiKeyFile, "utf8").trim()}`;
  const { status, text } = await postWithRetry(
    `${config.baseUrl}/chat/completions`,
    { method: "POST", headers, body: JSON.stringify(body) },
    Date.now() + ROLES[role].timeoutSec * 1000,
  );
  if (status < 200 || status >= 300) throw new Error(`model endpoint returned HTTP ${status}`);
  let content;
  try {
    content = extractContent(text);
  } catch (err) {
    if (err instanceof SyntaxError) throw new Error("model endpoint returned invalid JSON");
    throw err;
  }
  if (typeof content !== "string" || !content.trim()) throw new Error("model endpoint returned no message content");
  let parsed;
  try {
    parsed = parseStageReply(role, content);
  } catch (err) {
    if (err instanceof SyntaxError) throw new Error(`${role} model returned unparseable output`);
    throw err;
  }
  if (!parsed) throw new Error(`${role} model returned unparseable output`);
  if (cacheFile && (!validate || validate(parsed))) cacheWrite(cacheDir, cacheFile, content);
  return parsed;
}

export async function invokeStage(role, prompt, { cacheDir = null, validate = null } = {}) {
  const config = modelConfig(role);
  const body = buildChatRequest({ role, model: config.model, prompt });
  const key = sha256(JSON.stringify({ url: config.baseUrl, body }));
  const cacheFile = cacheDir ? path.join(cacheDir, `${key}.txt`) : null;
  const cached = cacheRead(cacheFile, role, validate);
  if (cached) return cached;
  return requestStage(role, config, body, cacheDir, cacheFile, validate);
}


export function modelInvoke(stateDir) {
  const cacheDir = path.join(stateDir, "model-cache");
  return (role, prompt, context = {}) => invokeStage(role, prompt, { cacheDir, validate: context.validate });
}
