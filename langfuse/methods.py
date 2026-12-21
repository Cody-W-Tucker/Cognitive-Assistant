"""Deterministic session discovery packets and structural contrasts (stdlib only).

Packet sessions are selected copies with ``group`` set to ``ordinary`` or
``enriched``. Enriched matches ``clue`` as a literal case-insensitive substring
in any turn input or output. Ordinary and enriched samples are separate
without-replacement draws over eligible sessions sorted by id; overlaps stay in
ordinary and are counted. Evidence, metadata, exclusions and prompts are
bounded. ``contrast`` compares exact structural metadata only, never text
semantics.
"""

from __future__ import annotations

import json
import math
import random
from collections import Counter
from datetime import datetime
from typing import Any

PACKET_SCHEMA = "cognitive-assistant.langfuse.methods.packet/1"
CONTRAST_SCHEMA = "cognitive-assistant.langfuse.methods.contrast/1"
ORDINARY = "ordinary"
ENRICHED = "enriched"
REQUIRED_TURN_FIELDS = ("trace_id", "time", "input", "output")
MAX_SAMPLE = 100
MAX_TURNS = 20
MAX_FIELD_CHARS = 2000
MAX_METADATA_CHARS = 500
MAX_METADATA_ITEMS = 32
MAX_METADATA_DEPTH = 3
MAX_EXCLUSIONS = 100
MAX_CONTROLS = 5
MAX_PROMPT_FIELD_CHARS = 800
MAX_PROMPT_CHARS = 8000

NON_COMPARABLE = {
    "id", "group", "turns", "metadata", "_truncated", "time", "timestamp", "start",
    "start_time", "starttime", "end", "end_time", "endtime", "created", "created_at",
    "createdat", "updated", "updated_at", "updatedat", "date", "duration", "latency",
    "cost", "tokens", "usage", "outcome", "outcomes", "success", "score", "scores",
    "error", "errors", "status", "result", "results", "label", "labels", "failure",
    "passed", "verdict", "tags", "gaps",
}


def _clip(text: str, limit: int) -> tuple[str, bool]:
    return (text, False) if len(text) <= limit else (text[:limit], True)


def _bounded_value(value: Any, depth: int = 0) -> tuple[Any, bool]:
    if isinstance(value, str):
        return _clip(value, MAX_METADATA_CHARS)
    if value is None or isinstance(value, bool):
        return value, False
    if isinstance(value, int):
        return value, False
    if isinstance(value, float):
        return (value, False) if math.isfinite(value) else (str(value), False)
    if isinstance(value, (list, tuple)):
        if depth >= MAX_METADATA_DEPTH:
            return None, True
        cut = len(value) > MAX_METADATA_ITEMS
        items = []
        for item in value[:MAX_METADATA_ITEMS]:
            bounded, item_cut = _bounded_value(item, depth + 1)
            items.append(bounded)
            cut = cut or item_cut
        return items, cut
    if isinstance(value, dict):
        if depth >= MAX_METADATA_DEPTH:
            return None, True
        cut = len(value) > MAX_METADATA_ITEMS
        result: dict[str, Any] = {}
        for index, (key, item) in enumerate(value.items()):
            if index >= MAX_METADATA_ITEMS:
                break
            key_text, key_cut = _clip(key if isinstance(key, str) else str(key), MAX_METADATA_CHARS)
            bounded, item_cut = _bounded_value(item, depth + 1)
            result[key_text] = bounded
            cut = cut or key_cut or item_cut
        return result, cut
    return _clip(str(value), MAX_METADATA_CHARS)[0], True


def _validate_turns(turns: Any) -> tuple[list[dict[str, Any]] | None, int, str | None, str | None]:
    if not isinstance(turns, list) or not turns:
        return None, 0, "missing_turns", None
    seen: set[str] = set()
    cleaned: list[dict[str, Any]] = []
    duplicates = 0
    for index, turn in enumerate(turns):
        if not isinstance(turn, dict):
            return None, 0, "invalid_turn", f"turns[{index}]"
        for field in REQUIRED_TURN_FIELDS:
            value = turn.get(field)
            valid = (
                isinstance(value, str) and bool(value.strip())
                if field in ("trace_id", "time")
                else isinstance(value, str)
            )
            if not valid:
                return None, 0, "missing_turn_field", f"turns[{index}].{field}"
        trace_id = turn["trace_id"]
        if trace_id in seen:
            duplicates += 1
            continue
        seen.add(trace_id)
        cleaned.append(turn)
    return cleaned, duplicates, None, None


def _collect(sessions: list[dict]) -> tuple[
    dict[str, dict[str, Any]], list[dict[str, Any]], Counter[str], int, int, int
]:
    eligible: dict[str, dict[str, Any]] = {}
    exclusions: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()
    excluded = exclusions_truncated = duplicate_turns = 0
    seen_ids: set[str] = set()
    for index, raw in enumerate(sessions):
        sid: str | None = None
        reason: str | None = None
        detail: str | None = None
        if not isinstance(raw, dict):
            reason, detail = "not_object", f"index[{index}]"
        else:
            raw_id = raw.get("id")
            sid = raw_id if isinstance(raw_id, str) and raw_id.strip() else None
            if sid is None:
                reason, detail = "missing_id", f"index[{index}]"
            elif sid in seen_ids:
                reason, detail = "duplicate_id", f"index[{index}]"
            else:
                seen_ids.add(sid)
                turns, duplicates, reason, detail = _validate_turns(raw.get("turns"))
                if turns is not None:
                    eligible[sid] = {"raw": raw, "turns": turns}
                    duplicate_turns += duplicates
                    continue
                detail = detail or f"index[{index}]"
        excluded += 1
        counts[reason] += 1
        if len(exclusions) < MAX_EXCLUSIONS:
            entry: dict[str, Any] = {"id": sid, "reason": reason}
            if detail:
                entry["detail"] = detail
            exclusions.append(entry)
        else:
            exclusions_truncated += 1
    return eligible, exclusions, counts, excluded, exclusions_truncated, duplicate_turns


def _matches_clue(turns: list[dict[str, Any]], clue: str, scope: str) -> bool:
    needle = clue.casefold()
    fields = ("input", "output") if scope == "all" else ("request",)
    return any(needle in turn[field].casefold() for turn in turns for field in fields)


def _draw(ids: list[str], eligible: dict, count: int, seed: int | str, balanced: bool) -> list[str]:
    rng = random.Random(seed)
    if not balanced:
        return rng.sample(ids, min(count, len(ids)))
    groups: dict[tuple, list[str]] = {}
    for sid in ids:
        key = tuple(eligible[sid]["raw"]["harnesses"])
        groups.setdefault(key, []).append(sid)
    for pool in groups.values():
        rng.shuffle(pool)
    chosen = []
    while groups and len(chosen) < count:
        # Randomize the partial round so small budgets do not favor the first harness.
        for key in rng.sample(list(groups), min(len(groups), count - len(chosen))):
            chosen.append(groups[key].pop())
            if not groups[key]:
                del groups[key]
    return chosen


def _pack_session(
    raw: dict[str, Any], turns: list[dict[str, Any]], group: str
) -> tuple[dict[str, Any], int, int, bool]:
    bounded_turns = []
    truncated_fields: list[str] = []
    omitted = max(0, len(turns) - MAX_TURNS)
    for turn in turns[:MAX_TURNS]:
        trace_id = turn["trace_id"]
        packed_turn: dict[str, Any] = {"trace_id": trace_id, "time": turn["time"]}
        for field in ("input", "output"):
            text, cut = _clip(turn[field], MAX_FIELD_CHARS)
            packed_turn[field] = text
            if cut:
                truncated_fields.append(f"{trace_id}.{field}")
        for key, value in turn.items():
            if key in REQUIRED_TURN_FIELDS:
                continue
            bounded, cut = _clip(value, MAX_FIELD_CHARS) if key == "request" and isinstance(value, str) else _bounded_value(value)
            packed_turn[key] = bounded
            if cut:
                truncated_fields.append(f"{trace_id}.{key}")
        bounded_turns.append(packed_turn)
    packed: dict[str, Any] = {"id": raw["id"], "group": group, "turns": bounded_turns}
    metadata_cut = False
    for key, value in raw.items():
        if key in ("id", "turns", "group"):
            continue
        bounded, cut = _bounded_value(value)
        packed[key] = bounded
        metadata_cut = metadata_cut or cut
    if omitted or truncated_fields or metadata_cut:
        packed["_truncated"] = {
            "turns_omitted": omitted, "fields": sorted(truncated_fields), "metadata": metadata_cut,
        }
    return packed, omitted, len(truncated_fields), metadata_cut


def _enriched_gaps(stats: dict[str, Any]) -> list[dict[str, Any]]:
    gaps: list[dict[str, Any]] = []
    enriched_selected = len(stats["enriched_ids"])
    if stats["clue_raw"] is not None and stats["clue_text"] is None:
        gaps.append({"kind": "clue_empty", "note": "Clue was blank; no enriched sample drawn."})
    if stats["clue_text"] is None:
        gaps.append({"kind": "enriched_not_requested", "note": "No clue provided; no enriched sample drawn."})
        return gaps
    if not stats["matching_ids"]:
        gaps.append({"kind": "enriched_no_matches", "clue": stats["clue_text"]})
    if stats["overlap_ids"]:
        gaps.append({"kind": "enriched_overlap_deduplicated", "count": len(stats["overlap_ids"])})
    if enriched_selected < stats["effective"]:
        gaps.append({
            "kind": "enriched_shortfall", "requested": stats["effective"],
            "selected": enriched_selected, "matches": len(stats["matching_ids"]),
            "overlap": len(stats["overlap_ids"]),
        })
    return gaps


def _discover_gaps(stats: dict[str, Any]) -> list[dict[str, Any]]:
    gaps: list[dict[str, Any]] = []
    ordinary_selected = len(stats["ordinary_ids"])
    if stats["excluded"]:
        gaps.append({
            "kind": "excluded_sessions", "count": stats["excluded"],
            "reasons": dict(sorted(stats["exclusion_counts"].items())),
            "note": "Excluded sessions had missing or invalid telemetry, not negative outcomes.",
        })
    gaps.extend(_enriched_gaps(stats))
    if stats["effective"] != stats["sample"]:
        gaps.append({"kind": "sample_capped", "requested": stats["sample"], "effective": stats["effective"]})
    if ordinary_selected < stats["effective"]:
        gaps.append({
            "kind": "ordinary_shortfall", "requested": stats["effective"],
            "selected": ordinary_selected, "eligible": stats["eligible"],
        })
    if stats["excluded"] and stats["exclusions_truncated"]:
        gaps.append({"kind": "exclusions_truncated", "omitted": stats["exclusions_truncated"]})
    if stats["omitted_turns"] or stats["truncated_fields"] or stats["metadata_truncated"]:
        gaps.append({
            "kind": "evidence_truncated", "turns_omitted": stats["omitted_turns"],
            "fields": stats["truncated_fields"], "metadata_sessions": stats["metadata_truncated"],
        })
    if not stats["packet_sessions"]:
        gaps.append({"kind": "no_sessions_selected"})
    return gaps


def _pack_selected(
    eligible: dict[str, dict[str, Any]], ordinary_ids: set[str], enriched_ids: set[str]
) -> tuple[list[dict[str, Any]], int, int, int]:
    packet_sessions: list[dict[str, Any]] = []
    omitted_total = truncated_total = metadata_total = 0
    for group, ids in ((ORDINARY, sorted(ordinary_ids)), (ENRICHED, sorted(enriched_ids))):
        for sid in ids:
            record = eligible[sid]
            packed, omitted, truncated, metadata_cut = _pack_session(record["raw"], record["turns"], group)
            packet_sessions.append(packed)
            omitted_total += omitted
            truncated_total += truncated
            metadata_total += int(metadata_cut)
    return packet_sessions, omitted_total, truncated_total, metadata_total


def _build_groups(stats: dict[str, Any]) -> dict[str, Any]:
    ordinary_ids, enriched_ids = stats["ordinary_ids"], stats["enriched_ids"]
    has_clue = stats["clue_text"] is not None
    return {
        ORDINARY: {
            "requested": stats["sample"], "effective_requested": stats["effective"],
            "selected": len(ordinary_ids), "ids": ordinary_ids,
        },
        ENRICHED: {
            "requested": stats["sample"] if has_clue else 0,
            "effective_requested": stats["effective"] if has_clue else 0,
            "clue": stats["clue_text"], "matches": len(stats["matching_ids"]),
            "overlap_with_ordinary": len(stats["overlap_ids"]),
            "selected": len(enriched_ids), "ids": enriched_ids,
        },
    }


def _build_coverage(stats: dict[str, Any]) -> dict[str, Any]:
    return {
        "input_sessions": stats["input_sessions"], "eligible_sessions": stats["eligible"],
        "excluded_sessions": stats["excluded"],
        "exclusion_reasons": dict(sorted(stats["exclusion_counts"].items())),
        "eligible_turns": stats["eligible_turns"], "duplicate_turns_dropped": stats["duplicate_turns"],
        "selected_sessions": len(stats["packet_sessions"]), "selected_turns": stats["selected_turns"],
        "group_sizes": {
            ORDINARY: len(stats["ordinary_ids"]), ENRICHED: len(stats["enriched_ids"]),
        },
        "clue_matches": len(stats["matching_ids"]),
        "clue_overlap_with_ordinary": len(stats["overlap_ids"]),
        "truncated_turns": stats["omitted_turns"], "truncated_fields": stats["truncated_fields"],
        "metadata_truncated_sessions": stats["metadata_truncated"],
    }


def _build_provenance(stats: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": PACKET_SCHEMA, "method": "discover", "seed": stats["seed"],
        "sample": stats["sample"], "effective_sample": stats["effective"],
        "clue": stats["clue_text"], "clue_provided": stats["clue_raw"] is not None,
        "rules": {
            "eligibility": "Session must have a unique non-empty string id and a non-empty turn list with trace_id, time, input and output fields; duplicate turn trace_ids keep the first turn.",
            ORDINARY: "Uniform random sample without replacement from eligible sessions sorted by id.",
            ENRICHED: "Uniform random sample without replacement from eligible sessions matching the clue as a literal case-insensitive substring in turn input or output, excluding sessions already selected as ordinary.",
            "deduplication": "Session ids are unique across selected groups; overlapping enriched matches stay in the ordinary sample and are counted.",
            "prevalence": "Estimate prevalence from the ordinary sample alone; do not pool enriched sessions into ordinary estimates.",
        },
        "bounds": {
            "max_sample": MAX_SAMPLE, "max_turns": MAX_TURNS, "max_field_chars": MAX_FIELD_CHARS,
            "max_metadata_chars": MAX_METADATA_CHARS, "max_metadata_items": MAX_METADATA_ITEMS,
            "max_metadata_depth": MAX_METADATA_DEPTH, "max_exclusions": MAX_EXCLUSIONS,
        },
        "selected_ids": {ORDINARY: stats["ordinary_ids"], ENRICHED: stats["enriched_ids"]},
    }


def discover(sessions: list[dict], sample: int, seed: int, clue: str | None, *,
             balanced: bool = False, scope: str = "all") -> dict:
    """Build a reproducible, bounded evidence packet from session records."""
    if not isinstance(sessions, list):
        raise ValueError("sessions must be a list")
    if isinstance(sample, bool) or not isinstance(sample, int) or sample < 0:
        raise ValueError("sample must be a non-negative integer")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if clue is not None and not isinstance(clue, str):
        raise ValueError("clue must be a string or None")
    clue_text = clue if isinstance(clue, str) and clue.strip() else None
    eligible, exclusions, exclusion_counts, excluded_total, exclusions_truncated, duplicate_turns = _collect(sessions)
    effective = min(sample, MAX_SAMPLE)
    eligible_ids = sorted(eligible)
    ordinary_list = _draw(eligible_ids, eligible, effective, seed, balanced)
    ordinary_ids = set(ordinary_list)
    matching_ids = (
        [sid for sid in eligible_ids if _matches_clue(eligible[sid]["turns"], clue_text, scope)]
        if clue_text is not None
        else []
    )
    overlap_ids = [sid for sid in matching_ids if sid in ordinary_ids]
    available = [sid for sid in matching_ids if sid not in ordinary_ids]
    enriched_list = _draw(available, eligible, effective, f"{seed}:{ENRICHED}", balanced)
    enriched_ids = set(enriched_list)
    packet_sessions, omitted_total, truncated_total, metadata_total = _pack_selected(
        eligible, ordinary_ids, enriched_ids
    )
    if clue_text:
        matches = set(matching_ids)
        for session in packet_sessions:
            session["_clue_match"] = session["id"] in matches
    stats = {
        "input_sessions": len(sessions), "sample": sample, "effective": effective, "seed": seed,
        "clue_raw": clue, "clue_text": clue_text, "eligible": len(eligible),
        "eligible_turns": sum(len(record["turns"]) for record in eligible.values()),
        "excluded": excluded_total, "exclusion_counts": exclusion_counts,
        "exclusions_truncated": exclusions_truncated, "duplicate_turns": duplicate_turns,
        "ordinary_ids": sorted(ordinary_ids), "enriched_ids": sorted(enriched_ids),
        "matching_ids": matching_ids, "overlap_ids": overlap_ids, "packet_sessions": packet_sessions,
        "selected_turns": sum(len(session["turns"]) for session in packet_sessions),
        "omitted_turns": omitted_total, "truncated_fields": truncated_total,
        "metadata_truncated": metadata_total,
    }
    provenance = _build_provenance(stats)
    provenance.update(clue_scope=scope, stratified=balanced)
    rules = provenance["rules"]
    if balanced:
        rules[ORDINARY] = "Randomized round robin across harness combinations, without replacement."
        rules[ENRICHED] = "Same draw over literal clue matches outside the ordinary sample."
        rules["prevalence"] = "Do not pool strata without weighting for the sampling design."
    if scope == "request":
        rules[ENRICHED] = "Request excerpts only, excluding ordinary IDs; same draw as ordinary."
    return {
        "schema": PACKET_SCHEMA, "sessions": packet_sessions, "groups": _build_groups(stats),
        "provenance": provenance, "coverage": _build_coverage(stats),
        "gaps": _discover_gaps(stats), "exclusions": exclusions,
    }


def _canonical(value: Any) -> str | None:
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError):
        return None


def _comparison_fields(session: dict[str, Any]) -> dict[str, tuple[str, Any]]:
    fields: dict[str, tuple[str, Any]] = {}

    def add(key: str, value: Any) -> None:
        lowered = key.lower().removeprefix("metadata.")
        if lowered in NON_COMPARABLE or lowered.startswith("_"):
            return
        canonical = _canonical(value)
        if canonical is not None:
            fields[key] = (canonical, value)

    for key, value in session.items():
        if isinstance(key, str) and key.lower() != "metadata":
            add(key, value)
    metadata = session.get("metadata")
    if isinstance(metadata, dict):
        for key, value in metadata.items():
            if isinstance(key, str):
                add(f"metadata.{key}", value)
    return fields


def _compare(candidate: dict[str, Any], other: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    candidate_fields = _comparison_fields(candidate)
    other_fields = _comparison_fields(other)
    matched: dict[str, Any] = {}
    for key, (canonical, display) in candidate_fields.items():
        if key not in other_fields or other_fields[key][0] != canonical:
            return False, {}
        matched[key] = display
    return True, matched


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _first_time(session: dict[str, Any]) -> datetime | None:
    turns = session.get("turns")
    if not isinstance(turns, list):
        return None
    parsed = [
        moment for turn in turns if isinstance(turn, dict)
        for moment in [_parse_time(turn.get("time"))] if moment is not None
    ]
    aware = [moment for moment in parsed if moment.tzinfo is not None]
    naive = [moment for moment in parsed if moment.tzinfo is None]
    return min(aware) if aware else min(naive) if naive else None


def _time_gap(first: dict[str, Any], second: dict[str, Any]) -> float | None:
    left, right = _first_time(first), _first_time(second)
    if left is None or right is None or (left.tzinfo is None) != (right.tzinfo is None):
        return None
    return abs((left - right).total_seconds())


def _turn_count(session: dict[str, Any]) -> int:
    turns = session.get("turns")
    return len(turns) if isinstance(turns, list) else 0


def _select_controls(
    candidate: dict[str, Any], pool: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], int]:
    candidate_id, candidate_turns = candidate["id"], _turn_count(candidate)
    ranked = []
    for other in pool:
        if other.get("id") == candidate_id:
            continue
        comparable, matched = _compare(candidate, other)
        if not comparable:
            continue
        turn_delta = abs(candidate_turns - _turn_count(other))
        gap = _time_gap(candidate, other)
        sort_gap = gap if gap is not None else float("inf")
        ranked.append((-len(matched), turn_delta, sort_gap, str(other.get("id")), other, matched, gap))
    ranked.sort(key=lambda item: item[:4])
    controls = []
    for _, turn_delta, _, _, other, matched, gap in ranked[:MAX_CONTROLS]:
        entry: dict[str, Any] = {
            "id": other["id"], "group": other.get("group"), "matched": matched,
            "turn_count": _turn_count(other), "turn_count_delta": turn_delta,
        }
        if gap is not None:
            entry["time_gap_seconds"] = gap
        controls.append(entry)
    return controls, len(ranked)


def _session_matches_clue(session: dict[str, Any], clue: str | None) -> bool:
    if clue is None:
        return False
    if isinstance(session.get("_clue_match"), bool):
        return session["_clue_match"]
    needle, turns = clue.casefold(), session.get("turns")
    if not isinstance(turns, list):
        return False
    for turn in turns:
        if isinstance(turn, dict) and any(
            isinstance(turn.get(field), str) and needle in turn[field].casefold()
            for field in ("input", "output")
        ):
            return True
    return False


def _prompt_text(turn: Any) -> tuple[str, str, str, str]:
    if not isinstance(turn, dict):
        return "", "", "", ""
    values = []
    for field in ("input", "output"):
        value = turn.get(field, "")
        text = value if isinstance(value, str) else _canonical(value) or str(value)
        values.append(_clip(text, MAX_PROMPT_FIELD_CHARS)[0])
    return str(turn.get("trace_id", "")), str(turn.get("time", "")), values[0], values[1]


def _pick_turn(session: dict[str, Any], clue: str | None, request_only: bool) -> Any:
    turns = session.get("turns")
    if not isinstance(turns, list):
        return None
    valid = [turn for turn in turns if isinstance(turn, dict)]
    if request_only:
        valid = [{**turn, "input": turn["request"]} for turn in valid if turn.get("request")]
    if not valid:
        return None
    if clue is not None:
        needle = clue.casefold()
        for turn in valid:
            if any(
                isinstance(turn.get(field), str) and needle in turn[field].casefold()
                for field in (("input",) if request_only else ("input", "output"))
            ):
                return turn
    return valid[0]


def _counterfactual_prompt(
    candidate: dict[str, Any], control: dict[str, Any], matched: dict[str, Any], clue: str | None,
    request_only: bool,
) -> str | None:
    candidate_turn = _pick_turn(candidate, clue, request_only)
    control_turn = _pick_turn(control, clue, request_only)
    if candidate_turn is None or control_turn is None:
        return None
    c_trace, c_time, c_input, c_output = _prompt_text(candidate_turn)
    k_trace, k_time, k_input, k_output = _prompt_text(control_turn)
    matched_text = _canonical(matched) or "{}"
    clue_text = _canonical(clue) if clue is not None else "none"
    prompt = (
        "Compare these literal session records.\n"
        f"Candidate: {candidate['id']} group={candidate.get('group')} trace={c_trace} time={c_time}\n"
        f"INPUT:\n{c_input}\nOUTPUT:\n{c_output}\n\n"
        f"Counterfactual control: {control['id']} group={control.get('group')} trace={k_trace} time={k_time}\n"
        f"INPUT:\n{k_input}\nOUTPUT:\n{k_output}\n\n"
        f"Matched structural fields (exact): {matched_text}\n"
        f"Literal clue: {clue_text}\n"
        "If the candidate turn were replaced by the control turn, what observable differences remain? "
        "Use only the literal text above; do not infer intent, quality, or cause."
    )
    return prompt[:MAX_PROMPT_CHARS]


def _packet_clue(packet: dict[str, Any]) -> str | None:
    provenance = packet.get("provenance")
    clue = provenance.get("clue") if isinstance(provenance, dict) else None
    if not isinstance(clue, str) or not clue.strip():
        groups = packet.get("groups")
        enriched = groups.get(ENRICHED) if isinstance(groups, dict) else None
        clue = enriched.get("clue") if isinstance(enriched, dict) else None
    return clue if isinstance(clue, str) and clue.strip() else None


def _control_gaps(stats: dict[str, Any]) -> list[dict[str, Any]]:
    gaps: list[dict[str, Any]] = []
    if not stats["candidate_turns"]:
        gaps.append({"kind": "candidate_no_turns"})
    if stats["positive_group"] is None or not stats["positive_available"]:
        gaps.append({"kind": "no_comparable_positive_controls", "group": stats["positive_group"]})
    if stats["negative_group"] is None:
        gaps.append({
            "kind": "no_negative_control_group",
            "note": "No ordinary contrast group was available; no negative controls can be formed without semantic assumptions.",
        })
    elif not stats["negative_available"]:
        gaps.append({"kind": "no_comparable_negative_controls", "group": stats["negative_group"]})
    if stats["positive_available"] > stats["positive_selected"]:
        gaps.append({
            "kind": "positive_controls_truncated", "available": stats["positive_available"],
            "selected": stats["positive_selected"],
        })
    if stats["negative_available"] > stats["negative_selected"]:
        gaps.append({
            "kind": "negative_controls_truncated", "available": stats["negative_available"],
            "selected": stats["negative_selected"],
        })
    if not stats["prompts"]:
        gaps.append({"kind": "no_counterfactual_prompts"})
    return gaps


def _contrast_pools(
    packet_sessions: list[dict[str, Any]], candidate_session: dict[str, Any], clue: str | None
) -> tuple[str | None, str | None, list[dict[str, Any]], list[dict[str, Any]]]:
    groups_present = {session.get("group") for session in packet_sessions}
    candidate_group = candidate_session.get("group")
    if ENRICHED in groups_present or clue is not None:
        positive_group, negative_group = ENRICHED, ORDINARY
    else:
        positive_group = candidate_group if isinstance(candidate_group, str) else None
        negative_group = None
    positive_pool = [
        session for session in packet_sessions
        if positive_group is not None and session.get("group") == positive_group
    ]
    negative_pool = [
        session for session in packet_sessions
        if negative_group is not None and session.get("group") == negative_group
        and not _session_matches_clue(session, clue)
    ]
    return positive_group, negative_group, positive_pool, negative_pool


def contrast(packet: dict, candidate: str) -> dict:
    """Return structurally comparable controls and literal counterfactual prompts."""
    if not isinstance(packet, dict):
        raise ValueError("packet must be a dict")
    if not isinstance(candidate, str) or not candidate:
        raise ValueError("candidate must be a non-empty session id")
    sessions = packet.get("sessions")
    if not isinstance(sessions, list):
        raise ValueError("packet must contain a sessions list")
    packet_sessions = [session for session in sessions if isinstance(session, dict)]
    lookup: dict[str, dict[str, Any]] = {}
    for session in packet_sessions:
        sid = session.get("id")
        if isinstance(sid, str) and sid not in lookup:
            lookup[sid] = session
    if candidate not in lookup:
        raise ValueError(f"unknown candidate session: {candidate}")
    candidate_session = lookup[candidate]
    clue = _packet_clue(packet)
    positive_group, negative_group, positive_pool, negative_pool = _contrast_pools(
        packet_sessions, candidate_session, clue
    )
    positive_controls, positive_available = _select_controls(candidate_session, positive_pool)
    negative_controls, negative_available = _select_controls(candidate_session, negative_pool)
    prompts: list[str] = []
    for control in positive_controls + negative_controls:
        control_session = lookup.get(control["id"])
        if control_session is None:
            continue
        prompt = _counterfactual_prompt(candidate_session, control_session, control["matched"], clue,
                                        packet.get("provenance", {}).get("clue_scope") == "request")
        if prompt is not None:
            prompts.append(prompt)
    stats = {
        "candidate_turns": _turn_count(candidate_session), "positive_group": positive_group,
        "negative_group": negative_group, "positive_available": positive_available,
        "negative_available": negative_available, "positive_selected": len(positive_controls),
        "negative_selected": len(negative_controls), "prompts": len(prompts),
    }
    return {
        "schema": CONTRAST_SCHEMA, "candidate": candidate,
        "review": {c["id"]: {"include": None, "reason": ""} for c in positive_controls + negative_controls},
        "candidate_group": candidate_session.get("group"), "clue": clue,
        "positive_controls": positive_controls, "negative_controls": negative_controls,
        "counterfactual_prompts": prompts,
        "coverage": {
            "packet_sessions": len(packet_sessions), "candidate_turns": stats["candidate_turns"],
            "positive_group": positive_group, "negative_group": negative_group,
            "positive_available": positive_available, "negative_available": negative_available,
            "positive_selected": stats["positive_selected"],
            "negative_selected": stats["negative_selected"],
        },
        "gaps": _control_gaps(stats),
        "provenance": {
            "schema": CONTRAST_SCHEMA, "method": "contrast",
            "comparability": "Exact equality of structural session metadata fields present on the candidate; volatile and outcome fields are ignored.",
            "matched_fields": sorted(_comparison_fields(candidate_session)),
            "controls_rule": "Positive and negative denote sampling groups, never outcome labels or causal controls. With a clue compare enriched cases and ordinary nonmatches; otherwise compare peers. Exclude the candidate. Rank by matched fields, turn-count delta, time gap, then id.",
            "counterfactual_rule": "One literal comparison prompt per selected control; no semantic rewriting or judgment.",
            "bounds": {
                "max_controls": MAX_CONTROLS, "max_prompt_field_chars": MAX_PROMPT_FIELD_CHARS,
                "max_prompt_chars": MAX_PROMPT_CHARS,
            },
        },
    }
