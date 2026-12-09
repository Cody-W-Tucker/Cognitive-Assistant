import { assertMinGapEvidence, normalizeQuote, shortHash } from "./state.js";

function addGap(groups, sessionId, gap) {
  const key = normalizeQuote(gap.quote || gap.mistake);
  if (!key) return;
  if (!groups.has(key)) groups.set(key, { gaps: [], sessions: new Set(), perSource: new Map() });
  const group = groups.get(key);
  group.gaps.push(gap);
  group.sessions.add(sessionId);
  if (!group.perSource.has(sessionId)) {
    group.perSource.set(sessionId, {
      quote: String(gap.quote || gap.mistake || key),
      mistake: String(gap.mistake || ""),
    });
  }
}

function foldGroups(evidenceRecords) {
  const groups = new Map();
  for (const record of (evidenceRecords || []).filter((r) => r && r.status === "ok")) {
    for (const gap of record.gaps || []) addGap(groups, record.transcriptId, gap);
  }
  return groups;
}

function clusterOf(key, group, minGapEvidence) {
  const first = group.gaps[0];
  const sources = [...group.sessions].sort();
  return {
    id: `g-${shortHash(key)}`,
    proposedInstruction: String(first.proposedInstruction || "exp-ungrouped"),
    representativeQuote: String(first.quote || first.mistake || key),
    mistake: String(first.mistake || ""),
    sources,
    count: sources.length,
    eligible: sources.length >= minGapEvidence,
    perSource: Object.fromEntries(group.perSource.entries()),
  };
}

export function foldEvidence(evidenceRecords, { minGapEvidence = 2 } = {}) {
  const floor = assertMinGapEvidence(minGapEvidence, "minGapEvidence");
  const groups = foldGroups(evidenceRecords);
  const clusters = [...groups.entries()].map(([key, group]) => clusterOf(key, group, floor));
  clusters.sort((a, b) => b.count - a.count || a.id.localeCompare(b.id));
  return { version: 1, minGapEvidence, clusters };
}
