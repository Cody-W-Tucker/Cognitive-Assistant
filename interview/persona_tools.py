"""Persona capabilities exposed to the shared interview CLI."""

from __future__ import annotations

import contextlib
import hashlib
import io
import uuid
from pathlib import Path
from typing import Any, Callable

from core import (
    adjustment_review,
    adjustments,
    blind,
    compile,
    compile_runs,
    confirmation,
    doctor,
    evidence,
    interview,
    paths,
    predictions,
    publish,
    situations,
    viability,
)
from core.config import get_profile, list_profiles
from core.predictions import MAIN_AGENT
from interview import persona_schema, persona_workers

PROFILES = list_profiles()
_BLIND_STATE_FIELDS = (
    "run", "cases", "held_out", "replay_passed", "judged",
    "soul_matched", "control_matched", "held_out_judged",
    "held_out_soul_matched", "held_out_control_matched", "passed",
)
_BLIND_VALIDATION_FIELDS = (*_BLIND_STATE_FIELDS, "previous_run", "regressions")
_CONFIRMATION_FIELDS = (
    "state", "passed", "outcome", "run", "cases", "expected_cases",
    "candidate_matched", "baseline_matched", "regressions",
    "paired_opportunities", "relevant_opportunities",
    "baseline_repeat_objections", "candidate_repeat_objections", "relative_reduction",
    "correctness_regressions", "completion_regressions",
    "attempts_remaining", "reason",
)


def _required(args: dict[str, Any], key: str) -> str:
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a non-empty string")
    return value


def _profile(args: dict[str, Any], *, required: bool = False) -> str | None:
    value = args.get("profile")
    if value is None and not required:
        return None
    if value not in PROFILES:
        raise ValueError(f"profile must be one of {', '.join(PROFILES)}")
    return value


def _quiet(function: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*args, **kwargs)


def _override_path() -> Path:
    return paths.ca_home() / "ledger" / "persona-overrides.jsonl"


def _overrides(profile: str | None = None) -> list[dict[str, Any]]:
    rows = []
    for row in paths.read_jsonl(_override_path()):
        if not isinstance(row, dict):
            continue
        if not all(isinstance(row.get(key), str) and row[key].strip() for key in ("id", "created_at", "reason", "author")):
            continue
        if profile is not None and row.get("profile") not in (None, profile):
            continue
        rows.append(row)
    return rows


def _latest_override(profile: str | None = None) -> dict[str, Any] | None:
    rows = _overrides(profile)
    return rows[-1] if rows else None


def _validation_snapshot() -> dict[str, Any]:
    health = doctor.report()
    blind_summary: dict[str, Any] = {}
    confirmation_summary: dict[str, Any] = {}
    for name in PROFILES:
        result = blind.results(name)
        blind_summary[name] = {key: result[key] for key in _BLIND_VALIDATION_FIELDS}
        confirmed = confirmation.results(name)
        confirmation_summary[name] = {key: confirmed[key] for key in _CONFIRMATION_FIELDS}
    passed = health["current_stage"] == "complete" and not any(health["corrupt_lines"].values())
    return {
        "passed": passed,
        "current_stage": health["current_stage"],
        "corrupt_lines": health["corrupt_lines"],
        "blind": blind_summary,
        "confirmation": confirmation_summary,
    }


def _state(args: dict[str, Any]) -> dict[str, Any]:
    profile = _profile(args)
    health = doctor.report(profile)
    validation = _validation_snapshot()
    evidence_rows = evidence.current_records()
    known = {row["id"] for row in evidence_rows}
    matched = predictions.matched_roots()
    situation_rows = situations.current_records()
    profiles: dict[str, Any] = {}
    for name in PROFILES:
        if profile is not None and name != profile:
            continue
        mine_situations = [row for row in situation_rows if row.get("profile") in (None, name)]
        states = [situations.state(row, known, matched) for row in mine_situations]
        mine_evidence = [row for row in evidence_rows if row.get("profile") in (None, name)]
        mine_predictions = predictions.predictions(name)
        run = compile_runs.active_run(name)
        complete, unfinished = compile_runs.candidates(run) if run is not None else ([], [])
        result = validation["blind"][name]
        confirmed = validation["confirmation"][name]
        used = {category for row in mine_situations for category in row.get("categories", [])}
        profiles[name] = {
            "evidence": len(mine_evidence),
            "situations": {value: states.count(value) for value in situations.STATES},
            "open": [
                {
                    "root": row["root"],
                    "summary": row["summary"],
                    "hypothetical": row.get("hypothetical", ""),
                    "categories": row.get("categories", []),
                    "grade": situations.grade(row),
                }
                for row, value in zip(mine_situations, states, strict=True)
                if value == "hypothetical"
            ],
            "predictions": {
                "total": len(mine_predictions),
                "unchecked": sum(row["check"] is None for row in mine_predictions),
            },
            "viability": {"status": viability.status(name), "current": viability.current(name)},
            "compile": {
                "run": str(run) if run is not None else None,
                "candidates": len(complete),
                "unfinished": [path.name for path in unfinished],
            },
            "blind": {key: result[key] for key in _BLIND_STATE_FIELDS},
            "confirmation": {key: confirmed[key] for key in _CONFIRMATION_FIELDS},
            "unseeded": [category for category in interview.seeds(name) if category not in used],
        }
    notes = interview.note_lines()
    uncovered = interview.uncovered_ranges()
    return {
        "current_stage": health["current_stage"],
        "stages": health["stages"],
        "corrupt_lines": health["corrupt_lines"],
        "notes": {
            "source": paths.INTERVIEW_NOTES_SOURCE,
            "path": str(paths.INTERVIEW_NOTES_PATH),
            "lines": len(notes[1]) if notes else 0,
            "pending_entries": [f"{first}-{last}" for first, last in uncovered],
        },
        "profiles": profiles,
        "override": _latest_override(profile),
        "finish": _finish_summary({}, validation=validation)["finish"],
    }


def _seeds(args: dict[str, Any]) -> dict[str, Any]:
    profile = _profile(args, required=True)
    assert profile is not None
    return {"profile": profile, "categories": interview.seeds(profile)}


def _quoted_answer(answer: str) -> str:
    return "\n".join(
        f"> {line.rstrip()}" if line.strip() else ">"
        for line in answer.strip().splitlines()
    )


def _case_direction(case: dict[str, Any], direction: str, evidence: list[str]) -> dict[str, Any]:
    entry = (case.get("compass") or {}).get(direction) or {}
    if entry.get("status") in ("found", "none found") and str(entry.get("findings") or "").strip():
        findings = entry["findings"].strip()
        sources = [item for item in entry.get("sources") or [] if isinstance(item, str) and item.strip()]
        if entry["status"] == "found" and not sources:
            return {"findings": "", "evidence": [], "status": "needs research"}
        if sources:
            findings += " Sources: " + "; ".join(sources) + "."
        return {"findings": findings, "evidence": evidence if entry["status"] == "found" else [], "status": entry["status"]}
    return {"findings": "", "evidence": [], "status": "needs research"}


def _record_lesson(args: dict[str, Any]) -> dict[str, Any]:
    from interview import tools as core_tools

    case_id = _required(args, "case_id")
    profile = _profile(args, required=True)
    assert profile is not None
    author = _required(args, "author")
    roots = args.get("roots", [])
    if not isinstance(roots, list) or any(
        not isinstance(root, str) or not root.strip() for root in roots
    ):
        raise ValueError("roots must be an array of situation roots")
    requested_categories = args.get("categories")
    if requested_categories is not None:
        if (
            not isinstance(requested_categories, list)
            or not requested_categories
            or any(
                not isinstance(item, str) or not item.strip()
                for item in requested_categories
            )
        ):
            raise ValueError("categories must be a non-empty array of seed categories")
    case = core_tools.call_core("case_get", {"case_id": case_id})
    verdict = case.get("verdict") if isinstance(case.get("verdict"), dict) else {}
    holds = bool(verdict.get("holds"))
    override = (
        case.get("status") == "closed"
        and case.get("outcome") == "held"
        and isinstance(case.get("override_by"), str)
        and bool(case["override_by"].strip())
        and isinstance(case.get("override_reason"), str)
        and bool(case["override_reason"].strip())
    )
    if not holds and not override:
        raise ValueError(
            "case does not hold and was not closed held with a person override"
        )
    basis = "person_override" if override and not holds else "holds"
    revisions = case.get("lesson_revisions") or []
    if (
        not revisions
        or not isinstance(revisions[-1], dict)
        or not isinstance(revisions[-1].get("text"), str)
        or not revisions[-1]["text"].strip()
    ):
        raise ValueError("case has no lesson revision to record")
    lesson = revisions[-1]
    lesson_text = lesson["text"]
    revision = lesson.get("revision", 0)
    override_info = (
        {
            "by": case["override_by"].strip(),
            "reason": case["override_reason"].strip(),
        }
        if override
        else None
    )
    seed_categories = interview.seeds(profile)
    if requested_categories is None:
        categories: list[str] = []
        if roots:
            for row in situations.current_records():
                if row.get("profile") in (None, profile) and (
                    row.get("id") in roots or row.get("root") in roots
                ):
                    for category in row.get("categories", []):
                        if category not in categories:
                            categories.append(category)
        if not categories:
            categories = list(seed_categories)
    else:
        categories = list(dict.fromkeys(item.strip() for item in requested_categories))
    unknown = [item for item in categories if item not in seed_categories]
    if unknown:
        raise ValueError(
            "unknown questionnaire categories: " + ", ".join(unknown)
        )
    ledger = paths.ca_home() / "ledger" / "persona-lessons.jsonl"
    with paths.ledger_lock(ledger):
        for row in paths.read_jsonl(ledger):
            if (
                isinstance(row, dict)
                and row.get("case_id") == case_id
                and row.get("situation_id")
                and isinstance(row.get("note_sources"), list)
                and isinstance(row.get("evidence_ids"), list)
            ):
                return row
        account_entries = [
            row for row in case.get("account", [])
            if isinstance(row, dict)
            and isinstance(row.get("text"), str)
            and row["text"].strip()
        ]
        answered = [
            row for row in case.get("hypotheticals", [])
            if isinstance(row, dict)
            and isinstance(row.get("text"), str)
            and row["text"].strip()
            and isinstance(row.get("answer"), dict)
            and isinstance(row["answer"].get("text"), str)
            and row["answer"]["text"].strip()
        ]
        note_specs: list[dict[str, Any]] = []
        for index, entry in enumerate(account_entries):
            note_specs.append(
                {
                    "kind": "account",
                    "receipt": f"persona_record_lesson:{case_id}:account:{index}",
                    "title": "Persona account",
                    "question": case["situation"],
                    "answer": entry["text"],
                    "reading": lesson_text,
                }
            )
        for row in answered:
            note_specs.append(
                {
                    "kind": "hypothetical",
                    "receipt": f"persona_record_lesson:{case_id}:hypothetical:{row.get('id')}",
                    "title": "Persona hypothetical",
                    "question": row["text"],
                    "answer": row["answer"]["text"],
                    "reading": lesson_text,
                }
            )
        if not note_specs:
            raise ValueError(
                "case has no account entry or answered hypothetical to record as evidence"
            )
        sources = []
        for spec in note_specs:
            source = interview.add_entry(
                roots,
                spec["title"],
                spec["question"],
                spec["answer"],
                spec["reading"],
                True,
                receipt=spec["receipt"],
            )
            spec["source"] = source
            sources.append(source)
        evidence_rows = []
        for spec in note_specs:
            prefix = "Account" if spec["kind"] == "account" else "Hypothetical answer"
            claim = f"{prefix}: {' '.join(spec['answer'].split())}"
            if len(claim) > 300:
                claim = claim[:297].rstrip() + "..."
            evidence_rows.append(
                {
                    "profile": profile,
                    "claim": claim,
                    "source": spec["source"],
                    "quote": _quoted_answer(spec["answer"]),
                    "author": author,
                }
            )
        by_key = {
            (row.get("claim"), row.get("source"), row.get("quote")): row
            for row in evidence.current_records()
        }
        missing = []
        for row in evidence_rows:
            key = (row["claim"], row["source"], row["quote"])
            if key not in by_key and row not in missing:
                missing.append(row)
        if missing:
            for row in evidence.add(missing):
                by_key[(row["claim"], row["source"], row["quote"])] = row
        evidence_ids = [
            by_key[(row["claim"], row["source"], row["quote"])]["id"]
            for row in evidence_rows
        ]
        account_ids = [
            evidence_id
            for spec, evidence_id in zip(note_specs, evidence_ids, strict=True)
            if spec["kind"] == "account"
        ]
        hypothetical_ids = [
            evidence_id
            for spec, evidence_id in zip(note_specs, evidence_ids, strict=True)
            if spec["kind"] == "hypothetical"
        ]
        existing = next(
            (
                row for row in situations.current_records()
                if row.get("case_id") == case_id
            ),
            None,
        )
        if existing is not None:
            situation_id = existing["id"]
            situation_root = existing["root"]
        else:
            situation_text = str(case.get("situation") or "").strip()
            if not situation_text:
                raise ValueError("case has no situation text to record")
            account_findings = " ".join(
                row["text"].strip() for row in account_entries
            )
            north = _case_direction(case, "north", account_ids) if (case.get("compass") or {}).get("north") else (
                {
                    "findings": account_findings,
                    "evidence": account_ids,
                    "status": "found",
                }
                if account_findings
                else {"findings": "", "evidence": [], "status": "needs research"}
            )
            south = (
                _case_direction(case, "south", hypothetical_ids or account_ids)
                if (case.get("compass") or {}).get("south")
                else {
                    "findings": lesson_text,
                    "evidence": hypothetical_ids or account_ids,
                    "status": "found",
                }
            )
            reason = (
                f"Held interview lesson from case {case_id} "
                f"(lesson revision {revision})."
            )
            if override_info:
                reason += (
                    f" Person override by {override_info['by']}: "
                    f"{override_info['reason']}"
                )
            record = {
                "profile": profile,
                "summary": situation_text,
                "translation": lesson_text,
                "compass": {
                    "north": north,
                    "west": _case_direction(case, "west", []),
                    "east": _case_direction(case, "east", hypothetical_ids),
                    "south": south,
                },
                "grade": 0,
                "grade_reason": situations.PENDING,
                "reason": reason,
                "model": "persona_record_lesson",
                "categories": categories,
                "hypothetical": (
                    situation_text
                    if situation_text.endswith("?")
                    else f"How would you approach this situation: {situation_text}?"
                ),
                "author": author,
                "case_id": case_id,
            }
            created = _situation({"action": "add", "record": record})
            situation_id = created["id"]
            situation_root = situation_id
        result = {
            "case_id": case_id,
            "profile": profile,
            "basis": basis,
            "holds": holds,
            "override": override_info,
            "lesson_revision": revision,
            "lesson": lesson_text,
            "note_sources": sources,
            "evidence_ids": evidence_ids,
            "situation_id": situation_id,
            "situation_root": situation_root,
            "created_at": paths.utc_now(),
        }
        paths.append_jsonl(ledger, [result])
        return result


def _evidence(args: dict[str, Any]) -> dict[str, Any]:
    action = _required(args, "action")
    if action == "add":
        created = evidence.add(args.get("records"))
        return {"created": created, "ids": [row["id"] for row in created]}
    if action == "list":
        profile = _profile(args)
        rows = evidence.current_records()
        if profile is not None:
            rows = [row for row in rows if row.get("profile") in (None, profile)]
        if args.get("unlinked"):
            situation_rows = situations.current_records()
            if profile is not None:
                situation_rows = [
                    row for row in situation_rows if row.get("profile") in (None, profile)
                ]
            linked = {
                identifier
                for row in situation_rows
                for direction in situations.DIRECTIONS
                for identifier in row["compass"][direction]["evidence"]
            }
            rows = [row for row in rows if row["id"] not in linked]
        return {"records": rows}
    if action == "check":
        ids = args.get("ids")
        if ids is not None and (not isinstance(ids, list) or any(not isinstance(item, str) or not item for item in ids)):
            raise ValueError("ids must be an array of evidence IDs")
        current = evidence.current_records()
        selected = [row for row in current if not ids or row["id"] in ids]
        results = []
        failed = []
        for row in selected:
            try:
                verified = evidence.verify(row["source"], row["quote"])
                results.append({"id": row["id"], "verified": verified})
            except ValueError as error:
                results.append({"id": row["id"], "verified": False, "error": str(error)})
                failed.append(row["id"])
        if ids:
            known = {row["id"] for row in current}
            for identifier in ids:
                if identifier not in known:
                    results.append({"id": identifier, "verified": False, "error": "not a current evidence id"})
                    failed.append(identifier)
        return {"ok": not failed, "results": results, "failed": failed}
    raise ValueError("action must be add, list, or check")


def _situation(args: dict[str, Any]) -> dict[str, Any]:
    action = _required(args, "action")
    if action == "add":
        validated = situations.validate(args.get("record"))
        with paths.ledger_lock(evidence.ledger_path()), paths.ledger_lock(situations.ledger_path()):
            evidence_map = {row["id"]: row for row in evidence.current_records()}
            situations._validate_evidence_links(validated["compass"], set(evidence_map))
            situations.check_new(
                validated,
                situations.stored_records(),
                {row["id"]: row for row in evidence.all_records()},
            )
            if validated.get("supersedes"):
                previous = next(
                    (row for row in situations.current_records() if row.get("id") == validated["supersedes"]),
                    None,
                )
                if previous is None:
                    raise ValueError(f"superseded id is not current: {validated['supersedes']}")
                if previous.get("profile") not in (None, validated["profile"]):
                    raise ValueError("a record cannot supersede another profile's situation")
            validated["id"] = str(uuid.uuid4())
            validated["created_at"] = paths.utc_now()
            paths.append_jsonl(situations.ledger_path(), [validated])
        return {"id": validated["id"], "grade": situations.grade(validated), "record": validated}
    if action == "list":
        profile = _profile(args)
        wanted_state = args.get("state")
        if wanted_state is not None and wanted_state not in situations.STATES:
            raise ValueError(f"state must be one of {', '.join(situations.STATES)}")
        min_grade = args.get("min_grade")
        if min_grade is not None and (
            not isinstance(min_grade, int) or isinstance(min_grade, bool) or min_grade not in range(4)
        ):
            raise ValueError("min_grade must be an integer from 0 to 3")
        known = {row["id"] for row in evidence.current_records()}
        matched = predictions.matched_roots()
        rows = []
        for row in situations.current_records():
            if profile is not None and row.get("profile") not in (None, profile):
                continue
            value = situations.state(row, known, matched)
            if wanted_state is not None and value != wanted_state:
                continue
            if min_grade is not None and situations.grade(row) < min_grade:
                continue
            rows.append({**row, "state": value})
        return {"situations": rows}
    if action == "show":
        identifier = _required(args, "id")
        stored = situations.stored_records()
        if not any(row.get("id") == identifier for row in stored):
            raise ValueError(f"situation id not found: {identifier}")
        root = situations.root_id(identifier, stored)
        row = next((item for item in situations.current_records() if item["root"] == root), None)
        if row is None:
            raise ValueError(f"no current situation for root {root}")
        return {"root": root, "situation": situations._expanded(row)}
    raise ValueError("action must be add, list, or show")


def _viability(args: dict[str, Any]) -> dict[str, Any]:
    action = _required(args, "action")
    if action == "add":
        row = viability.add(args.get("record"))
        return {"id": row["id"], "verdict": row}
    if action == "show":
        profile = _profile(args, required=True)
        assert profile is not None
        return {
            "profile": profile,
            "status": viability.status(profile),
            "fingerprint": viability.fingerprint(profile),
            "current": viability.current(profile),
            "latest": viability.latest(profile),
        }
    raise ValueError("action must be add or show")


def _compile(args: dict[str, Any]) -> dict[str, Any]:
    action = _required(args, "action")
    if action == "prepare":
        profile = _profile(args, required=True)
        assert profile is not None
        run = _quiet(compile.prepare, profile)
        return {"profile": profile, "run": str(run), "draft_prompt": str(run / "draft-prompt.md")}
    if action == "synthesize":
        profile = _profile(args, required=True)
        assert profile is not None
        run_id = args.get("run_id")
        if run_id is not None and (not isinstance(run_id, str) or not run_id.strip()):
            raise ValueError("run_id must be a non-empty string")
        output = _quiet(compile.synthesize, profile, run_id)
        return {"profile": profile, "synthesis_prompt": str(output)}
    if action == "stamp":
        _quiet(doctor.stamp_files)
        return {"stamped": True, "stamp": doctor.current_stamp()}
    raise ValueError("action must be prepare, synthesize, or stamp")


def _draft_prompt(profile_name: str) -> tuple[Path, list[str]]:
    profile = get_profile(profile_name)
    evidence_rows = evidence.current_records()
    by_id = {
        row["id"]: row for row in evidence_rows
        if row.get("profile") in (None, profile_name)
    }
    known = set(by_id)
    matched = predictions.matched_roots()
    situation_rows = [row for row in situations.current_records() if row.get("profile") == profile_name]
    material = interview.seeds(profile_name)
    placed: dict[str, list[str]] = {category: [] for category in material}
    cited: set[str] = set()
    settled = 0
    for situation in situation_rows:
        value = situations.state(situation, known, matched)
        if value == "settled":
            settled += 1
        block = f"State: {value}\n" + compile._situation_block(situation, by_id)
        for category in situation.get("categories", []):
            placed.setdefault(category, []).append(block)
        cited.update(
            identifier for direction in situations.DIRECTIONS
            for identifier in situation["compass"][direction]["evidence"]
        )
    sections = [
        f"## {category}\n\n"
        + "\n".join(f"- {line}" for line in material.get(category, []))
        + "\n\n"
        + ("\n\n".join(blocks) if blocks else "(No situation for this category yet.)")
        for category, blocks in placed.items()
    ]
    mine_evidence = [row for row in evidence_rows if row.get("profile") in (None, profile_name)]
    other = [
        f"- Claim: {row['claim']}\n  Source: {row['source']}\n  Quote: {row['quote']}"
        for row in mine_evidence if row["id"] not in cited
    ]
    sections.append("## Evidence outside situations\n\n" + ("\n".join(other) or "(none)"))
    gaps = []
    if not mine_evidence:
        gaps.append("no evidence recorded for this profile")
    elif len(mine_evidence) < doctor.MIN_EVIDENCE_PER_PROFILE:
        gaps.append(f"fewer than {doctor.MIN_EVIDENCE_PER_PROFILE} evidence records for this profile")
    if not situation_rows:
        gaps.append("no situations recorded for this profile")
    if not settled:
        gaps.append("no settled situation to replay yet")
    if gaps:
        sections.append("## Draft gaps\n\n" + "\n".join(f"- {gap}" for gap in gaps))
    if profile.human_profile_path.is_file():
        sections.append(
            "## Existing profile (revise, do not discard)\n\n"
            + profile.human_profile_path.read_text(encoding="utf-8").strip()
        )
    corrections = adjustments.fingerprint(profile_name)
    if corrections:
        sections.append(compile._corrections_block(profile_name))
    run = paths.ca_home() / "interview" / "drafts" / profile_name
    run.mkdir(parents=True, exist_ok=True)
    prompt = profile.prompt("initial_template.md").replace("{context}", "\n\n".join(sections))
    paths.atomic_write(run / "draft-prompt.md", prompt)
    return run, gaps


def _draft_soul(args: dict[str, Any]) -> dict[str, Any]:
    profile = _profile(args)
    names = [profile] if profile is not None else PROFILES
    evidence_rows = evidence.current_records()
    situation_rows = situations.current_records()
    gaps = []
    if not evidence_rows:
        gaps.append("no evidence recorded")
    if not situation_rows:
        gaps.append("no situations recorded")
    missing_profiles = [name for name in names if not get_profile(name).human_profile_path.is_file()]
    if missing_profiles:
        gaps.append("missing human profile for " + ", ".join(missing_profiles))
    base = _required(args, "content")
    content = "# SOUL draft (unvalidated)\n\n<!-- persona-draft: unvalidated -->\n\n" + base
    if gaps:
        content += "\n\n## Draft gaps\n\n" + "\n".join(f"- {gap}" for gap in gaps)
    content = content.rstrip() + "\n"
    target = paths.ca_home() / "interview" / "drafts" / "SOUL.md"
    paths.atomic_write(target, content)
    return {
        "path": str(target),
        "content": content,
        "gaps": gaps,
        "thin": bool(gaps),
        "validated": False,
    }


def _draft(args: dict[str, Any]) -> dict[str, Any]:
    action = _required(args, "action")
    if action == "prompt":
        profile = _profile(args)
        names = [profile] if profile is not None else PROFILES
        runs = []
        for name in names:
            run, gaps = _draft_prompt(name)
            runs.append({
                "profile": name,
                "run": str(run),
                "draft_prompt": str(run / "draft-prompt.md"),
                "gaps": gaps,
                "thin": bool(gaps),
            })
        return {"profiles": runs}
    if action == "soul":
        return _draft_soul(args)
    raise ValueError("action must be prompt or soul")


def _blind(args: dict[str, Any]) -> dict[str, Any]:
    action = _required(args, "action")
    if action == "start":
        profile = _profile(args, required=True)
        assert profile is not None
        run = blind.start(profile)
        return {"profile": profile, "run": run}
    if action == "show":
        profile = _profile(args, required=True)
        assert profile is not None
        result = blind.results(profile)
        return {
            **result,
            "cases": blind.cases(profile),
            "baseline": {"arm": "control", "matched": result["held_out_control_matched"]},
            "improved": result["held_out_soul_matched"] > result["held_out_control_matched"],
        }
    if action in {"case", "predict", "judge", "diagnose"}:
        handlers = {
            "case": blind.add_case,
            "predict": blind.add_prediction,
            "judge": blind.add_judgment,
            "diagnose": blind.diagnose,
        }
        row = handlers[action](args.get("record"))
        response: dict[str, Any] = {"id": row["id"], "record": row}
        if action == "diagnose":
            response["action"] = row["action"]
        return response
    if action == "answer":
        answers = args.get("answers")
        if not isinstance(answers, dict) or any(
            not isinstance(key, str) or not key.strip() or not isinstance(value, str) or not value.strip()
            for key, value in answers.items()
        ):
            raise ValueError("answers must be an object of non-empty case IDs to verbatim answers")
        blind.record_answers(answers)
        return {"recorded": list(answers)}
    if action == "resume":
        record = args.get("record")
        if record is None:
            record = {
                "profile": _profile(args, required=True),
                "reason": _required(args, "reason"),
                "author": _required(args, "author"),
            }
        row = blind.resume(record)
        return {"id": row["id"], "resume": row}
    raise ValueError("action must be start, show, case, predict, judge, diagnose, answer, or resume")


def _adjustment(args: dict[str, Any]) -> dict[str, Any]:
    action = _required(args, "action")
    if action == "add":
        rows = adjustments.add(args.get("batch", args.get("record")))
        return {"created": rows, "ids": [row["id"] for row in rows]}
    if action == "review":
        return {"result": adjustment_review.record(args.get("review", args.get("record")))}
    if action == "list":
        profile = _profile(args, required=True)
        assert profile is not None
        return {
            "profile": profile,
            "adjustments": adjustments.active(profile),
            "render": adjustments.render(profile),
        }
    raise ValueError("action must be add, review, or list")


def _acceptance_target() -> dict[str, Any]:
    draft = paths.ca_home() / "interview" / "drafts" / "SOUL.md"
    files = publish.finished() if paths.BOOTSTRAP_SOUL_PATH.is_file() else {}
    return {
        "repository": str(publish.repository_root(paths.REPO_ROOT)),
        "draft": hashlib.sha256(draft.read_bytes()).hexdigest() if draft.is_file() else None,
        "build": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
    }


def _accepted(validation: dict[str, Any]) -> dict[str, Any] | None:
    target = _acceptance_target()
    for row in reversed(_overrides()):
        if (
            row.get("decision") == "accept"
            and row.get("profile") is None
            and row.get("scope") in ("validation", "build")
            and row.get("validation") == validation
            and row.get("target") == target
        ):
            return row
    return None


def _override(args: dict[str, Any]) -> dict[str, Any]:
    if "profile" in args:
        raise ValueError("profile is not accepted; overrides apply to the whole acceptance")
    reason = _required(args, "reason")
    author = args.get("author") if args.get("author") is not None else args.get("human")
    if not isinstance(author, str) or not author.strip():
        raise ValueError("author or human must be a non-empty string naming the person")
    if author.strip().casefold() == MAIN_AGENT.casefold():
        raise ValueError("override records the person's explicit decision; name the person as author")
    scope = args.get("scope", "validation")
    if scope not in ("validation", "build"):
        raise ValueError("scope must be validation or build")
    decision = args.get("decision", "accept")
    if not isinstance(decision, str) or not decision.strip():
        raise ValueError("decision must be a non-empty string")
    note = args.get("note")
    if note is not None and (not isinstance(note, str) or not note.strip()):
        raise ValueError("note must be a non-empty string when provided")
    draft = paths.ca_home() / "interview" / "drafts" / "SOUL.md"
    if scope == "validation" and not draft.is_file():
        raise ValueError("scope validation requires an existing private draft")
    if scope == "build" and not paths.BOOTSTRAP_SOUL_PATH.is_file():
        raise ValueError(f"scope build requires a built SOUL: {paths.BOOTSTRAP_SOUL_PATH}")
    validation = _validation_snapshot()
    row = {
        "id": str(uuid.uuid4()),
        "created_at": paths.utc_now(),
        "reason": reason.strip(),
        "author": author.strip(),
        "scope": scope,
        "decision": decision.strip(),
        "target": _acceptance_target(),
        **({"note": note.strip()} if note is not None else {}),
        "validation": validation,
    }
    with paths.ledger_lock(_override_path()):
        paths.append_jsonl(_override_path(), [row])
    return {"override": row, "validation": validation}


def _finish_summary(
    args: dict[str, Any], validation: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Build a read-only finish summary without writing a separate ledger."""
    reason = args.get("reason")
    if reason is not None and (not isinstance(reason, str) or not reason.strip()):
        raise ValueError("reason must be a non-empty string when provided")
    requested = args.get("outcome")
    if requested is not None and requested not in ("draft", "blocked"):
        raise ValueError("outcome must be draft or blocked when provided")
    if validation is None:
        validation = _validation_snapshot()
    override = _accepted(validation)
    if validation["passed"]:
        outcome = "validated"
    elif override is not None:
        outcome = "overridden"
    elif requested is not None:
        outcome = requested
    elif (
        paths.BOOTSTRAP_SOUL_PATH.is_file()
        or (paths.ca_home() / "interview" / "drafts" / "SOUL.md").is_file()
        or any(get_profile(name).human_profile_path.is_file() for name in PROFILES)
    ):
        outcome = "draft"
    else:
        outcome = "blocked"
    draft = paths.ca_home() / "interview" / "drafts" / "SOUL.md"
    artifacts = {
        "draft_soul": str(draft) if draft.is_file() else None,
        "alignment_soul": str(paths.BOOTSTRAP_SOUL_PATH) if paths.BOOTSTRAP_SOUL_PATH.is_file() else None,
        "human_profiles": {
            name: str(get_profile(name).human_profile_path)
            if get_profile(name).human_profile_path.is_file() else None
            for name in PROFILES
        },
    }
    notes = interview.note_lines()
    summary = {
        "outcome": outcome,
        "reason": reason.strip() if reason is not None else "",
        "validation": validation,
        "override": override["id"] if override is not None else None,
        "artifacts": artifacts,
        "notes_entries": len(interview.entry_ranges(notes[1])) if notes else 0,
    }
    return {
        "finish": summary,
        "outcome": outcome,
        "validation": validation,
        "override": override,
        "artifacts": artifacts,
        "recorded": False,
    }


def _finish(args: dict[str, Any]) -> dict[str, Any]:
    return _finish_summary(args)


def _publish(args: dict[str, Any]) -> dict[str, Any]:
    validation = _validation_snapshot()
    override = _accepted(validation)
    if not validation["passed"] and (override is None or override["scope"] != "build"):
        raise ValueError(
            "validation has not passed; draft acceptance does not authorize publishing a different build"
        )
    if not paths.BOOTSTRAP_SOUL_PATH.is_file():
        raise ValueError(f"no built SOUL to publish: {paths.BOOTSTRAP_SOUL_PATH}")
    changed = publish.publish(args.get("reconcile"))
    return {
        "published": changed,
        "validation_passed": validation["passed"],
        "override": override["id"] if override is not None else None,
    }


_HANDLERS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "persona_state": _state,
    "persona_seeds": _seeds,
    "persona_evidence": _evidence,
    "persona_situation": _situation,
    "persona_record_lesson": _record_lesson,
    "persona_viability": _viability,
    "persona_worker": persona_workers.worker,
    "persona_compile": _compile,
    "persona_draft": _draft,
    "persona_blind": _blind,
    "persona_adjustment": _adjustment,
    "persona_override": _override,
    "persona_finish": _finish,
    "persona_publish": _publish,
}


_PERSONA_TOOLS = persona_schema.tools()

TOOLS: dict[str, dict[str, Any]] = {
    "persona_state": _PERSONA_TOOLS["persona_state"],
    "persona_seeds": _PERSONA_TOOLS["persona_seeds"],
    "persona_evidence": _PERSONA_TOOLS["persona_evidence"],
    "persona_situation": _PERSONA_TOOLS["persona_situation"],
    "persona_record_lesson": _PERSONA_TOOLS["persona_record_lesson"],
    "persona_viability": _PERSONA_TOOLS["persona_viability"],
    "persona_worker": persona_workers.WORKER_TOOL,
    "persona_compile": _PERSONA_TOOLS["persona_compile"],
    "persona_draft": _PERSONA_TOOLS["persona_draft"],
    "persona_blind": _PERSONA_TOOLS["persona_blind"],
    "persona_adjustment": _PERSONA_TOOLS["persona_adjustment"],
    "persona_override": _PERSONA_TOOLS["persona_override"],
    "persona_finish": _PERSONA_TOOLS["persona_finish"],
    "persona_publish": _PERSONA_TOOLS["persona_publish"],
}


def call(name: str, args: dict[str, Any] | None = None) -> Any:
    """Invoke one persona interview tool and return a JSON-serializable result."""
    handler = _HANDLERS.get(name)
    if handler is None:
        raise ValueError(f"unknown persona tool: {name}")
    if args is None:
        args = {}
    if not isinstance(args, dict):
        raise ValueError("arguments must be a JSON object")
    return handler(args)
