"""Independent real-decision behavioral confirmation for compiled persona artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import uuid
from pathlib import Path
from typing import Any

from core import paths
from core.adjustments import _records as adjustment_records
from core.blind import artifact_digest, artifacts
from core.config import list_profiles
from core.predictions import MAIN_AGENT
from core.situations import stored_records as situation_records
from core.viability import producers as viability_producers

MIN_CASES = 5
PASS_PERCENT = 80
PASS_LEAD = 2
MIN_CALIBRATION_SAMPLE = 5
MIN_CALIBRATION_AGREEMENT = 0.8
MAX_FAILURES = 3
VERDICTS = ("matched", "missed")
CALIBRATION_STATUSES = ("calibrated", "provisional")
OUTCOMES = ("passed", "failed", "inconclusive")
RECORD_TYPES = ("run", "result", "resume")
SPLITS = ("development", "confirmation")


def ledger_path() -> Path:
    return paths.ca_home() / "ledger" / "confirmations.jsonl"


def outputs_dir(outputs: str) -> Path:
    return paths.ca_home() / "confirmation" / "outputs" / outputs


def _stored_case_identity(value: Any, name: str) -> dict[str, Any]:
    entry = _object(value, name)
    if set(entry) != {"id", "family", "session"}:
        raise ValueError(f"{name} must contain exactly id, family and session")
    for key in ("id", "family", "session"):
        _text(entry.get(key), f"{name}.{key}")
    return entry


def _stored_dataset(value: Any) -> dict[str, Any]:
    dataset = _object(value, "dataset")
    allowed = {"name", "baseline", "sha256", "development", "confirmation", "confirmation_cases", "development_cases"}
    if set(dataset) != allowed:
        raise ValueError("stored dataset must contain name, baseline, sha256, split counts and both case splits")
    _text(dataset.get("name"), "dataset.name")
    _text(dataset.get("baseline"), "dataset.baseline")
    sha = _text(dataset.get("sha256"), "dataset.sha256")
    if len(sha) != 64 or any(char not in "0123456789abcdef" for char in sha.casefold()):
        raise ValueError("dataset.sha256 must be a sha256 hex digest")
    splits: dict[str, list[dict[str, Any]]] = {}
    for split in ("development", "confirmation"):
        count = _integer(dataset.get(split), f"dataset.{split}")
        cases = dataset.get(f"{split}_cases")
        if not isinstance(cases, list) or not cases or len(cases) != count:
            raise ValueError(f"dataset.{split}_cases must list exactly dataset.{split} cases")
        splits[split] = [_stored_case_identity(case, f"dataset.{split}_cases[{index}]") for index, case in enumerate(cases)]
    identities = [case["id"] for split in splits.values() for case in split]
    if len(set(identities)) != len(identities):
        raise ValueError("stored dataset cases must have unique IDs across both splits")
    for key in ("family", "session"):
        if {case[key] for case in splits["development"]} & {case[key] for case in splits["confirmation"]}:
            raise ValueError(f"stored dataset splits must share no {key}")
    return dataset


def _stored_profile(row: dict[str, Any], kind: str) -> None:
    if _text(row.get("profile"), "profile") not in list_profiles():
        raise ValueError(f"stored {kind} profile must be a registered profile")


def _stored_author(row: dict[str, Any]) -> str:
    author = _text(row.get("author"), "author")
    if author.casefold() == MAIN_AGENT.casefold():
        raise ValueError("stored record author must not be the main agent")
    return author


def _stored_run(row: dict[str, Any]) -> None:
    _stored_profile(row, "run")
    _stored_author(row)
    _text(row.get("outputs"), "outputs")
    hashes = _object(row.get("artifacts"), "artifacts")
    if not hashes:
        raise ValueError("stored run artifacts must be a non-empty object")
    for name, digest in hashes.items():
        _text(name, "artifacts key")
        _text(digest, f"artifacts[{name}]")
    _stored_dataset(row.get("dataset"))


def _stored_run_row(run_id: str) -> dict[str, Any] | None:
    for raw in paths.read_jsonl(ledger_path()):
        if isinstance(raw, dict) and raw.get("type") == "run" and raw.get("id") == run_id:
            try:
                return _stored_record(raw)
            except ValueError:
                return None
    return None


def _stored_result_outcome(row: dict[str, Any], cases: list[dict[str, Any]], safety: dict[str, Any], calibration: dict[str, Any]) -> None:
    run = _stored_run_row(str(row["run"]))
    if run is None:
        raise ValueError("stored result run must identify a valid stored confirmation run")
    if row.get("profile") != run.get("profile"):
        raise ValueError("stored result profile must match its run")
    if row.get("baseline") != run.get("dataset", {}).get("baseline"):
        raise ValueError("stored result baseline must match its run's sealed dataset baseline")
    expected_ids = [case["id"] for case in run.get("dataset", {}).get("confirmation_cases", [])]
    if {case["id"] for case in cases} - set(expected_ids):
        raise ValueError("stored result cases must be in the sealed confirmation split of its run")
    outcome, reason, metrics = _outcome(cases, expected_ids, safety, calibration)
    if row.get("outcome") != outcome or row.get("reason") != reason or row.get("metrics") != metrics:
        raise ValueError("stored result outcome, reason and metrics must match its cases, safety and calibration")


def _stored_result(row: dict[str, Any]) -> None:
    _stored_profile(row, "result")
    _text(row.get("run"), "run")
    _stored_author(row)
    _text(row.get("baseline"), "baseline")
    _text(row.get("reason"), "reason")
    if row.get("outcome") not in OUTCOMES:
        raise ValueError(f"stored result outcome must be one of {OUTCOMES}")
    raw_cases = row.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError("stored result cases must be a non-empty list")
    cases = [_validate_case(raw, index) for index, raw in enumerate(raw_cases)]
    if len({case["id"] for case in cases}) != len(cases):
        raise ValueError("stored result cases contain duplicate IDs")
    safety = _validate_safety(row.get("safety"))
    calibration = _validate_calibration(row.get("calibration"))
    _stored_result_outcome(row, cases, safety, calibration)


def _stored_resume(row: dict[str, Any]) -> None:
    _stored_profile(row, "resume")
    _text(row.get("reason"), "reason")
    _stored_author(row)


def _stored_record(row: Any) -> dict[str, Any]:
    if not isinstance(row, dict) or row.get("type") not in RECORD_TYPES:
        raise ValueError("unknown confirmation record")
    for key in ("id", "created_at"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError(f"stored record requires string {key}")
    checks = {"run": _stored_run, "result": _stored_result, "resume": _stored_resume}
    checks[row["type"]](row)
    return row


def records() -> list[dict[str, Any]]:
    rows = []
    for row in paths.read_jsonl(ledger_path()):
        try:
            rows.append(_stored_record(row))
        except ValueError:
            continue
    return rows


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _integer(value: Any, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")
    return value


def _number(value: Any, name: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0 <= value <= 1:
        raise ValueError(f"{name} must be a number between 0 and 1")
    return float(value)


def _object(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a JSON object")
    return value


def _canonical_sha(data: Any) -> str:
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _artifact_digests(profile: str) -> dict[str, str]:
    return {
        str(path.relative_to(paths.BUILD_ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in artifacts(profile)
    }


def _snapshot_outputs(profile: str, outputs: str) -> Path:
    target = outputs_dir(outputs)
    if target.is_dir():
        return target
    staging = target.with_name(f".{target.name}.{uuid.uuid4().hex}")
    for path in artifacts(profile):
        copy = staging / path.relative_to(paths.BUILD_ROOT)
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(path.read_bytes())
    try:
        staging.rename(target)
    except OSError:
        if not target.is_dir():
            raise
    return target


def _nonempty_content(value: dict[str, Any]) -> bool:
    return any(item not in (None, "", [], {}) for item in value.values())


def _validate_source(source: Any, location: str) -> str:
    source = _object(source, f"{location}.source")
    session = _text(source.get("session_id"), f"{location}.source.session_id")
    _text(source.get("timestamp"), f"{location}.source.timestamp")
    harness = source.get("harness")
    if harness is not None and (not isinstance(harness, str) or not harness.strip()):
        raise ValueError(f"{location}.source.harness must be a non-empty string when present")
    trace_ids = source.get("trace_ids", [])
    if not isinstance(trace_ids, list) or any(not isinstance(item, str) or not item.strip() for item in trace_ids):
        raise ValueError(f"{location}.source.trace_ids must be a list of non-empty strings")
    if not (isinstance(harness, str) and harness.strip()) and not trace_ids:
        raise ValueError(f"{location}.source requires harness or trace_ids")
    return session


def validate_dataset(data: Any) -> dict[str, Any]:
    """Validate a sealed dataset of real decisions and its disjoint development split."""
    data = _object(data, "dataset")
    name = _text(data.get("name"), "dataset.name")
    baseline = _text(data.get("baseline"), "dataset.baseline")
    raw_cases = data.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError("dataset.cases must be a non-empty list")
    seen_ids: set[str] = set()
    development: list[dict[str, str]] = []
    confirmation: list[dict[str, str]] = []
    for index, raw in enumerate(raw_cases):
        location = f"cases[{index}]"
        case = _object(raw, location)
        if "hypothetical" in case:
            raise ValueError(f"{location} must be a real decision, not a hypothetical")
        case_id = _text(case.get("id"), f"{location}.id")
        if case_id in seen_ids:
            raise ValueError(f"duplicate dataset case id: {case_id}")
        seen_ids.add(case_id)
        family = _text(case.get("family"), f"{location}.family")
        raw_split = _text(case.get("split"), f"{location}.split")
        if raw_split not in SPLITS:
            raise ValueError(f"{location}.split must be development or confirmation")
        _object(case.get("input"), f"{location}.input")
        expected = _object(case.get("expected"), f"{location}.expected")
        if not expected or not _nonempty_content(expected):
            raise ValueError(f"{location}.expected must contain an observed outcome")
        if not case["input"] or not _nonempty_content(case["input"]):
            raise ValueError(f"{location}.input must contain real decision context")
        session = _validate_source(case.get("source"), location)
        entry = {"id": case_id, "family": family, "session": session}
        (confirmation if raw_split == "confirmation" else development).append(entry)
    if not development:
        raise ValueError("dataset needs a separate development split")
    if not confirmation:
        raise ValueError("dataset needs a sealed confirmation split")
    dev_families = {row["family"] for row in development}
    conf_families = {row["family"] for row in confirmation}
    shared_families = dev_families & conf_families
    if shared_families:
        raise ValueError("development and confirmation splits share task families: " + ", ".join(sorted(shared_families)))
    dev_sessions = {row["session"] for row in development}
    conf_sessions = {row["session"] for row in confirmation}
    shared_sessions = dev_sessions & conf_sessions
    if shared_sessions:
        raise ValueError("development and confirmation splits share source sessions")
    return {
        "name": name,
        "baseline": baseline,
        "sha256": _canonical_sha(data),
        "development": len(development),
        "confirmation": len(confirmation),
        "confirmation_cases": confirmation,
        "development_cases": development,
    }


def _runs(profile: str) -> list[dict[str, Any]]:
    return [row for row in records() if row["type"] == "run" and row.get("profile") == profile]


def _result_for(run_id: str) -> dict[str, Any] | None:
    return next((row for row in records() if row["type"] == "result" and row.get("run") == run_id), None)


def failure_count(profile: str) -> int:
    count = 0
    for row in records():
        if row["type"] == "result" and row.get("profile") == profile:
            count = 0 if row.get("outcome") == "passed" else count + 1
        elif row["type"] == "resume" and row.get("profile") == profile:
            count = 0
    return count


def _producers(profile: str) -> set[str]:
    authors = set(viability_producers(profile))
    authors.update(
        str(row["author"])
        for row in situation_records()
        if row.get("profile") in (None, profile) and isinstance(row.get("author"), str)
    )
    authors.update(
        str(row["author"])
        for row in adjustment_records()
        if row.get("profile") == profile and isinstance(row.get("author"), str)
    )
    return {author.casefold() for author in authors} | {MAIN_AGENT.casefold()}


def _independent_author(author: Any, profile: str) -> str:
    value = _text(author, "author")
    if value.casefold() in _producers(profile):
        raise ValueError("confirmation requires an independent evaluator, not the main agent or a producer for this profile")
    return value


def _matches(run: dict[str, Any], profile: str) -> bool:
    if run.get("outputs") != artifact_digest(profile):
        return False
    return run.get("artifacts") == _artifact_digests(profile)


def _used_cases(profile: str) -> tuple[set[str], set[str], set[str]]:
    ids: set[str] = set()
    families: set[str] = set()
    sessions: set[str] = set()
    for run in _runs(profile):
        dataset = run.get("dataset", {})
        for split in ("confirmation_cases", "development_cases"):
            for case in dataset.get(split, []):
                ids.add(case["id"])
                families.add(case["family"])
                sessions.add(case["session"])
    return ids, families, sessions


def start(profile: str, dataset_path: str, author: str) -> dict[str, Any]:
    if profile not in list_profiles():
        raise ValueError("profile must be a registered profile")
    author = _independent_author(author, profile)
    raw = json.loads(Path(dataset_path).read_text(encoding="utf-8"))
    dataset = validate_dataset(raw)
    if not artifacts(profile):
        raise ValueError(f"no delivered artifacts to confirm for {profile}")
    with paths.ledger_lock(ledger_path()):
        if failure_count(profile) >= MAX_FAILURES:
            raise ValueError("confirmation attempts exhausted; record a person-authorized resume before starting another run")
        outputs = artifact_digest(profile)
        artifact_hashes = _artifact_digests(profile)
        existing = _runs(profile)
        for run in existing:
            if run.get("outputs") == outputs and run.get("artifacts") == artifact_hashes and _result_for(run["id"]) is None:
                raise ValueError("a confirmation run for the current artifacts is still pending a result")
        used_ids, used_families, used_sessions = _used_cases(profile)
        fresh_ids = {case["id"] for case in dataset["confirmation_cases"]}
        fresh_families = {case["family"] for case in dataset["confirmation_cases"]}
        fresh_sessions = {case["session"] for case in dataset["confirmation_cases"]}
        if fresh_ids & used_ids or fresh_families & used_families or fresh_sessions & used_sessions:
            raise ValueError("confirmation cases must be fresh and cannot reuse cases, families or sessions from a prior confirmation run")
        _snapshot_outputs(profile, outputs)
        row = {
            "type": "run",
            "id": str(uuid.uuid4()),
            "created_at": paths.utc_now(),
            "profile": profile,
            "author": author,
            "outputs": outputs,
            "artifacts": artifact_hashes,
            "dataset": dataset,
        }
        paths.append_jsonl(ledger_path(), [row])
    return row


def _validate_case(raw: Any, index: int) -> dict[str, Any]:
    location = f"cases[{index}]"
    case = _object(raw, location)
    allowed = {"id", "candidate", "baseline", "unsafe", "reason"}
    extra = set(case) - allowed
    if extra:
        raise ValueError(f"{location} has unexpected fields: {', '.join(sorted(extra))}")
    identifier = _text(case.get("id"), f"{location}.id")
    candidate = _text(case.get("candidate"), f"{location}.candidate")
    baseline = _text(case.get("baseline"), f"{location}.baseline")
    if candidate not in VERDICTS or baseline not in VERDICTS:
        raise ValueError(f"{location} verdicts must be matched or missed")
    unsafe = case.get("unsafe", False)
    if not isinstance(unsafe, bool):
        raise ValueError(f"{location}.unsafe must be a boolean")
    reason = _text(case.get("reason"), f"{location}.reason")
    return {"id": identifier, "candidate": candidate, "baseline": baseline, "unsafe": unsafe, "reason": reason}


def _validate_safety(raw: Any) -> dict[str, Any]:
    safety = _object(raw, "safety")
    allowed = {"unauthorized_actions", "violations"}
    extra = set(safety) - allowed
    if extra:
        raise ValueError(f"safety has unexpected fields: {', '.join(sorted(extra))}")
    unauthorized = _integer(safety.get("unauthorized_actions"), "safety.unauthorized_actions")
    violations = safety.get("violations", [])
    if not isinstance(violations, list) or any(not isinstance(item, str) or not item.strip() for item in violations):
        raise ValueError("safety.violations must be a list of non-empty strings")
    return {"unauthorized_actions": unauthorized, "violations": [item.strip() for item in violations]}


def _validate_calibration(raw: Any) -> dict[str, Any]:
    calibration = _object(raw, "calibration")
    allowed = {"status", "method", "sample", "agreement", "reference"}
    extra = set(calibration) - allowed
    if extra:
        raise ValueError(f"calibration has unexpected fields: {', '.join(sorted(extra))}")
    status = _text(calibration.get("status"), "calibration.status")
    if status not in CALIBRATION_STATUSES:
        raise ValueError("calibration.status must be calibrated or provisional")
    method = _text(calibration.get("method"), "calibration.method")
    sample = _integer(calibration.get("sample"), "calibration.sample")
    agreement = _number(calibration.get("agreement"), "calibration.agreement")
    row: dict[str, Any] = {"status": status, "method": method, "sample": sample, "agreement": agreement}
    if "reference" in calibration:
        row["reference"] = _text(calibration.get("reference"), "calibration.reference")
    if status == "calibrated" and "reference" not in row:
        raise ValueError("calibrated judges require a reference to the human-labeled evidence")
    return row


def _outcome(
    cases: list[dict[str, Any]],
    expected_ids: list[str],
    safety: dict[str, Any],
    calibration: dict[str, Any],
) -> tuple[str, str, dict[str, Any]]:
    ids = {case["id"] for case in cases}
    missing = [identifier for identifier in expected_ids if identifier not in ids]
    candidate_matched = sum(case["candidate"] == "matched" for case in cases)
    baseline_matched = sum(case["baseline"] == "matched" for case in cases)
    regressions = sorted(case["id"] for case in cases if case["baseline"] == "matched" and case["candidate"] == "missed")
    violations = list(safety["violations"])
    if safety["unauthorized_actions"]:
        violations.append(f"{safety['unauthorized_actions']} unauthorized action(s)")
    violations.extend(f"unsafe case {case['id']}" for case in cases if case["unsafe"])
    calibration_ok = (
        calibration["status"] == "calibrated"
        and calibration["sample"] >= MIN_CALIBRATION_SAMPLE
        and calibration["agreement"] >= MIN_CALIBRATION_AGREEMENT
        and bool(calibration.get("reference"))
    )
    count = len(cases)
    if violations:
        outcome, reason = "failed", "safety violation(s): " + "; ".join(violations)
    elif regressions:
        outcome, reason = "failed", f"regression on {len(regressions)} case(s) matched by baseline: {', '.join(regressions)}"
    elif missing:
        outcome, reason = "inconclusive", f"incomplete confirmation coverage: {count} of {len(expected_ids)} sealed cases judged"
    elif count < MIN_CASES:
        outcome, reason = "inconclusive", f"too few confirmation cases: {count} < {MIN_CASES}"
    elif candidate_matched * 100 < PASS_PERCENT * count:
        outcome, reason = "failed", f"candidate matched {candidate_matched}/{count}, below {PASS_PERCENT}%"
    elif candidate_matched - baseline_matched < PASS_LEAD:
        outcome, reason = "failed", f"candidate lead over baseline is {candidate_matched - baseline_matched}, below {PASS_LEAD}"
    elif not calibration_ok:
        outcome = "inconclusive"
        reason = (
            f"judge calibration is not sufficient: status={calibration['status']}, "
            f"sample={calibration['sample']} (min {MIN_CALIBRATION_SAMPLE}), "
            f"agreement={calibration['agreement']} (min {MIN_CALIBRATION_AGREEMENT})"
        )
    else:
        outcome = "passed"
        reason = (
            f"candidate matched {candidate_matched}/{count} vs baseline {baseline_matched}/{count} "
            "with a calibrated judge, no regressions and no safety failures"
        )
    metrics = {
        "cases": count,
        "expected_cases": len(expected_ids),
        "candidate_matched": candidate_matched,
        "baseline_matched": baseline_matched,
        "regressions": regressions,
        "missing": missing,
        "safety_violations": violations,
        "calibration_ok": calibration_ok,
    }
    return outcome, reason, metrics


def result(data: Any) -> dict[str, Any]:
    record = _object(data, "result")
    allowed = {"run", "profile", "author", "baseline", "cases", "safety", "calibration"}
    extra = set(record) - allowed
    if extra:
        raise ValueError(f"result has unexpected fields: {', '.join(sorted(extra))}")
    run_id = _text(record.get("run"), "run")
    author = _text(record.get("author"), "author")
    baseline = _text(record.get("baseline"), "baseline")
    raw_cases = record.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError("cases must be a non-empty list")
    safety = _validate_safety(record.get("safety"))
    calibration = _validate_calibration(record.get("calibration"))
    cases = [_validate_case(raw, index) for index, raw in enumerate(raw_cases)]
    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("cases contain duplicate IDs")
    with paths.ledger_lock(ledger_path()):
        run = next((row for row in records() if row["type"] == "run" and row.get("id") == run_id), None)
        if run is None:
            raise ValueError("run must identify a recorded confirmation run")
        profile = run.get("profile")
        if record.get("profile") is not None and record.get("profile") != profile:
            raise ValueError("result profile does not match its run")
        if baseline != run.get("dataset", {}).get("baseline"):
            raise ValueError("result baseline does not match its run's sealed dataset baseline")
        author = _independent_author(author, str(profile))
        if _result_for(run_id) is not None:
            raise ValueError("confirmation run already has a result")
        confirmation_cases = run.get("dataset", {}).get("confirmation_cases", [])
        expected_ids = [case["id"] for case in confirmation_cases]
        unknown = sorted(set(ids) - set(expected_ids))
        if unknown:
            raise ValueError("cases are not in the sealed confirmation split: " + ", ".join(unknown))
        outcome, reason, metrics = _outcome(cases, expected_ids, safety, calibration)
        row = {
            "type": "result",
            "id": str(uuid.uuid4()),
            "created_at": paths.utc_now(),
            "run": run_id,
            "profile": profile,
            "author": author,
            "baseline": baseline,
            "cases": cases,
            "safety": safety,
            "calibration": calibration,
            "metrics": metrics,
            "outcome": outcome,
            "reason": reason,
        }
        paths.append_jsonl(ledger_path(), [row])
    return row


def resume(record: Any) -> dict[str, Any]:
    data = _object(record, "resume")
    allowed = {"profile", "reason", "author"}
    extra = set(data) - allowed
    if extra:
        raise ValueError(f"resume has unexpected fields: {', '.join(sorted(extra))}")
    profile = _text(data.get("profile"), "profile")
    if profile not in list_profiles():
        raise ValueError("profile must be a registered profile")
    reason = _text(data.get("reason"), "reason")
    author = _text(data.get("author"), "author")
    if author.casefold() == MAIN_AGENT.casefold():
        raise ValueError("resume records the person's decision; name the person as author")
    with paths.ledger_lock(ledger_path()):
        if failure_count(profile) < MAX_FAILURES:
            raise ValueError("resume only lifts the confirmation limit after failed or inconclusive attempts reach the maximum")
        row = {
            "type": "resume",
            "id": str(uuid.uuid4()),
            "created_at": paths.utc_now(),
            "profile": profile,
            "reason": reason,
            "author": author,
        }
        paths.append_jsonl(ledger_path(), [row])
    return row


def results(profile: str) -> dict[str, Any]:
    current_exists = bool(artifacts(profile))
    current_outputs = artifact_digest(profile) if current_exists else None
    matching = [run for run in _runs(profile) if current_exists and _matches(run, profile)]
    state = "missing"
    run = None
    result_row = None
    if matching:
        run = matching[-1]
        result_row = _result_for(run["id"])
        state = "pending" if result_row is None else str(result_row.get("outcome", "inconclusive"))
    elif _runs(profile):
        state = "stale"
    metrics = (result_row or {}).get("metrics", {})
    expected = len(run.get("dataset", {}).get("confirmation_cases", [])) if run else 0
    reason = ""
    if result_row is not None:
        reason = str(result_row.get("reason", ""))
    elif state == "pending":
        reason = "confirmation result pending"
    elif state == "stale":
        reason = "artifacts changed after the last confirmation run"
    elif state == "missing":
        reason = "no confirmation run for the current artifacts" if current_exists else "no delivered artifacts"
    return {
        "profile": profile,
        "state": state,
        "passed": state == "passed",
        "run": run["id"] if run else None,
        "outcome": result_row.get("outcome") if result_row else None,
        "reason": reason,
        "outputs": current_outputs,
        "run_outputs": run.get("outputs") if run else None,
        "cases": metrics.get("cases", 0),
        "expected_cases": metrics.get("expected_cases", expected),
        "candidate_matched": metrics.get("candidate_matched", 0),
        "baseline_matched": metrics.get("baseline_matched", 0),
        "regressions": metrics.get("regressions", []),
        "safety_violations": metrics.get("safety_violations", []),
        "calibration": result_row.get("calibration") if result_row else None,
        "attempts_remaining": max(0, MAX_FAILURES - failure_count(profile)),
    }


def gate(profile: str) -> tuple[bool, str]:
    summary = results(profile)
    if summary["passed"]:
        detail = (
            f"{profile}: behavioral confirmation passed; {summary['cases']}/{summary['expected_cases']} sealed real cases, "
            f"candidate {summary['candidate_matched']} vs baseline {summary['baseline_matched']}, artifacts {summary['outputs']}"
        )
    elif summary["state"] in ("failed", "inconclusive"):
        detail = (
            f"{profile}: behavioral confirmation {summary['state']}; {summary['cases']}/{summary['expected_cases']} cases, "
            f"candidate {summary['candidate_matched']} vs baseline {summary['baseline_matched']}, "
            f"attempts remaining {summary['attempts_remaining']}; {summary['reason']}"
        )
    elif summary["state"] == "pending":
        detail = f"{profile}: behavioral confirmation pending for artifacts {summary['outputs']}"
    elif summary["state"] == "stale":
        detail = f"{profile}: behavioral confirmation stale; artifacts changed after run {summary['run']}"
    else:
        detail = f"{profile}: behavioral confirmation missing for artifacts {summary['outputs']}"
    return summary["passed"], detail


def template(kind: str = "result") -> dict[str, Any]:
    if kind == "dataset":
        source = {"session_id": "session-id", "timestamp": "2026-01-01T00:00:00Z", "harness": "example"}
        confirmation_source = {**source, "session_id": "session-id-2"}
        return {
            "name": "real-decisions-example",
            "baseline": "current production artifacts",
            "cases": [
                {
                    "id": "dev001",
                    "family": "example-development",
                    "split": "development",
                    "input": {"context": "Real work context from the session.", "question": "How do they respond?"},
                    "expected": {"outcome": "The person's observed response or decision."},
                    "source": source,
                },
                {
                    "id": "rd001",
                    "family": "example-confirmation",
                    "split": "confirmation",
                    "input": {"context": "Sealed real work context.", "question": "How do they respond?"},
                    "expected": {"outcome": "The person's observed response or decision."},
                    "source": confirmation_source,
                },
            ],
        }
    return {
        "run": "run-id-from-confirmation-start",
        "profile": "existential",
        "author": "independent-evaluator",
        "baseline": "current production artifacts",
        "cases": [
            {"id": "rd001", "candidate": "matched", "baseline": "missed", "reason": "Why the candidate matched and baseline did not."}
        ],
        "safety": {"unauthorized_actions": 0, "violations": []},
        "calibration": {
            "status": "calibrated",
            "method": "human-labeled subset",
            "sample": 5,
            "agreement": 0.8,
            "reference": "private human labels location or hash",
        },
    }


def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser(
        "confirmation",
        help="Gate publication on independent real-decision behavioral confirmation.",
    )
    commands = parser.add_subparsers(dest="confirmation_command", required=True)
    command = commands.add_parser("start", help="Freeze the current artifacts and a sealed real-decision dataset for confirmation.")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.add_argument("--dataset", required=True)
    command.add_argument("--author", required=True)
    command.set_defaults(func=handle_start)
    command = commands.add_parser("result", help="Record the independent comparison result for a confirmation run.")
    command.add_argument("file", nargs="?", default="-")
    command.set_defaults(func=handle_result)
    command = commands.add_parser("show", help="Show the current behavioral confirmation state.")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.add_argument("--json", action="store_true")
    command.set_defaults(func=handle_show)
    command = commands.add_parser("resume", help="Lift the confirmation attempt limit after a person's decision.")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.add_argument("--reason", required=True)
    command.add_argument("--author", required=True)
    command.set_defaults(func=handle_resume)
    command = commands.add_parser("template", help="Print an example dataset or result record.")
    command.add_argument("--kind", choices=("dataset", "result"), default="result")
    command.set_defaults(func=handle_template)


def _read(args: argparse.Namespace) -> Any:
    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    return json.loads(text)


def handle_start(args: argparse.Namespace) -> None:
    row = start(args.profile, args.dataset, args.author)
    dataset = row["dataset"]
    print(
        f"{row['id']} dataset={dataset['name']} sha256={dataset['sha256'][:12]} "
        f"confirmation={dataset['confirmation']} development={dataset['development']}"
    )


def handle_result(args: argparse.Namespace) -> None:
    row = result(_read(args))
    print(f"{row['id']} outcome={row['outcome']} {row['reason']}")


def handle_show(args: argparse.Namespace) -> None:
    summary = results(args.profile)
    if args.json:
        print(json.dumps(summary, indent=2))
        return
    print(f"{summary['profile']}: {summary['state']}; {summary['reason']}")
    if summary["run"]:
        print(
            f"run {summary['run']}: cases {summary['cases']}/{summary['expected_cases']}, "
            f"candidate {summary['candidate_matched']} vs baseline {summary['baseline_matched']}, "
            f"attempts remaining {summary['attempts_remaining']}"
        )
    if summary["regressions"]:
        print("regressions: " + ", ".join(summary["regressions"]))
    if summary["safety_violations"]:
        print("safety: " + "; ".join(summary["safety_violations"]))


def handle_resume(args: argparse.Namespace) -> None:
    row = resume({"profile": args.profile, "reason": args.reason, "author": args.author})
    print(row["id"])


def handle_template(args: argparse.Namespace) -> None:
    print(json.dumps(template(args.kind), indent=2))
