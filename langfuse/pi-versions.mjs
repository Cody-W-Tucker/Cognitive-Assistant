import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

const hash = (value) => createHash("sha256").update(value).digest("base64");
const valid = (entry) => Number.isSafeInteger(entry?.version) && entry.version > 0;

function manifestPath() {
  if (process.env.PI_LANGFUSE_VERSIONS_FILE) return process.env.PI_LANGFUSE_VERSIONS_FILE;
  const cache = process.env.XDG_CACHE_HOME || join(homedir(), ".cache");
  return join(cache, "cognitive-assistant", "langfuse-versions.json");
}

function collectBlocks(systemPrompt, options) {
  const blocks = new Set();
  if (typeof systemPrompt !== "string" || !systemPrompt) return blocks;
  blocks.add(hash(systemPrompt));
  for (const value of [options?.customPrompt, options?.appendSystemPrompt]) {
    for (const text of Array.isArray(value) ? value : [value]) {
      if (typeof text === "string" && text) blocks.add(hash(text));
    }
  }
  if (Array.isArray(options?.contextFiles)) {
    for (const item of options.contextFiles) {
      if (typeof item?.content === "string" && item.content) blocks.add(hash(item.content));
    }
  }
  return blocks;
}

export function resolvePromptVersions(systemPrompt, options) {
  try {
    const baseUrl = process.env.LANGFUSE_BASE_URL;
    const publicKey = process.env.LANGFUSE_PUBLIC_KEY;
    if (!baseUrl || !publicKey) return {};
    const manifest = JSON.parse(readFileSync(manifestPath(), "utf8"));
    const url = new URL(baseUrl);
    if (
      manifest.baseUrl !== url.origin + url.pathname.replace(/\/+$/, "") ||
      manifest.project !== hash(publicKey)
    ) {
      return {};
    }
    const prompts = manifest.prompts;
    if (!prompts || typeof prompts !== "object") return {};

    const blocks = collectBlocks(systemPrompt, options);
    const matches = Object.entries(prompts).filter(([, entry]) => valid(entry) && blocks.has(entry.sha256));
    if (!matches.length) return {};

    const [promptName, primary] = matches.find(([key]) => key === "agents/root") ?? matches[0];
    const intents = matches
      .flatMap(([, value]) => value.intents ?? [])
      .filter((key) => valid(prompts[key]))
      .map((key) => [key, prompts[key]]);
    const promptVersions = Object.fromEntries(
      [...matches, ...intents].map(([key, value]) => [key, value.version]),
    );
    return { promptName, promptVersion: primary.version, promptVersions };
  } catch {
    return {};
  }
}
