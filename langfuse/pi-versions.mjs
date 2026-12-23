import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { homedir } from "node:os";
import { isAbsolute, join } from "node:path";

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

  const paths = new Set();
  for (const [, filePath] of systemPrompt.matchAll(/<project_instructions\s+path="([^"]+)">/g)) {
    if (isAbsolute(filePath)) paths.add(filePath);
  }
  for (const [, filePath] of systemPrompt.matchAll(/^Instructions from: (\/[^\n]+)$/gm)) {
    paths.add(filePath);
  }
  if (Array.isArray(options?.contextFiles)) {
    for (const item of options.contextFiles) {
      if (typeof item?.content === "string" && item.content) blocks.add(hash(item.content));
      if (typeof item?.path === "string" && isAbsolute(item.path)) paths.add(item.path);
    }
  }
  for (const filePath of paths) {
    try {
      const content = readFileSync(filePath, "utf8");
      if (content && systemPrompt.includes(content)) blocks.add(hash(content));
    } catch {
      // Skip unreadable context files.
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
