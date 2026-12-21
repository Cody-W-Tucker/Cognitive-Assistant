"""Exercise the persona tool consumer with disposable ledgers and prompts repository."""

from __future__ import annotations

import importlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "interview"))
sys.path.insert(0, str(ROOT / "persona"))

import persona_tools  # noqa: E402
from core import blind, doctor, paths  # noqa: E402

QUESTION = "What would you do before replacing an established workflow?"
ANSWER = "I would test one real task.\nI would keep the fallback."


class PersonaToolsTest(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory(prefix="ca-persona-tools-")
        self.addCleanup(workspace.cleanup)
        self.home = Path(workspace.name) / "home"
        self.repo = Path(workspace.name) / "repo"
        self.repo.mkdir(parents=True)
        old_home = os.environ.get("CA_HOME")
        old_repo = os.environ.get("CA_REPO")
        os.environ["CA_HOME"] = str(self.home)
        os.environ["CA_REPO"] = str(self.repo)
        importlib.reload(paths)
        self.addCleanup(self._restore_env, old_home, old_repo)

    def _restore_env(self, old_home: str | None, old_repo: str | None) -> None:
        if old_home is None:
            os.environ.pop("CA_HOME", None)
        else:
            os.environ["CA_HOME"] = old_home
        if old_repo is None:
            os.environ.pop("CA_REPO", None)
        else:
            os.environ["CA_REPO"] = old_repo
        importlib.reload(paths)

    def call(self, name: str, args: dict[str, Any] | None = None) -> Any:
        return persona_tools.call(name, args or {})

    def answer(self) -> str:
        return self.call("persona_answer", {
            "question": QUESTION,
            "answer": ANSWER,
            "reading": "Prefer a reversible trial with a fallback.",
            "title": "Fixture decision",
        })["source"]

    def add_situation(self, profile: str, author: str, *, categories: list[str] | None = None) -> str:
        if categories is None:
            categories = [next(iter(self.call("persona_seeds", {"profile": profile})["categories"]))]
        record = {
            "profile": profile,
            "summary": QUESTION,
            "translation": "Make a reversible trial before replacing a workflow.",
            "compass": {
                direction: {"status": "needs research", "findings": "", "evidence": []}
                for direction in ("north", "west", "east", "south")
            },
            "grade": 0,
            "grade_reason": "pending compilation",
            "reason": "Discover the decision rule.",
            "categories": categories,
            "hypothetical": QUESTION,
            "model": "fixture",
            "author": author,
        }
        return self.call("persona_situation", {"action": "add", "record": record})["id"]

    def test_tools_contract(self) -> None:
        self.assertTrue(persona_tools.TOOLS)
        for name, definition in persona_tools.TOOLS.items():
            self.assertTrue(name.startswith("persona_"), name)
            self.assertEqual(set(definition), {"description", "inputSchema"})
            self.assertTrue(definition["description"].strip())
            self.assertEqual(definition["inputSchema"]["type"], "object")
        with self.assertRaises(ValueError):
            self.call("persona_missing")
        result = self.call("persona_state")
        json.dumps(result)
        self.assertEqual(result["question_budget"], 3)

    def test_state_and_seeds(self) -> None:
        state = self.call("persona_state")
        self.assertEqual(state["current_stage"], "interview")
        self.assertEqual(set(state["profiles"]), {"existential", "operational"})
        self.assertEqual(state["notes"]["pending_entries"], [])
        seeds = self.call("persona_seeds", {"profile": "existential"})
        self.assertTrue(seeds["categories"])
        with self.assertRaises(ValueError):
            self.call("persona_seeds", {"profile": "unknown"})

    def test_answer_evidence_and_skip(self) -> None:
        source = self.answer()
        notes = paths.INTERVIEW_NOTES_PATH.read_text(encoding="utf-8")
        self.assertIn("> I would test one real task.", notes)
        self.assertIn("Tentative reading:", notes)
        records = [
            {
                "profile": None,
                "claim": line,
                "source": source,
                "quote": line,
                "author": "producer-1",
                "model": "fixture",
            }
            for line in ANSWER.splitlines()
        ]
        added = self.call("persona_evidence", {"action": "add", "records": records})
        self.assertEqual(len(added["ids"]), 2)
        self.assertTrue(all(row["verified"] for row in added["created"]))
        listed = self.call("persona_evidence", {"action": "list"})
        self.assertEqual(len(listed["records"]), 2)
        checked = self.call("persona_evidence", {"action": "check", "ids": added["ids"]})
        self.assertTrue(checked["ok"])
        paths.INTERVIEW_NOTES_PATH.write_text(
            notes.replace("I would test one real task.", "The answer changed."),
            encoding="utf-8",
        )
        bad = self.call("persona_evidence", {"action": "check", "ids": added["ids"]})
        self.assertFalse(bad["ok"])
        self.assertIn(added["ids"][0], bad["failed"])
        with self.assertRaises(ValueError):
            self.call("persona_evidence", {
                "action": "add",
                "records": {
                    "profile": None,
                    "claim": "Unsupported",
                    "source": source,
                    "quote": "Not in the answer",
                    "author": "producer-1",
                },
            })
        skipped = self.call("persona_skip", {"source": source, "reason": "Procedural aside."})
        self.assertEqual(skipped["skipped"], source)
        self.assertEqual(self.call("persona_state")["notes"]["pending_entries"], [])

    def test_situation_prediction_and_safeguards(self) -> None:
        source = self.answer()
        evidence = self.call("persona_evidence", {
            "action": "add",
            "records": {
                "profile": None,
                "claim": "Test one real task.",
                "source": source,
                "quote": "I would test one real task.",
                "author": "producer-1",
            },
        })
        situation = self.add_situation("existential", "producer-1")
        self.assertEqual(self.call("persona_situation", {"action": "list"})["situations"][0]["state"], "hypothetical")
        shown = self.call("persona_situation", {"action": "show", "id": situation})
        self.assertEqual(shown["root"], situation)
        with self.assertRaises(ValueError):
            self.call("persona_prediction", {
                "action": "add",
                "record": {
                    "profile": "existential",
                    "situation": situation,
                    "prediction": "Try a small trial.",
                    "author": "main agent",
                },
            })
        predicted = self.call("persona_prediction", {
            "action": "add",
            "record": {
                "profile": "existential",
                "situation": situation,
                "prediction": "Try a small trial.",
                "author": "predictor-1",
            },
        })
        self.assertEqual(predicted["prediction"]["situation"], situation)
        with self.assertRaises(ValueError):
            self.call("persona_prediction", {
                "action": "check",
                "id": predicted["id"],
                "verdict": "void",
                "learning": "Cannot check own prediction.",
                "author": "predictor-1",
            })
        self.assertEqual(len(evidence["ids"]), 1)

    def test_draft_now_from_existing_material_without_live_writes(self) -> None:
        self.repo.joinpath("by-hand.txt").write_text("keep", encoding="utf-8")
        source = self.answer()
        self.call("persona_evidence", {
            "action": "add",
            "records": {
                "profile": None,
                "claim": "Test one real task.",
                "source": source,
                "quote": "I would test one real task.",
                "author": "producer-1",
            },
        })
        self.add_situation("existential", "producer-1")
        prompt = self.call("persona_draft", {"action": "prompt", "profile": "existential"})
        item = prompt["profiles"][0]
        self.assertTrue(item["thin"])
        self.assertTrue(Path(item["draft_prompt"]).is_file())
        draft_text = Path(item["draft_prompt"]).read_text(encoding="utf-8")
        self.assertIn("Test one real task.", draft_text)
        self.assertIn("Draft gaps", draft_text)
        soul = self.call("persona_draft", {"action": "soul", "profile": "existential"})
        self.assertFalse(soul["validated"])
        self.assertTrue(soul["thin"])
        self.assertEqual(Path(soul["path"]).parent, self.home / "interview" / "drafts")
        self.assertIn("unvalidated", soul["content"])
        self.assertIn("Test one real task.", soul["content"])
        self.assertEqual({path.name for path in self.repo.iterdir()}, {"by-hand.txt"})

    def test_worker_cards_are_independent_and_releasable(self) -> None:
        listing = self.call("persona_worker", {"action": "list"})
        self.assertTrue(listing["workers"])
        for card in listing["workers"]:
            self.assertRegex(card["id"], r"^[0-9a-f]{12}$")
            self.assertIn(card["role"], {"evidence", "compass", "predict", "compile", "blind", "skill"})
        first, second = listing["workers"][:2]
        claimed = self.call("persona_worker", {"action": "claim", "id": first["id"]})
        other = self.call("persona_worker", {"action": "claim", "id": second["id"]})
        self.assertNotEqual(claimed["author"], other["author"])
        self.assertIn(f"Author: {claimed['author']}", claimed["body"])
        self.assertIn("Commands:", claimed["body"])
        released = self.call("persona_worker", {"action": "release", "id": first["id"]})
        self.assertEqual(released["released"], first["id"])
        again = self.call("persona_worker", {"action": "claim", "id": first["id"]})
        self.assertEqual(again["author"], claimed["author"])

    def test_blind_finish_override_and_publish_safeguards(self) -> None:
        shown = self.call("persona_blind", {"action": "show", "profile": "existential"})
        self.assertFalse(shown["passed"])
        self.assertEqual(shown["baseline"], {"arm": "control", "matched": 0})
        with self.assertRaises(ValueError):
            self.call("persona_blind", {
                "action": "case",
                "record": {
                    "profile": "existential",
                    "hypothetical": "A new case?",
                    "categories": [next(iter(self.call("persona_seeds", {"profile": "existential"})["categories"]))],
                    "author": "case-writer",
                },
            })
        finished = self.call("persona_finish", {"reason": "Stop after the bounded interview."})
        self.assertEqual(finished["outcome"], "blocked")
        self.assertFalse(finished["validation"]["passed"])
        self.assertEqual({path.name for path in self.repo.iterdir()}, set())
        with self.assertRaises(ValueError):
            self.call("persona_publish")
        with self.assertRaises(ValueError):
            self.call("persona_override", {"reason": "Accept the draft.", "author": "main agent"})
        before_doctor = doctor.report()["current_stage"]
        before_blind = blind.results("existential")["passed"]
        override = self.call("persona_override", {
            "reason": "Accept the labeled draft without validation.",
            "author": "Cody",
        })
        self.assertFalse(override["override"]["validation"]["passed"])
        self.assertTrue((self.home / "ledger" / "persona-overrides.jsonl").is_file())
        self.assertEqual(doctor.report()["current_stage"], before_doctor)
        self.assertEqual(blind.results("existential")["passed"], before_blind)
        self.assertEqual(self.call("persona_state")["override"]["id"], override["override"]["id"])
        finished = self.call("persona_finish")
        self.assertEqual(finished["outcome"], "overridden")
        self.assertEqual(finished["override"]["id"], override["override"]["id"])
        paths.BOOTSTRAP_SOUL_PATH.parent.mkdir(parents=True, exist_ok=True)
        paths.BOOTSTRAP_SOUL_PATH.write_text("# Fixture SOUL\n\nTrial the task.\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.call("persona_publish")
        override = self.call("persona_override", {"reason": "Accept this build.", "author": "Cody", "scope": "build"})
        published = self.call("persona_publish")
        self.assertIn("hermes/SOUL.md", published["published"])
        self.assertFalse(published["validation_passed"])
        self.assertEqual(published["override"], override["override"]["id"])
        target = self.repo / "hermes" / "SOUL.md"
        self.assertIn("Fixture SOUL", target.read_text(encoding="utf-8"))
        target.write_text("Edited by hand.\n", encoding="utf-8")
        paths.BOOTSTRAP_SOUL_PATH.write_text("# Rebuilt SOUL\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.call("persona_publish")
        self.call("persona_override", {"reason": "Accept this rebuild.", "author": "Cody", "scope": "build"})
        with self.assertRaises(ValueError) as refused:
            self.call("persona_publish")
        self.assertIn("edited outside the build", str(refused.exception))
        self.assertEqual(target.read_text(encoding="utf-8"), "Edited by hand.\n")


if __name__ == "__main__":
    unittest.main()
