import json
import subprocess
import sys
import unittest
from pathlib import Path


class DecisionContract(unittest.TestCase):
    def test_worker_only_receives_search_inputs(self) -> None:
        manifest = {"name": "fixture", "baseline": "original", "cases": [
            {"id": split, "family": split, "split": split, "input": {"task": split},
             "expected": {"private": True}, "annotation": "reviewer only"}
            for split in ("search", "held_out")
        ]}
        cli = [sys.executable, "-m", "research"]
        cwd = Path(__file__).parent
        frozen = subprocess.check_output([*cli, "freeze"], cwd=cwd, input=json.dumps(manifest), text=True)
        digest = json.loads(frozen)["packet_sha256"]
        worker = subprocess.check_output([*cli, "inputs", "--sha256", digest], cwd=cwd, input=frozen, text=True)
        self.assertEqual(json.loads(worker), {
            "split": "search", "packet_sha256": digest,
            "cases": [{"id": "search", "input": {"task": "search"}}],
        })

    def validate(self, document: dict) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-m", "research", "validate", "--application", "boundary"],
            cwd=Path(__file__).parent, input=json.dumps(document), text=True, capture_output=True,
        )

    def test_no_supported_crossing_needs_reason(self) -> None:
        self.assertNotEqual(self.validate({"options": []}).returncode, 0)
        result = self.validate({"options": [], "reason": "No recipient evidence"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["review"], "pending")

    def test_selectable_actions(self) -> None:
        option = {
            "limit": "Owner approval missing", "mechanism": "Translation",
            "action": "Prepare an aggregate for owner review", "unlock": "Shared planning",
            "verification": "Check whether a planner can make the decision",
            "uncertainty": "Aggregate may hide important variation", "evidence": ["A"],
        }
        result = self.validate({"options": [option]})
        self.assertEqual(result.returncode, 0, result.stderr)
        for invalid in [{"evidence": []}, {"action": " "}, {"verification": None}]:
            with self.subTest(invalid=invalid):
                self.assertNotEqual(self.validate({"options": [option | invalid]}).returncode, 0)
        self.assertNotEqual(self.validate({"options": [option, option]}).returncode, 0)
