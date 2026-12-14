"""Process gates for the persona workflow."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

from core import paths, skill_engine
from core.adjustments import fingerprint as corrections_fingerprint
from core.adjustments import ledger_path as adjustments_path
from core.compile_runs import MIN_CANDIDATES as COMPILE_MIN_CANDIDATES, active_run, candidates as run_candidates, corrections_current, label as candidate_label
from core.config import all_profiles, list_profiles
from core.evidence import current_records as evidence_records, ledger_path as evidence_path, verify
from core.evidence import _stored_record as _stored_evidence
from core.predictions import _stored_record as _stored_prediction, ledger_path as predictions_path, matched_roots
from core.situations import DIRECTIONS, SETTLED_GRADE, current_records as situation_records, grade, ledger_path as situation_path, stale_evidence_ids, state
from core.situations import _stored_record as _stored_situation
from core.viability import _stored_record as _stored_viability, current as current_viability, ledger_path as viability_path, status as viability_status
from core.interview import _stored_record as _stored_skip, skip_ledger_path as skips_path

STAGES = ("interview", "evidence", "situations", "compile", "validate", "skills")
MIN_EVIDENCE_PER_PROFILE = 3
HANDOFF_GRADE = SETTLED_GRADE

def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]

def current_stamp(profile: str | None = None) -> str:
    profile_hashes = []
    for p in all_profiles():
        try:
            digest = _digest(p.human_profile_path.read_bytes())
        except OSError:
            digest = "none"
        profile_hashes.append((p.name, digest))
    ids = sorted(f"{row['id']}:{grade(row)}" for row in situation_records() if grade(row) >= HANDOFF_GRADE)
    ledger_hash = _digest("\n".join(ids).encode()) if ids else "none"
    values = dict(profile_hashes)
    names = [profile] if profile is not None else [p.name for p in all_profiles()]
    corrections = [(name, corrections_fingerprint(name)) for name in names]
    suffix = "".join(f" adjustments-{name}={value}" for name, value in corrections if value)
    return f"<!-- ca-compiled: existential={values.get('existential', 'none')} operational={values.get('operational', 'none')} ledger={ledger_hash}{suffix} -->"

def run_after_verdict(profile: str, run: Any) -> bool:
    if not corrections_current(profile, run):
        return False
    verdict = current_viability(profile)
    if not verdict or verdict["verdict"] != "viable":
        return False
    marker = run / "draft-prompt.md"
    try:
        return datetime.fromtimestamp(marker.stat().st_mtime, timezone.utc) >= datetime.fromisoformat(verdict["created_at"])
    except (OSError, ValueError):
        return False

def _corrupt(path: Any, is_valid: Any = None) -> int:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return 0
    count = 0
    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            count += 1
            continue
        if is_valid is not None:
            try:
                is_valid(row)
            except ValueError:
                count += 1
        elif not isinstance(row, dict) or not row.get("id"):
            count += 1
    return count

def _interview_gate() -> tuple[bool, str]:
    notes = paths.INTERVIEW_NOTES_PATH
    if not notes.is_file() or not notes.stat().st_size:
        return False, f"missing/empty shared interview notes: {paths.INTERVIEW_NOTES_SOURCE}"
    from core.next_step import _uncovered_ranges
    pending = _uncovered_ranges()
    if pending:
        return False, f"entries awaiting filing: {len(pending)}"
    return True, "shared interview notes present and every entry filed"


def _invalid_skills() -> list[str]:
    invalid = []
    for file in skill_engine.iter_skills():
        try:
            skill_engine.validate_skill_document(file.parent.name, file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            invalid.append(f"{file}: {error}")
    return invalid


def _situations_gate(profiles: list[Any], evidence: list[dict[str, Any]], situations: list[dict[str, Any]]) -> tuple[bool, list[str]]:
    healthy = True
    details: list[str] = []
    known = {r["id"] for r in evidence}
    matched = matched_roots()
    for p in profiles:
        mine = [r for r in situations if r.get("profile") in (None, p.name)]
        stale = [r["id"] for r in mine if stale_evidence_ids(r, known)]
        states = [state(r, known, matched) for r in mine]
        settled = states.count("settled")
        viable = (current_viability(p.name) or {}).get("verdict") == "viable"
        healthy &= bool(settled) and "awaiting compile" not in states and viable
        details.append(
            f"{p.name}: {settled} settled, {states.count('hypothetical')} hypothetical, "
            f"{states.count('awaiting compile')} awaiting compile, {states.count('set aside')} set aside, "
            f"viability {viability_status(p.name)}"
        )
        if stale:
            details.append("stale (superseded evidence, supersede the situation): " + ", ".join(stale))
    return healthy, details


def _run_progress(profile: Any, run: Any) -> tuple[bool, str]:
    """Say how far the active compile run got, so an interrupted run can be resumed."""
    if run is None:
        return False, "no compile run prepared"
    complete, unfinished = run_candidates(run)
    started = datetime.fromtimestamp((run / "draft-prompt.md").stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    parts = [f"run {run.name[:8]} (prepared {started})", f"candidates {len(complete)}/{COMPILE_MIN_CANDIDATES}"]
    if complete:
        parts[-1] += " (" + ", ".join(candidate_label(path) for path in complete) + ")"
    if unfinished:
        parts.append("interrupted: " + ", ".join(candidate_label(path) for path in unfinished))
    synthesis = run / "synthesis-prompt.md"
    human = profile.human_profile_path
    synthesized = synthesis.is_file() and human.is_file() and human.stat().st_mtime >= synthesis.stat().st_mtime
    if not synthesis.is_file():
        parts.append("synthesis prompt missing")
    elif not synthesized:
        parts.append("human_profile.md not yet synthesized from this run")
    valid = len(complete) >= COMPILE_MIN_CANDIDATES and synthesized
    return valid, ("ready, " if valid else "") + "; ".join(parts)


def _compile_gate(profiles: list[Any]) -> tuple[bool, list[str]]:
    healthy = True
    checks: list[str] = []
    for p in profiles:
        run = active_run(p.name)
        valid, progress = _run_progress(p, run)
        checks.append(f"{p.name}: {progress}")
        after = bool(run and run_after_verdict(p.name, run))
        if not after:
            checks.append(f"{p.name}: latest compile run does not follow a current viable verdict or has stale corrections")
        healthy &= valid and after
        for group in ([p.name, "tools"] if p.name == "operational" else [p.name]):
            skills = list((paths.SKILLS_DIR / group).glob("*/SKILL.md"))
            if not skills or (p.human_profile_path.is_file() and any(
                skill.stat().st_mtime < p.human_profile_path.stat().st_mtime for skill in skills
            )):
                healthy = False
                checks.append(f"{group} skills missing/stale")
    for filename in ("SOUL.md", "INTERACTION_POSTURE.md", "alignment_spec.md"):
        file = paths.ALIGNMENT_ARTIFACTS_DIR / filename
        stamped = file.is_file() and current_stamp() in file.read_text(encoding="utf-8", errors="replace")
        checks.append(f"{filename}: {'current' if stamped else 'missing/stale'}")
        healthy &= stamped
    return healthy, checks


def _validate_gate(profiles: list[Any]) -> tuple[bool, list[str]]:
    from core.adjustment_review import blocker
    from core.blind import results

    healthy = True
    details: list[str] = []
    for p in profiles:
        problem = blocker(p.name)
        result = results(p.name)
        healthy &= result["passed"] and not problem
        if problem:
            details.append(f"{p.name}: {problem}")
        details.append(
            f"{p.name}: replay {'passed' if result['replay_passed'] else 'pending or failed'}; blind test {'passed' if result['passed'] else 'not passed'}; {result['cases']} cases "
            f"({result['held_out']} held-out), {result['judged']} judged, soul {result['soul_matched']} vs control {result['control_matched']} matched"
        )
    return healthy, details


def stage_results(profile_name: str | None = None) -> list[dict[str, Any]]:
    profiles = [p for p in all_profiles() if profile_name is None or p.name == profile_name]
    evidence = evidence_records()
    situations = situation_records()
    results = []
    for stage in STAGES:
        details: list[str] = []
        healthy = True
        if stage == "interview":
            healthy, detail = _interview_gate()
            details.append(detail)
        elif stage == "evidence":
            from core.next_step import _uncovered_ranges
            for p in profiles:
                rows = [r for r in evidence if r.get("profile") in (None, p.name)]
                failed = 0
                for row in rows:
                    try:
                        verify(row["source"], row["quote"])
                    except (ValueError, KeyError):
                        failed += 1
                linked = {i for s in situations if s.get("profile") in (None, p.name) for d in DIRECTIONS for i in s["compass"][d]["evidence"]}
                pending = _uncovered_ranges()
                details.append(f"{p.name}: {len(rows)}/{MIN_EVIDENCE_PER_PROFILE}, unlinked={sum(r['id'] not in linked for r in rows)}, unverified={sum(not r.get('verified') for r in rows)}, failed re-check={failed}, pending entries={len(pending)}")
                healthy &= len(rows) >= MIN_EVIDENCE_PER_PROFILE and failed == 0 and not pending
        elif stage == "situations":
            healthy, found = _situations_gate(profiles, evidence, situations)
            details.extend(found)
        elif stage == "compile":
            healthy, found = _compile_gate(profiles)
            details.extend(found)
        elif stage == "validate":
            healthy, found = _validate_gate(profiles)
            details.extend(found)
        else:
            invalid = _invalid_skills()
            healthy = not invalid
            details.append("all skills validate" if healthy else "; ".join(invalid))
        results.append({"stage": stage, "status": "PASS" if healthy else "FAIL", "details": details, "healthy": healthy})
    return results

def add_parser(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("doctor")
    parser.add_argument("--stage", choices=STAGES)
    parser.add_argument("--profile", choices=list_profiles())
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--stamp", action="store_true")
    parser.add_argument("--write", action="store_true")

def report(profile: str | None = None) -> dict[str, Any]:
    from core.adjustment_review import ledger_path as reviews_path, _stored_record as _stored_review
    from core.adjustments import _stored_batch as _stored_adjustments
    from core.blind import _stored_record as _stored_blind, ledger_path as blind_path

    rows = stage_results(profile)
    current = next((r["stage"] for r in rows if not r["healthy"]), "complete")
    corrupt = {"evidence": _corrupt(evidence_path(), _stored_evidence), "situations": _corrupt(situation_path(), _stored_situation), "predictions": _corrupt(predictions_path(), _stored_prediction), "viability": _corrupt(viability_path(), _stored_viability), "interview-skips": _corrupt(skips_path(), _stored_skip), "blind": _corrupt(blind_path(), _stored_blind), "adjustments": _corrupt(adjustments_path(), _stored_adjustments), "adjustment-reviews": _corrupt(reviews_path(), _stored_review)}
    return {"current_stage": current, "stages": rows, "corrupt_lines": corrupt, "stamp": current_stamp()}


def handle_doctor(args: argparse.Namespace) -> int:
    if args.stamp:
        if args.write:
            stamp_files()
            return 0
        print(current_stamp())
        return 0
    health = report(args.profile)
    rows, current, corrupt = health["stages"], health["current_stage"], health["corrupt_lines"]
    if args.stage is None:
        blocked = False
        for row in rows:
            if blocked:
                row["status"] = "PENDING"
                row["healthy"] = False
                row["details"].insert(0, "waiting for the preceding stage gate")
            elif not row["healthy"]:
                blocked = True
    selected = [r for r in rows if args.stage is None or r["stage"] == args.stage]
    if args.json:
        print(json.dumps({**health, "stages": selected}, indent=2))
    else:
        print(f"Current stage: {current}")
        for row in selected:
            print(f"{row['stage']}: {row['status']} - {'; '.join(row['details'])}")
        print("Corrupt ledger lines: " + ", ".join(f"{k}={v}" for k, v in corrupt.items()))
        gate_passed = args.stage is not None and all(row["healthy"] for row in selected)
        next_stage = current if args.stage is None or gate_passed else args.stage
        instructions = {"interview":"Run `python -m core next`.", "evidence":"Run `python -m core next`.", "situations":"Run `python -m core next`.", "compile":"Run `python -m core next`.", "validate":"Run `python -m core next`.", "skills":"Run `python -m core next`."}
        if gate_passed:
            print(f"Gate passed: {args.stage}. Rerun `python -m core next` for the next step.")
        else:
            print("Next: " + (instructions[next_stage] + " The main agent gates with `python -m core doctor --stage " + next_stage + "`." if next_stage in instructions else "Workflow complete."))
    return 0 if all(row["healthy"] for row in selected) else 1


def stamp_files(stamp: str | None = None) -> None:
    for profile in all_profiles():
        run = active_run(profile.name)
        if (run is not None and not corrections_current(profile.name, run)) or (
            run is None and corrections_fingerprint(profile.name)
        ):
            raise ValueError(f"{profile.name}: compile run has stale corrections; prepare and complete a new run before stamping")
    current = stamp or current_stamp()
    marker = re.compile(r"^<!-- ca-compiled: .* -->$")
    for file in (paths.INTERACTION_POSTURE_PATH, paths.BOOTSTRAP_SOUL_PATH, paths.ALIGNMENT_SPEC_PATH):
        if not file.is_file():
            print(f"skip missing artifact: {file}")
            continue
        content = file.read_text(encoding="utf-8", errors="replace")
        lines = [line for line in content.splitlines() if not marker.fullmatch(line)]
        while lines and not lines[-1].strip():
            lines.pop()
        lines.extend(["", current])
        paths.atomic_write(file, "\n".join(lines) + "\n")
