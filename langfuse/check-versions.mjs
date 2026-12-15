import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const { makeVersions } = await import(pathToFileURL(resolve(process.argv[2])));
const hash = value => createHash("sha256").update(value).digest("base64");
const root = await mkdtemp(join(tmpdir(), "langfuse-versions-"));

try {
  process.env.XDG_CACHE_HOME = root;
  process.env.LANGFUSE_BASE_URL = "https://langfuse.example";
  process.env.LANGFUSE_PUBLIC_KEY = "public";
  const shared = join(root, "shared.md");
  const project = join(root, "AGENTS.md");
  await writeFile(shared, "# Shared\n\nShared rules.\n");
  await writeFile(project, "# Project\n\nProject rules.\n");
  await mkdir(join(root, "cognitive-assistant"));
  await writeFile(join(root, "cognitive-assistant", "langfuse-versions.json"), JSON.stringify({
    baseUrl: "https://langfuse.example",
    project: hash("public"),
    skills: {},
    prompts: {
      "harness/context/opencode": { version: 2, sha256: hash("# Shared\n\nShared rules.\n"), intents: ["harness/intent/delegation"] },
      "harness/intent/delegation": { version: 7, sha256: hash("Shared rules.\n") },
      "agents/root": { version: 4, sha256: hash("# Project\n\nProject rules.\n") },
    },
  }));

  const joined = `# Code Mode\n\nInstructions from: ${shared}\n# Shared\n\nShared rules.\n\n\n` +
    `Instructions from: ${project}\n# Project\n\nProject rules.\n`;
  const input = { sessionID: "session", system: [{ type: "text", text: joined }], tools: {} };
  const versions = makeVersions({});
  const endGeneration = () => {
    const span = {
      name: "opencode.generation",
      startTime: [Math.floor(Date.now() / 1000), 0],
      attributes: { "session.id": "session", "langfuse.observation.type": "generation" },
      setAttributes(values) { Object.assign(this.attributes, values); },
      setAttribute(key, value) { this.attributes[key] = value; },
    };
    versions.processor.onEnding(span);
    return span.attributes["langfuse.observation.metadata.promptVersions"];
  };
  const expected = { "harness/context/opencode": 2, "agents/root": 4, "harness/intent/delegation": 7 };

  await versions.capture(input);
  assert.deepEqual(JSON.parse(endGeneration() ?? "{}"), expected, "joined instruction files are not attributed");

  const next = versions.capture(input);
  const overlapping = endGeneration();
  await next;
  assert.deepEqual(JSON.parse(overlapping ?? "{}"), expected, "the next step cleared the previous generation's versions");

  await writeFile(project, "# Project\n\nEdited after the session started.\n");
  await versions.capture(input);
  assert.deepEqual(JSON.parse(endGeneration() ?? "{}"), { "harness/context/opencode": 2, "harness/intent/delegation": 7 }, "text changed on disk is still attributed");
} finally {
  await rm(root, { recursive: true });
}
