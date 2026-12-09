import path from "node:path";

import { analyzeTraces, loadContexts } from "./analyze.js";
import { consolidateLedger, saveOpenGaps } from "./consolidate.js";
import { distill } from "./distill.js";
import { foldEvidence } from "./fold.js";
import { discoverTranscripts, readTranscript } from "./harnesses.js";
import { langfuseClient } from "./langfuse.js";
import { resolveInvoke } from "./model.js";
import { outcomeSnapshot, runOutcome, sessionMeta } from "./outcome.js";
import { loadPrompt } from "./prompts.js";
import { propose } from "./propose.js";
import { readSoulSnapshot } from "./soul.js";
import {
  assertMinGapEvidence,
  checkpointKey,
  evidenceFile,
  initStateDir,
  readEvidenceRecords,
  readSessionCheckpoint,
  readSessionEvidence,
  timestampId,
  writeJson,
} from "./state.js";
import { mapPool, sha256 } from "./util.js";


async function collectTrace(transcript, client) {
  let events, revision, self;
  try {
    ({ events, revision, self } = await readTranscript(transcript, { client }));
  } catch (err) {
    return { transcriptId: transcript.id, harness: transcript.harness, readError: `unreadable session: ${err.message}` };
  }
  if (self) return { transcriptId: transcript.id, harness: transcript.harness, skipReason: "the runtime's own session" };
  const count = (pred) => events.filter(pred).length;
  return {
    transcriptId: transcript.id,
    harness: transcript.harness,
    activity: {
      userTurns: count((e) => e?.kind === "message" && e.role === "user"),
      assistantTurns: count((e) => e?.kind === "message" && e.role === "assistant"),
      toolCalls: count((e) => e?.kind === "tool"),
    },
    distilled: distill(events, transcript),

    outcomeSnapshot: outcomeSnapshot(transcript, events, revision),
  };
}


export function capSessions(transcripts, max) {
  if (max == null || transcripts.length <= max) return transcripts;
  const rank = (t) => (t.harness === "hermes" ? 0 : 1);
  return [...transcripts].sort((a, b) => rank(a) - rank(b) || (b.mtimeMs || 0) - (a.mtimeMs || 0)).slice(0, max);
}

function countByHarness(transcripts) {
  const counts = {};
  for (const t of transcripts) counts[t.harness] = (counts[t.harness] || 0) + 1;
  return counts;
}


function validateOptions({ stateDir, analyzer, maxSessions, idleHours, minGapEvidence }) {
  const floor = assertMinGapEvidence(minGapEvidence, "minGapEvidence");
  if (!stateDir) throw new Error("improve-run: --state-dir is required");
  if (analyzer !== "model" && analyzer !== "mock") throw new Error(`improve-run: --analyzer must be model or mock (got ${JSON.stringify(analyzer)})`);
  if (maxSessions !== null && !(Number.isInteger(Number(maxSessions)) && Number(maxSessions) > 0)) throw new Error("--max-sessions must be a positive integer");
  const cap = maxSessions === null ? null : Number(maxSessions);
  const idle = idleHours === null || String(idleHours).trim() === "" ? NaN : Number(idleHours);
  if (!Number.isFinite(idle) || idle < 0) throw new Error("--idle-hours must be a non-negative number");
  return { floor, cap, idle };
}

async function discoverPending({ client, stateDir, since, harnesses, idle, cap, emit }) {
  emit("discover:start");
  const needsMetadata = (t) => {
    if (t.harness !== "hermes") return false;
    const evidence = readSessionEvidence(stateDir, t.harness, t.id);
    return evidence?.status === "ok" && (evidence.startedAt == null || evidence.source == null);
  };
  const discovery = await discoverTranscripts({ client, stateDir, since, harnesses, idleHours: idle, now: Date.now(), includeCheckpointed: needsMetadata });
  for (const t of discovery.transcripts) {
    if (!needsMetadata(t) || t.startedAtMs == null || !t.source) continue;
    const evidence = readSessionEvidence(stateDir, t.harness, t.id);
    if (evidence.source != null && evidence.source !== t.source) continue;
    writeJson(evidenceFile(stateDir, t.id, t.harness), {
      ...evidence, sessionAt: evidence.startedAt ?? t.startedAtMs, startedAt: evidence.startedAt ?? t.startedAtMs,
      source: t.source, endedAt: evidence.endedAt ?? sessionMeta(t).endedAt, cwd: evidence.cwd ?? t.cwd,
      gitRepoRoot: evidence.gitRepoRoot ?? null, parentSessionId: evidence.parentSessionId ?? null,
    });
  }
  const analyzed = discovery.transcripts.filter((t) => readSessionEvidence(stateDir, t.harness, t.id)?.status === "ok");
  const transcripts = capSessions(discovery.transcripts.filter((t) => !analyzed.includes(t)), cap);
  const perHarness = countByHarness(transcripts);
  emit("discover:done", { transcripts: transcripts.length, perHarness });
  return { discovery, analyzed, transcripts, perHarness };
}

function persistCursor({ stateDir, proposal, records, transcripts, analyzed, discovery }) {
  const processed = readSessionCheckpoint(stateDir);
  const done = new Set(records.filter((r) => r.status === "ok" || r.status === "skipped").map((r) => checkpointKey({ harness: r.harness, id: r.transcriptId })));
  for (const t of transcripts) if (done.has(checkpointKey(t))) processed[checkpointKey(t)] = t.mtimeMs ?? null;
  for (const t of analyzed) processed[checkpointKey(t)] = t.mtimeMs ?? null;
  writeJson(path.join(stateDir, "cursor.json"), {
    version: 2,
    lastRun: proposal.createdAt,
    lastProposalId: proposal.id,
    processed,
    perHarness: discovery.perHarness,
  });
}

export async function runPipeline({
  client = null,
  stateDir,
  soulPath,
  posturePath = null,
  experiencePath = null,
  since = "30d",
  harnesses = null,
  analyzer = "model",
  minGapEvidence = 2,
  invoke = null,
  progress = null,
  jobs = Number(process.env.CA_IMPROVE_JOBS || 4),
  idleHours = 12,
  maxSessions = null,
}) {
  const emit = (event, data = {}) => progress?.(event, data);
  const { floor, cap, idle } = validateOptions({ stateDir, analyzer, maxSessions, idleHours, minGapEvidence });
  const soul = readSoulSnapshot(soulPath);
  const injected = invoke;
  let model;
  ({ invoke, model } = resolveInvoke({ invoke, analyzer, stateDir, role: "analysis" }));
  client ??= langfuseClient();
  initStateDir(stateDir);
  const runId = timestampId("run");

  const { discovery, analyzed, transcripts, perHarness } = await discoverPending({ client, stateDir, since, harnesses, idle, cap, emit });

  emit("analyze:start", { pending: transcripts.length, analyzer });
  const traces = await mapPool(transcripts, jobs, (t) => collectTrace(t, client));


  const sessions = new Map(transcripts.map((t) => [checkpointKey(t), t]));
  const contexts = loadContexts({ soulPath, posturePath, experiencePath });
  const rubric = {
    promptSha: sha256(loadPrompt("analysis")),
    contextSha: sha256(JSON.stringify([contexts.soulBaseline, contexts.interactionPosture, contexts.experienceRecords])),
    model,
  };
  const tally = { done: 0, ok: 0, failed: 0, skipped: 0 };
  const records = await analyzeTraces(traces, {
    invoke,
    contexts,
    stateDir,
    runId,
    jobs,
    onRecord: (record) => {
      const file = evidenceFile(stateDir, record.transcriptId, record.harness);
      const session = sessions.get(checkpointKey({ harness: record.harness, id: record.transcriptId }));

      if (record.status === "ok" || readSessionEvidence(stateDir, record.harness, record.transcriptId)?.status !== "ok") {
        const snapshot = traces.find((t) => t.harness === record.harness && t.transcriptId === record.transcriptId)?.outcomeSnapshot;
        writeJson(file, { ...record, ...sessionMeta(session), rubric, outcomeSnapshot: snapshot ?? null });
      }
      tally.done += 1;
      tally[record.status] += 1;
      emit("analyze:tick", { ...tally });
    },
  });
  emit("analyze:done", { ...tally });


  await runOutcome({ client, stateDir, since: "all", limit: cap, analyzer, invoke: injected });
  const evidenceRecords = readEvidenceRecords(stateDir);
  emit("fold:start");
  const consolidation = await consolidateLedger(foldEvidence(evidenceRecords, { minGapEvidence: floor }), {
    invoke,
    stateDir,
    runId,
    minGapEvidence: floor,
  });
  saveOpenGaps(stateDir, consolidation.openGaps);
  const { ledger } = consolidation;
  writeJson(path.join(stateDir, "ledger.json"), ledger);
  emit("fold:done", { clusters: ledger.clusters.length, eligible: ledger.clusters.filter((c) => c.eligible).length });

  const proposal = await propose({
    stateDir,
    runId,
    ledger,
    evidenceRecords,
    soul,
    floor,
    invoke,
    analyzer,
    consolidation,
    harnessSummary: Object.entries(perHarness).map(([h, n]) => `${h} ${n}`).join(", ") || "none",
    emit,
    stats: {
      transcripts: transcripts.length,
      analyzed: tally.ok,
      skipped: tally.skipped,
      failed: tally.failed,
    },
  });

  persistCursor({ stateDir, proposal, records, transcripts, analyzed, discovery });
  return proposal;
}
