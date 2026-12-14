"""Durable workflow turns and a named-tool transport for the harness driver."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import sys
import uuid
from pathlib import Path
from typing import Any

from core import blind, cards, interview, next_step, paths, workflow_tasks
from core.doctor import report, stage_results
from core.predictions import open_prediction

MESSAGE_LIMIT = 15


def _session_path() -> Path:
    checkout = hashlib.sha256(str(paths.REPO_ROOT).encode()).hexdigest()[:16]
    return paths.ca_home() / "workflow" / f"{checkout}.json"


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def _ids(values: Any, label: str) -> list[str]:
    if not isinstance(values, list) or any(not isinstance(value, str) or not value for value in values):
        raise ValueError(f"{label} must be an array of IDs")
    if len(values) != len(set(values)):
        raise ValueError(f"{label} contains duplicate IDs")
    return values


def _save(path: Path, session: dict[str, Any]) -> None:
    paths.atomic_write(path, json.dumps(session, indent=2, ensure_ascii=False) + "\n")


def _budget(session: dict[str, Any]) -> int:
    return max(0, (MESSAGE_LIMIT - 1 - session["used"]) // 2)


def _current_work() -> dict[str, Any]:
    stage = next((row["stage"] for row in stage_results() if not row["healthy"]), "complete")
    return workflow_tasks.work(stage)


def _new_offer(path: Path, session: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    if session["offer"] is not None:
        raise ValueError("the current question still needs an answer")
    if not _budget(session):
        raise ValueError("there is no room for another exchange")
    work = _current_work()
    identifier = str(uuid.uuid4())
    if args["kind"] == "held_out":
        selected = _ids(args.get("cases"), "cases")
        available = {row["id"]: row for row in work["held_out"]}
        if not 1 <= len(selected) <= 3 or any(case not in available for case in selected):
            raise ValueError("select one to three current unanswered held-out cases with both predictions")
        offer = {"id": identifier, "kind": "held_out", "questions": [available[case] for case in selected]}
    elif args["kind"] == "interview":
        main = work["main"] or {}
        if main.get("kind") not in {"pose a hypothetical", "resolve one validation gap"}:
            raise ValueError("there is no current interview question")
        title = main.get("title") or _text(args.get("title"), "title")
        question = _text(args.get("question"), "question")
        roots = _ids(args.get("roots", []), "roots")
        if any(line.lstrip().startswith("##") for line in question.splitlines()) or "\n" in title:
            raise ValueError("question and title must not introduce a notes heading")
        offered = {"id": "interview", "question": question}
        predictors = next_step.next_cards(predict=roots, question=question) if roots else []
        offer = {"id": identifier, "kind": "interview", "questions": [offered], "roots": roots,
                 "title": title, "predictors": [card["card"] for card in predictors]}
    else:
        raise ValueError("expected an interview or held-out question")
    _offer_status(offer)
    session["offer"] = offer
    session["used"] += 2
    _save(path, session)
    return offer


def _offer_status(offer: dict[str, Any]) -> dict[str, Any]:
    workers = []
    for root, identifier in zip(offer.get("roots", []), offer.get("predictors", []), strict=True):
        row = cards.load(identifier)
        prediction = open_prediction(root)
        if row is None:
            raise ValueError(f"missing predictor card {identifier}")
        if prediction is not None:
            if prediction["author"] != row["author"]:
                raise ValueError(f"{root} has an unchecked prediction from a different question")
            continue
        workers.append({"id": identifier, "skill": row["skill"], "profile": row["profile"],
                        "label": "predict the person's answer",
                        "running": bool(row["claimed_at"]) and not cards.stale_claim(row["claimed_at"])})
    return {"id": offer["id"], "questions": offer["questions"], "workers": workers, "kind": offer["kind"]}


def _reply(path: Path, session: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    answers = args.get("answers")
    if not isinstance(answers, dict):
        raise ValueError("answers must be an object keyed by the offered question IDs")
    answers = {key: _text(value, "answer") for key, value in answers.items()}
    reading = args.get("reading")
    if reading is not None:
        reading = _text(reading, "reading")
    digest = hashlib.sha256(json.dumps([answers, reading], sort_keys=True).encode()).hexdigest()
    last = session.get("last")
    if last and last["id"] == args.get("offer"):
        if last["digest"] != digest:
            raise ValueError("a different reply was already recorded for this offer")
        return last["result"]
    offer = session["offer"]
    if not offer or offer["id"] != args.get("offer") or set(answers) != {row["id"] for row in offer["questions"]}:
        raise ValueError("reply must cover every question in the current offer")
    if _offer_status(offer)["workers"]:
        raise ValueError("hold the answer until its independent predictors have recorded")
    result = {"recorded": list(answers)}
    if offer["kind"] == "held_out":
        if reading is not None:
            raise ValueError("held-out answers must not include an interview reading")
        blind.record_answers(answers)
    else:
        reading = _text(reading, "reading")
        source = interview.add_entry(
            offer["roots"], offer["title"], offer["questions"][0]["question"], answers["interview"],
            reading, receipt=offer["id"],
        )
        result["source"] = source
    session["offer"] = None
    session["last"] = {"id": offer["id"], "digest": digest, "result": result}
    _save(path, session)
    return result


def _finish(path: Path, session: dict[str, Any], args: dict[str, Any]) -> dict[str, Any]:
    health = report()
    kind = args["kind"]
    if kind == "complete":
        if session["offer"] or health["current_stage"] != "complete" or any(health["corrupt_lines"].values()):
            raise ValueError("the workflow gates have not passed")
    elif kind != "blocked":
        raise ValueError("expected a complete or blocked finish")
    terminal = {"kind": kind, "messages": session["used"] + 1, "reason": _text(args["reason"], "reason"), "health": health}
    if kind == "complete":
        terminal["soul"] = str(paths.BOOTSTRAP_SOUL_PATH)
    session["terminal"] = terminal
    _save(path, session)
    return terminal


def request(method: str, args: dict[str, Any]) -> Any:
    path = _session_path()
    with paths.ledger_lock(path):
        session = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"used": 0, "offer": None, "terminal": None}
        if method == "status":
            health = report()
            status = {"health": health, "exchanges": _budget(session), "offer": session["offer"], "terminal": session["terminal"]}
            if (args.get("include_work") and not session["offer"] and not session["terminal"]
                    and not any(health["corrupt_lines"].values())):
                status["batch"] = workflow_tasks.work(health["current_stage"])
            return status
        if method == "restart":
            if not session["terminal"]:
                raise ValueError("restart requires a finished or blocked session")
            pending = session["offer"]
            _save(path, {**session, "used": 2 if pending else 0, "terminal": None})
            return {"restarted": True}
        if session["terminal"]:
            return session["terminal"]
        if method == "action":
            if args in _current_work()["actions"]:
                workflow_tasks.perform(args)
                return {"performed": args["kind"]}
            return {"performed": None}
        if method == "offer":
            return _new_offer(path, session, args)
        if method == "pending":
            return _offer_status(session["offer"]) if session["offer"] else None
        if method == "reply":
            return _reply(path, session, args)
        if method == "reserve":
            return cards.reserve(_ids(args.get("ids"), "cards"))
        if method == "release":
            identifier = _text(args.get("id"), "card ID")
            current = _offer_status(session["offer"]) if session["offer"] else _current_work()
            if identifier not in {task["id"] for task in current["workers"] if task["running"]}:
                raise ValueError("only an unfinished running card can be retried")
            cards.release(identifier)
            return {"released": identifier}
        if method == "finish":
            return _finish(path, session, args)
        raise ValueError(f"unknown workflow method: {method}")


def serve(_args: argparse.Namespace) -> None:
    for line in sys.stdin:
        try:
            call = json.loads(line)
            if not isinstance(call, dict) or not isinstance(call.get("args"), dict):
                raise ValueError("expected a method with an arguments object")
            with contextlib.redirect_stdout(io.StringIO()):
                value = request(call.get("method", ""), call["args"])
            response = {"ok": True, "value": value}
        except (KeyError, OSError, ValueError) as error:
            response = {"ok": False, "error": str(error)}
        print(json.dumps(response, ensure_ascii=False), flush=True)


def add_parser(subparsers: argparse._SubParsersAction[Any]) -> None:
    parser = subparsers.add_parser("workflow-tools", help=argparse.SUPPRESS)
    parser.set_defaults(func=serve)
