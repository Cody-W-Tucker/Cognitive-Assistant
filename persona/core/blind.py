"""Blind test: predict the person's answers from the compiled outputs alone."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import uuid
from pathlib import Path
from typing import Any

from core import paths
from core.config import get_profile, list_profiles
from core.doctor import current_stamp
from core.evidence import _local_source, current_records as current_evidence
from core.interview import seeds
from core.predictions import MAIN_AGENT, matched_roots, predictions
from core.situations import current_records as current_situations, state

HELD_OUT = 5
PASS_PERCENT = 80
PASS_LEAD = 2
REPLAY_FORMAT = "interview-question-v1"
EXTRA_CASES = 2
MAX_FAILURES = 3
LEAK_QUOTE = 20
ARMS = ("soul", "control")
VERDICTS = ("matched", "missed")


def ledger_path() -> Path:
    return paths.ca_home() / "ledger" / "blind.jsonl"


def notes_path(profile: str) -> Path:
    return paths.BUILD_ROOT / "workspaces" / profile / "data" / "blind-test-notes.md"


def _notes(profile: str) -> list[str]:
    try:
        return notes_path(profile).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []


def _stored_record(row: Any) -> dict[str, Any]:
    if not isinstance(row, dict) or row.get("type") not in ("run", "case", "prediction", "judgment", "diagnosis", "resume"):
        raise ValueError("unknown blind record")
    for key in ("id", "created_at"):
        if not isinstance(row.get(key), str) or not row[key].strip():
            raise ValueError(f"stored record requires string {key}")
    return row


def records() -> list[dict[str, Any]]:
    rows = []
    for row in paths.read_jsonl(ledger_path()):
        try:
            rows.append(_stored_record(row))
        except ValueError:
            continue
    return rows


def artifacts(profile: str) -> list[Path]:
    files = [paths.BOOTSTRAP_SOUL_PATH, paths.INTERACTION_POSTURE_PATH, paths.ALIGNMENT_SPEC_PATH, get_profile(profile).human_profile_path]
    files.extend(sorted((paths.SKILLS_DIR / profile).glob("*/SKILL.md")))
    return [path for path in files if path.is_file()]


def artifact_digest(profile: str) -> str:
    digest = hashlib.sha256()
    for path in artifacts(profile):
        digest.update(str(path.relative_to(paths.BUILD_ROOT)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def snapshot_dir(outputs: str) -> Path:
    return paths.ca_home() / "blind" / "outputs" / outputs


def snapshot_outputs(profile: str) -> Path:
    """Keep a copy of the exact artifacts a run tests so a repair can start from them."""
    target = snapshot_dir(artifact_digest(profile))
    if not target.is_dir():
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


def tested_outputs(profile: str, outputs: Any) -> bool:
    """Whether digest ``outputs`` names the current artifacts.

    Digests recorded before the build moved to CA home hashed other paths and the
    retired ``tools`` skills, so fall back to the content of the saved snapshot.
    """
    if outputs == artifact_digest(profile):
        return True
    if not isinstance(outputs, str) or not re.fullmatch(r"[0-9a-f]{12}", outputs):
        return False
    root = snapshot_dir(outputs)
    retired = root / "workspaces" / "skills" / "tools"
    saved = {
        path.relative_to(root): path.read_bytes()
        for path in root.rglob("*") if path.is_file() and not path.is_relative_to(retired)
    }
    return bool(saved) and saved == {path.relative_to(paths.BUILD_ROOT): path.read_bytes() for path in artifacts(profile)}


def _runs(rows: list[dict[str, Any]], profile: str) -> list[dict[str, Any]]:
    return [
        row for row in rows if row["type"] == "run" and row.get("profile") == profile
        and row.get("replay_format") == REPLAY_FORMAT
    ]


def current_run(profile: str) -> dict[str, Any] | None:
    stamp = current_stamp(profile)
    return next((
        row for row in reversed(_runs(records(), profile))
        if row.get("stamp") == stamp and tested_outputs(profile, row.get("outputs"))
    ), None)


def earlier_held_out(profile: str) -> list[dict[str, Any]]:
    run = current_run(profile)
    return [
        row for row in records()
        if row["type"] == "case" and row.get("profile") == profile and row.get("origin") == "held-out"
        and not row.get("bank_of") and row.get("run") != (run or {}).get("id")
    ]


def first_arm(case_id: str) -> str:
    return ARMS[int(hashlib.sha256(case_id.encode()).hexdigest(), 16) % 2]


def cases(profile: str) -> list[dict[str, Any]]:
    run = current_run(profile)
    if run is None:
        return []
    rows = records()
    found = []
    for case in (row for row in rows if row["type"] == "case" and row.get("run") == run["id"]):
        arms = {row["arm"]: row for row in rows if row["type"] == "prediction" and row.get("case") == case["id"] and isinstance(row.get("arm"), str)}
        judgment = next((row for row in rows if row["type"] == "judgment" and row.get("case") == case["id"]), None)
        found.append({**case, "predictions": arms, "judgment": judgment, "answer": answer(profile, case, arms)})
    return found


def _entry(profile: str, case_id: str, after: int) -> str | None:
    lines = _notes(profile)
    starts = [index for index, line in enumerate(lines) if line.startswith("## ")]
    for position, start in enumerate(starts):
        if start + 1 > after and case_id in lines[start]:
            end = starts[position + 1] if position + 1 < len(starts) else len(lines)
            return "\n".join(lines[start:end]).strip()
    return None


def _interview_text() -> str:
    try:
        return paths.INTERVIEW_NOTES_PATH.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def _normalized(text: str) -> str:
    return " ".join(text.split()).casefold()


def _missed_originals(rows: list[dict[str, Any]]) -> set[str]:
    by_id = {row["id"]: row for row in rows if row["type"] == "case"}
    return {
        by_id[row["case"]].get("bank_of") or row["case"]
        for row in rows if row["type"] == "judgment" and row.get("soul") == "missed" and row.get("case") in by_id
    }


def bank(profile: str) -> list[dict[str, Any]]:
    rows = records()
    leaked = _interview_text()
    missed = _missed_originals(rows)
    retired = {
        row.get("bank_of") or row["id"]
        for row in rows if row["type"] == "case" and row["id"] in leaked
    }
    quotes = [_normalized(row["quote"]) for row in current_evidence() if len(row.get("quote", "").strip()) >= LEAK_QUOTE]
    found: dict[str, dict[str, Any]] = {}
    for row in rows:
        if row["type"] != "case" or row.get("profile") != profile or row.get("origin") != "held-out":
            continue
        original = row.get("bank_of") or row["id"]
        if original in found or original in leaked or original in retired or original in missed:
            continue
        entry = _entry(profile, original, 0)
        if entry is None or any(quote in _normalized(entry) for quote in quotes):
            continue
        found[original] = {**row, "bank_of": original}
    return list(found.values())


def _entry_start(source: str, root: str, lines: list[str]) -> int:
    local = _local_source(source)
    if not local or local[0].resolve() != paths.INTERVIEW_NOTES_PATH.resolve() or local[1] is None:
        raise ValueError(f"Expected an interview citation for {root}: {source}")
    first = local[1]
    last = local[2] if local[2] is not None else first
    if not 1 <= first <= last <= len(lines):
        raise ValueError(f"Invalid interview range: {source}")
    start = next((i for i in range(first - 1, -1, -1) if lines[i].startswith("## ")), None)
    if start is None or root not in lines[start] or any(line.startswith("## ") for line in lines[start + 1:last]):
        raise ValueError(f"Expected one interview entry for {root}: {source}")
    if any(line.startswith("### ") for line in lines[start + 1:first]):
        raise ValueError(f"Cannot replay a follow-up without its original question: {source}")
    return start


def _exchange(source: str, root: str, lines: list[str]) -> tuple[int, str, str]:
    start = _entry_start(source, root, lines)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith(("## ", "### "))), len(lines))
    question, marker, response = "\n".join(lines[start + 1:end]).strip().partition("\nAnswer (verbatim):\n")
    if not marker or not question.startswith(("Question: ", "Hypothetical: ")):
        raise ValueError(f"Missing original question or answer: {source}")
    question = question.partition(": ")[2].strip()
    quoted = []
    for line in response.strip().splitlines():
        if not line.startswith(">"):
            break
        quoted.append(line)
    forbidden = (">", "Tentative reading:", "Answer (verbatim):", "Question:", "Hypothetical:")
    if not question or any(line.startswith(forbidden) for line in question.splitlines()[1:]) or not any(line[1:].strip() for line in quoted):
        raise ValueError(f"Ambiguous interview exchange: {source}")
    return start, question, "\n".join(quoted)


def answer(profile: str, case: dict[str, Any], arms: dict[str, dict[str, Any]]) -> str | None:
    if case["origin"] == "replay":
        try:
            _, question, text = _exchange(case["answer_source"], case["situation"], _interview_text().splitlines())
        except ValueError:
            return None
        if question != case["hypothetical"] or hashlib.sha256(text.encode()).hexdigest() != case["answer_digest"]:
            return None
        return text
    if set(arms) != set(ARMS):
        return None
    after = max(row["notes_lines"] for row in arms.values())
    if case.get("bank_of"):
        return _entry(profile, case["bank_of"], 0) or _entry(profile, case["id"], after)
    return _entry(profile, case["id"], after)


def replay_passed(rows: list[dict[str, Any]]) -> bool:
    replay = [row for row in rows if row["origin"] == "replay"]
    return bool(replay) and all(row["answer"] and row["judgment"] and row["judgment"]["soul"] == "matched" for row in replay)


def _matched(judgments: list[dict[str, Any]], arm: str) -> int:
    return sum(row[arm] == "matched" for row in judgments)


def held_out_verdict(judgments: list[dict[str, Any] | None]) -> bool | None:
    """Pass or fail for a run's held-out judgments; None while more judging or cases are needed.

    Enough matches without the lead over the control means the questions were too easy, so
    up to EXTRA_CASES more are asked before that counts as a failure.
    """
    judged = [row for row in judgments if row]
    if len(judged) < HELD_OUT or len(judged) < len(judgments):
        return None
    soul = _matched(judged, "soul")
    if soul * 100 < PASS_PERCENT * len(judged):
        return False
    if soul - _matched(judged, "control") >= PASS_LEAD:
        return True
    return None if len(judged) < HELD_OUT + EXTRA_CASES else False


def _held_out_judgments(rows: list[dict[str, Any]]) -> list[dict[str, Any] | None]:
    return [row["judgment"] for row in rows if row["origin"] == "held-out"]


def held_out_target(rows: list[dict[str, Any]]) -> int:
    judgments = _held_out_judgments(rows)
    if len(judgments) >= HELD_OUT and all(judgments) and held_out_verdict(judgments) is None:
        return len(judgments) + 1
    return max(HELD_OUT, len(judgments))


def previous_judged_run(profile: str, before: str | None = None) -> dict[str, Any] | None:
    """Latest judged run of this profile, ignoring `before` and every run after it."""
    rows = records()
    judged = {row["case"] for row in rows if row["type"] == "judgment"}
    runs = _runs(rows, profile)
    if before:
        runs = runs[:next((i for i, run in enumerate(runs) if run["id"] == before), len(runs))]
    for run in reversed(runs):
        if any(row["type"] == "case" and row.get("run") == run["id"] and row["id"] in judged for row in rows):
            return run
    return None


def regressions(profile: str, rows: list[dict[str, Any]]) -> tuple[str | None, set[str]]:
    """Replay cases missed now that the previous judged run matched."""
    run = current_run(profile)
    earlier = previous_judged_run(profile, run["id"]) if run else None
    if earlier is None:
        return None, set()
    ledger = records()
    judgments = {row["case"]: row for row in ledger if row["type"] == "judgment"}
    passed = {
        (_normalized(row["hypothetical"]), row.get("answer_digest"))
        for row in ledger
        if row["type"] == "case" and row.get("run") == earlier["id"] and row.get("origin") == "replay"
        and judgments.get(row["id"], {}).get("soul") == "matched"
    }
    return earlier["id"], {
        row["id"] for row in rows
        if row["origin"] == "replay" and row["judgment"] and row["judgment"]["soul"] != "matched"
        and (_normalized(row["hypothetical"]), row.get("answer_digest")) in passed
    }


def results(profile: str) -> dict[str, Any]:
    rows = cases(profile)
    judged = [row for row in rows if row["judgment"]]
    earlier, regressed = regressions(profile, rows)
    judgments = [row["judgment"] for row in judged]
    held_out = _held_out_judgments(rows)
    held_out_judged = [row for row in held_out if row]
    return {
        "run": (current_run(profile) or {}).get("id"), "cases": len(rows), "held_out": len(held_out),
        "replay_passed": replay_passed(rows), "judged": len(judged),
        "soul_matched": _matched(judgments, "soul"), "control_matched": _matched(judgments, "control"),
        "held_out_judged": len(held_out_judged), "held_out_soul_matched": _matched(held_out_judged, "soul"),
        "held_out_control_matched": _matched(held_out_judged, "control"),
        "passed": held_out_verdict(held_out) is True,
        "misses": [
            {**row, "id": row.get("bank_of") or row["id"], "regressed": row["id"] in regressed}
            for row in judged if row["judgment"]["soul"] != "matched"
        ],
        "previous_run": earlier, "regressions": len(regressed),
    }


def failure_count(profile: str) -> int:
    rows = records()
    judgments = {row["case"]: row for row in rows if row["type"] == "judgment"}
    resumed = {row.get("run") for row in rows if row["type"] == "resume" and row.get("profile") == profile}
    count = 0
    for run in reversed(_runs(rows, profile)):
        if run["id"] in resumed:
            break
        verdict = held_out_verdict([
            judgments.get(row["id"]) for row in rows
            if row["type"] == "case" and row["run"] == run["id"] and row["origin"] == "held-out"
        ])
        if verdict:
            break
        count += verdict is False
    return count


def last_misses(profile: str) -> list[dict[str, Any]]:
    rows = records()
    runs = _runs(rows, profile)
    judged = {row["case"]: row for row in rows if row["type"] == "judgment"}
    for run in reversed(runs):
        run_cases = [row for row in rows if row["type"] == "case" and row.get("run") == run["id"]]
        if any(row["id"] in judged for row in run_cases):
            return [
                {**row, "reason": judged[row["id"]]["reason"]}
                for row in run_cases if row["id"] in judged and judged[row["id"]]["soul"] != "matched"
            ]
    return []


def replay_cases(profile: str) -> list[dict[str, Any]]:
    known = {row["id"] for row in current_evidence()}
    matched = matched_roots()
    checks = sorted(
        (row["check"] for row in predictions(profile) if row["check"] and row["check"]["verdict"] == "matched"),
        key=lambda check: check["created_at"],
    )
    sources = {check["situation"]: check["source"] for check in checks}
    lines = _interview_text().splitlines()
    entries: dict[int, dict[str, Any]] = {}
    for situation in current_situations():
        if situation.get("profile") != profile or state(situation, known, matched) != "settled":
            continue
        root = situation["root"]
        source = sources[root]
        index, question, text = _exchange(source, root, lines)
        case = entries.setdefault(index, {
            "situation": root, "roots": [], "categories": [], "hypothetical": question,
            "answer_source": source, "answer_digest": hashlib.sha256(text.encode()).hexdigest(),
        })
        case["roots"].append(root)
        case["categories"] = sorted(set(case["categories"]).union(situation.get("categories", [])))
    if not entries:
        raise ValueError("replay requires a settled situation")
    return list(entries.values())


def start(profile: str) -> dict[str, Any]:
    from core.adjustment_review import blocker
    from core.adjustments import active

    with paths.ledger_lock(ledger_path()):
        problem = blocker(profile)
        if problem:
            raise ValueError(problem)
        if current_run(profile):
            raise ValueError("a blind test run already exists for the current compile stamp")
        run = {
            "type": "run", "id": str(uuid.uuid4()), "created_at": paths.utc_now(), "profile": profile,
            "stamp": current_stamp(profile), "outputs": artifact_digest(profile), "replay_format": REPLAY_FORMAT,
        }
        snapshot_outputs(profile)
        rows = [run]
        for case in replay_cases(profile):
            rows.append({
                "type": "case", "id": str(uuid.uuid4()), "created_at": paths.utc_now(), "run": run["id"],
                "profile": profile, "origin": "replay", "author": "cli", **case,
            })
        reusable = [] if active(profile) else bank(profile)[:HELD_OUT - 1]
        for banked in reusable:
            rows.append({
                "type": "case", "id": str(uuid.uuid4()), "created_at": paths.utc_now(), "run": run["id"],
                "profile": profile, "origin": "held-out", "bank_of": banked["bank_of"],
                "hypothetical": banked["hypothetical"], "categories": banked.get("categories", []), "author": "cli",
            })
        paths.append_jsonl(ledger_path(), rows)
    return run


def _require(record: Any, keys: tuple[str, ...]) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("record must be a JSON object")
    for key in keys:
        if not isinstance(record.get(key), str) or not record[key].strip():
            raise ValueError(f"{key} must be a non-empty string")
    if record["author"] == MAIN_AGENT:
        raise ValueError("blind test records come from subagents, not the main agent")
    return record


def _case(case_id: str) -> dict[str, Any]:
    for profile in list_profiles():
        found = next((row for row in cases(profile) if row["id"] == case_id), None)
        if found:
            return found
    raise ValueError(f"case is not in a current blind test run: {case_id}")


def add_case(record: Any) -> dict[str, Any]:
    record = _require(record, ("profile", "hypothetical", "author"))
    profile = record["profile"]
    if profile not in list_profiles():
        raise ValueError("profile must be a registered profile")
    categories = record.get("categories")
    if not isinstance(categories, list) or not categories or any(item not in seeds(profile) for item in categories):
        raise ValueError("categories must name at least one questionnaire category of the profile")
    with paths.ledger_lock(ledger_path()):
        run = current_run(profile)
        if run is None:
            raise ValueError("start a blind test run first")
        rows = cases(profile)
        if sum(row["origin"] == "held-out" for row in rows) >= held_out_target(rows):
            raise ValueError("no more held-out cases needed")
        if any(_normalized(row["hypothetical"]) == _normalized(record["hypothetical"]) for row in rows + earlier_held_out(profile)):
            raise ValueError("write a new hypothetical")
        row = {
            "type": "case", "id": str(uuid.uuid4()), "created_at": paths.utc_now(), "run": run["id"],
            "profile": profile, "origin": "held-out", "hypothetical": record["hypothetical"].strip(),
            "categories": categories, "author": record["author"],
        }
        paths.append_jsonl(ledger_path(), [row])
    return row


def add_prediction(record: Any) -> dict[str, Any]:
    record = _require(record, ("case", "arm", "prediction", "author"))
    if record["arm"] not in ARMS:
        raise ValueError(f"arm must be one of {', '.join(ARMS)}")
    with paths.ledger_lock(ledger_path()):
        case = _case(record["case"])
        if record["arm"] in case["predictions"]:
            raise ValueError(f"case already has a {record['arm']} prediction")
        if record["author"] in {case["author"], *(row["author"] for row in case["predictions"].values())}:
            raise ValueError("each arm needs its own predictor, distinct from the case author")
        row = {
            "type": "prediction", "id": str(uuid.uuid4()), "created_at": paths.utc_now(), "case": case["id"],
            "arm": record["arm"], "prediction": record["prediction"].strip(), "author": record["author"],
            "notes_lines": len(_notes(case["profile"])),
        }
        paths.append_jsonl(ledger_path(), [row])
    return row


def record_answers(answers: dict[str, str]) -> None:
    entries = []
    with paths.ledger_lock(ledger_path()):
        for identifier, text in answers.items():
            case = _case(identifier)
            if case["origin"] != "held-out" or set(case["predictions"]) != set(ARMS):
                raise ValueError(f"{identifier} needs both blind predictions before recording an answer")
            body = "\n".join(f"> {line.rstrip()}" if line.strip() else ">" for line in text.strip().splitlines())
            entry = f"## {identifier}\n{body}"
            if case["answer"] == entry:
                continue
            if case["answer"] is not None:
                raise ValueError(f"{identifier} already has a different answer")
            entries.append((notes_path(case["profile"]), entry))
        for path, entry in entries:
            prior = path.read_text(encoding="utf-8").rstrip() if path.exists() else ""
            paths.atomic_write(path, f"{prior}\n\n{entry}\n".lstrip("\n"))


def add_judgment(record: Any) -> dict[str, Any]:
    record = _require(record, ("case", "first", "second", "reason", "author"))
    if record["first"] not in VERDICTS or record["second"] not in VERDICTS:
        raise ValueError(f"first and second must be one of {', '.join(VERDICTS)}")
    with paths.ledger_lock(ledger_path()):
        case = _case(record["case"])
        if case["judgment"]:
            raise ValueError("case already judged")
        if not case["answer"] or set(case["predictions"]) != set(ARMS):
            raise ValueError("case needs both predictions and the person's answer before judging")
        if record["author"] in {case["author"], *(row["author"] for row in case["predictions"].values())}:
            raise ValueError("the judge wrote this case or one of its predictions; dispatch a different subagent")
        first = first_arm(case["id"])
        second = ARMS[1 - ARMS.index(first)]
        row = {
            "type": "judgment", "id": str(uuid.uuid4()), "created_at": paths.utc_now(), "case": case["id"],
            first: record["first"], second: record["second"], "reason": record["reason"].strip(), "author": record["author"],
        }
        paths.append_jsonl(ledger_path(), [row])
    return row


def diagnosis(run: str) -> dict[str, Any] | None:
    return next((row for row in records() if row["type"] == "diagnosis" and row["run"] == run), None)


def diagnose(record: Any) -> dict[str, Any]:
    record = _require(record, ("profile", "run", "action", "reason", "author"))
    profile = record["profile"]
    if profile not in list_profiles() or record["action"] not in ("recompile", "interview", "review"):
        raise ValueError("expected a registered profile and recompile, interview or review")
    with paths.ledger_lock(ledger_path()):
        result = results(profile)
        rows = cases(profile)
        if result["run"] != record["run"] or diagnosis(record["run"]):
            raise ValueError("expected undiagnosed current run")
        if held_out_verdict(_held_out_judgments(rows)) is not False:
            raise ValueError("diagnose only a run whose judged held-out cases failed the pass mark")
        if record["action"] == "recompile" and not any(
            row["origin"] == "held-out" and row["judgment"] and row["judgment"]["soul"] != "matched" for row in rows
        ):
            raise ValueError("no held-out answer was wrong, so ask harder questions or send it to human review")
        for case in rows:
            if record["author"] in {
                case["author"], (case["judgment"] or {}).get("author"), *(arm["author"] for arm in case["predictions"].values()),
            }:
                raise ValueError("dispatch an independent reviewer")
        row = {**record, "type": "diagnosis", "id": str(uuid.uuid4()), "created_at": paths.utc_now()}
        paths.append_jsonl(ledger_path(), [row])
    return row


def resume(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict) or not all(
        isinstance(record.get(key), str) and record[key].strip() for key in ("profile", "reason", "author")
    ):
        raise ValueError("resume requires profile, reason and author")
    if record["author"].strip().casefold() == MAIN_AGENT.casefold():
        raise ValueError("resume records the person's decision; name the person as author")
    profile = record["profile"]
    if profile not in list_profiles():
        raise ValueError("profile must be a registered profile")
    with paths.ledger_lock(ledger_path()):
        run = current_run(profile)
        if run is None or failure_count(profile) < MAX_FAILURES:
            raise ValueError("resume only lifts a failed-run limit on the current run")
        row = {
            "type": "resume", "id": str(uuid.uuid4()), "created_at": paths.utc_now(), "profile": profile,
            "run": run["id"], "reason": record["reason"].strip(), "author": record["author"].strip(),
        }
        paths.append_jsonl(ledger_path(), [row])
    return row


def add_parsers(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("blind", help="Blind-test the compiled outputs against the person's answers.")
    commands = parser.add_subparsers(dest="blind_command", required=True)
    command = commands.add_parser("start")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.set_defaults(func=handle_start)
    for name, func in (("case", handle_case), ("predict", handle_predict), ("judge", handle_judge), ("diagnose", handle_diagnose)):
        command = commands.add_parser(name)
        command.add_argument("file", nargs="?", default="-")
        command.set_defaults(func=func)
    command = commands.add_parser("resume")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.add_argument("--reason", required=True)
    command.add_argument("--author", required=True)
    command.set_defaults(func=handle_resume)
    command = commands.add_parser("show")
    command.add_argument("--profile", required=True, choices=list_profiles())
    command.add_argument("--json", action="store_true")
    command.set_defaults(func=handle_show)


def _read(args: argparse.Namespace) -> Any:
    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    return json.loads(text)


def handle_start(args: argparse.Namespace) -> None:
    run = start(args.profile)
    rows = cases(args.profile)
    print(f"{run['id']} replay cases={sum(row['origin'] == 'replay' for row in rows)} banked held-out={sum(bool(row.get('bank_of')) for row in rows)}")


def handle_case(args: argparse.Namespace) -> None:
    print(add_case(_read(args))["id"])


def handle_predict(args: argparse.Namespace) -> None:
    row = add_prediction(_read(args))
    print(f"{row['id']} arm={row['arm']}")


def handle_judge(args: argparse.Namespace) -> None:
    row = add_judgment(_read(args))
    print(f"{row['id']} soul={row['soul']} control={row['control']}")


def handle_diagnose(args: argparse.Namespace) -> None:
    print(diagnose(_read(args))["action"])


def handle_show(args: argparse.Namespace) -> None:
    result = results(args.profile)
    if args.json:
        print(json.dumps({**result, "cases": cases(args.profile)}, indent=2))
        return
    print(
        f"run {result['run'] or 'none'}: {result['cases']} cases ({result['held_out']} held-out), "
        f"{result['judged']} judged, soul {result['soul_matched']} matched, control {result['control_matched']} matched; "
        f"held-out soul {result['held_out_soul_matched']} vs control {result['held_out_control_matched']} of {result['held_out_judged']} judged, "
        f"{'PASS' if result['passed'] else 'not passed'}"
    )
    if result["regressions"]:
        print(f"regressions: {result['regressions']} replay case(s) matched in run {result['previous_run']}")
    for row in result["misses"]:
        flag = ", regressed" if row["regressed"] else ""
        print(f"- miss {row['id']} ({row['origin']}{flag}): {row['hypothetical']}")


def handle_resume(args: argparse.Namespace) -> None:
    print(resume({"profile": args.profile, "reason": args.reason, "author": args.author})["id"])
