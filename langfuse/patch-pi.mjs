import { copyFileSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

function replaceOnce(source, before, after) {
  const parts = source.split(before);
  if (parts.length !== 2) throw new Error(`Expected one upstream match: ${before}`);
  return parts.join(after);
}

const pluginDir = process.argv[2];
if (!pluginDir) throw new Error("Usage: node patch-pi.mjs <pi-observability-plugin-dir>");

const srcDir = join(pluginDir, "src");
const here = dirname(fileURLToPath(import.meta.url));
copyFileSync(join(here, "pi-versions.mjs"), join(srcDir, "pi-versions.mjs"));

const indexPath = join(srcDir, "index.ts");
let source = readFileSync(indexPath, "utf8");

source = replaceOnce(
  source,
  'import { LangfuseSpanProcessor } from "@langfuse/otel";',
  'import { LangfuseSpanProcessor } from "@langfuse/otel";\nimport { resolvePromptVersions } from "./pi-versions.mjs";',
);

source = replaceOnce(
  source,
  "  turnImages: PiImagePart[];\n}",
  "  turnImages: PiImagePart[];\n  promptVersions?: Record<string, number>;\n  promptName?: string;\n  promptVersion?: number;\n}",
);

source = replaceOnce(
  source,
  "    const sessionId = ctx.sessionManager.getSessionId();\n    const turnNumber = resolveTurnNumber(ctx, event.prompt);",
  "    const sessionId = ctx.sessionManager.getSessionId();\n    const turnNumber = resolveTurnNumber(ctx, event.prompt);\n    const resolvedPrompts = resolvePromptVersions((event as { systemPrompt?: string }).systemPrompt, (event as { systemPromptOptions?: unknown }).systemPromptOptions, config);",
);

source = replaceOnce(
  source,
  "          session_id: sessionId,\n          turn_number: turnNumber,",
  "          session_id: sessionId,\n          turn_number: turnNumber,\n          ...(resolvedPrompts.promptVersions ? { promptVersions: resolvedPrompts.promptVersions } : {}),",
);

source = replaceOnce(
  source,
  "      turnImages: [...promptImages],\n    };",
  "      turnImages: [...promptImages],\n      ...(resolvedPrompts.promptVersions ? { promptVersions: resolvedPrompts.promptVersions } : {}),\n      ...(resolvedPrompts.promptName && resolvedPrompts.promptVersion ? { promptName: resolvedPrompts.promptName, promptVersion: resolvedPrompts.promptVersion } : {}),\n    };",
);

source = replaceOnce(
  source,
  "        metadata: {\n          assistant_index: index - 1,",
  "        ...(state.promptName && state.promptVersion ? { prompt: { name: state.promptName, version: state.promptVersion, isFallback: false } } : {}),\n        metadata: {\n          assistant_index: index - 1,\n          ...(state.promptVersions ? { promptVersions: state.promptVersions } : {}),",
);

writeFileSync(indexPath, source);
