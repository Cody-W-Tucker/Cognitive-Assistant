const PAGE_LIMIT = 1000;
const RETRIES = 4;


export function langfuseConfig(env = process.env) {
  const missing = ["LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_BASE_URL"].filter((name) => !env[name]);
  if (missing.length) throw new Error(`${missing.join(", ")} not set: the improvement runtime reads sessions from Langfuse`);
  return { baseUrl: env.LANGFUSE_BASE_URL, publicKey: env.LANGFUSE_PUBLIC_KEY, secretKey: env.LANGFUSE_SECRET_KEY };
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function requestWithRetries(url, { fetchImpl, auth, base, pathname, retryDelayMs }) {
  for (let attempt = 0; attempt <= RETRIES; attempt += 1) {
    let response;
    try {
      response = await fetchImpl(url, { headers: { Authorization: auth, Accept: "application/json" } });
    } catch (err) {
      if (attempt === RETRIES) throw new Error(`Langfuse unreachable at ${base}: ${err.message}`);
      await sleep(retryDelayMs * 2 ** attempt);
      continue;
    }
    const shouldRetry = (response.status === 429 || response.status >= 500) && attempt < RETRIES;
    if (shouldRetry) {
      await sleep(retryDelayMs * 2 ** attempt);
      continue;
    }
    return response;
  }
  throw new Error(`Langfuse ${pathname} request exhausted retries`);
}

function requestUrl(base, pathname, query) {
  const url = new URL(base + pathname);
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null) url.searchParams.set(key, String(value));
  }
  return url;
}

export function langfuseClient({ baseUrl, publicKey, secretKey, fetch: fetchImpl = globalThis.fetch, retryDelayMs = 500 } = langfuseConfig()) {
  const base = String(baseUrl).replace(/\/+$/, "");
  const auth = `Basic ${Buffer.from(`${publicKey}:${secretKey}`).toString("base64")}`;

  async function get(pathname, query = {}) {
    const response = await requestWithRetries(requestUrl(base, pathname, query), { fetchImpl, auth, base, pathname, retryDelayMs });
    const text = await response.text();
    if (!response.ok) throw new Error(`Langfuse ${pathname} returned ${response.status}`);
    try {
      return JSON.parse(text);
    } catch (err) {
      if (err instanceof SyntaxError) throw new Error(`Langfuse ${pathname} returned non-JSON`);
      throw err;
    }
  }


  async function observations(query = {}) {
    const out = [];
    let cursor;
    do {
      const page = await get("/api/public/v2/observations", { limit: PAGE_LIMIT, ...query, cursor });
      if (!Array.isArray(page?.data)) throw new Error("Langfuse observations page has no data array");
      out.push(...page.data);
      cursor = page.meta?.cursor || undefined;
    } while (cursor);
    return out;
  }

  return { observations };
}
