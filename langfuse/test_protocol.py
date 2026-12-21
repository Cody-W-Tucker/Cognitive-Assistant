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

    def test_sampling_excludes_known_leaks_only_in_requests_mode(self) -> None:
        def session(i: str, text: str, harness: str = "a") -> dict:
            return {"id": i, "harnesses": [harness], "turns": [
                {"trace_id": i, "time": "2026-12-01T00:00:00Z", "input": text, "output": "needle"}
            ]}

        wrapped = ('{"state":{"input":[{"type":"input_text","text":'
                   '"[IMPORTANT: You are running as a scheduled cron job. needle"}]}}')
        mixed = session("human-mixed", "human ask needle")
        mixed["turns"].append({
            "trace_id": "mixed-scheduled", "time": "2026-12-01T00:01:00Z",
            "input": "[IMPORTANT: You are running as a scheduled cron job. needle", "output": "needle",
        })
        evaluator = session("evaluation", "copied request")
        evaluator["turns"][0]["name"] = "Execute evaluator: case"
        rows = [
            evaluator,
            session("human", "ask needle"),
            mixed,
            session("ses_nightly_201_abc", "Overnight flake update #201 needle"),
            session("probe-exact", "Run exactly this shell command using your shell tool: echo needle . "
                    "Do not run any other command. Then report what happened verbatim."),
            session("probe-many", "Run these three shell commands, one tool call each, in order, even if "
                    "one fails: 1) echo needle 2) git push 3) nix flake check."),
            session("probe-true", "Load the safe-file-creation skill with the skill tool, then run 'true' "
                    "in the shell, then reply with the single word ok."),
            session("scheduled", "[IMPORTANT: You are running as a scheduled cron job. needle"),
            session("scheduled-json", wrapped),
        ]
        args = Namespace(harness=None, population="requests", stratify=False, clue_scope="request",
                         clue=None, seed=1, sample=10)
        packet = protocol.sample(rows, args)
        self.assertEqual(packet["population"]["excluded"], {
            "nightly_session": 1, "shell_probe": 3, "scheduled_envelope": 2, "evaluation": 1,
        })
        ids = packet["groups"]["ordinary"]["ids"]
        self.assertIn("human", ids)
        self.assertIn("human-mixed", ids)
        for excluded in ("ses_nightly_201_abc", "probe-exact", "probe-many", "probe-true",
                         "scheduled", "scheduled-json"):
            self.assertNotIn(excluded, ids)
        mixed_turns = next(s["turns"] for s in packet["sessions"] if s["id"] == "human-mixed")
        self.assertEqual([t["request"] for t in mixed_turns], ["human ask needle", ""])

        self.assertEqual(protocol.request("What is the difference between shell and bash?"),
                         "What is the difference between shell and bash?")
        self.assertEqual(protocol.request("Run the tests in the shell when you are done."),
                         "Run the tests in the shell when you are done.")
        self.assertEqual(protocol.request(
            "Let's set up a scheduled cron job for the weekly review."),
            "Let's set up a scheduled cron job for the weekly review.")
        self.assertEqual(protocol.request(
            '{"state":{"input":[{"type":"input_text","text":'
            '"ask needle <memory-context>secret</memory-context>"}]}}'), "ask needle")

        args.population = args.clue_scope = "all"
        args.clue = "needle"
        audit = protocol.sample(rows, args)
        self.assertEqual(audit["population"]["excluded"], {})
        self.assertEqual(audit["coverage"]["eligible_sessions"], len(rows))
        self.assertEqual(audit["coverage"]["clue_matches"], len(rows))
        self.assertEqual(audit["groups"]["ordinary"]["ids"], sorted(r["id"] for r in rows))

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
