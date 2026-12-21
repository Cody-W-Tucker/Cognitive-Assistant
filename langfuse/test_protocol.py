import unittest
from argparse import Namespace

import methods
import protocol


class ProtocolTests(unittest.TestCase):
    def test_scope_and_balanced_draw(self) -> None:
        def session(i: int, text: str, harness: str = "a") -> dict:
            return {"id": str(i), "harnesses": [harness], "turns": [
                {"trace_id": str(i), "time": "2026-12-01T00:00:00Z", "input": text, "output": "needle"}
            ]}

        rows = [session(i, "ask <memory-context>needle</memory-context>") for i in range(20)]
        rows.extend([session(20, "needle", "b"), session(21, "Workspace boundary (important): needle")])
        args = Namespace(harness=None, population="requests", stratify=True, clue_scope="request",
                         clue="needle", seed=42, sample=2)
        packet = protocol.sample(rows, args)
        self.assertEqual(packet["coverage"]["clue_matches"], 1)
        self.assertEqual(packet["coverage"]["eligible_sessions"], 21)
        self.assertIn("20", packet["groups"]["ordinary"]["ids"])
        self.assertEqual(packet, protocol.sample(rows[::-1], args))
        args.harness = ["a"]
        args.population = args.clue_scope = "all"
        self.assertEqual(protocol.sample(rows, args)["coverage"]["clue_matches"], 21)

    def test_relevance_before_transfer(self) -> None:
        contrast = methods.contrast({"sessions": [
            {"id": name, "group": "ordinary", "turns": []} for name in ("case", "other")
        ]}, "case")
        doc = {"actor": "builder", "recipient": "owner", "goal": "verify", "output": "report",
               "contrast": contrast, "decisions": contrast["review"]}
        with self.assertRaises(ValueError):
            protocol.alternatives(doc)
        doc["decisions"]["other"] = {"include": False, "reason": "same task retry"}
        result = protocol.alternatives(doc)
        self.assertEqual(result["included"], [])
        self.assertNotIn("transfer:other", result["unranked_probes"])
        doc["decisions"]["other"] = {"include": True, "reason": "independent recipient"}
        self.assertIn("transfer:other", protocol.alternatives(doc)["unranked_probes"])
