import copy
import json
import unittest
from collections import Counter

import methods


class MethodsTestCase(unittest.TestCase):
    def test_clipped_match_is_not_a_negative_control(self) -> None:
        cases = [
            {"id": sid, "turns": [{"trace_id": sid, "time": "2026-01-01T00:00:00Z",
                                   "input": text, "output": "ok"}]}
            for sid, text in [("a", "needle"), ("b", "x" * 3000 + "needle"), ("c", "other")]
        ]
        packet = methods.discover(cases, 3, 42, "needle")
        result = methods.contrast(packet, "a")
        self.assertEqual([c["id"] for c in result["negative_controls"]], ["c"])

    def turn(
        self,
        trace_id: str,
        *,
        time: str = "2026-01-01T00:00:00+00:00",
        input_text: str = "input",
        output_text: str = "output",
        **extra: object,
    ) -> dict:
        return {
            "trace_id": trace_id,
            "time": time,
            "input": input_text,
            "output": output_text,
            **extra,
        }

    def session(self, sid: str, *, turns: list[dict] | None = None, **extra: object) -> dict:
        if turns is None:
            turns = [self.turn(f"{sid}-t1", input_text=f"input {sid}", output_text=f"output {sid}")]
        return {"id": sid, "turns": turns, **extra}

    def packet_session(
        self,
        sid: str,
        group: str,
        *,
        project: str = "p",
        model: str = "m",
        text: str = "plain",
        time: str = "2026-01-01T00:00:00+00:00",
        **extra: object,
    ) -> dict:
        return {
            "id": sid,
            "group": group,
            "project": project,
            "model": model,
            "turns": [self.turn(f"{sid}-t1", time=time, input_text=text, output_text="done")],
            **extra,
        }


class DiscoverTests(MethodsTestCase):
    def test_reproducible_ordinary_sample_and_provenance(self) -> None:
        sessions = [
            self.session(f"s{i:02d}", project="p", metadata={"model": "m"})
            for i in range(12)
        ]
        first = methods.discover(sessions, sample=3, seed=7, clue=None)
        second = methods.discover(list(reversed(sessions)), sample=3, seed=7, clue=None)
        self.assertEqual(first, second)
        ids = [session["id"] for session in first["sessions"]]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(ids), 3)
        self.assertEqual({session["group"] for session in first["sessions"]}, {"ordinary"})
        self.assertEqual(first["groups"]["ordinary"]["selected"], 3)
        self.assertEqual(first["groups"]["enriched"]["selected"], 0)
        self.assertEqual(first["provenance"]["seed"], 7)
        self.assertEqual(first["provenance"]["effective_sample"], 3)
        self.assertEqual(first["provenance"]["selected_ids"]["ordinary"], ids)
        self.assertEqual(first["sessions"][0]["project"], "p")
        self.assertEqual(first["sessions"][0]["metadata"], {"model": "m"})
        self.assertEqual(json.loads(json.dumps(first)), first)

    def test_literal_enriched_sample_is_separate_and_deduplicated(self) -> None:
        sessions = [
            self.session(
                f"m{i}",
                turns=[self.turn(f"m{i}-t1", input_text=f"please retry request {i}")],
            )
            for i in range(8)
        ]
        sessions.append(
            self.session(
                "out-match",
                turns=[self.turn("out-match-t1", input_text="nothing", output_text="RETRY later")],
            )
        )
        sessions.append(
            self.session(
                "plain",
                turns=[self.turn("plain-t1", input_text="plain", output_text="done")],
            )
        )
        packet = methods.discover(sessions, sample=2, seed=4, clue="retry")
        ordinary = packet["groups"]["ordinary"]["ids"]
        enriched = packet["groups"]["enriched"]["ids"]
        self.assertEqual(len(ordinary), 2)
        self.assertEqual(len(enriched), 2)
        self.assertTrue(set(ordinary).isdisjoint(enriched))
        self.assertEqual(len(packet["sessions"]), 4)
        matching = {f"m{i}" for i in range(8)} | {"out-match"}
        self.assertTrue(set(enriched) <= matching)
        self.assertNotIn("plain", enriched)
        self.assertEqual(packet["groups"]["enriched"]["matches"], len(matching))
        overlap = set(ordinary) & matching
        self.assertEqual(packet["groups"]["enriched"]["overlap_with_ordinary"], len(overlap))
        if overlap:
            self.assertIn(
                "enriched_overlap_deduplicated",
                [gap["kind"] for gap in packet["gaps"]],
            )
        by_group = {session["group"]: session["id"] for session in packet["sessions"]}
        self.assertEqual(len([s for s in packet["sessions"] if s["group"] == "enriched"]), 2)
        self.assertEqual(set(by_group), {"ordinary", "enriched"})
        self.assertEqual(packet["coverage"]["group_sizes"]["ordinary"], 2)
        self.assertEqual(packet["coverage"]["group_sizes"]["enriched"], 2)

    def test_exclusions_coverage_and_gaps(self) -> None:
        sessions = [
            self.session("ok"),
            {"id": "no-turns"},
            {"turns": [self.turn("orphan")]},
            self.session("dup"),
            self.session("dup"),
            {"id": "bad-turn", "turns": [{"trace_id": "t", "time": "2026-01-01T00:00:00Z", "input": "x"}]},
            {
                "id": "bad-type",
                "turns": [
                    {"trace_id": "t", "time": "2026-01-01T00:00:00Z", "input": 1, "output": "x"}
                ],
            },
            "not-a-dict",
        ]
        packet = methods.discover(sessions, sample=10, seed=0, clue=None)
        self.assertEqual([s["id"] for s in packet["sessions"]], ["dup", "ok"])
        self.assertEqual(packet["coverage"]["input_sessions"], 8)
        self.assertEqual(packet["coverage"]["eligible_sessions"], 2)
        self.assertEqual(packet["coverage"]["excluded_sessions"], 6)
        self.assertEqual(
            Counter(entry["reason"] for entry in packet["exclusions"]),
            Counter({
                "missing_turn_field": 2,
                "missing_turns": 1,
                "missing_id": 1,
                "duplicate_id": 1,
                "not_object": 1,
            }),
        )
        gap = next(gap for gap in packet["gaps"] if gap["kind"] == "excluded_sessions")
        self.assertEqual(gap["count"], 6)
        self.assertIn("not negative outcomes", gap["note"])
        shortfall = next(gap for gap in packet["gaps"] if gap["kind"] == "ordinary_shortfall")
        self.assertEqual(shortfall["requested"], 10)
        self.assertEqual(shortfall["selected"], 2)

    def test_bounds_turn_dedup_and_truncation(self) -> None:
        first = self.turn(
            "t1",
            input_text="x" * 5000,
            output_text="y" * 5000,
            extra="z" * 2000,
        )
        turns = [first]
        for i in range(2, methods.MAX_TURNS + 4):
            turns.append(self.turn(f"t{i}"))
        turns.insert(1, self.turn("t1", input_text="DUP", output_text="DUP"))
        raw = self.session("s1", turns=turns, notes="n" * 2000)
        packet = methods.discover([raw], sample=1, seed=1, clue=None)
        out = packet["sessions"][0]
        self.assertEqual(len(out["turns"]), methods.MAX_TURNS)
        self.assertEqual(len(out["turns"][0]["input"]), methods.MAX_FIELD_CHARS)
        self.assertEqual(len(out["turns"][0]["output"]), methods.MAX_FIELD_CHARS)
        self.assertEqual(len(out["turns"][0]["extra"]), methods.MAX_METADATA_CHARS)
        self.assertEqual(len(out["notes"]), methods.MAX_METADATA_CHARS)
        self.assertEqual(out["turns"][0]["input"], "x" * methods.MAX_FIELD_CHARS)
        self.assertEqual(packet["coverage"]["duplicate_turns_dropped"], 1)
        self.assertEqual(packet["coverage"]["eligible_turns"], methods.MAX_TURNS + 3)
        self.assertEqual(packet["coverage"]["selected_turns"], methods.MAX_TURNS)
        self.assertEqual(packet["coverage"]["truncated_turns"], 3)
        self.assertEqual(out["_truncated"]["turns_omitted"], 3)
        self.assertTrue(out["_truncated"]["metadata"])
        for name in ("t1.input", "t1.output", "t1.extra"):
            self.assertIn(name, out["_truncated"]["fields"])
        self.assertIn("evidence_truncated", [gap["kind"] for gap in packet["gaps"]])
        self.assertEqual(json.loads(json.dumps(packet)), packet)

    def test_sample_and_exclusion_bounds(self) -> None:
        sessions = [self.session(f"s{i:03d}") for i in range(methods.MAX_SAMPLE + 5)]
        packet = methods.discover(sessions, sample=methods.MAX_SAMPLE + 10, seed=3, clue=None)
        self.assertEqual(len(packet["sessions"]), methods.MAX_SAMPLE)
        self.assertEqual(packet["provenance"]["effective_sample"], methods.MAX_SAMPLE)
        self.assertTrue(
            any(
                gap["kind"] == "sample_capped" and gap["requested"] == methods.MAX_SAMPLE + 10
                for gap in packet["gaps"]
            )
        )

        bad = [{"id": f"bad{i}"} for i in range(methods.MAX_EXCLUSIONS + 7)]
        empty = methods.discover(bad, sample=1, seed=0, clue=None)
        self.assertEqual(len(empty["exclusions"]), methods.MAX_EXCLUSIONS)
        self.assertEqual(empty["coverage"]["excluded_sessions"], methods.MAX_EXCLUSIONS + 7)
        self.assertEqual(empty["coverage"]["eligible_sessions"], 0)
        self.assertEqual(empty["provenance"]["bounds"]["max_exclusions"], methods.MAX_EXCLUSIONS)
        self.assertEqual(empty["sessions"], [])
        self.assertTrue(
            any(
                gap["kind"] == "exclusions_truncated" and gap["omitted"] == 7
                for gap in empty["gaps"]
            )
        )
        self.assertIn("no_sessions_selected", [gap["kind"] for gap in empty["gaps"]])

    def test_clue_none_or_blank_and_validation(self) -> None:
        packet = methods.discover([self.session("a")], sample=2, seed=0, clue=None)
        self.assertIsNone(packet["provenance"]["clue"])
        self.assertEqual(packet["groups"]["enriched"]["selected"], 0)
        kinds = [gap["kind"] for gap in packet["gaps"]]
        self.assertIn("enriched_not_requested", kinds)
        self.assertIn("ordinary_shortfall", kinds)

        blank = methods.discover([self.session("a")], sample=1, seed=0, clue="   ")
        self.assertIsNone(blank["provenance"]["clue"])
        self.assertIn("clue_empty", [gap["kind"] for gap in blank["gaps"]])

        empty = methods.discover([], sample=1, seed=0, clue=None)
        self.assertEqual(empty["sessions"], [])
        self.assertIn("no_sessions_selected", [gap["kind"] for gap in empty["gaps"]])

        with self.assertRaises(ValueError):
            methods.discover([], -1, 0, None)
        with self.assertRaises(ValueError):
            methods.discover("sessions", 1, 0, None)
        with self.assertRaises(ValueError):
            methods.discover([], 1, True, None)
        with self.assertRaises(ValueError):
            methods.discover([], 1, 0, 3)

    def test_discover_does_not_mutate_input(self) -> None:
        sessions = [
            self.session(
                "a",
                metadata={"nested": {"v": "x"}},
                turns=[self.turn("t", notes="n")],
            )
        ]
        before = copy.deepcopy(sessions)
        methods.discover(sessions, sample=1, seed=0, clue=None)
        self.assertEqual(sessions, before)


class ContrastTests(MethodsTestCase):
    def test_comparable_controls_and_counterfactual_prompts(self) -> None:
        packet = {
            "sessions": [
                self.packet_session("cand", "enriched", text="please retry", outcome="failed"),
                self.packet_session("pos1", "enriched", text="please retry too", outcome="passed"),
                self.packet_session("pos-other", "enriched", model="other", text="please retry"),
                self.packet_session("neg1", "ordinary", text="plain", outcome="passed"),
                self.packet_session("neg-other", "ordinary", model="other"),
                self.packet_session("neg-clue", "ordinary", text="retry appears here"),
            ],
            "provenance": {"clue": "retry"},
        }
        result = methods.contrast(packet, "cand")
        self.assertEqual(result["candidate"], "cand")
        self.assertEqual(result["candidate_group"], "enriched")
        self.assertEqual(result["clue"], "retry")
        self.assertEqual([c["id"] for c in result["positive_controls"]], ["pos1"])
        self.assertEqual([c["id"] for c in result["negative_controls"]], ["neg1"])
        self.assertEqual(result["positive_controls"][0]["matched"], {"project": "p", "model": "m"})
        self.assertEqual(result["negative_controls"][0]["matched"], {"project": "p", "model": "m"})
        self.assertEqual(result["coverage"]["positive_available"], 1)
        self.assertEqual(result["coverage"]["negative_available"], 1)
        self.assertEqual(len(result["counterfactual_prompts"]), 2)
        for prompt in result["counterfactual_prompts"]:
            self.assertIsInstance(prompt, str)
            self.assertLessEqual(len(prompt), methods.MAX_PROMPT_CHARS)
            self.assertIn("cand", prompt)
            self.assertIn("retry", prompt)
        prompts = result["counterfactual_prompts"]
        self.assertTrue(any("pos1" in prompt for prompt in prompts))
        self.assertTrue(any("neg1" in prompt for prompt in prompts))
        self.assertEqual(
            result["positive_controls"] + result["negative_controls"],
            [c for c in result["positive_controls"] + result["negative_controls"] if c["id"] != "cand"],
        )
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_no_clue_ordinary_only_packet_and_bad_inputs(self) -> None:
        packet = {
            "sessions": [
                self.packet_session("a", "ordinary", text="one"),
                self.packet_session(
                    "b",
                    "ordinary",
                    text="two",
                    time="2026-01-01T00:00:01+00:00",
                ),
            ]
        }
        result = methods.contrast(packet, "a")
        self.assertEqual([c["id"] for c in result["positive_controls"]], ["b"])
        self.assertEqual(result["negative_controls"], [])
        kinds = [gap["kind"] for gap in result["gaps"]]
        self.assertIn("no_negative_control_group", kinds)
        self.assertEqual(len(result["counterfactual_prompts"]), 1)
        self.assertIn("b", result["counterfactual_prompts"][0])

        with self.assertRaises(ValueError):
            methods.contrast(packet, "missing")
        with self.assertRaises(ValueError):
            methods.contrast({"sessions": "bad"}, "a")
        with self.assertRaises(ValueError):
            methods.contrast(packet, "")

    def test_controls_are_bounded_and_ranked(self) -> None:
        sessions = [
            self.packet_session(
                "cand",
                "enriched",
                text="clue here",
                time="2026-01-01T00:00:00+00:00",
            )
        ]
        for i in range(7):
            sessions.append(
                self.packet_session(
                    f"n{i}",
                    "ordinary",
                    text="plain",
                    time=f"2026-01-01T00:00:0{i}+00:00",
                )
            )
        packet = {"sessions": sessions, "provenance": {"clue": "clue"}}
        result = methods.contrast(packet, "cand")
        self.assertEqual(len(result["negative_controls"]), methods.MAX_CONTROLS)
        self.assertEqual(result["coverage"]["negative_available"], 7)
        self.assertEqual(result["coverage"]["negative_selected"], methods.MAX_CONTROLS)
        self.assertEqual(len(result["counterfactual_prompts"]), methods.MAX_CONTROLS)
        self.assertEqual(
            [c["id"] for c in result["negative_controls"]],
            ["n0", "n1", "n2", "n3", "n4"],
        )
        gaps = {gap["kind"]: gap for gap in result["gaps"]}
        self.assertEqual(gaps["negative_controls_truncated"]["available"], 7)
        self.assertEqual(gaps["negative_controls_truncated"]["selected"], methods.MAX_CONTROLS)
        self.assertIn("no_comparable_positive_controls", gaps)


if __name__ == "__main__":
    unittest.main()
