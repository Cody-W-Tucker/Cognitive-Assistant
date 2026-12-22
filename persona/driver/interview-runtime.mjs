import { spawn } from "node:child_process";
import { Host, Runtime } from "psychoscript";

export const DEFAULT_LIMITS = Object.freeze({
  schemaTimeoutMs: 10_000,
  callTimeoutMs: 90_000,
  executionTimeoutMs: 180_000,
  maxOutputBytes: 256 * 1024,
  cliOutputBytes: 1024 * 1024,
  cliErrorBytes: 256 * 1024,
  maxInputBytes: 256 * 1024,
  maxCodeBytes: 64 * 1024,
  maxCalls: 32,
  maxConcurrent: 4,
  maxValueDepth: 32,
  defaultSearchLimit: 20,
  maxSearchLimit: 50,
  maxQueryChars: 500,
});

const NAME_PATTERN = /^[A-Za-z0-9_][A-Za-z0-9_.-]*$/;
const RESERVED_NAMES = new Set(["__proto__", "constructor", "prototype"]);

function isPlainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function abortError(signal) {
  if (signal !== undefined && signal.reason instanceof Error) return signal.reason;
  const error = new Error("interview operation aborted");
  error.name = "AbortError";
  return error;
}

export function raceWithSignal(promise, signal) {
  if (signal === undefined) return promise;
  if (signal.aborted) return Promise.reject(abortError(signal));
  return new Promise((resolve, reject) => {
    const onAbort = () => reject(abortError(signal));
    signal.addEventListener("abort", onAbort, { once: true });
    Promise.resolve(promise).then(
      (value) => {
        signal.removeEventListener("abort", onAbort);
        resolve(value);
      },
      (error) => {
        signal.removeEventListener("abort", onAbort);
        reject(error);
      },
    );
  });
}

function validateOperationName(name) {
  if (
    typeof name !== "string" ||
    name.length === 0 ||
    !NAME_PATTERN.test(name) ||
    RESERVED_NAMES.has(name)
  ) {
    throw new Error(
      `Invalid interview operation name ${JSON.stringify(name)}; expected a valid operation name such as case_open.`,
    );
  }
  return name;
}

export function resolveInterviewBinary(env = process.env) {
  const raw = env?.CA_INTERVIEW_BIN;
  if (typeof raw === "string" && raw.trim() !== "") {
    if (raw.includes("\0")) throw new Error("CA_INTERVIEW_BIN must not contain NUL bytes.");
    if (raw.length > 4096) throw new Error("CA_INTERVIEW_BIN is too long.");
    return raw;
  }
  return "interview";
}

export function validateSchema(value) {
  if (!isPlainObject(value)) {
    throw new Error("interview schema must return a JSON object keyed by flat operation name.");
  }
  const schema = {};
  for (const [name, entry] of Object.entries(value)) {
    validateOperationName(name);
    if (!isPlainObject(entry)) {
      throw new Error(`interview schema entry ${name} must be an object with description and inputSchema.`);
    }
    if (typeof entry.description !== "string" || entry.description.trim() === "") {
      throw new Error(`interview schema entry ${name} requires a non-empty description.`);
    }
    if (!isPlainObject(entry.inputSchema)) {
      throw new Error(`interview schema entry ${name} requires a JSON Schema object inputSchema.`);
    }
    schema[name] = { description: entry.description, inputSchema: entry.inputSchema };
  }
  return schema;
}

export function createLimiter(max) {
  let active = 0;
  const waiting = [];

  function startWaiting() {
    while (active < max && waiting.length > 0) {
      const entry = waiting.shift();
      if (entry.signal !== undefined) entry.signal.removeEventListener("abort", entry.onAbort);
      active += 1;
      entry.resolve();
    }
  }

  async function acquire(signal) {
    if (signal?.aborted) throw abortError(signal);
    if (active < max) {
      active += 1;
      return;
    }
    await new Promise((resolve, reject) => {
      const entry = { resolve, reject, signal, onAbort: undefined };
      entry.onAbort = () => {
        const index = waiting.indexOf(entry);
        if (index >= 0) waiting.splice(index, 1);
        reject(abortError(signal));
      };
      if (signal !== undefined) {
        signal.addEventListener("abort", entry.onAbort, { once: true });
        if (signal.aborted) {
          entry.onAbort();
          return;
        }
      }
      waiting.push(entry);
    });
  }

  function release() {
    active -= 1;
    startWaiting();
  }

  return { acquire, release };
}

function commandLabel(args) {
  return args.length === 0 ? "interview" : `interview ${args.join(" ")}`;
}

async function runInterviewCommand({
  binary,
  cwd,
  env,
  args,
  input,
  signal,
  timeoutMs,
  maxOutputBytes,
  maxErrorBytes,
  limiter,
}) {
  const label = commandLabel(args);
  const controller = new AbortController();
  const onExternalAbort = () => controller.abort(abortError(signal));
  if (signal !== undefined) {
    if (signal.aborted) controller.abort(abortError(signal));
    else signal.addEventListener("abort", onExternalAbort, { once: true });
  }
  const deadlineTimer = setTimeout(() => {
    controller.abort(new Error(`${label} timed out after ${timeoutMs}ms.`));
  }, timeoutMs);
  const effectiveSignal = controller.signal;
  const cleanupDeadline = () => {
    clearTimeout(deadlineTimer);
    if (signal !== undefined) signal.removeEventListener("abort", onExternalAbort);
  };
  let acquired = false;
  try {
    await limiter.acquire(effectiveSignal);
    acquired = true;
    if (effectiveSignal.aborted) throw abortError(effectiveSignal);
    return await new Promise((resolve, reject) => {
      let settled = false;
      let child;
      const outChunks = [];
      const errChunks = [];
      let outSize = 0;
      let errSize = 0;

      const cleanup = () => {
        cleanupDeadline();
        effectiveSignal.removeEventListener("abort", onAbort);
      };

      let pendingError;
      const finish = (error, value) => {
        if (settled) return;
        if (error !== undefined) {
          if (pendingError !== undefined) return;
          pendingError = error;
          if (
            child !== undefined &&
            child.pid !== undefined &&
            child.exitCode === null &&
            child.signalCode === null
          ) {
            try {
              child.kill("SIGKILL");
              return;
            } catch (killError) {
              pendingError = new Error(`${error.message}; could not stop child: ${killError.message}`);
            }
          }
          settled = true;
          cleanup();
          reject(pendingError);
          return;
        }
        settled = true;
        cleanup();
        resolve(value);
      };

      const onAbort = () => finish(abortError(effectiveSignal));

      try {
        child = spawn(binary, args, {
          cwd,
          env,
          stdio: ["pipe", "pipe", "pipe"],
          shell: false,
          windowsHide: true,
        });
      } catch (error) {
        finish(
          new Error(
            `Cannot start interview CLI (${binary}) in ${cwd}: ${error.message}. Set CA_INTERVIEW_BIN or add interview to PATH.`,
          ),
        );
        return;
      }

      child.on("error", (error) => {
        finish(
          new Error(
            `Cannot start interview CLI (${binary}) in ${cwd}: ${error.message}. Set CA_INTERVIEW_BIN or add interview to PATH.`,
          ),
        );
      });

      child.stdin.on("error", (error) => {
        finish(new Error(`Cannot send input to interview CLI (${binary}): ${error.message}`));
      });

      child.stdout.on("data", (chunk) => {
        outSize += chunk.length;
        if (outSize > maxOutputBytes) {
          finish(new Error(`${label} output exceeded ${maxOutputBytes} bytes.`));
          return;
        }
        outChunks.push(chunk);
      });

      child.stderr.on("data", (chunk) => {
        errSize += chunk.length;
        if (errSize > maxErrorBytes) {
          finish(new Error(`${label} error output exceeded ${maxErrorBytes} bytes.`));
          return;
        }
        errChunks.push(chunk);
      });

      child.on("close", (code, termSignal) => {
        if (settled) return;
        if (pendingError !== undefined) {
          settled = true;
          cleanup();
          reject(pendingError);
          return;
        }
        const stdout = Buffer.concat(outChunks).toString("utf8");
        const stderr = Buffer.concat(errChunks).toString("utf8");
        if (code === 0) {
          finish(undefined, { stdout, stderr });
          return;
        }
        const how = termSignal ? `signal ${termSignal}` : `exit code ${code}`;
        const detail = stderr.trim() || stdout.trim() || "no error output";
        finish(new Error(`${label} failed with ${how}: ${detail}`));
      });

      if (effectiveSignal.aborted) {
        finish(abortError(effectiveSignal));
        return;
      }
      effectiveSignal.addEventListener("abort", onAbort, { once: true });

      child.stdin.end(input ?? "");
    });
  } finally {
    cleanupDeadline();
    if (acquired) limiter.release();
  }
}

async function loadSchema({ binary, cwd, env, signal, config, limiter }) {
  const { stdout } = await runInterviewCommand({
    binary,
    cwd,
    env,
    args: ["schema"],
    input: undefined,
    signal,
    timeoutMs: config.schemaTimeoutMs,
    maxOutputBytes: config.cliOutputBytes,
    maxErrorBytes: config.cliErrorBytes,
    limiter,
  });
  let parsed;
  try {
    parsed = JSON.parse(stdout);
  } catch (error) {
    throw new Error(`interview schema returned invalid JSON: ${error.message}`);
  }
  return validateSchema(parsed);
}

function scoreEntry(entry, query, terms) {
  const name = entry.name.toLowerCase();
  const description = entry.description.toLowerCase();
  const haystack = `${name} ${description}`;
  let matched = 0;
  for (const term of terms) {
    if (haystack.includes(term)) matched += 1;
  }
  if (matched === 0) return 0;
  let score = matched * 10;
  if (name === query) score += 100;
  else if (name.startsWith(query)) score += 50;
  else if (name.includes(query)) score += 30;
  if (description.includes(query)) score += 20;
  return score;
}

export function searchSchema(schema, input = {}, limits = DEFAULT_LIMITS) {
  if (!isPlainObject(input)) throw new Error("interview_search input must be a JSON object.");
  if (
    input.query !== undefined &&
    (typeof input.query !== "string" || input.query.length > limits.maxQueryChars)
  ) {
    throw new Error(`query must be a string up to ${limits.maxQueryChars} characters.`);
  }
  const limit = input.limit === undefined ? limits.defaultSearchLimit : input.limit;
  if (!Number.isInteger(limit) || limit < 1 || limit > limits.maxSearchLimit) {
    throw new Error(`limit must be an integer from 1 to ${limits.maxSearchLimit}.`);
  }
  if (input.name !== undefined) {
    if (typeof input.name !== "string" || input.name.length === 0) {
      throw new Error("name must be a non-empty string.");
    }
    const entry = Object.hasOwn(schema, input.name) ? schema[input.name] : undefined;
    const operations =
      entry === undefined
        ? []
        : [{ name: input.name, description: entry.description, inputSchema: entry.inputSchema }];
    return { operations, total: operations.length, returned: operations.length, truncated: false };
  }
  const query = (input.query ?? "").trim().toLowerCase();
  let entries = Object.entries(schema).map(([name, entry]) => ({
    name,
    description: entry.description,
    inputSchema: entry.inputSchema,
  }));
  if (query === "") {
    entries.sort((left, right) => left.name.localeCompare(right.name));
  } else {
    const terms = query.split(/\s+/).filter(Boolean);
    entries = entries
      .map((entry) => ({ entry, score: scoreEntry(entry, query, terms) }))
      .filter(({ score }) => score > 0)
      .sort((left, right) => right.score - left.score || left.entry.name.localeCompare(right.entry.name))
      .map(({ entry }) => entry);
  }
  const total = entries.length;
  const operations = entries.slice(0, limit);
  return { operations, total, returned: operations.length, truncated: total > operations.length };
}

function validateLimits(config) {
  for (const [key, value] of Object.entries(config)) {
    if (!Number.isInteger(value) || value <= 0) {
      throw new Error(`Invalid interview limit ${key}: expected a positive integer.`);
    }
  }
  if (config.maxValueDepth > 256) {
    throw new Error("Invalid interview limit maxValueDepth: expected 1 to 256.");
  }
  return config;
}

export function createInterviewService({ cwd, env = process.env, limits = {}, limiter: sharedLimiter } = {}) {
  if (typeof cwd !== "string" || cwd.trim() === "") {
    throw new Error("interview plugin requires an OpenCode project directory.");
  }
  const config = validateLimits({ ...DEFAULT_LIMITS, ...limits });
  const limiter = sharedLimiter ?? createLimiter(config.maxConcurrent);
  const binary = resolveInterviewBinary(env);
  const getSchema = (signal) => loadSchema({ binary, cwd, env, signal, config, limiter });

  async function search(input = {}, { signal } = {}) {
    if (!isPlainObject(input)) throw new Error("interview_search input must be a JSON object.");
    const schema = await getSchema(signal);
    return searchSchema(schema, input, config);
  }

  async function execute({ code, signal, authorize } = {}) {
    const startedAt = Date.now();
    if (typeof code !== "string" || code.trim() === "") {
      throw new Error("interview_execute code must be a non-empty string.");
    }
    if (Buffer.byteLength(code, "utf8") > config.maxCodeBytes) {
      throw new Error(`interview_execute code exceeds ${config.maxCodeBytes} bytes.`);
    }
    const schema = await getSchema(signal);
    let callCount = 0;
    let permissionError;

    async function invoke(name, rawArgs, call) {
      if (permissionError !== undefined) throw permissionError;
      if (typeof name !== "string" || !Object.hasOwn(schema, name)) {
        throw Host.fail(
          "UnknownOperation",
          `Unknown interview operation ${JSON.stringify(name)}. Use interview_search to discover operations.`,
          Object.keys(schema).slice(0, 10),
        );
      }
      if (callCount >= config.maxCalls) {
        throw Host.fail(
          "CallLimitExceeded",
          `interview_execute allows at most ${config.maxCalls} CLI calls per run.`,
        );
      }
      callCount += 1;
      const args = rawArgs === undefined ? {} : rawArgs;
      if (!isPlainObject(args)) {
        throw Host.fail("InvalidArguments", `Arguments for ${name} must be a JSON object.`);
      }
      const payload = JSON.stringify(args);
      if (payload === undefined) {
        throw Host.fail("InvalidArguments", `Arguments for ${name} must be JSON-serializable.`);
      }
      if (Buffer.byteLength(payload, "utf8") > config.maxInputBytes) {
        throw Host.fail(
          "InputLimitExceeded",
          `Arguments for ${name} exceed ${config.maxInputBytes} bytes.`,
        );
      }
      if (authorize !== undefined) {
        try {
          await raceWithSignal(authorize(name), call.signal);
        } catch (error) {
          permissionError = error;
          throw error;
        }
      }
      if (call.signal.aborted) throw abortError(call.signal);
      let response;
      try {
        response = await runInterviewCommand({
          binary,
          cwd,
          env,
          args: ["call", name],
          input: payload,
          signal: call.signal,
          timeoutMs: config.callTimeoutMs,
          maxOutputBytes: config.cliOutputBytes,
          maxErrorBytes: config.cliErrorBytes,
          limiter,
        });
      } catch (error) {
        if (error?.name === "AbortError" || typeof error?.kind === "string") throw error;
        throw Host.fail(
          "OperationFailed",
          error instanceof Error ? error.message : String(error),
        );
      }
      try {
        return JSON.parse(response.stdout);
      } catch (error) {
        throw Host.fail(
          "InvalidOutput",
          `interview call ${name} returned invalid JSON: ${error.message}`,
        );
      }
    }

    const toolGlobals = Object.fromEntries(
      Object.keys(schema).map((name) => [
        name,
        Host.fn(([args], call) => invoke(name, args, call), { type: "async" }),
      ]),
    );
    const remainingTimeoutMs = config.executionTimeoutMs - (Date.now() - startedAt);
    if (remainingTimeoutMs <= 0) {
      throw new Error(
        `interview_execute exceeded its ${config.executionTimeoutMs}ms budget before the program started.`,
      );
    }
    const runtime = Runtime.make({
      limits: {
        timeoutMs: remainingTimeoutMs,
        maxOutputBytes: config.maxOutputBytes,
        maxValueDepth: config.maxValueDepth,
      },
      globals: () => ({
        tools: toolGlobals,
        call: Host.fn(([name, args], call) => invoke(name, args, call), { type: "async" }),
      }),
    });

    let result;
    try {
      result = await runtime.execute(code, { signal });
    } catch (error) {
      if (permissionError !== undefined) throw permissionError;
      throw error;
    }
    if (permissionError !== undefined) throw permissionError;
    if (!result.ok) {
      const diagnostic = result.error;
      const logs = result.logs?.length ? `\nLogs:\n${result.logs.join("\n")}` : "";
      const failure = new Error(
        `interview_execute failed (${diagnostic.kind}): ${diagnostic.message}${logs}`,
      );
      failure.kind = diagnostic.kind;
      throw failure;
    }
    return {
      value: result.value === undefined ? null : result.value,
      logs: result.logs ?? [],
      warnings: result.warnings ?? [],
      truncated: result.truncated === true,
    };
  }

  return {
    search,
    execute,
  };
}
