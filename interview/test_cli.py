"""End-to-end tests for the standalone interview CLI contract and invariants."""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

INTERVIEW_DIR = Path(__file__).resolve().parent
CLI = INTERVIEW_DIR / "cli.py"


class InterviewCLITest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / "ca-home"
        self.env = {**os.environ, "CA_HOME": str(self.home)}

    def run_cli(
        self,
        *args: str,
        stdin: str = "{}",
        cli: Path | None = None,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(cli or CLI), *args],
            input=stdin,
            text=True,
            capture_output=True,
            env=env or self.env,
            check=False,
        )

    def call(self, name: str, args: dict[str, Any], *, cli: Path | None = None) -> Any:
        result = self.run_cli("call", name, stdin=json.dumps(args), cli=cli)
        self.assertEqual(result.returncode, 0, msg=f"{name} failed: {result.stderr}")
        return json.loads(result.stdout)

    def call_fail(
        self, name: str, args: dict[str, Any], *, cli: Path | None = None, contains: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        result = self.run_cli("call", name, stdin=json.dumps(args), cli=cli)
        self.assertNotEqual(result.returncode, 0, msg=f"{name} unexpectedly succeeded")
        if contains is not None:
            self.assertIn(contains, result.stderr)
        return result

    def state(self) -> dict[str, Any]:
        return json.loads((self.home / "interview" / "state.json").read_text(encoding="utf-8"))

    def start(self, max_questions: int = 5) -> dict[str, Any]:
        return self.call(
            "interview_start",
            {"title": "Test interview", "bounds": {"max_questions": max_questions}},
        )

    def ask_answer(self, interview_id: str, question: str, answer: str) -> tuple[dict[str, Any], dict[str, Any]]:
        asked = self.call("interview_ask", {"interview_id": interview_id, "question": question})
        answered = self.call("interview_answer", {"question_id": asked["id"], "answer": answer})
        return asked, answered

    def test_schema_contract(self) -> None:
        result = self.run_cli("schema")
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        schema = json.loads(result.stdout)
        expected = {
            "interview_start", "interview_get", "interview_pause", "interview_resume",
            "interview_close", "interview_ask", "interview_answer", "interpretation_add",
            "interpretation_list", "evidence_add", "evidence_list", "defer_add",
            "defer_resolve", "defer_list", "card_issue", "card_claim", "card_complete",
            "card_release", "card_list", "artifact_add", "artifact_get", "artifact_list",
            "evaluation_add", "evaluation_list", "override_add", "override_list",
        }
        self.assertTrue(expected.issubset(schema))
        for name, definition in schema.items():
            self.assertEqual(set(definition), {"description", "inputSchema"}, msg=name)
            self.assertIsInstance(definition["description"], str)
            self.assertTrue(definition["description"].strip())
            self.assertEqual(definition["inputSchema"]["type"], "object", msg=name)

    def test_schema_validates_calls_before_dispatch(self) -> None:
        self.call_fail("interview_start", {"title": "x"}, contains="missing required property bounds")
        self.call_fail(
            "interview_start",
            {"title": "x", "bounds": {"max_questions": 1}, "extra": True},
            contains="unexpected property extra",
        )
        self.call_fail("interview_start", {"title": "x", "bounds": {"max_questions": 0}})
        self.call_fail("no_such_tool", {}, contains="unknown tool")
        result = self.run_cli("call", "interview_get", stdin="[]")
        self.assertNotEqual(result.returncode, 0)
        result = self.run_cli("call", "interview_get", stdin="{not json")
        self.assertNotEqual(result.returncode, 0)
        result = self.run_cli("schema", "extra")
        self.assertNotEqual(result.returncode, 0)

    def test_resume_with_declined_question(self) -> None:
        ref = {"interview_id": self.start(max_questions=2)["id"]}
        self.ask_answer(ref["interview_id"], "First?", "Exact answer")
        self.call("interview_ask", {**ref, "question": "Second?"})
        self.call("interview_pause", ref)
        pending, = self.call("interview_list", {})["interviews"]
        self.assertEqual(pending["id"], ref["interview_id"])
        transcript = self.call("interview_get", {**ref, "transcript": True})["transcript"]
        self.assertEqual(transcript[0]["answer"]["text"], "Exact answer")
        self.call("interview_resume", ref)
        self.call("interview_skip", {"question_id": transcript[1]["id"]})
        self.call_fail("interview_ask", {**ref, "question": "Third?"}, contains="bound reached")
        self.call("interview_close", {**ref, "outcome": "completed"})
        self.assertEqual(self.call("interview_list", {})["interviews"], [])

    def test_bounded_lifecycle_and_verbatim_answers(self) -> None:
        interview = self.start(max_questions=2)
        self.assertEqual(interview["status"], "active")
        first, answer = self.ask_answer(interview["id"], "How do you decide?", "  Ship\non  Fridays.  ")
        self.assertEqual(answer["text"], "  Ship\non  Fridays.  ")
        self.assertEqual(answer["sha256"], hashlib.sha256("  Ship\non  Fridays.  ".encode()).hexdigest())
        self.assertEqual(first["status"], "open")
        second = self.call("interview_ask", {"interview_id": interview["id"], "question": "Second?"})
        self.call_fail(
            "interview_ask", {"interview_id": interview["id"], "question": "Third?"},
            contains="question bound reached",
        )
        paused = self.call("interview_pause", {"interview_id": interview["id"], "reason": "break"})
        self.assertEqual(paused["status"], "paused")
        self.call_fail(
            "interview_answer", {"question_id": second["id"], "answer": "yes"}, contains="require an active interview"
        )
        self.call_fail(
            "interview_ask", {"interview_id": interview["id"], "question": "While paused?"},
            contains="require an active interview",
        )
        resumed = self.call("interview_resume", {"interview_id": interview["id"]})
        self.assertEqual(resumed["status"], "active")
        self.call_fail(
            "interview_close", {"interview_id": interview["id"], "outcome": "completed"},
            contains="unanswered question",
        )
        self.call("interview_answer", {"question_id": second["id"], "answer": "yes"})
        self.call_fail(
            "interview_answer", {"question_id": second["id"], "answer": "again"},
            contains="not open",
        )
        closed = self.call(
            "interview_close", {"interview_id": interview["id"], "outcome": "completed", "reason": "done"}
        )
        self.assertEqual(closed["status"], "closed")
        self.assertEqual(closed["outcome"], "completed")
        self.call_fail("interview_resume", {"interview_id": interview["id"]}, contains="cannot resume")
        self.call_fail("interview_pause", {"interview_id": interview["id"]}, contains="cannot pause")
        fetched = self.call("interview_get", {"interview_id": interview["id"]})
        self.assertEqual(fetched["counts"]["questions"], 2)
        self.assertEqual(fetched["counts"]["answers"], 2)
        self.assertEqual(fetched["counts"]["open_questions"], 0)

    def test_abandoned_interview_allows_open_questions(self) -> None:
        interview = self.start()
        self.call("interview_ask", {"interview_id": interview["id"], "question": "Open?"})
        closed = self.call("interview_close", {"interview_id": interview["id"], "outcome": "abandoned"})
        self.assertEqual(closed["outcome"], "abandoned")
        self.call_fail(
            "interview_ask", {"interview_id": interview["id"], "question": "After close?"},
            contains="interview is closed",
        )

    def test_interpretations_stay_separate_from_answers(self) -> None:
        interview = self.start()
        _question, answer = self.ask_answer(interview["id"], "What matters?", "Speed matters.")
        first = self.call(
            "interpretation_add",
            {"answer_id": answer["id"], "interpretation": "Values speed", "author": "reader-a"},
        )
        second = self.call(
            "interpretation_add",
            {"answer_id": answer["id"], "interpretation": "Values reliability too", "author": "reader-b"},
        )
        self.assertNotEqual(first["id"], second["id"])
        listed = self.call("interpretation_list", {"answer_id": answer["id"]})
        self.assertEqual(len(listed["items"]), 2)
        stored = self.state()
        self.assertEqual(stored["answers"][answer["id"]]["text"], "Speed matters.")
        self.assertEqual(len(stored["interpretations"]), 2)
        self.call_fail("interpretation_add", {"answer_id": "missing", "interpretation": "x"})
        self.call_fail("interpretation_add", {"answer_id": answer["id"], "interpretation": "  "})

    def test_evidence_provenance_and_verbatim_quotes(self) -> None:
        interview = self.start()
        _question, answer = self.ask_answer(interview["id"], "Policy?", "We ship on Fridays. Never on Mondays.")
        evidence = self.call(
            "evidence_add",
            {
                "interview_id": interview["id"],
                "answer_id": answer["id"],
                "quote": "Never on Mondays.",
                "claim": "Mondays are excluded",
                "author": "reader",
            },
        )
        self.assertTrue(evidence["verified"])
        self.assertEqual(evidence["source_kind"], "answer")
        self.assertEqual(evidence["source_id"], answer["id"])
        self.assertEqual(evidence["offset"], 20)
        self.assertEqual(evidence["end_offset"], 37)
        self.call_fail(
            "evidence_add",
            {"interview_id": interview["id"], "answer_id": answer["id"], "quote": "never on mondays"},
            contains="verbatim",
        )
        self.call_fail(
            "evidence_add",
            {"interview_id": interview["id"], "answer_id": answer["id"], "quote": "Never  on Mondays."},
            contains="verbatim",
        )
        external = self.call(
            "evidence_add",
            {"interview_id": interview["id"], "source": "notes/decision.md:12", "quote": "Ship weekly"},
        )
        self.assertFalse(external["verified"])
        self.assertEqual(external["source_kind"], "external")
        self.assertIsNone(external["answer_id"])
        self.call_fail(
            "evidence_add",
            {"interview_id": interview["id"], "answer_id": answer["id"], "source": "both", "quote": "We"},
            contains="exactly one",
        )
        self.call_fail("evidence_add", {"interview_id": interview["id"], "quote": "We"}, contains="exactly one")
        other = self.start()
        self.call_fail(
            "evidence_add",
            {"interview_id": other["id"], "answer_id": answer["id"], "quote": "We"},
            contains="does not belong",
        )
        listed = self.call("evidence_list", {"interview_id": interview["id"], "answer_id": answer["id"]})
        self.assertEqual(len(listed["items"]), 1)

    def test_deferred_work(self) -> None:
        interview = self.start()
        item = self.call(
            "defer_add",
            {
                "interview_id": interview["id"],
                "description": "Ask about pricing",
                "reason": "Not relevant yet",
                "resume_when": "After product scope is settled",
            },
        )
        self.assertEqual(item["status"], "open")
        self.assertEqual(len(self.call("defer_list", {"status": "open"})["items"]), 1)
        resolved = self.call("defer_resolve", {"deferral_id": item["id"], "resolution": "Answered later"})
        self.assertEqual(resolved["status"], "resolved")
        self.call_fail(
            "defer_resolve", {"deferral_id": item["id"], "resolution": "Again"},
            contains="not open",
        )
        self.assertEqual(len(self.call("defer_list", {"status": "resolved"})["items"]), 1)
        self.call_fail(
            "defer_add", {"interview_id": interview["id"], "description": "x", "reason": " "},
            contains="non-empty",
        )
        self.call_fail("defer_add", {"interview_id": "missing", "description": "x", "reason": "y"})

    def test_worker_cards(self) -> None:
        interview = self.start()
        card = self.call(
            "card_issue",
            {
                "interview_id": interview["id"],
                "role": "evidence",
                "title": "Extract evidence",
                "instructions": "Quote the answer.",
                "metadata": {"priority": 1},
            },
        )
        self.assertEqual(card["status"], "open")
        claimed = self.call("card_claim", {"card_id": card["id"], "worker": "worker-a"})
        self.assertEqual(claimed["claimed_by"], "worker-a")
        self.call_fail("card_claim", {"card_id": card["id"], "worker": "worker-b"}, contains="not open")
        self.call_fail(
            "card_complete", {"card_id": card["id"], "worker": "worker-b", "result": {"ok": True}},
            contains="different worker",
        )
        released = self.call("card_release", {"card_id": card["id"], "worker": "worker-a"})
        self.assertEqual(released["status"], "open")
        self.assertIsNone(released["claimed_by"])
        self.call("card_claim", {"card_id": card["id"], "worker": "worker-b"})
        self.call_fail(
            "card_complete", {"card_id": card["id"], "worker": "worker-b", "result": None},
            contains="must not be null",
        )
        completed = self.call(
            "card_complete", {"card_id": card["id"], "worker": "worker-b", "result": {"ok": True}}
        )
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(completed["result"], {"ok": True})
        self.call_fail("card_release", {"card_id": card["id"], "worker": "worker-b"}, contains="not claimed")
        self.assertEqual(len(self.call("card_list", {"interview_id": interview["id"]})["items"]), 1)
        self.call_fail(
            "card_issue",
            {"interview_id": "missing", "role": "r", "title": "t", "instructions": "i"},
        )

    def test_artifacts_provenance_and_revisions(self) -> None:
        interview = self.start()
        _question, answer = self.ask_answer(interview["id"], "What?", "Concise.")
        evidence = self.call(
            "evidence_add", {"interview_id": interview["id"], "answer_id": answer["id"], "quote": "Concise."}
        )
        card = self.call(
            "card_issue",
            {"interview_id": interview["id"], "role": "writer", "title": "Draft", "instructions": "Write it."},
        )
        self.call("card_claim", {"card_id": card["id"], "worker": "writer-1"})
        self.call("card_complete", {"card_id": card["id"], "worker": "writer-1", "result": "draft"})
        artifact = self.call(
            "artifact_add",
            {
                "interview_id": interview["id"],
                "name": "soul.md",
                "content": "Be concise.",
                "producer": "writer-1",
                "source_card_id": card["id"],
                "evidence_ids": [evidence["id"]],
            },
        )
        self.assertEqual(artifact["sha256"], hashlib.sha256(b"Be concise.").hexdigest())
        self.assertEqual(artifact["source_card_id"], card["id"])
        self.assertEqual(artifact["evidence_ids"], [evidence["id"]])
        self.call_fail(
            "artifact_add",
            {"interview_id": interview["id"], "name": "soul.md", "content": "Other", "producer": "writer-1"},
            contains="supersedes",
        )
        revised = self.call(
            "artifact_add",
            {
                "interview_id": interview["id"],
                "name": "soul.md",
                "content": "Be concise and kind.",
                "producer": "writer-1",
                "supersedes": artifact["id"],
            },
        )
        self.assertEqual(revised["supersedes"], artifact["id"])
        self.call_fail(
            "artifact_add",
            {
                "interview_id": interview["id"],
                "name": "soul.md",
                "content": "Third",
                "producer": "writer-1",
                "supersedes": artifact["id"],
            },
            contains="already superseded",
        )
        self.call_fail(
            "artifact_add",
            {
                "interview_id": interview["id"],
                "name": "other.md",
                "content": "Third",
                "producer": "writer-1",
                "supersedes": revised["id"],
            },
            contains="same name",
        )
        self.call_fail(
            "artifact_add",
            {
                "interview_id": interview["id"],
                "name": "x.md",
                "content": "x",
                "producer": "writer-1",
                "evidence_ids": [evidence["id"], evidence["id"]],
            },
            contains="unique",
        )
        fetched = self.call("artifact_get", {"artifact_id": artifact["id"]})
        self.assertEqual(fetched["content"], "Be concise.")
        current = self.call("artifact_list", {"interview_id": interview["id"], "current_only": True})
        self.assertEqual([row["id"] for row in current["items"]], [revised["id"]])
        all_rows = self.call("artifact_list", {"interview_id": interview["id"]})
        self.assertEqual(len(all_rows["items"]), 2)

    def test_independent_evaluations(self) -> None:
        interview = self.start()
        card = self.call(
            "card_issue",
            {"interview_id": interview["id"], "role": "writer", "title": "Draft", "instructions": "Write."},
        )
        self.call("card_claim", {"card_id": card["id"], "worker": "bob"})
        self.call("card_complete", {"card_id": card["id"], "worker": "bob", "result": "ok"})
        artifact = self.call(
            "artifact_add",
            {
                "interview_id": interview["id"],
                "name": "out.md",
                "content": "Output",
                "producer": "alice",
                "source_card_id": card["id"],
            },
        )
        self.call_fail(
            "evaluation_add",
            {"artifact_id": artifact["id"], "evaluator": "alice", "verdict": "pass"},
            contains="independent of the artifact producer",
        )
        self.call_fail(
            "evaluation_add",
            {"artifact_id": artifact["id"], "evaluator": "bob", "verdict": "pass"},
            contains="independent of the source card worker",
        )
        self.call_fail(
            "evaluation_add",
            {"artifact_id": artifact["id"], "evaluator": "carol", "verdict": "maybe"},
        )
        evaluation = self.call(
            "evaluation_add",
            {
                "artifact_id": artifact["id"],
                "evaluator": "carol",
                "verdict": "pass",
                "rationale": "Meets the evidence.",
            },
        )
        self.assertEqual(evaluation["artifact_sha256"], artifact["sha256"])
        listed = self.call("evaluation_list", {"artifact_id": artifact["id"]})
        self.assertEqual(len(listed["items"]), 1)
        self.call_fail("evaluation_add", {"artifact_id": "missing", "evaluator": "carol", "verdict": "pass"})

    def test_human_override_preserves_original_results(self) -> None:
        interview = self.start()
        artifact = self.call(
            "artifact_add",
            {"interview_id": interview["id"], "name": "out.md", "content": "Output", "producer": "alice"},
        )
        evaluation = self.call(
            "evaluation_add",
            {"artifact_id": artifact["id"], "evaluator": "carol", "verdict": "pass", "rationale": "Looks fine."},
        )
        override = self.call(
            "override_add",
            {
                "target_kind": "evaluation",
                "target_id": evaluation["id"],
                "human": "dana",
                "reason": "Reviewed the missing case",
                "decision": "fail",
                "note": "Re-run after fix",
            },
        )
        self.assertEqual(override["original"], evaluation)
        self.assertEqual(override["decision"], "fail")
        evaluations = self.call("evaluation_list", {"interview_id": interview["id"]})
        self.assertEqual(evaluations["items"][0]["verdict"], "pass")
        overrides = self.call("override_list", {"target_id": evaluation["id"]})
        self.assertEqual(len(overrides["items"]), 1)
        self.call_fail(
            "override_add",
            {"target_kind": "evaluation", "target_id": evaluation["id"], "human": " ", "reason": "r", "decision": "d"},
            contains="non-empty",
        )
        self.call_fail(
            "override_add",
            {"target_kind": "evaluation", "target_id": evaluation["id"], "human": "dana", "reason": " ", "decision": "d"},
            contains="non-empty",
        )
        self.call_fail(
            "override_add",
            {"target_kind": "evaluation", "target_id": "missing", "human": "dana", "reason": "r", "decision": "d"},
            contains="not found",
        )

    def test_state_is_private_under_ca_home_and_corrupt_state_fails(self) -> None:
        self.start()
        state_file = self.home / "interview" / "state.json"
        self.assertTrue(state_file.is_file())
        state_file.write_text("{broken", encoding="utf-8")
        result = self.run_cli("call", "interview_get", stdin=json.dumps({"interview_id": "x"}))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("cannot read interview state", result.stderr)

    def test_concurrent_questions_and_card_claims_are_atomic(self) -> None:
        interview = self.start(max_questions=20)
        question_args = [
            {"interview_id": interview["id"], "question": f"Question {index}"} for index in range(8)
        ]
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda args: self.run_cli("call", "interview_ask", stdin=json.dumps(args)), question_args))
        self.assertTrue(all(result.returncode == 0 for result in results), msg=[result.stderr for result in results])
        self.assertEqual(self.call("interview_get", {"interview_id": interview["id"]})["counts"]["questions"], 8)
        card = self.call(
            "card_issue",
            {"interview_id": interview["id"], "role": "r", "title": "t", "instructions": "i"},
        )
        claim_args = [{"card_id": card["id"], "worker": f"worker-{index}"} for index in range(6)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            claims = list(pool.map(lambda args: self.run_cli("call", "card_claim", stdin=json.dumps(args)), claim_args))
        winners = [result for result in claims if result.returncode == 0]
        self.assertEqual(len(winners), 1, msg=[result.stderr for result in claims])
        stored_card = self.state()["cards"][card["id"]]
        self.assertEqual(stored_card["status"], "claimed")
        self.assertEqual(stored_card["claimed_by"], json.loads(winners[0].stdout)["claimed_by"])

    def _copy_cli(self, persona: str | None, alignment: str | None) -> Path:
        copy_dir = self.root / f"copy-{len(list(self.root.glob('copy-*')))}" / "interview"
        shutil.copytree(
            INTERVIEW_DIR, copy_dir, ignore=shutil.ignore_patterns("__pycache__", "test_cli.py")
        )
        if persona is not None:
            (copy_dir / "persona_tools.py").write_text(persona, encoding="utf-8")
        if alignment is not None:
            (copy_dir / "alignment_tools.py").write_text(alignment, encoding="utf-8")
        return copy_dir / "cli.py"

    def test_optional_extensions_load_with_same_schema_and_validation(self) -> None:
        persona = (
            "TOOLS = {'persona_ping': {'description': 'Ping persona.', "
            "'inputSchema': {'type': 'object', 'properties': {'name': {'type': 'string', 'minLength': 1}}, "
            "'required': ['name'], 'additionalProperties': False}}}\n"
            "def call(name, args):\n"
            "    if args['name'] == 'boom':\n"
            "        raise RuntimeError('extension boom')\n"
            "    return {'echo': args['name']}\n"
        )
        alignment = (
            "TOOLS = {'alignment_score': {'description': 'Score alignment.', "
            "'inputSchema': {'type': 'object', 'properties': {'values': {'type': 'array', "
            "'items': {'type': 'number'}}}, 'required': ['values'], 'additionalProperties': False}}}\n"
            "def call(name, args):\n"
            "    return {'sum': sum(args['values'])}\n"
        )
        cli = self._copy_cli(persona, alignment)
        schema_result = self.run_cli("schema", cli=cli)
        self.assertEqual(schema_result.returncode, 0, msg=schema_result.stderr)
        schema = json.loads(schema_result.stdout)
        self.assertIn("persona_ping", schema)
        self.assertIn("alignment_score", schema)
        self.assertIn("interview_start", schema)
        self.assertEqual(self.call("persona_ping", {"name": "Ada"}, cli=cli), {"echo": "Ada"})
        self.assertEqual(self.call("alignment_score", {"values": [1, 2.5]}, cli=cli), {"sum": 3.5})
        bad = self.call_fail("persona_ping", {}, cli=cli, contains="missing required property name")
        self.assertNotIn("extension tool", bad.stderr)
        self.call_fail("alignment_score", {"values": ["x"]}, cli=cli, contains="expected number")
        self.call_fail("persona_ping", {"name": "boom"}, cli=cli, contains="extension boom")

    def test_bad_or_conflicting_extensions_fail_cleanly(self) -> None:
        malformed = (
            "TOOLS = {'bad_tool': {'description': 'x', 'inputSchema': {'type': 'array'}}}\n"
            "def call(name, args):\n    return {}\n"
        )
        cli = self._copy_cli(malformed, None)
        result = self.run_cli("schema", cli=cli)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("inputSchema must be an object schema", result.stderr)
        conflict = (
            "TOOLS = {'interview_start': {'description': 'Conflict.', "
            "'inputSchema': {'type': 'object', 'properties': {}}}}\n"
            "def call(name, args):\n    return {}\n"
        )
        cli = self._copy_cli(conflict, None)
        result = self.run_cli("call", "interview_start", stdin=json.dumps({"title": "x", "bounds": {"max_questions": 1}}), cli=cli)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("conflict with core", result.stderr)
        non_json = (
            "TOOLS = {'odd_tool': {'description': 'Odd.', "
            "'inputSchema': {'type': 'object', 'properties': {}}}}\n"
            "def call(name, args):\n    return {1, 2}\n"
        )
        cli = self._copy_cli(non_json, None)
        result = self.run_cli("call", "odd_tool", stdin="{}", cli=cli)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not valid JSON", result.stderr)


if __name__ == "__main__":
    unittest.main()
