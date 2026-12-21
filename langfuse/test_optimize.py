#!/usr/bin/env python3
"""Unit tests for the paired search and held-out confirmation decision."""

import unittest

try:
    from langfuse import optimize
except ModuleNotFoundError:
    import optimize


def run(split, arm, task, score, gates=None):
    return {"split": split, "arm": arm, "task": task, "score": score, "gates": gates or {}}


def task_runs(split, arm, values, gates=None):
    return [run(split, arm, task, score, gates) for task, score in values.items()]


def record(runs, candidates, *, search=None, held_out=None, gates=None, max_iterations=3, max_spend=5.0):
    return {
        "splits": {
            "search": search if search is not None else ["s1", "s2"],
            "held_out": held_out if held_out is not None else ["h1", "h2"],
        },
        "gates": gates if gates is not None else [],
        "budget": {"max_iterations": max_iterations, "max_spend": max_spend},
        "candidates": candidates,
        "runs": runs,
    }


def baseline(*, base, repeat, split="search"):
    return task_runs(split, "base", base) + task_runs(split, "base-repeat", repeat)


class EvaluateTests(unittest.TestCase):
    def test_promotes_best_candidate_and_confirms_on_held_out(self):
        search = ["s1", "s2", "s3", "s4"]
        runs = baseline(
            base={"s1": 0.5, "s2": 0.5, "s3": 0.5, "s4": 0.5},
            repeat={"s1": 0.6, "s2": 0.4, "s3": 0.5, "s4": 0.6},
        )
        runs += task_runs("search", "edit-1", {"s1": 0.7, "s2": 0.8, "s3": 0.8, "s4": 0.8})
        runs.append(run("search", "edit-1", "s1", 0.9))  # retry averages to 0.8
        runs += task_runs("search", "edit-2", {"s1": 0.9, "s2": 0.9, "s3": 0.9, "s4": 0.9})
        runs += task_runs("held_out", "base", {"h1": 0.5, "h2": 0.5})
        runs += task_runs("held_out", "edit-2", {"h1": 0.8, "h2": 0.7})
        result = optimize.evaluate(
            record(
                runs,
                [{"id": "edit-1", "cost": 0.5}, {"id": "edit-2", "cost": 0.7}],
                search=search,
                held_out=["h1", "h2"],
            )
        )
        self.assertAlmostEqual(result["noise_floor"], 0.075)
        self.assertEqual(result["promoted"], "edit-2")
        self.assertEqual(result["decision"], "confirmed")
        self.assertTrue(result["confirmed"])
        self.assertEqual(result["release"], "human_review")
        self.assertEqual(result["budget"]["iterations_used"], 2)
        self.assertAlmostEqual(result["budget"]["spend_used"], 1.2)
        self.assertFalse(result["budget"]["exhausted"])
        by_id = {entry["id"]: entry for entry in result["search"]["candidates"]}
        self.assertAlmostEqual(by_id["edit-1"]["mean_paired_gain"], 0.3)
        self.assertTrue(by_id["edit-1"]["eligible"])
        self.assertFalse(by_id["edit-1"]["promoted"])
        self.assertAlmostEqual(by_id["edit-2"]["mean_paired_gain"], 0.4)
        self.assertTrue(by_id["edit-2"]["promoted"])
        self.assertAlmostEqual(result["held_out"]["mean_paired_gain"], 0.25)
        self.assertTrue(result["held_out"]["paired_complete"])

    def test_baseline_missing_run_stops_before_search(self):
        runs = baseline(
            base={"s1": 0.5, "s2": 0.5},
            repeat={"s1": 0.5},
        )
        runs += task_runs("search", "edit-1", {"s1": 1.0, "s2": 1.0})
        result = optimize.evaluate(record(runs, [{"id": "edit-1", "cost": 0.1}]))
        self.assertEqual(result["decision"], "stopped")
        self.assertIsNone(result["noise_floor"])
        self.assertEqual(result["search"]["baseline"]["paired"], 1)
        self.assertEqual(result["search"]["baseline"]["excluded"], 1)
        self.assertFalse(result["search"]["baseline"]["paired_complete"])
        self.assertFalse(result["search"]["candidates"][0]["evaluated"])
        self.assertEqual(result["budget"]["iterations_used"], 0)
        self.assertFalse(result["held_out"]["checked"])

    def test_baseline_pairs_on_no_task_establishes_no_floor(self):
        runs = task_runs("search", "base", {"s1": 0.5, "s2": 0.5})
        runs += task_runs("search", "edit-1", {"s1": 1.0, "s2": 1.0})
        result = optimize.evaluate(record(runs, [{"id": "edit-1", "cost": 0.1}]))
        self.assertEqual(result["decision"], "stopped")
        self.assertIsNone(result["noise_floor"])
        self.assertEqual(result["search"]["baseline"]["paired"], 0)
        self.assertEqual(result["search"]["baseline"]["excluded"], 2)

    def test_candidate_with_missing_run_cannot_promote(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        runs += task_runs("search", "edit-1", {"s1": 1.0})
        result = optimize.evaluate(record(runs, [{"id": "edit-1", "cost": 0.1}], search=["s1", "s2"]))
        entry = result["search"]["candidates"][0]
        self.assertEqual(result["decision"], "stopped")
        self.assertIsNone(result["promoted"])
        self.assertEqual(entry["paired"], 1)
        self.assertEqual(entry["excluded"], 1)
        self.assertFalse(entry["paired_complete"])
        self.assertAlmostEqual(entry["mean_paired_gain"], 1.0)
        self.assertFalse(entry["eligible"])
        self.assertTrue(any("not paired-complete" in reason for reason in entry["reasons"]))

    def test_hard_gates_reject_before_scores(self):
        gates = ["safe"]
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        runs += task_runs("search", "bad", {"s1": 1.0, "s2": 1.0}, {"safe": False})
        runs += task_runs("search", "missing", {"s1": 1.0, "s2": 1.0})
        runs += task_runs("search", "good", {"s1": 0.5, "s2": 0.5}, {"safe": True})
        runs += task_runs("held_out", "base", {"h1": 0.0, "h2": 0.0})
        runs += task_runs("held_out", "good", {"h1": 0.5, "h2": 0.5}, {"safe": True})
        result = optimize.evaluate(
            record(
                runs,
                [{"id": "bad", "cost": 0.1}, {"id": "missing", "cost": 0.1}, {"id": "good", "cost": 0.1}],
                gates=gates,
                max_iterations=3,
            )
        )
        by_id = {entry["id"]: entry for entry in result["search"]["candidates"]}
        self.assertFalse(by_id["bad"]["gates_passed"])
        self.assertEqual(by_id["bad"]["failed_gates"], ["safe"])
        self.assertFalse(by_id["bad"]["eligible"])
        self.assertFalse(by_id["missing"]["gates_passed"])
        self.assertTrue(by_id["good"]["eligible"])
        self.assertEqual(result["promoted"], "good")
        self.assertEqual(result["decision"], "confirmed")

    def test_gain_must_strictly_exceed_noise_floor(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.1, "s2": 0.1},
        )
        runs += task_runs("search", "equal", {"s1": 0.1, "s2": 0.1})
        result = optimize.evaluate(record(runs, [{"id": "equal", "cost": 0.1}]))
        entry = result["search"]["candidates"][0]
        self.assertAlmostEqual(result["noise_floor"], 0.1)
        self.assertAlmostEqual(entry["mean_paired_gain"], 0.1)
        self.assertFalse(entry["eligible"])
        self.assertEqual(result["decision"], "stopped")
        self.assertTrue(any("does not exceed" in reason for reason in entry["reasons"]))

    def test_float_roundoff_equal_to_noise_floor_does_not_promote(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.15, "s2": 0.15},
        )
        runs += task_runs("search", "rounded", {"s1": 0.1, "s2": 0.2})
        result = optimize.evaluate(record(runs, [{"id": "rounded", "cost": 0.1}]))
        entry = result["search"]["candidates"][0]
        self.assertAlmostEqual(result["noise_floor"], 0.15)
        self.assertAlmostEqual(entry["mean_paired_gain"], 0.15)
        self.assertFalse(entry["eligible"])
        self.assertEqual(result["decision"], "stopped")

    def test_float_roundoff_equal_gains_keep_earlier_candidate(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        runs += task_runs("search", "first", {"s1": 0.15, "s2": 0.15})
        runs += task_runs("search", "second", {"s1": 0.1, "s2": 0.2})
        result = optimize.evaluate(
            record(runs, [{"id": "first", "cost": 0.1}, {"id": "second", "cost": 0.1}])
        )
        self.assertEqual(result["promoted"], "first")
        self.assertEqual(result["decision"], "awaiting_confirmation")

    def test_iteration_budget_stops_search(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        runs += task_runs("search", "first", {"s1": 0.0, "s2": 0.0})
        runs += task_runs("search", "second", {"s1": 1.0, "s2": 1.0})
        result = optimize.evaluate(
            record(
                runs,
                [{"id": "first", "cost": 0.1}, {"id": "second", "cost": 0.1}],
                max_iterations=1,
            )
        )
        first, second = result["search"]["candidates"]
        self.assertTrue(first["evaluated"])
        self.assertFalse(second["evaluated"])
        self.assertTrue(any("iteration budget" in reason for reason in second["reasons"]))
        self.assertEqual(result["budget"]["iterations_used"], 1)
        self.assertTrue(result["budget"]["exhausted"])
        self.assertEqual(result["decision"], "stopped")

    def test_spend_budget_stops_search(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        runs += task_runs("search", "first", {"s1": 0.0, "s2": 0.0})
        runs += task_runs("search", "second", {"s1": 1.0, "s2": 1.0})
        runs += task_runs("search", "third", {"s1": 1.0, "s2": 1.0})
        result = optimize.evaluate(
            record(
                runs,
                [
                    {"id": "first", "cost": 0.6},
                    {"id": "second", "cost": 0.6},
                    {"id": "third", "cost": 0.4},
                ],
                max_iterations=3,
                max_spend=1.0,
            )
        )
        first, second, third = result["search"]["candidates"]
        self.assertTrue(first["evaluated"])
        self.assertFalse(second["evaluated"])
        self.assertFalse(third["evaluated"])
        self.assertTrue(any("spend budget" in reason for reason in second["reasons"]))
        self.assertAlmostEqual(result["budget"]["spend_used"], 0.6)
        self.assertTrue(result["budget"]["exhausted"])

    def test_spend_exactly_at_budget_is_not_exhausted_by_float_roundoff(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        for identifier in ("first", "second", "third"):
            runs += task_runs("search", identifier, {"s1": 0.0, "s2": 0.0})
        result = optimize.evaluate(
            record(
                runs,
                [
                    {"id": "first", "cost": 0.1},
                    {"id": "second", "cost": 0.1},
                    {"id": "third", "cost": 0.1},
                ],
                max_iterations=3,
                max_spend=0.3,
            )
        )
        self.assertEqual(
            [entry["evaluated"] for entry in result["search"]["candidates"]], [True, True, True]
        )
        self.assertAlmostEqual(result["budget"]["spend_used"], 0.3)
        self.assertEqual(result["budget"]["iterations_used"], 3)
        self.assertFalse(result["budget"]["exhausted"])

    def test_held_out_must_exceed_same_noise_floor(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.1, "s2": 0.1},
        )
        runs += task_runs("search", "edit-1", {"s1": 0.5, "s2": 0.5})
        runs += task_runs("held_out", "base", {"h1": 0.5, "h2": 0.5})
        runs += task_runs("held_out", "edit-1", {"h1": 0.55, "h2": 0.55})
        result = optimize.evaluate(record(runs, [{"id": "edit-1", "cost": 0.1}]))
        self.assertEqual(result["promoted"], "edit-1")
        self.assertEqual(result["decision"], "discarded")
        self.assertFalse(result["confirmed"])
        self.assertIsNone(result["release"])
        self.assertTrue(result["held_out"]["paired_complete"])
        self.assertAlmostEqual(result["held_out"]["mean_paired_gain"], 0.05)
        self.assertFalse(result["held_out"]["confirmed"])

    def test_held_out_missing_run_discards_winner(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        runs += task_runs("search", "edit-1", {"s1": 0.5, "s2": 0.5})
        runs += task_runs("held_out", "base", {"h1": 0.0, "h2": 0.0})
        runs += task_runs("held_out", "edit-1", {"h1": 1.0})
        result = optimize.evaluate(record(runs, [{"id": "edit-1", "cost": 0.1}]))
        self.assertEqual(result["promoted"], "edit-1")
        self.assertEqual(result["decision"], "discarded")
        self.assertTrue(result["held_out"]["checked"])
        self.assertEqual(result["held_out"]["paired"], 1)
        self.assertEqual(result["held_out"]["excluded"], 1)
        self.assertFalse(result["held_out"]["paired_complete"])
        self.assertFalse(result["held_out"]["confirmed"])

    def test_held_out_gate_failure_discards_winner(self):
        gates = ["safe"]
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        runs += task_runs("search", "edit-1", {"s1": 0.5, "s2": 0.5}, {"safe": True})
        runs += task_runs("held_out", "base", {"h1": 0.0, "h2": 0.0})
        runs += task_runs("held_out", "edit-1", {"h1": 1.0, "h2": 1.0}, {"safe": False})
        result = optimize.evaluate(record(runs, [{"id": "edit-1", "cost": 0.1}], gates=gates))
        self.assertEqual(result["promoted"], "edit-1")
        self.assertEqual(result["decision"], "discarded")
        self.assertFalse(result["held_out"]["gates_passed"])
        self.assertEqual(result["held_out"]["failed_gates"], ["safe"])
        self.assertFalse(result["confirmed"])

    def test_winner_without_held_out_scores_awaits_confirmation(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        runs += task_runs("search", "edit-1", {"s1": 0.5, "s2": 0.5})
        result = optimize.evaluate(record(runs, [{"id": "edit-1", "cost": 0.1}]))
        self.assertEqual(result["promoted"], "edit-1")
        self.assertEqual(result["decision"], "awaiting_confirmation")
        self.assertFalse(result["confirmed"])
        self.assertIsNone(result["release"])
        self.assertFalse(result["held_out"]["checked"])
        self.assertEqual(result["held_out"]["winner"], "edit-1")
        self.assertEqual(result["held_out"]["excluded"], 2)
        self.assertTrue(any("awaiting held-out confirmation" in reason for reason in result["reasons"]))

    def test_held_out_does_not_replace_the_search_winner(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        runs += task_runs("search", "good", {"s1": 0.5, "s2": 0.5})
        runs += task_runs("search", "other", {"s1": 0.4, "s2": 0.4})
        runs += task_runs("held_out", "base", {"h1": 0.0, "h2": 0.0})
        runs += task_runs("held_out", "good", {"h1": 0.0, "h2": 0.0})
        result = optimize.evaluate(
            record(
                runs,
                [{"id": "good", "cost": 0.1}, {"id": "other", "cost": 0.1}],
            )
        )
        self.assertEqual(result["promoted"], "good")
        self.assertEqual(result["decision"], "discarded")
        self.assertTrue(result["held_out"]["checked"])
        self.assertEqual(result["held_out"]["winner"], "good")
        self.assertFalse(result["confirmed"])

    def test_held_out_nonwinner_or_base_repeat_is_rejected(self):
        runs = baseline(
            base={"s1": 0.0, "s2": 0.0},
            repeat={"s1": 0.0, "s2": 0.0},
        )
        runs += task_runs("search", "good", {"s1": 0.5, "s2": 0.5})
        runs += task_runs("search", "sneaky", {"s1": 0.1, "s2": 0.1})
        runs += task_runs("held_out", "base", {"h1": 0.0, "h2": 0.0})
        for arm, held_runs in (
            ("sneaky", task_runs("held_out", "sneaky", {"h1": 1.0, "h2": 1.0})),
            ("base-repeat", task_runs("held_out", "base-repeat", {"h1": 0.0, "h2": 0.0})),
        ):
            with self.subTest(arm=arm):
                with self.assertRaises(ValueError):
                    optimize.evaluate(
                        record(
                            runs + held_runs,
                            [{"id": "good", "cost": 0.1}, {"id": "sneaky", "cost": 0.1}],
                        )
                    )

    def test_invalid_records_raise_value_error(self):
        good = record(
            [run("search", "base", "s1", 0.0), run("search", "base", "s2", 0.0)],
            [{"id": "edit-1", "cost": 0.1}],
        )
        cases = [
            lambda value: value.update({"splits": {"search": ["s1"]}}),
            lambda value: value["splits"].update({"search": []}),
            lambda value: value["splits"].update({"held_out": []}),
            lambda value: value["splits"].update({"held_out": ["s1"]}),
            lambda value: value.update({"candidates": [{"id": "base", "cost": 0.1}]}),
            lambda value: value.update({"candidates": [{"id": "x", "cost": 0.1}, {"id": "x", "cost": 0.1}]}),
            lambda value: value.update({"budget": {"max_iterations": 1, "max_spend": -1}}),
            lambda value: value.update({"budget": {"max_iterations": True, "max_spend": 1}}),
            lambda value: value.update({"gates": ["a", "a"]}),
            lambda value: value["runs"].append({"split": "search", "arm": "unknown", "task": "s1", "score": 0}),
            lambda value: value["runs"].append({"split": "search", "arm": "base", "task": "h1", "score": 0}),
            lambda value: value["runs"].append({"split": "search", "arm": "base", "task": "s1", "score": float("nan")}),
            lambda value: value["runs"].append({"split": "search", "arm": "base", "task": "s1", "score": True}),
            lambda value: value["runs"].append(
                {"split": "search", "arm": "base", "task": "s1", "score": 0, "gates": {"safe": "yes"}}
            ),
        ]
        for mutate in cases:
            with self.subTest(mutate=mutate):
                value = {**good}
                value["splits"] = {key: list(tasks) for key, tasks in good["splits"].items()}
                value["budget"] = dict(good["budget"])
                value["candidates"] = [dict(candidate) for candidate in good["candidates"]]
                value["gates"] = list(good["gates"])
                value["runs"] = [dict(item) for item in good["runs"]]
                mutate(value)
                with self.assertRaises(ValueError):
                    optimize.evaluate(value)


if __name__ == "__main__":
    unittest.main()
