import fs from "node:fs";
import path from "node:path";
import { execFile, execFileSync } from "node:child_process";
import { promisify } from "node:util";

import { discoverTranscripts, readTranscript } from "./harnesses.js";
import { ATTACHED_MARKER, DAY_MS, time } from "./util.js";

const execFileAsync = promisify(execFile);
const MESSAGE_LIMIT = 2000;
const MAX_SESSIONS = 8;
const MAX_TOUCHED = 60;
const MAX_REPOS = 4;
const MAX_COMMITS = 30;
const SOURCES = new Set(["desktop", "tui", "cli"]);


function message(text) {
  if (typeof text !== "string") return "";
  return text.split(ATTACHED_MARKER, 1)[0].trim().slice(0, MESSAGE_LIMIT);
}

function samePath(a, b) {
  return typeof a === "string" && typeof b === "string" && path.isAbsolute(a) && path.isAbsolute(b) && path.resolve(a) === path.resolve(b);
}

function subprocessUnavailable(error) {
  return Number.isInteger(error.code) || Number.isInteger(error.status) || typeof error.signal === "string"
    || ["ENOENT", "ENOTDIR", "ETIMEDOUT", "ERR_CHILD_PROCESS_STDIO_MAXBUFFER"].includes(error.code);
}

function repoRoot(row) {
  for (const dir of [row.gitRepoRoot, row.cwd]) {
    if (typeof dir !== "string" || !path.isAbsolute(dir)) continue;
    try {
      return execFileSync("git", ["-C", dir, "rev-parse", "--show-toplevel"], { encoding: "utf8", timeout: 3000, stdio: ["ignore", "pipe", "ignore"] }).trim();
    } catch (err) {
      if (!subprocessUnavailable(err)) throw err;
    }
  }
  return null;
}


function addTouchedPaths(value, seen) {
  for (const [found] of value.matchAll(/(?<![\w.~/-])\/[\w.@+-]+(?:\/[\w.@+-]+)+/g)) {
    if (seen.size < MAX_TOUCHED && found.length <= 300) seen.add(found);
  }
}

function visitTouchedValue(value, seen, depth) {
  if (seen.size >= MAX_TOUCHED || depth > 4) return;
  if (typeof value === "string") return addTouchedPaths(value, seen);
  if (value && typeof value === "object") {
    for (const item of Object.values(value)) visitTouchedValue(item, seen, depth + 1);
  }
}

export function touchedPaths(events) {
  const seen = new Set();
  for (const event of events || []) if (event?.kind === "tool") visitTouchedValue(event.input, seen, 0);
  return [...seen];
}


function reposOf(session, touched) {
  const roots = [];
  const tried = new Set();
  const add = (dir) => {
    if (roots.length >= MAX_REPOS || typeof dir !== "string" || !path.isAbsolute(dir) || tried.has(dir)) return;
    tried.add(dir);
    const root = repoRoot({ cwd: dir });
    if (root && !roots.includes(root)) roots.push(root);
  };
  add(repoRoot(session));
  for (const item of Array.isArray(touched) ? touched : []) {
    if (typeof item !== "string") continue;

    add(fs.statSync(item, { throwIfNoEntry: false })?.isDirectory() ? item : path.dirname(item));
  }
  return roots;
}

function noteDate(row) {

  const explicit = typeof row.date === "string" ? row.date : "";
  const filename = typeof row.file === "string" ? row.file.split("/").pop() : "";
  const value = explicit || (/^(\d{4}-\d{2}-\d{2})(?:\b|_)/.exec(filename)?.[1] ?? "");
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
  const start = Date.parse(`${value}T00:00:00.000Z`);
  return Number.isFinite(start) && new Date(start).toISOString().slice(0, 10) === value ? start : null;
}

function followupCandidate(candidate, session, window) {
  if (candidate.harness === session.harness && candidate.id === (session.transcriptId ?? session.id)) return null;
  if (candidate.harness === "hermes" && !SOURCES.has(candidate.source)) return null;
  if (candidate.harness !== "hermes" && !sameRepository(candidate, window)) return null;
  const began = time(candidate.startedAtMs);
  const ended = time(candidate.mtimeMs);
  if (!Number.isFinite(began) || !Number.isFinite(ended) || began < window.start || began > window.end || ended < began || ended > window.end) return null;
  return { candidate, began };
}

function sameRepository(candidate, window) {
  if (!window.located) return false;
  return window.root ? samePath(window.root, repoRoot(candidate)) : samePath(window.cwd, candidate.cwd);
}

async function sessionSummary(candidate, began, client) {
  const { events, self } = await readTranscript(candidate, { client });
  if (self) return null;
  const users = events.filter((e) => e.kind === "message" && e.role === "user" && message(e.text));
  const assistants = events.filter((e) => e.kind === "message" && e.role === "assistant" && message(e.text));
  if (!users.length && !assistants.length) return null;
  return { ref: `session:${candidate.id}`, harness: candidate.harness, date: new Date(began).toISOString(), firstUser: message(users[0]?.text), lastAssistant: message(assistants.at(-1)?.text) };
}

async function collectLaterSessions(pool, session, window, client) {
  const later = pool.map((candidate) => followupCandidate(candidate, session, window)).filter(Boolean).sort((a, b) => a.began - b.began);
  const sessions = [];
  for (const { candidate, began } of later) {
    if (sessions.length >= MAX_SESSIONS) break;
    let summary;
    try {
      summary = await sessionSummary(candidate, began, client);
    } catch (err) {
      if (!(err instanceof Error && err.message.includes("not found in Langfuse"))) throw err;
      continue;
    }
    if (summary) sessions.push(summary);
  }
  return sessions;
}

async function collectCommits(session, touched, start, end) {
  const commits = [];
  for (const repo of reposOf(session, touched)) {
    try {
      const { stdout } = await execFileAsync("git", ["-C", repo, "log", `--since-as-filter=${new Date(start).toISOString()}`, "--format=%H%x00%cI%x00%s%x00"], { maxBuffer: 4 * 1024 * 1024, timeout: 30000 });
      const fields = stdout.split("\0");
      for (let i = 0; i + 2 < fields.length; i += 3) {
        const hash = fields[i].trim();
        const date = fields[i + 1];
        const at = time(date);
        if (/^[a-f0-9]{40,64}$/.test(hash) && at >= start && at <= end) commits.push({ ref: `commit:${hash}`, repo: path.basename(repo), date, subject: message(fields[i + 2]).slice(0, 300) });
      }
    } catch (err) {
      if (!subprocessUnavailable(err)) throw err;
    }
  }
  return commits.sort((a, b) => time(a.date) - time(b.date)).slice(0, MAX_COMMITS);
}

async function collectJournal(firstUserMessage, start, end) {
  const query = message(firstUserMessage).replace(/\s+/g, " ").slice(0, 500);
  if (!query) return [];
  let rows;
  try {
    const { stdout } = await execFileAsync("qmd", ["search", "-c", "Journal", "--format", "json", "-n", "50", "--", query], { maxBuffer: 4 * 1024 * 1024, timeout: 30000 });
    rows = JSON.parse(stdout);
  } catch (err) {
    if (!(err instanceof SyntaxError) && !subprocessUnavailable(err)) throw err;
  }
  if (!Array.isArray(rows)) return [];
  return rows.flatMap((row) => {
    if (!row || typeof row !== "object" || Array.isArray(row)) return [];
    const date = noteDate(row);
    const id = typeof row.docid === "string" ? row.docid.replace(/^#/, "") : "";
    if (date === null || date < start || date + DAY_MS - 1 > end || !/^[a-zA-Z0-9_-]+$/.test(id) || !String(row.file ?? "").startsWith("qmd://Journal/")) return [];
    return [{ ref: `note:${id}`, date: new Date(date).toISOString().slice(0, 10), text: message(row.snippet) }];
  });
}

export async function collectFollowup({ session, firstUserMessage = "", matureDays = 3, client = null, stateDir = null, candidates = null, touched = [] } = {}) {
  const start = time(session?.endedAt);
  if (!Number.isFinite(start)) throw new Error("followup: session endedAt is required");
  if (typeof matureDays !== "number" || !Number.isFinite(matureDays) || matureDays < 0) throw new Error("followup: matureDays must be non-negative");
  const end = start + matureDays * DAY_MS;
  if (!Number.isFinite(end) || end > 8640000000000000) throw new Error("followup: invalid window");
  const root = repoRoot(session);
  const cwd = session.cwd;
  const located = (typeof root === "string" && path.isAbsolute(root)) || (typeof cwd === "string" && path.isAbsolute(cwd));
  const pool = (typeof candidates === "function" ? await candidates() : candidates)
    ?? (await discoverTranscripts({ client, stateDir, since: "all", ignoreCheckpoint: true })).transcripts;
  const window = { start, end, root, cwd, located };
  const sessions = await collectLaterSessions(pool, session, window, client);
  const commits = await collectCommits(session, touched, start, end);
  const journal = await collectJournal(firstUserMessage, start, end);
  return { sessions, commits, journal };
}
