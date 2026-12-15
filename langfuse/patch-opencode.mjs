import { readFileSync, writeFileSync } from "node:fs";

// These exact matches deliberately fail when the pinned upstream bundle changes.
function replaceOnce(source, before, after) {
  const parts = source.split(before);
  if (parts.length !== 2) throw new Error(`Expected one upstream match: ${before}`);
  return parts.join(after);
}

const dist = process.argv[2];
const packagePath = `${dist}/package.json`;
const pkg = JSON.parse(readFileSync(packagePath, "utf8"));
pkg.main = "./index.mjs";
pkg.exports = { ".": "./index.mjs" };
writeFileSync(packagePath, `${JSON.stringify(pkg, null, 2)}\n`);

const v2Path = `${dist}/v2/index.js`;
let v2 = readFileSync(v2Path, "utf8");
v2 = `import { makeVersions } from "../versions.mjs";\n${v2}`;
v2 = replaceOnce(
  v2,
  "\tasync setup(ctx) {",
  "\tasync setup(ctx) {\n\t\tconst versions = makeVersions(ctx);",
);
v2 = replaceOnce(
  v2,
  "\t\t\topencodeVersion: ctx.app.version,\n\t\t\ttags",
  "\t\t\topencodeVersion: ctx.app.version,\n\t\t\tversionProcessor: versions.processor,\n\t\t\ttags",
);
v2 = replaceOnce(
  v2,
  'registrations.push(await ctx.session.hook("context", (input) => {',
  'registrations.push(await ctx.session.hook("context", async (input) => {\n\t\t\tawait versions.capture(input);',
);
writeFileSync(v2Path, v2);

const runtimePath = `${dist}/runtime-ku15Ukfq.js`;
let runtime = readFileSync(runtimePath, "utf8");
runtime = replaceOnce(
  runtime,
  "\t\t\tspanProcessors: [\n\t\t\t\tmakePluginVersionSpanProcessor(),",
  "\t\t\tspanProcessors: [\n\t\t\t\t...input.versionProcessor ? [input.versionProcessor] : [],\n\t\t\t\tmakePluginVersionSpanProcessor(),",
);
// OpenCode sets the plugin up once per open location, and every setup hears every session.
// Only the shared client keeps each call to one record, so the processor goes to that client.
runtime = replaceOnce(
  runtime,
  "\t\tconst client = yield* createLangfuseClient(clientInput);",
  "\t\tconst client = yield* createLangfuseClient({ ...clientInput, versionProcessor: input.versionProcessor });",
);
writeFileSync(runtimePath, runtime);
