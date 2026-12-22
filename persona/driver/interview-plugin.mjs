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

export function resolveProjectDirectory(location) {
  if (location !== null && typeof location === "object") {
    if (typeof location.directory === "string" && location.directory.trim() !== "") {
      return location.directory;
    }
    if (location.location !== null && typeof location.location === "object") {
      const nested = resolveProjectDirectory(location.location);
      if (nested !== undefined) return nested;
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
  return undefined;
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
let sharedRegistration;
let liveSetups = 0;
let liveContexts = [];
let lifecycleChain = Promise.resolve();

function enqueueLifecycle(operation) {
  const run = lifecycleChain.then(operation, operation);
  lifecycleChain = run.then(
    () => {},
    () => {},
  );
  return run;
}

function activeContext() {
  for (let index = liveContexts.length - 1; index >= 0; index -= 1) {
    if (!liveContexts[index].disposed) return liveContexts[index].ctx;
  }
  return liveContexts[liveContexts.length - 1]?.ctx;
}

async function resolveServiceForContext(ctx, context) {
  let directory = resolveProjectDirectory(context);
  if (
    directory === undefined &&
    isRecord(context) &&
    typeof context.sessionID === "string" &&
    context.sessionID !== ""
  ) {
    const session = await raceWithSignal(ctx.session.get({ sessionID: context.sessionID }), context.signal);
    const info = isRecord(session?.data) ? session.data : session;
    directory =
      resolveProjectDirectory(info?.location) ??
      resolveProjectDirectory(session?.location) ??
      resolveProjectDirectory(info);
  }
  if (directory === undefined) {
    throw new Error(
      "Cannot determine the project directory for this interview session; " +
        "refusing to run the interview CLI in another directory.",
    );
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
  const entry = { ctx, disposed: false };
  liveContexts.push(entry);
  liveSetups += 1;
  try {
    await enqueueLifecycle(async () => {
      if (sharedRegistration !== undefined) return sharedRegistration;
      const pending = (async () => {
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
        const ctx = activeContext();
        if (ctx === undefined) throw new Error("interview plugin is not set up.");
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
        const ctx = activeContext();
        if (ctx === undefined) throw new Error("interview plugin is not set up.");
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
      })();
      sharedRegistration = pending;
      pending.catch(() => {
        if (sharedRegistration === pending) sharedRegistration = undefined;
      });
      return sharedRegistration;
    });
  } catch (error) {
    entry.disposed = true;
    liveSetups -= 1;
    throw error;
  }
  let disposed = false;
  return async () => {
    if (disposed) return;
    disposed = true;
    entry.disposed = true;
    await enqueueLifecycle(async () => {
      liveSetups -= 1;
      if (liveSetups > 0) return;
      liveSetups = 0;
      if (sharedRegistration !== undefined) {
        const disposeShared = await sharedRegistration.catch(() => undefined);
        if (disposeShared !== undefined) await disposeShared();
        sharedRegistration = undefined;
      }
      liveContexts = liveContexts.filter((candidate) => !candidate.disposed);
      servicesByDirectory.clear();
    });
  };
}

export default {
  id: "interview",
  async setup(ctx) {
    return setupInterviewPlugin(ctx);
  },
};
