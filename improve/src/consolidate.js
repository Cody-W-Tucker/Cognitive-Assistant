import path from "node:path";

import { renderPrompt } from "./prompts.js";
import { ask, assertMinGapEvidence, normalizeQuote, readJson, writeJson } from "./state.js";

const OPEN_GAPS_FILENAME = "open-gaps.json";

const observationKey = (cluster) => normalizeQuote(cluster?.representativeQuote || cluster?.mistake || "");

export function loadOpenGaps(stateDir) {
  const parsed = readJson(path.join(stateDir, OPEN_GAPS_FILENAME));
  return { version: 1, gaps: Array.isArray(parsed?.gaps) ? parsed.gaps : [] };
}

export function saveOpenGaps(stateDir, gaps) {
  writeJson(path.join(stateDir, OPEN_GAPS_FILENAME), { version: 1, updatedAt: new Date().toISOString(), gaps });
}

function openGapEntry(c) {
  const key = observationKey(c);
  const memberKeys = new Set((c.memberKeys || []).map(String));
  if (key) memberKeys.add(key);
  for (const entry of c.quoteProvenance || []) {
    const quoteKey = normalizeQuote(entry?.quote);
    if (quoteKey) memberKeys.add(quoteKey);
  }
  return {
    id: String(c.id),
    key,
    proposedInstruction: c.proposedInstruction,
    representativeQuote: c.representativeQuote,
    mistake: c.mistake,
    sources: (c.sources || []).map(String),
    count: (c.sources || []).length,
    eligible: Boolean(c.eligible),
    ...(c.mergedFrom ? { mergedFrom: [...c.mergedFrom] } : {}),
    memberIds: (c.mergedFrom || c.memberIds || [String(c.id)]).map(String),
    memberKeys: [...memberKeys].filter(Boolean),
    ...(c.perSource ? { perSource: { ...c.perSource } } : {}),
    ...(c.quoteProvenance ? { quoteProvenance: c.quoteProvenance.map((e) => ({ ...e })) } : {}),
  };
}

function absorbProvenance(perSource, quoteProvenance, member) {
  for (const [source, sighting] of Object.entries(member.perSource || {})) {
    quoteProvenance.push({ source: String(source), quote: String(sighting?.quote || ""), mistake: String(sighting?.mistake || ""), from: String(member.id) });
    if (!perSource[source]) perSource[source] = { ...sighting };
  }
  for (const entry of member.quoteProvenance || []) {
    quoteProvenance.push({ ...entry });
    if (entry?.source && !perSource[entry.source] && entry.quote) {
      perSource[entry.source] = { quote: entry.quote, mistake: entry.mistake || "" };
    }
  }
}

function addMemberKeys(gap, byMemberKey) {
  for (const memberKey of gap.memberKeys || []) {
    const normalized = normalizeQuote(memberKey);
    if (normalized) byMemberKey.set(normalized, gap);
  }
  const sightings = [...(gap.quoteProvenance || []), ...Object.values(gap.perSource || {})].map((sighting) => normalizeQuote(sighting?.quote));
  for (const normalized of sightings) {
    if (normalized && !byMemberKey.has(normalized)) byMemberKey.set(normalized, gap);
  }
}

function indexOneGap(gap, indexes) {
  const key = String(gap.key || observationKey(gap));
  if (key) indexes.byKey.set(key, gap);
  for (const id of gap.mergedFrom || gap.memberIds || []) indexes.byMemberId.set(String(id), gap);
  addMemberKeys(gap, indexes.byMemberKey);
}

function indexOpenGaps(open) {
  const indexes = {
    byId: new Map(open.map((gap) => [String(gap.id), gap])),
    byKey: new Map(),
    byMemberId: new Map(),
    byMemberKey: new Map(),
  };
  for (const gap of open) indexOneGap(gap, indexes);
  return indexes;
}

function findOpenGap(c, indexes) {
  const key = observationKey(c);
  const direct = indexes.byId.get(String(c.id));
  if (direct && key === String(direct.key || observationKey(direct))) return direct;
  if (key && indexes.byKey.has(key)) return indexes.byKey.get(key);
  if (indexes.byMemberId.has(String(c.id))) return indexes.byMemberId.get(String(c.id));
  if (key && indexes.byMemberKey.has(key)) return indexes.byMemberKey.get(key);
  return null;
}

function mergeCorroboratedCluster(cluster, match, floor) {
  const union = [...new Set([...cluster.sources, ...(match.sources || []).map(String)])].sort();
  const grew = union.length > cluster.sources.length;
  if (union.length < floor && !(grew && !cluster.eligible)) return false;
  const shouldCount = union.length >= floor && (grew || !cluster.corroboratedOpenGap);
  const perSource = { ...(cluster.perSource || {}) };
  const quoteProvenance = [...(cluster.quoteProvenance || [])];
  absorbProvenance(perSource, quoteProvenance, match);
  if (union.length >= floor) {
    if (grew && !cluster.eligible) cluster.openGapPromotedSingleton = true;
    cluster.corroboratedOpenGap = true;
  }
  cluster.sources = union;
  cluster.count = union.length;
  cluster.eligible = union.length >= floor;
  if (Object.keys(perSource).length) cluster.perSource = perSource;
  if (quoteProvenance.length) cluster.quoteProvenance = quoteProvenance;
  return shouldCount;
}

export function corroborateOpenGaps(ledger, persisted, { minGapEvidence = 2 } = {}) {
  const floor = assertMinGapEvidence(minGapEvidence, "minGapEvidence");
  const clusters = (ledger?.clusters || []).map((c) => ({ ...c, sources: (c.sources || []).map(String) }));
  const open = Array.isArray(persisted?.gaps) ? persisted.gaps : [];
  const indexes = indexOpenGaps(open);
  let corroborated = 0;
  for (const c of clusters) {
    const match = findOpenGap(c, indexes);
    if (!match) continue;
    if (mergeCorroboratedCluster(c, match, floor)) corroborated += 1;
  }
  return { clusters, corroborated };
}

function renderGapEntries(clusters) {
  return (clusters || [])
    .map((c) => {
      const flat = String(c.mistake || "").replace(/\s+/g, " ").trim();
      const mistake = flat.length > 160 ? `${flat.slice(0, 160)}...` : flat;
      return `[${c.id}] (sessions=${(c.sources || []).length}) ${c.proposedInstruction}${mistake ? `\n    mistake: ${mistake}` : ""}`;
    })
    .join("\n");
}

function buildConsolidatePrompt(ledger) {
  return renderPrompt("consolidate", { GAP_ENTRIES: renderGapEntries(ledger?.clusters) || "(none)" });
}

function parseMergeGroup(group, known, claimed) {
  if (!Array.isArray(group)) return null;
  const ids = group
    .map((raw) => typeof raw === "string" ? raw.trim() : "")
    .filter((id, index, all) => id && known.has(id) && !claimed.has(id) && all.indexOf(id) === index);
  if (ids.length < 2) return null;
  for (const id of ids) claimed.add(id);
  return ids;
}

export function parseConsolidateResult(parsed, ledger) {
  const known = new Set((ledger?.clusters || []).map((c) => String(c?.id)));
  if (!Array.isArray(parsed?.merges)) return [];
  const claimed = new Set();
  return parsed.merges.map((group) => parseMergeGroup(group, known, claimed)).filter(Boolean);
}

export function mergeClusters(ledger, groups, { minGapEvidence = 2 } = {}) {
  const floor = assertMinGapEvidence(minGapEvidence, "minGapEvidence");
  const byId = new Map((ledger?.clusters || []).map((c) => [String(c.id), c]));
  const groupOf = new Map();
  for (const group of groups || []) for (const id of group) groupOf.set(String(id), group);
  const out = [];
  for (const c of ledger?.clusters || []) {
    const group = groupOf.get(String(c.id));
    if (!group) {
      out.push(c);
      continue;
    }
    if (group[0] !== String(c.id)) continue;
    const members = group.map((id) => byId.get(String(id))).filter(Boolean);
    const sources = [...new Set(members.flatMap((m) => m.sources || []))].sort();
    const perSource = {};
    const quoteProvenance = [];
    for (const m of members) absorbProvenance(perSource, quoteProvenance, m);
    const canonical = members.reduce((best, m) =>
      String(m.proposedInstruction || "").length < String(best.proposedInstruction || "").length ? m : best,
    );
    out.push({
      ...canonical,
      sources,
      count: sources.length,
      eligible: sources.length >= floor,
      perSource,
      quoteProvenance,
      mergedFrom: group.slice(),
      memberIds: group.slice(),
      memberKeys: [...new Set(members.map(observationKey).filter(Boolean))],
    });
  }
  out.sort((a, b) => b.count - a.count || String(a.id).localeCompare(String(b.id)));
  return { ...ledger, clusters: out };
}

export async function consolidateLedger(ledger, { invoke, stateDir, runId, minGapEvidence = 2 }) {
  const floor = assertMinGapEvidence(minGapEvidence, "minGapEvidence");
  const persisted = loadOpenGaps(stateDir);
  const { clusters, corroborated } = corroborateOpenGaps(ledger, persisted, { minGapEvidence: floor });
  const working = { ...ledger, clusters };
  const openNote = corroborated ? ` open-gap corroboration merged ${corroborated} singleton/eligible gap(s) before the floor.` : "";
  const finish = (final, merged, note, extra = {}) => {
    const snapshot = new Map(persisted.gaps.map((g) => [String(g.id || g.key), { ...g }]));
    for (const c of [...clusters, ...final.clusters]) snapshot.set(String(c.id), openGapEntry(c));
    return { ledger: final, openGaps: [...snapshot.values()], merged, note: `${note}${openNote}`.trim(), ...extra };
  };
  if (clusters.length < 2) {
    return finish(working, corroborated, "consolidation skipped: fewer than two open gaps.", { skipped: "fewer than two open gaps" });
  }
  let reply;
  try {
    const prompt = buildConsolidatePrompt(working);
    reply = await ask(invoke, "consolidate", prompt, { ledger: working }, { stateDir, runId });
  } catch (err) {
    return finish(working, 0, `consolidation failed (${err.message}); continuing with exact observation identity for this run.`, { failed: err.message });
  }
  if (!Array.isArray(reply?.merges)) {
    return finish(working, 0, "consolidation returned no parseable merge list; continuing with exact observation identity for this run.", { failed: "no parseable merge list" });
  }
  const groups = parseConsolidateResult(reply, working);
  if (!groups.length) {
    return finish(working, 0, "consolidation returned no valid merges; continuing with exact observation identity for this run.");
  }
  const mergedLedger = mergeClusters(working, groups, { minGapEvidence: floor });
  const mergedCount = groups.reduce((n, g) => n + g.length - 1, 0) + corroborated;
  return finish(mergedLedger, mergedCount, `consolidation merged ${groups.length} group(s).`);
}
