"""Unit tests for the frontier update method."""

from __future__ import annotations

import copy
import unittest
from typing import Any

import frontier

QUESTION: dict[str, Any] = {
    "id": "q-1",
    "question": "Does the intervention reduce retries?",
    "date": "2026-12-20",
    "evidence": ["case-1"],
    "rejected": ["tried prompt-only"],
    "uncertainty": "low",
    "next_action": "run replay",
    "stop_rule": "replay is inconclusive",
    "status": "open",
}


class FrontierUpdateTest(unittest.TestCase):
    def test_adds_new_question(self) -> None:
        document = {"questions": [], "updates": [copy.deepcopy(QUESTION)]}
        original = copy.deepcopy(document)
        result = frontier.update(document)
        self.assertEqual(result, {"questions": [QUESTION]})
        self.assertEqual(document, original)

    def test_preserves_prior_evidence_and_decisions(self) -> None:
        update = copy.deepcopy(QUESTION) | {
            "evidence": ["case-2"],
            "rejected": ["tried model-only", "tried prompt-only"],
            "uncertainty": "medium",
            "next_action": "run held-out replay",
            "status": "resolved",
        }
        document = {"questions": [copy.deepcopy(QUESTION)], "updates": [update]}
        result = frontier.update(document)
        merged = result["questions"][0]
        self.assertEqual(merged["evidence"], ["case-1", "case-2"])
        self.assertEqual(merged["rejected"], ["tried prompt-only", "tried model-only"])
        self.assertEqual(merged["uncertainty"], "medium")
        self.assertEqual(merged["next_action"], "run held-out replay")
        self.assertEqual(merged["status"], "resolved")

    def test_result_is_deterministic_and_input_unchanged(self) -> None:
        document = {
            "questions": [copy.deepcopy(QUESTION)],
            "updates": [copy.deepcopy(QUESTION) | {"evidence": ["case-2"]}],
        }
        snapshot = copy.deepcopy(document)
        first = frontier.update(document)
        second = frontier.update(document)
        self.assertEqual(first, second)
        self.assertEqual(document, snapshot)
        self.assertEqual(first["questions"][0]["evidence"], ["case-1", "case-2"])

    def test_rejects_conflicting_identity(self) -> None:
        for change in (
            {"question": "A different question"},
            {"date": "2026-12-19"},
        ):
            with self.subTest(change=change):
                document = {
                    "questions": [copy.deepcopy(QUESTION)],
                    "updates": [copy.deepcopy(QUESTION) | change],
                }
                with self.assertRaises(ValueError):
                    frontier.update(document)

    def test_later_update_keeps_previous_decision(self) -> None:
        change = QUESTION | {"date": "2026-12-21", "next_action": "repeat on a new sample"}
        result = frontier.update({"questions": [QUESTION], "updates": [change]})
        self.assertEqual(result["questions"][0]["history"], [QUESTION])
        self.assertEqual(frontier.update(result | {"updates": [change]}), result)

    def test_history_preserves_extra_fields(self) -> None:
        question = copy.deepcopy(QUESTION) | {"owner": "team-a", "tags": ["replay"]}
        change = copy.deepcopy(question) | {"date": "2026-12-21", "next_action": "repeat"}
        result = frontier.update({"questions": [question], "updates": [change]})
        history = result["questions"][0]["history"]
        self.assertEqual(history, [question])
        self.assertNotIn("history", history[0])

    def test_rejects_duplicate_and_conflicting_ids(self) -> None:
        duplicate_existing = {
            "questions": [copy.deepcopy(QUESTION), copy.deepcopy(QUESTION)],
            "updates": [],
        }
        with self.assertRaises(ValueError):
            frontier.update(duplicate_existing)
        duplicate_updates = {
            "questions": [],
            "updates": [
                copy.deepcopy(QUESTION),
                copy.deepcopy(QUESTION) | {"evidence": ["case-2"]},
            ],
        }
        with self.assertRaises(ValueError):
            frontier.update(duplicate_updates)

    def test_rejects_reopening_resolved_question(self) -> None:
        resolved = copy.deepcopy(QUESTION) | {"status": "resolved"}
        document = {"questions": [resolved], "updates": [copy.deepcopy(QUESTION)]}
        with self.assertRaises(ValueError):
            frontier.update(document)

    def test_rejects_missing_fields_and_bad_values(self) -> None:
        for entry in (
            {key: value for key, value in QUESTION.items() if key != "stop_rule"},
            copy.deepcopy(QUESTION) | {"status": "blocked"},
            copy.deepcopy(QUESTION) | {"evidence": [" "]},
            copy.deepcopy(QUESTION) | {"rejected": "not-a-list"},
            copy.deepcopy(QUESTION) | {"question": ""},
        ):
            with self.subTest(entry=entry):
                document = {"questions": [], "updates": [entry]}
                with self.assertRaises(ValueError):
                    frontier.update(document)
        with self.assertRaises(ValueError):
            frontier.update({"questions": []})
        with self.assertRaises(ValueError):
            frontier.update([])


if __name__ == "__main__":
    unittest.main()
