import { renderPrompt } from "./prompts.js";
import { ask } from "./state.js";
import { oneLine } from "./util.js";

export const MAX_PLANS = 16;
const MAX_INTENT_CHARS = 500;
const PLAN_KEYS = new Set(["id", "kind", "clusterId", "provisionalIntent", "provisionalSources", "provisionalCount"]);
const SAFE_PLAN_ID = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;

function renderEvidence(ledger, evidenceIndex) {
  const lines = [];
  for (const c of ledger.clusters) {
    if (!c.eligible) continue;
    lines.push(`- [${c.id}] sessions=${c.sources.length} :: ${c.proposedInstruction}`);
    for (const source of c.sources.slice(0, 4)) {
      const quote = c.perSource?.[source]?.quote || evidenceIndex.get(source)?.[0]?.quote || c.representativeQuote;
      lines.push(`    "${oneLine(quote || "", 240)}" (${source})`);
    }
  }
  return lines.length ? lines.join("\n") : "(no eligible gap clusters)";
}

export function renderRejections(rejections) {
  if (!rejections.length) return "(none)";
  return rejections
    .map((r) => {
      const bits = [];
      if (r.clusterId) bits.push(`cluster ${r.clusterId}`);
      if (r.title) bits.push(`title "${r.title}"`);
      if (r.sources) bits.push(`sessions=${Array.isArray(r.sources) ? r.sources.length : r.sources}`);
      if (r.reason) bits.push(`reason ${r.reason}`);
      return `${r.edit ? `[${r.edit}]` : "-"} ${r.title || r.clusterId || "rejected candidate"} (${bits.join("; ") || "no detail"})`;
    })
    .join("\n");
}

function buildSynthesisPrompt(ledger, { evidenceIndex, rejections, transcriptCount, harnessSummary, runNote, soul }) {
  return renderPrompt(
    "synthesis",
    {
      EVIDENCE: renderEvidence(ledger, evidenceIndex),
      REJECTIONS: renderRejections(rejections),
      TRANSCRIPT_COUNT: String(transcriptCount),
      HARNESS_SUMMARY: String(harnessSummary),
      RUN_NOTE: String(runNote || ""),
      SOUL_SNAPSHOT: soul.text,
      SOUL_SHA256: soul.sha256,
    },
  );
}

const isPathLike = (value) => {
  const s = String(value);
  return !s.trim() || s.includes("/") || s.includes("\\") || s.includes("..") || s.startsWith("~") || /^[A-Za-z]:/.test(s);
};

function planShapeErrors(plan) {
  if (!plan || typeof plan !== "object" || Array.isArray(plan)) return ["is malformed (object required)"];
  const extra = Object.keys(plan).filter((key) => !PLAN_KEYS.has(key));
  if (extra.length) return [`carries unexpected field(s) ${extra.join(", ")} (annotation authors records; code assigns storage)`];
  if (plan.kind !== undefined && plan.kind !== "add") return ['kind must be "add"'];
  return [];
}

function planCluster(plan, eligibleById) {
  const clusterId = String(plan.clusterId ?? "").trim();
  if (!clusterId || isPathLike(clusterId)) return { errors: ["clusterId is missing or path-like"] };
  const cluster = eligibleById.get(clusterId);
  if (!cluster) return { errors: [`cluster ${JSON.stringify(clusterId)} is unknown or not eligible`] };
  return { cluster, clusterId, errors: [] };
}

function planContentErrors(plan, cluster, floor) {
  const intent = String(plan.provisionalIntent ?? "").trim();
  if (!intent) return ["provisionalIntent is required"];
  if (intent.length > MAX_INTENT_CHARS) return [`provisionalIntent exceeds ${MAX_INTENT_CHARS} chars`];
  if (!Array.isArray(plan.provisionalSources)) return ["provisionalSources array is required"];
  const sources = [...new Set(plan.provisionalSources.map((s) => String(s).trim()).filter(Boolean))];
  if (sources.length < floor) return [`provisionalSources needs >=${floor} distinct sessions`];
  const clusterSources = new Set(cluster.sources.map(String));
  const foreign = sources.find((s) => isPathLike(s) || !clusterSources.has(s));
  if (foreign !== undefined) return [`provisional source ${JSON.stringify(foreign)} is path-like or not evidence from cluster ${cluster.id}`];
  if (plan.provisionalCount !== undefined && Number(plan.provisionalCount) !== sources.length) return ["provisionalCount must equal distinct source count"];
  return [];
}

function planErrors(plan, eligibleById, floor) {
  const shapeErrors = planShapeErrors(plan);
  if (shapeErrors.length) return shapeErrors;
  const clusterResult = planCluster(plan, eligibleById);
  if (clusterResult.errors.length) return clusterResult.errors;
  return planContentErrors(plan, clusterResult.cluster, floor);
}


export function validatePlans(reply, { ledger, floor }) {
  if (!reply || typeof reply !== "object" || Array.isArray(reply) || Object.keys(reply).join() !== "plans" || !Array.isArray(reply.plans)) {
    return { ok: false, plans: [], errors: ["synthesis reply must be exactly {plans:[...]}"] };
  }
  if (reply.plans.length > MAX_PLANS) {
    return { ok: false, plans: [], errors: [`synthesis reply exceeds ${MAX_PLANS} plans (got ${reply.plans.length})`] };
  }
  const eligibleById = new Map(ledger.clusters.filter((c) => c.eligible).map((c) => [String(c.id), c]));
  const errors = [];
  const plans = [];
  const seen = new Set();
  reply.plans.forEach((plan, i) => {
    const problems = planErrors(plan, eligibleById, floor);
    const id = plan?.id !== undefined ? String(plan.id).trim() : `e${i + 1}`;
    if (!problems.length && (!SAFE_PLAN_ID.test(id) || id.includes(".."))) problems.push(`id ${JSON.stringify(plan.id)} is not a safe label`);
    if (!problems.length && seen.has(id)) problems.push(`duplicate plan id ${JSON.stringify(id)}`);
    if (problems.length) {
      errors.push(...problems.map((p) => `plans[${i}] ${p}`));
      return;
    }
    seen.add(id);
    const sources = [...new Set(plan.provisionalSources.map((s) => String(s).trim()).filter(Boolean))];
    plans.push({
      id,
      kind: "add",
      clusterId: String(plan.clusterId).trim(),
      provisionalIntent: String(plan.provisionalIntent).trim(),
      provisionalSources: sources,
      provisionalCount: sources.length,
    });
  });
  return errors.length ? { ok: false, plans: [], errors } : { ok: true, plans, errors: [] };
}


export async function synthesize(ledger, { invoke, stateDir, runId, floor, soul, evidenceIndex, rejections, transcriptCount, harnessSummary, runNote }) {
  let reply;
  try {
    const prompt = buildSynthesisPrompt(ledger, { evidenceIndex, rejections, transcriptCount, harnessSummary, runNote, soul });
    reply = await ask(invoke, "synthesis", prompt, { ledger, floor }, { stateDir, runId });
  } catch (err) {
    return { plans: [], failed: true, note: `synthesis failed (${err.message}); no candidate edits for this run` };
  }
  const check = validatePlans(reply, { ledger, floor });
  if (!check.ok) {
    return { plans: [], failed: true, note: `synthesis plans invalid (${check.errors.join("; ")}); no candidate edits for this run` };
  }
  if (!check.plans.length) {
    return { plans: [], failed: false, note: "synthesis returned zero plans; no provisional record warranted for this run" };
  }
  return { plans: check.plans, failed: false, note: `synthesis validated ${check.plans.length} plan(s)` };
}
