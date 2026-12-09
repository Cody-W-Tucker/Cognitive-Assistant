import { renderPrompt } from "./prompts.js";
import { ask } from "./state.js";

const BODY_MAX_CHARS = 2000;
const RECORD_ID = /^exp-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*-[A-Za-z0-9]{12}$/;
const VERDICTS = new Set(["keep", "drop", "revert"]);
const MAX_SOURCES_PER_PLAN = 8;
const MAX_QUOTES_PER_SOURCE = 2;
const MAX_TOTAL_QUOTE_CHARS = 8000;

export function isValidRecordId(id) {
  return typeof id === "string" && RECORD_ID.test(id);
}

function allowedQuotes(cluster, source, evidenceIndex) {
  const out = new Set();
  const own = cluster?.perSource?.[source]?.quote;
  if (own) out.add(String(own));
  for (const entry of cluster?.quoteProvenance || []) {
    if (String(entry?.source) === source && entry?.quote) out.add(String(entry.quote));
  }
  for (const p of evidenceIndex.get(source) || []) if (p?.quote) out.add(String(p.quote));
  return out;
}

function renderSourceQuotes(source, cluster, evidenceIndex, budget) {
  const candidates = [...(evidenceIndex.get(source) || []).map((p) => p?.quote), cluster?.perSource?.[source]?.quote];
  const quotes = [];
  for (const quote of candidates) {
    if (typeof quote !== "string" || !quote || quotes.includes(quote) || quotes.length >= MAX_QUOTES_PER_SOURCE) continue;
    if (quote.length > budget.remaining) continue;
    budget.remaining -= quote.length;
    quotes.push(quote);
  }
  return quotes.length ? quotes.map((q) => `    - [${source}] ${JSON.stringify(q)}`).join("\n") : `    - [${source}] (no staged quote)`;
}

function renderPlan(plan, clusters, evidenceIndex, budget) {
  const cluster = clusters.get(plan.clusterId);
  const lines = plan.provisionalSources.slice(0, MAX_SOURCES_PER_PLAN)
    .map((source) => renderSourceQuotes(source, cluster, evidenceIndex, budget));
  return (
    `- [${plan.id}] ${plan.provisionalIntent}\n` +
    `    cluster=${plan.clusterId} eligibleSources=${plan.provisionalSources.join(", ")}\n` +
    `    provisional intent (untrusted): ${plan.provisionalIntent}\n` +
    `    allowed evidence (copy byte-for-byte; same-source only):\n${lines.join("\n")}`
  );
}

function renderPlans(plans, ledger, evidenceIndex) {
  const clusters = new Map(ledger.clusters.map((c) => [String(c.id), c]));
  const budget = { remaining: MAX_TOTAL_QUOTE_CHARS };
  return plans.map((plan) => renderPlan(plan, clusters, evidenceIndex, budget)).join("\n");
}

export function renderAnnotatePrompt(plans, { runId, ledger, evidenceIndex, soul }) {
  return renderPrompt(
    "annotate",
    {
      COUNT: String(plans.length),
      STAGED_CANDIDATES: renderPlans(plans, ledger, evidenceIndex),
      RUN_ID: String(runId),
      SOUL_SNAPSHOT: soul.text,
      SOUL_SHA256: soul.sha256,
    },
  );
}

const blank = (value) => !value || !String(value).trim();

function validateRecordFields(record) {
  const errors = [];
  if (!isValidRecordId(record.id)) errors.push(`record.id must be exp-<slug>-<12-char hash> (got ${JSON.stringify(record.id)})`);
  if (blank(record.title)) errors.push("record.title is required");
  if (blank(record.body)) errors.push("record.body is required");
  else if (String(record.body).length > BODY_MAX_CHARS) errors.push(`record.body exceeds ${BODY_MAX_CHARS} chars`);
  if (blank(record.counterevidence)) errors.push("record.counterevidence is required (or 'none observed')");
  if (blank(record.compilerImplication)) errors.push("record.compilerImplication is required");
  return errors;
}

function validateRecordCluster(record, ledger) {
  const errors = [];
  const cluster = ledger.clusters.find((c) => String(c.id) === String(record.clusterId ?? ""));
  if (!cluster) errors.push(`unknown cluster ${JSON.stringify(record.clusterId)}`);
  else if (!cluster.eligible) errors.push(`cluster ${JSON.stringify(record.clusterId)} is not eligible`);
  const sources = new Set(Array.isArray(record.sources) ? record.sources.map(String) : []);
  if (sources.size < 2) errors.push("record.sources needs >=2 distinct sessions");
  const clusterSources = new Set((cluster?.sources || []).map(String));
  for (const source of sources) {
    if (cluster && !clusterSources.has(source)) errors.push(`source ${JSON.stringify(source)} is not evidence from cluster ${cluster.id}`);
  }
  return { errors, cluster, sources, clusterSources };
}

function validateRecordEvidence(record, cluster, clusterSources, sources, evidenceIndex) {
  const errors = [];
  if (!Array.isArray(record.evidence) || !record.evidence.length) {
    errors.push("record.evidence is required");
    return { errors, sources: new Set() };
  }
  const evidenceSources = new Set();
  for (const item of record.evidence) {
    if (!item || typeof item !== "object") {
      errors.push("malformed evidence item");
      continue;
    }
    const source = String(item.source);
    evidenceSources.add(source);
    if (!clusterSources.has(source)) errors.push(`unknown evidence source ${JSON.stringify(item.source)}`);
    else if (!allowedQuotes(cluster, source, evidenceIndex).has(String(item.text))) errors.push(`evidence quote is not an exact quote from source ${source}`);
  }
  if (evidenceSources.size < 2) errors.push("record.evidence needs >=2 distinct sessions");
  if (sources.size !== evidenceSources.size || [...sources].some((s) => !evidenceSources.has(s))) {
    errors.push("record.sources must exactly match the evidence source set");
  }
  return { errors, sources: evidenceSources };
}

export function validateRecord(record, { ledger, evidenceIndex }) {
  if (!record || typeof record !== "object") return ["record is required"];
  const errors = validateRecordFields(record);
  const clusterResult = validateRecordCluster(record, ledger);
  errors.push(...clusterResult.errors);
  const evidenceResult = validateRecordEvidence(record, clusterResult.cluster, clusterResult.clusterSources, clusterResult.sources, evidenceIndex);
  errors.push(...evidenceResult.errors);
  return errors;
}

function annotateFailure(reason) {
  return { kept: [], annotated: 0, failed: true, note: `annotate failed (${reason}); no candidate edits for this run` };
}

async function requestAnnotations(plans, context) {
  const { invoke, stateDir, runId, ledger, evidenceIndex, soul } = context;
  try {
    const prompt = renderAnnotatePrompt(plans, { runId, ledger, evidenceIndex, soul });
    return await ask(invoke, "annotate", prompt, { plans, ledger, evidenceIndex }, { stateDir, runId });
  } catch (err) {
    return { error: err.message };
  }
}

function annotationErrors(plan, annotation, context) {
  const verdict = String(annotation?.verdict ?? "").trim();
  if (!annotation) return `missing annotation for ${plan.id}`;
  if (!VERDICTS.has(verdict)) return `annotation for ${plan.id} has verdict ${JSON.stringify(annotation.verdict)} (want keep|drop|revert)`;
  if (verdict !== "keep") return null;
  const errors = validateRecord(annotation.record, context);
  if (!errors.length) {
    const record = annotation.record;
    const sources = new Set(plan.provisionalSources);
    if (String(record.clusterId) !== plan.clusterId) errors.push("record.clusterId must match the plan cluster");
    for (const source of [...record.sources, ...record.evidence.map((item) => item.source)]) {
      if (!sources.has(String(source))) errors.push(`source ${JSON.stringify(source)} is not in plan.provisionalSources`);
    }
  }
  return errors.length ? `annotation invalid for ${plan.id} (${errors.join("; ")})` : null;
}

function keepAnnotation(plan, annotation) {
  const verdict = String(annotation.verdict).trim();
  if (verdict !== "keep") return null;
  return { plan, annotation: { verdict, reason: String(annotation.reason || annotation.rationale || "") }, record: annotation.record };
}

function evaluateAnnotations(plans, reply, context) {
  if (!Array.isArray(reply?.annotations)) return { error: "annotate returned no annotations" };
  const byId = new Map(reply.annotations.filter((a) => a && typeof a === "object").map((a) => [String(a.id), a]));
  const kept = [];
  for (const plan of plans) {
    const annotation = byId.get(plan.id);
    const error = annotationErrors(plan, annotation, context);
    if (error) return { error };
    const accepted = keepAnnotation(plan, annotation);
    if (accepted) kept.push(accepted);
  }
  return { kept };
}

export async function annotate(plans, context) {
  const reply = await requestAnnotations(plans, context);
  if (reply?.error) return annotateFailure(reply.error);
  const evaluated = evaluateAnnotations(plans, reply, { ledger: context.ledger, evidenceIndex: context.evidenceIndex });
  if (evaluated.error) return annotateFailure(evaluated.error);
  return { kept: evaluated.kept, annotated: plans.length, failed: false, note: "" };
}
