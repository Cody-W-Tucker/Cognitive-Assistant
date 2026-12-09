import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { SELF_SESSION_SENTINEL } from "./sentinel.js";

const DEFAULT_PROMPT_DIR = path.join(
  path.dirname(fileURLToPath(import.meta.url)),
  "..",
  "prompts",
);

const cache = new Map();

function promptPath(name, promptsDir) {
  if (!/^[a-z0-9-]+$/.test(name)) {
    throw new Error(`invalid prompt name ${JSON.stringify(name)} (want [a-z0-9-]+)`);
  }
  return path.join(path.resolve(promptsDir || DEFAULT_PROMPT_DIR), `${name}.md`);
}


export function loadPrompt(name, { promptsDir } = {}) {
  const file = promptPath(name, promptsDir);
  if (!cache.has(file)) {
    let text;
    try {
      text = fs.readFileSync(file, "utf8");
    } catch {
      throw new Error(`prompt not found: ${name} (looked in ${file})`);
    }
    cache.set(file, text);
  }
  return cache.get(file);
}

const TOKEN_PATTERN = /\{\{([A-Za-z0-9_]+)\}\}/g;
const DECLARED_PATTERN = /^[A-Z][A-Z0-9_]*$/;


function declaredPlaceholders(template) {
  const seen = [];
  for (const match of String(template).matchAll(TOKEN_PATTERN)) {
    if (!seen.includes(match[1])) seen.push(match[1]);
  }
  return seen;
}


function validateProvided(provided) {
  for (const key of Object.keys(provided)) {
    if (!DECLARED_PATTERN.test(key)) {
      throw new Error(`unexpected placeholder value ${JSON.stringify(key)} (want UPPER_SNAKE)`);
    }
  }
}

function validateTokens(tokens, provided) {
  for (const token of tokens) {
    if (!DECLARED_PATTERN.test(token)) {
      throw new Error(`unexpected template token {{${token}}} (want UPPER_SNAKE)`);
    }
    if (!Object.hasOwn(provided, token)) {
      throw new Error(`missing placeholder value for {{${token}}}`);
    }
  }
  for (const key of Object.keys(provided)) {
    if (!tokens.includes(key)) {
      throw new Error(`unused placeholder value {{${key}}} (not declared by this prompt)`);
    }
  }
}

function validateMalformedTokens(text) {
  for (const m of text.matchAll(/\{\{[^}]*\}\}/g)) {
    if (!DECLARED_PATTERN.test(m[0].slice(2, -2))) {
      throw new Error(`unexpected template token ${m[0]} (want UPPER_SNAKE)`);
    }
  }
}

export function render(template, values) {
  const text = String(template);
  const provided = values && typeof values === "object" ? values : {};
  validateProvided(provided);
  const tokens = declaredPlaceholders(text);
  validateTokens(tokens, provided);
  validateMalformedTokens(text);
  return text.replace(TOKEN_PATTERN, (_match, key) => String(provided[key]));
}


export function renderPrompt(name, values, { promptsDir } = {}) {
  return `${SELF_SESSION_SENTINEL}\n${render(loadPrompt(name, { promptsDir }), values)}`;
}
