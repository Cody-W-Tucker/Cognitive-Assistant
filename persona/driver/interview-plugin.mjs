import {
  DEFAULT_LIMITS,
  createInterviewService,
  createLimiter,
  raceWithSignal,
} from "./interview-runtime.mjs";

export const INTERVIEW_SEARCH_SCHEMA = {
  type: "object",
  properties: {
    name: {
      type: "string",
      description: "Exact flat operation name to inspect, for example case_open.",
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
        "JavaScript program run in the confined PsychoScript interpreter. Call operations as await call(name, args); await tools.<flat_name>(args) only works when flat_name is a valid JavaScript identifier, otherwise use await tools[\"name\"](args). Return JSON with return.",
    },
  },
  required: ["code"],
  additionalProperties: false,
};

export const INTERVIEW_SEARCH_DESCRIPTION =
  'Discover CLI operations before interview_execute. Inspect an exact input schema with {"name":"case_open"}, search descriptions with {"query":"persona"}, or list with {}. Refine the search if truncated.';

export const INTERVIEW_EXECUTE_DESCRIPTION =
  'Run confined PsychoScript using operations discovered with interview_search. Example: return await call("case_list", {}); or return await tools.case_open({subject:"alignment",situation:"Reviewing a routing mismatch"}); Use tools.<name> only for identifier-shaped names; for names with dots or hyphens or starting with a digit, use call(name, args). No shell or direct filesystem access. Each call is permission-checked and commits separately. Await all calls. Limits: 90 seconds per call, 180 seconds per program, 32 calls, 4 concurrent.';

function isRecord(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function directoryCandidates(value) {
  if (!isRecord(value)) return [];
  const found = [];
  if (typeof value.directory === "string" && value.directory.trim() !== "") {
    found.push(value.directory);
  }
  if (isRecord(value.location)) found.push(...directoryCandidates(value.location));
  if (isRecord(value.project)) {
    if (typeof value.project.directory === "string" && value.project.directory.trim() !== "") {
      found.push(value.project.directory);
    }
    if (typeof value.project.canonical === "string" && value.project.canonical.trim() !== "") {
      found.push(value.project.canonical);
    }
  }
  return found;
}

async function assertPermission(ctx, context, action, metadata, signal) {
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
  await raceWithSignal(ctx.permission.assert(request), signal);
}

const servicesByDirectory = new Map();
const sharedLimiter = createLimiter(DEFAULT_LIMITS.maxConcurrent);

async function resolveServiceForContext(ctx, context) {
  if (!isRecord(context) || typeof context.sessionID !== "string" || context.sessionID === "") {
    throw new Error(
      "Cannot determine the project directory for this interview session; " +
        "refusing to run the interview CLI in another directory.",
    );
  }
  let session;
  try {
    session = await raceWithSignal(ctx.session.get({ sessionID: context.sessionID }), context.signal);
  } catch (error) {
    if (context.signal?.aborted) throw error;
    throw new Error(
      "Cannot determine the project directory for this interview session; " +
        `refusing to run the interview CLI in another directory (${error.message}).`,
    );
  }
  const info = isRecord(session?.data) ? session.data : session;
  const directory =
    typeof info?.location?.directory === "string" && info.location.directory.trim() !== ""
      ? info.location.directory
      : undefined;
  if (directory === undefined) {
    throw new Error(
      "Cannot determine the project directory for this interview session; " +
        "refusing to run the interview CLI in another directory.",
    );
  }
  for (const candidate of directoryCandidates(context)) {
    if (candidate !== directory) {
      throw new Error(
        `Interview context directory ${candidate} disagrees with session directory ${directory}; ` +
          "refusing to run the interview CLI in another directory.",
      );
    }
  }
  let service = servicesByDirectory.get(directory);
  if (service === undefined) {
    service = createInterviewService({ cwd: directory, env: process.env, limiter: sharedLimiter });
    servicesByDirectory.set(directory, service);
  }
  return service;
}

export async function setupInterviewPlugin(ctx) {
  if (!isRecord(ctx) || !isRecord(ctx.tool) || typeof ctx.tool.transform !== "function") {
    throw new Error("OpenCode tool registry is unavailable for the interview plugin.");
  }
  if (!isRecord(ctx.permission) || typeof ctx.permission.assert !== "function") {
    throw new Error("OpenCode permission service is unavailable for the interview plugin.");
  }
  if (!isRecord(ctx.session) || typeof ctx.session.get !== "function") {
    throw new Error("OpenCode session service is unavailable for the interview plugin.");
  }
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
        await assertPermission(ctx, context, "interview_search", undefined, context.signal);
        const service = await resolveServiceForContext(ctx, context);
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
        await assertPermission(ctx, context, "interview_execute", undefined, context.signal);
        const service = await resolveServiceForContext(ctx, context);
        const result = await service.execute({
          code: input.code,
          signal: context.signal,
          authorize: async (operation) => {
            await assertPermission(ctx, context, operation, { operation }, context.signal);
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
