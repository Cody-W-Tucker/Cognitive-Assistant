import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { homedir } from "node:os";
import { dirname, isAbsolute, join } from "node:path";

const hash = value => createHash("sha256").update(value).digest("base64");
const valid = entry => Number.isSafeInteger(entry?.version) && entry.version > 0;
const inputKey = "langfuse.observation.input";
const skillTools = new Set(["skill", "Skill", "loadSkill", "skill_read", "Read", "readFile"]);
const revisionPath = new URL("./CA_REVISION", import.meta.url);
const revision = !existsSync(revisionPath) ? null : (() => {
  const value = readFileSync(revisionPath, "utf8").trim();
  return value && value !== "unknown" && !/\s/.test(value) ? value : null;
})();
const revisionKey = "cognitiveAssistantRevision";
const release = revision ? `cognitive-assistant-langfuse-opencode@${revision}` : null;

async function installed(skill, entry) {
  if (!valid(entry) || !isAbsolute(skill.path) || !entry.files?.["SKILL.md"]) return false;
  try {
    for (const [file, digest] of Object.entries(entry.files)) {
      if (isAbsolute(file) || file.split("/").includes("..")) return false;
      const bytes = await readFile(join(dirname(skill.path), file));
      if (hash(bytes) !== digest) return false;
      if (file === "SKILL.md" && typeof skill.content === "string" &&
          bytes.toString().replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n/, "").trim() !== skill.content.trim()) return false;
    }
    return true;
  } catch {
    return false;
  }
}

async function promptAttributes(system, prompts) {
  const blocks = new Set();
  const sources = new Map();
  for (const { text } of system) {
    blocks.add(hash(text));
    for (const [, path] of text.matchAll(/^Instructions from: (\/[^\n]+)$/gm)) sources.set(path, text);
  }
  await Promise.all([...sources].map(async ([path, text]) => {
    const content = await readFile(path, "utf8").catch(() => "");
    if (content && text.includes(`Instructions from: ${path}\n${content}`)) blocks.add(hash(content));
  }));
  const matches = Object.entries(prompts).filter(([, entry]) => valid(entry) && blocks.has(entry.sha256));
  if (!matches.length) return {};
  const [name, entry] = matches.find(([key]) => key === "agents/root") ?? matches[0];
  const intents = matches.flatMap(([, value]) => value.intents ?? [])
    .filter(key => valid(prompts[key])).map(key => [key, prompts[key]]);
  return {
    "langfuse.observation.prompt.name": name,
    "langfuse.observation.prompt.version": entry.version,
    "langfuse.observation.metadata.promptVersions": JSON.stringify(
      Object.fromEntries([...matches, ...intents].map(([key, value]) => [key, value.version])),
    ),
  };
}

async function snapshot(context, { system, tools }) {
  const cache = process.env.XDG_CACHE_HOME || join(homedir(), ".cache");
  const manifest = JSON.parse(await readFile(join(cache, "cognitive-assistant", "langfuse-versions.json"), "utf8"));
  const url = new URL(process.env.LANGFUSE_BASE_URL);
  if (manifest.baseUrl !== url.origin + url.pathname.replace(/\/+$/, "") ||
      manifest.project !== hash(process.env.LANGFUSE_PUBLIC_KEY)) return {};

  const attributes = await promptAttributes(system, manifest.prompts);
  if (!tools.skill) return { attributes };
  const response = await context.skill.list({ location: context.location }).catch(() => null);
  const inventory = response?.data ?? [];
  const ids = tools.skill.input?.properties?.id?.enum;
  const available = [];
  const names = new Map();
  await Promise.all(inventory.map(async skill => {
    if (ids && !ids.includes(skill.id)) return;
    const entry = manifest.skills[skill.name];
    if (!await installed(skill, entry)) return;
    names.set(skill.id, skill.name);
    available.push({ name: skill.name, version: entry.version });
  }));
  available.sort((a, b) => a.name.localeCompare(b.name));
  return { attributes, names, skills: available.length ? JSON.stringify(available) : undefined };
}

function tag(span, current) {
  const type = span.attributes["langfuse.observation.type"];
  if (type === "generation") span.setAttributes(current.attributes);
  else if (type !== "tool" || !skillTools.has(span.name)) return;
  if (!current.skills) return;
  span.setAttribute("langfuse.observation.skills_available", current.skills);
  if (type === "tool" && span.name === "skill") {
    const args = JSON.parse(span.attributes[inputKey]);
    const name = current.names.get(args.id);
    if (name && !args.name) span.setAttribute(inputKey, JSON.stringify({ ...args, name }));
  }
}

export function makeVersions(context) {
  const sessions = globalThis.langfuseVersionSessions ??= new Map();
  return {
    processor: {
      onStart(span) {
        if (!revision) return;
        if (!span.attributes["langfuse.release"]) span.setAttribute("langfuse.release", release);
        span.setAttribute(`langfuse.observation.metadata.${revisionKey}`, revision);
        span.setAttribute(`langfuse.trace.metadata.${revisionKey}`, revision);
      },
      onEnding(span) {
        const current = sessions.get(span.attributes["session.id"]);
        if (!current) return;
        try {
          tag(span, current);
        } catch {
        }
      },
      onEnd(span) {
        if (span.name === "opencode.turn") sessions.delete(span.attributes["session.id"]);
      },
      async forceFlush() {},
      async shutdown() { sessions.clear(); },
    },
    async capture(input) {
      let current;
      let timer;
      const unknown = Symbol("unknown");
      try {
        current = await Promise.race([
          snapshot(context, input),
          new Promise(resolve => { timer = setTimeout(() => resolve(unknown), 500); }),
        ]);
      } catch {
        current = unknown;
      } finally {
        clearTimeout(timer);
        if (current === unknown) return;
        if (current?.attributes) sessions.set(input.sessionID, current);
        else sessions.delete(input.sessionID);
      }
    },
  };
}
