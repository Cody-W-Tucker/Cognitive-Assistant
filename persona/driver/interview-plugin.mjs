import { createInterviewService } from "./interview-runtime.mjs";

export const INTERVIEW_SEARCH_SCHEMA = {
  type: "object",
  properties: {
    name: {
      type: "string",
      description: "Exact flat operation name to inspect, for example interview_start.",
    },
    query: {
      type: "string",
      description: "Words matched against operation names and descriptions; omit to list operations.",
    },
    limit: {
      type: "integer",
      minimum: 1,
      maximum: 50,
      description: "Maximum operations to return for a query or listing (default 20, max 50).",
    },
  },
  additionalProperties: false,
};

export const INTERVIEW_EXECUTE_SCHEMA = {
  type: "object",
  properties: {
    code: {
      type: "string",
      description:
        "JavaScript program run in the confined PsychoScript interpreter. Call operations as await tools.<flat_name>(args) or await call(name, args), and return JSON with return.",
    },
  },
  required: ["code"],
  additionalProperties: false,
};

export const INTERVIEW_SEARCH_DESCRIPTION =
  'Search the interview CLI operations and inspect their JSON Schema inputs. Use this before interview_execute to find flat operation names such as interview_start, persona_record, or alignment_show. Examples: {"name":"interview_start"} inspects one operation; {"query":"start interview","limit":5} searches names and descriptions; {} lists operations. Returns JSON {"operations":[{"name":"...","description":"...","inputSchema":{...}}],"total":N,"returned":M,"truncated":false}.';

export const INTERVIEW_EXECUTE_DESCRIPTION =
  'Run JavaScript in the confined PsychoScript interpreter with the interview CLI operations exposed as async functions. Discover names and schemas with interview_search first. Inside code, call an operation as await tools.<flat_name>(args), such as await tools.interview_start({subject:"brand"}), or await call("<flat_name>", args). Arguments must be JSON objects; each call runs interview call NAME with JSON on stdin in this project directory and returns its parsed JSON result. No shell, filesystem, network, timers, process, eval, imports, or arbitrary code outside the interpreter are available, and every operation is permission-checked under its own action. Use return to produce the result. Examples: const session = await tools.interview_start({subject:"brand"}); return session; or return await call("interview_start", {subject:"brand"});. Returns JSON {"ok":true,"value":<return value>,"logs":[...]} and throws on failure. Bounds: 30s runtime, 32 CLI calls per run, 4 concurrent CLI processes, 64 KiB code, 256 KiB interpreter output, 1 MiB CLI output.';

function isRecord(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

export function resolveProjectDirectory(location) {
  if (location !== null && typeof location === "object") {
    if (typeof location.directory === "string" && location.directory.trim() !== "") {
      return location.directory;
    }
    if (location.project !== null && typeof location.project === "object") {
      if (
        typeof location.project.directory === "string" &&
        location.project.directory.trim() !== ""
      ) {
        return location.project.directory;
      }
      if (
        typeof location.project.canonical === "string" &&
        location.project.canonical.trim() !== ""
      ) {
        return location.project.canonical;
      }
    }
  }
  return process.cwd();
}

async function assertPermission(ctx, context, action, metadata) {
  if (!isRecord(context) || typeof context.sessionID !== "string" || context.sessionID === "") {
    throw new Error("interview plugin tools require an OpenCode session context.");
  }
  const request = {
    sessionID: context.sessionID,
    action,
    resources: ["*"],
    save: ["*"],
  };
  if (context.agent !== undefined) request.agent = context.agent;
  if (typeof context.messageID === "string" && typeof context.id === "string") {
    request.source = { type: "tool", messageID: context.messageID, id: context.id };
  }
  if (metadata !== undefined) request.metadata = metadata;
  await ctx.permission.assert(request);
}

export async function setupInterviewPlugin(ctx) {
  if (!isRecord(ctx) || !isRecord(ctx.tool) || typeof ctx.tool.transform !== "function") {
    throw new Error("OpenCode tool registry is unavailable for the interview plugin.");
  }
  if (!isRecord(ctx.permission) || typeof ctx.permission.assert !== "function") {
    throw new Error("OpenCode permission service is unavailable for the interview plugin.");
  }
  const cwd = resolveProjectDirectory(ctx.location);
  const service = createInterviewService({ cwd, env: process.env });
  const registration = await ctx.tool.transform((editor) => {
    editor.namespace({
      name: "interview",
      description: "Bounded interview CLI operations: search schemas and execute them in PsychoScript.",
    });
    editor.add({
      name: "search",
      description: INTERVIEW_SEARCH_DESCRIPTION,
      input: INTERVIEW_SEARCH_SCHEMA,
      options: { namespace: "interview", codemode: false },
      execute: async (input, context) => {
        if (!isRecord(input)) {
          throw new Error('interview_search expects an object such as {"query":"start"}.');
        }
        await assertPermission(ctx, context, "interview_search");
        const result = await service.search(input, { signal: context.signal });
        return { content: JSON.stringify(result) };
      },
    });
    editor.add({
      name: "execute",
      description: INTERVIEW_EXECUTE_DESCRIPTION,
      input: INTERVIEW_EXECUTE_SCHEMA,
      options: { namespace: "interview", codemode: false },
      execute: async (input, context) => {
        if (!isRecord(input) || typeof input.code !== "string") {
          throw new Error('interview_execute expects {"code":"..."} with a JavaScript program.');
        }
        await assertPermission(ctx, context, "interview_execute");
        const result = await service.execute({
          code: input.code,
          signal: context.signal,
          authorize: async (operation) => {
            await assertPermission(ctx, context, operation, { operation });
          },
        });
        const payload = { ok: true, value: result.value, logs: result.logs };
        if (result.warnings.length > 0) payload.warnings = result.warnings;
        if (result.truncated) payload.truncated = true;
        return { content: JSON.stringify(payload) };
      },
    });
  });
  return async () => {
    if (registration !== null && typeof registration === "object" && typeof registration.dispose === "function") {
      await registration.dispose();
    }
  };
}

export default {
  id: "interview",
  async setup(ctx) {
    return setupInterviewPlugin(ctx);
  },
};
