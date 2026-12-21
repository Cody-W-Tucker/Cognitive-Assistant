"""Unit tests for mode_radar.py."""

import contextlib
import io
import json
import unittest
from unittest.mock import patch

import mode_radar


class ModeRadarTests(unittest.TestCase):
    def test_build_state_requires_input_and_output(self) -> None:
        self.assertIsNone(mode_radar.build_state({"input": "", "output": "hi"}))
        self.assertIsNone(mode_radar.build_state({"input": "hi", "output": None}))
        state = mode_radar.build_state({"input": {"text": "fix bug"}, "output": "fixed"})
        self.assertEqual(state, "USER:\nfix bug\n\nASSISTANT:\nfixed")

    def test_build_state_drops_reasoning_and_unwraps_json_strings(self) -> None:
        output = [
            {"type": "reasoning", "content": "I will plan"},
            {"type": "text", "content": "fixed the bug"},
        ]
        state = mode_radar.build_state({"input": "fix it", "output": output})
        self.assertEqual(state, "USER:\nfix it\n\nASSISTANT:\nfixed the bug")

        encoded = json.dumps({"role": "assistant", "content": output})
        state = mode_radar.build_state({"input": "fix it", "output": encoded})
        self.assertEqual(state, "USER:\nfix it\n\nASSISTANT:\nfixed the bug")

    def test_visible_text_matches_plain_dict_semantics(self) -> None:
        self.assertIsNone(
            mode_radar.build_state({"input": "hi", "output": {"content": "", "output": "tool stdout"}})
        )
        self.assertIsNone(
            mode_radar.build_state({"input": "hi", "output": {"message": {"content": "nested"}}})
        )
        state = mode_radar.build_state(
            {"input": "hi", "output": {"content": "real work", "output": "tool stdout"}}
        )
        self.assertEqual(state, "USER:\nhi\n\nASSISTANT:\nreal work")
        self.assertIsNone(
            mode_radar.build_state({"input": "hi", "output": json.dumps({"output": "tool stdout"})})
        )
        self.assertIsNone(
            mode_radar.build_state(
                {"input": "hi", "output": json.dumps([{"output": "tool stdout"}, {"result": "x"}])}
            )
        )
        state = mode_radar.build_state(
            {
                "input": "hi",
                "output": {
                    "content": [{"type": "reasoning", "content": "I will plan"}],
                    "text": "real work",
                },
            }
        )
        self.assertEqual(state, "USER:\nhi\n\nASSISTANT:\nreal work")

    def test_build_state_treats_hermes_no_reply_as_empty(self) -> None:
        self.assertIsNone(
            mode_radar.build_state({"name": "Hermes turn", "input": "hi", "output": "NO_REPLY"})
        )

    def test_build_state_keeps_tail_of_long_text(self) -> None:
        long_output = "plan " * 1500 + "completed the change"
        state = mode_radar.build_state({"input": "do it", "output": long_output})
        self.assertIsNotNone(state)
        self.assertIn("completed the change", state or "")
        self.assertIn("truncated", state or "")

    def test_extract_label_handles_string_and_dict(self) -> None:
        self.assertEqual(mode_radar.extract_label("execution"), "execution")
        self.assertEqual(mode_radar.extract_label({"value": "scaffolding", "confidence": 0.9}), "scaffolding")
        self.assertIsNone(mode_radar.extract_label({}))

    def test_normalize_label_validates_against_modes(self) -> None:
        self.assertEqual(mode_radar.normalize_label("Execution"), "execution")
        self.assertEqual(mode_radar.normalize_label({"value": " SUPPORT "}), "support")
        self.assertIsNone(mode_radar.normalize_label("free text"))
        self.assertIsNone(mode_radar.normalize_label(None))

    def test_build_scores_marks_mismatch_deterministically(self) -> None:
        obs = {"id": "obs-1", "traceId": "tr-1"}
        scores = mode_radar.build_scores(obs, "execution", "scaffolding")
        by_name = {s["name"]: s for s in scores}
        self.assertEqual(by_name["requested_mode"]["value"], "execution")
        self.assertEqual(by_name["delivered_mode"]["value"], "scaffolding")
        self.assertEqual(by_name["mode_mismatch"]["value"], 1)
        self.assertEqual(by_name["mode_mismatch"]["id"], mode_radar.score_id("obs-1", "mode_mismatch"))

        matched = {s["name"]: s for s in mode_radar.build_scores(obs, "execution", "execution")}
        self.assertEqual(matched["mode_mismatch"]["value"], 0)
        with self.assertRaises(ValueError):
            mode_radar.build_scores(obs, "free text", "execution")

    def test_fetch_turns_paginates_beyond_one_page(self) -> None:
        def fake_api(resource: str, action: str, *args: str) -> dict:
            name = args[args.index("--name") + 1] if "--name" in args else ""
            if name != "opencode.turn":
                return {"data": []}
            if "--cursor" in args:
                return {"data": [{"id": "obs-2", "name": "opencode.turn", "input": "b", "output": "done b"}]}
            return {
                "data": [{"id": "obs-1", "name": "opencode.turn", "input": "a", "output": "done a"}],
                "meta": {"cursor": "next-page"},
            }

        with patch.object(mode_radar, "langfuse_api", side_effect=fake_api):
            turns = mode_radar.fetch_turns(24)
        self.assertEqual([t["id"] for t in turns], ["obs-1", "obs-2"])

    def test_list_paginated_raises_on_endless_fresh_cursors(self) -> None:
        calls = 0

        def fake_api(resource: str, action: str, *args: str) -> dict:
            nonlocal calls
            calls += 1
            return {"data": [], "meta": {"cursor": f"cursor-{calls}"}}

        with patch.object(mode_radar, "langfuse_api", side_effect=fake_api):
            with self.assertRaises(SystemExit):
                mode_radar.list_paginated("scores")
        self.assertEqual(calls, mode_radar.MAX_PAGES)

    def test_fetch_turns_deeply_nested_output_does_not_abort_probe(self) -> None:
        nested: object = "leaf"
        for _ in range(5000):
            nested = [nested]

        def fake_api(resource: str, action: str, *args: str) -> dict:
            name = args[args.index("--name") + 1] if "--name" in args else ""
            if name == "opencode.turn":
                return {"data": [{
                    "id": "obs-1", "traceId": "tr-1", "name": "opencode.turn",
                    "input": "fix it", "output": nested,
                }]}
            return {"data": []}

        with patch.object(mode_radar, "langfuse_api", side_effect=fake_api):
            turns = mode_radar.fetch_turns(24)
        self.assertEqual(len(turns), 1)

    def test_observations_fetches_request_io_fields(self) -> None:
        requested: list[tuple[str, str]] = []

        def fake_api(resource: str, action: str, *args: str) -> dict:
            name = args[args.index("--name") + 1] if "--name" in args else ""
            fields = args[args.index("--fields") + 1] if "--fields" in args else ""
            requested.append((name, fields))
            if name == "opencode.turn":
                return {"data": [{
                    "id": "obs-1", "traceId": "tr-1", "name": "opencode.turn",
                    "input": "fix it", "output": "",
                }]}
            if name == "opencode.generation":
                return {"data": [{
                    "id": "gen-1", "traceId": "tr-1", "startTime": "2026-01-01T00:00:00Z",
                    "output": "fixed the bug",
                }]}
            return {"data": []}

        with patch.object(mode_radar, "langfuse_api", side_effect=fake_api):
            mode_radar.fetch_turns(24)
        by_name = dict(requested)
        self.assertIn("io", by_name["opencode.turn"].split(","))
        self.assertIn("io", by_name["opencode.generation"].split(","))

    def test_fetch_turns_recovers_opencode_generation_output(self) -> None:
        def fake_api(resource: str, action: str, *args: str) -> dict:
            name = args[args.index("--name") + 1] if "--name" in args else ""
            if name == "opencode.turn":
                return {"data": [{
                    "id": "obs-1", "traceId": "tr-1", "name": "opencode.turn",
                    "input": "fix it", "output": "",
                }]}
            if name == "opencode.generation":
                return {"data": [{
                    "id": "gen-1", "traceId": "tr-1", "startTime": "2026-01-01T00:00:00Z",
                    "output": "fixed the bug",
                }]}
            return {"data": []}

        with patch.object(mode_radar, "langfuse_api", side_effect=fake_api):
            turns = mode_radar.fetch_turns(24)
        self.assertEqual(turns[0]["output"], "fixed the bug")
        self.assertEqual(
            mode_radar.build_state(turns[0]),
            "USER:\nfix it\n\nASSISTANT:\nfixed the bug",
        )

    def test_fetch_turns_generation_lookup_failure_leaves_turn_skipped(self) -> None:
        def fake_api(resource: str, action: str, *args: str) -> dict:
            name = args[args.index("--name") + 1] if "--name" in args else ""
            if name == "opencode.generation":
                raise SystemExit("generation lookup failed")
            if name == "opencode.turn":
                return {"data": [
                    {
                        "id": "obs-1", "traceId": "tr-1", "name": "opencode.turn",
                        "input": "fix it", "output": "",
                    },
                    {
                        "id": "obs-2", "traceId": "tr-2", "name": "opencode.turn",
                        "input": "fix it", "output": "fixed",
                    },
                ]}
            return {"data": []}

        failures: list[int] = []
        with patch.object(mode_radar, "langfuse_api", side_effect=fake_api):
            turns = mode_radar.fetch_turns(24, failures)
        self.assertEqual(failures, [1])
        self.assertEqual(turns[0]["output"], "")
        self.assertIsNone(mode_radar.build_state(turns[0]))
        self.assertEqual(turns[1]["output"], "fixed")

    def test_generation_answer_follows_pagination_to_latest(self) -> None:
        def fake_api(resource: str, action: str, *args: str) -> dict:
            if "--cursor" in args:
                return {"data": [{
                    "id": "gen-2", "traceId": "tr-1", "startTime": "2026-01-01T02:00:00Z",
                    "output": "final answer",
                }]}
            return {
                "data": [{
                    "id": "gen-1", "traceId": "tr-1", "startTime": "2026-01-01T01:00:00Z",
                    "output": "intermediate answer",
                }],
                "meta": {"cursor": "next-page"},
            }

        with patch.object(mode_radar, "langfuse_api", side_effect=fake_api):
            answer = mode_radar.generation_answer("tr-1", "2026-01-01T00:00:00Z")
        self.assertEqual(answer, "final answer")

    def test_fetch_turns_caps_recoveries_without_aborting(self) -> None:
        missing = [{
            "id": f"obs-{i}", "traceId": f"tr-{i}", "name": "opencode.turn",
            "input": "fix it", "output": "",
        } for i in range(mode_radar.MAX_RECOVERIES + 1)]
        lookups: list[str] = []

        def fake_api(resource: str, action: str, *args: str) -> dict:
            name = args[args.index("--name") + 1] if "--name" in args else ""
            if name == "opencode.turn":
                return {"data": missing}
            if name == "opencode.generation":
                lookups.append(args[args.index("--trace-id") + 1])
            return {"data": []}

        failures: list[int] = []
        with patch.object(mode_radar, "langfuse_api", side_effect=fake_api):
            turns = mode_radar.fetch_turns(24, failures)
        self.assertEqual(len(turns), mode_radar.MAX_RECOVERIES + 1)
        self.assertEqual(len(lookups), mode_radar.MAX_RECOVERIES)
        self.assertEqual(failures, [1])

    def test_fetch_existing_scores_follows_pagination(self) -> None:
        def fake_api(resource: str, action: str, *args: str) -> dict:
            if "--cursor" in args:
                return {"data": [{"id": "s-2", "name": "delivered_mode"}]}
            return {
                "data": [{"id": "s-1", "name": "requested_mode"}],
                "meta": {"cursor": "next-page"},
            }

        with patch.object(mode_radar, "langfuse_api", side_effect=fake_api):
            existing = mode_radar.fetch_existing_scores(24)
        self.assertEqual(existing, {"s-1", "s-2"})

    def test_fetch_existing_scores_allows_more_than_turn_cap(self) -> None:
        rows = {"data": [
            {"id": f"s-{i}", "name": "requested_mode"} for i in range(3000)
        ]}
        with patch.object(mode_radar, "langfuse_api", return_value=rows):
            existing = mode_radar.fetch_existing_scores(24)
        self.assertEqual(len(existing), 3000)

    def test_fetch_turns_dedups_by_observation_id(self) -> None:
        def fake_api(resource: str, action: str, *args: str) -> dict:
            name = args[args.index("--name") + 1] if "--name" in args else ""
            if name == "opencode.turn":
                return {"data": [
                    {"id": "obs-1", "name": "opencode.turn", "input": "a", "output": "first"},
                    {"id": "obs-1", "name": "opencode.turn", "input": "a", "output": "second"},
                    {"id": "obs-2", "name": "opencode.turn", "input": "b", "output": "done b"},
                ]}
            return {"data": []}

        with patch.object(mode_radar, "langfuse_api", side_effect=fake_api):
            turns = mode_radar.fetch_turns(24)
        self.assertEqual([t["id"] for t in turns], ["obs-1", "obs-2"])
        self.assertEqual(turns[0]["output"], "first")

    def test_run_dry_run_skips_writes(self) -> None:
        turns = [
            {"id": "obs-1", "traceId": "tr-1", "input": "do x", "output": "planned x"},
            {"id": "obs-2", "traceId": "tr-2", "input": "", "output": "empty"},
        ]
        with (
            patch.object(mode_radar, "fetch_turns", return_value=turns),
            patch.object(mode_radar, "fetch_existing_scores", return_value=set()),
            patch.object(mode_radar, "classify_turn", return_value=("Execution", "scaffolding")),
            patch.object(mode_radar, "write_scores") as mock_write,
        ):
            summary = mode_radar.run(24, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=True)
        self.assertEqual(
            summary,
            {"turns": 2, "scored": 1, "mismatches": 1, "skipped": 1, "failed": 0, "already_scored": 0},
        )
        mock_write.assert_not_called()

    def test_run_skips_already_scored_and_writes_batch_once(self) -> None:
        turns = [
            {"id": "obs-1", "traceId": "tr-1", "input": "do x", "output": "done x"},
            {"id": "obs-2", "traceId": "tr-2", "input": "do y", "output": "done y"},
        ]
        existing = {mode_radar.score_id("obs-1", name) for name in mode_radar.SCORE_NAMES}
        with (
            patch.object(mode_radar, "fetch_turns", return_value=turns),
            patch.object(mode_radar, "fetch_existing_scores", return_value=existing),
            patch.object(mode_radar, "classify_turn", return_value=("execution", "execution")),
            patch.object(mode_radar, "write_scores") as mock_write,
        ):
            summary = mode_radar.run(24, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=False)
        self.assertEqual(summary["already_scored"], 1)
        self.assertEqual(summary["scored"], 1)
        mock_write.assert_called_once()
        self.assertEqual(len(mock_write.call_args.args[0]), 3)

    def test_run_overwrites_partially_scored_turn_with_full_trio(self) -> None:
        turns = [
            {"id": "obs-1", "traceId": "tr-1", "input": "do x", "output": "done x"},
            {"id": "obs-2", "traceId": "tr-2", "input": "do y", "output": "done y"},
        ]
        existing = {mode_radar.score_id("obs-1", "requested_mode")}
        existing.update(mode_radar.score_id("obs-2", name) for name in mode_radar.SCORE_NAMES)
        with (
            patch.object(mode_radar, "fetch_turns", return_value=turns),
            patch.object(mode_radar, "fetch_existing_scores", return_value=existing),
            patch.object(mode_radar, "classify_turn", return_value=("scaffolding", "scaffolding")),
            patch.object(mode_radar, "write_scores") as mock_write,
        ):
            summary = mode_radar.run(24, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=False)
        self.assertEqual(summary["already_scored"], 1)
        self.assertEqual(summary["scored"], 1)
        mock_write.assert_called_once()
        written = mock_write.call_args.args[0]
        self.assertEqual({s["observationId"] for s in written}, {"obs-1"})
        self.assertEqual([s["name"] for s in written], list(mode_radar.SCORE_NAMES))
        self.assertEqual(written[0]["value"], "scaffolding")

    def test_run_counts_build_state_failure_and_continues(self) -> None:
        turns = [
            {"id": "obs-1", "traceId": "tr-1", "input": "do x", "output": "done x"},
            {"id": "obs-2", "traceId": "tr-2", "input": "do y", "output": "done y"},
        ]
        with (
            patch.object(mode_radar, "fetch_turns", return_value=turns),
            patch.object(mode_radar, "fetch_existing_scores", return_value=set()),
            patch.object(
                mode_radar,
                "build_state",
                side_effect=[RecursionError("too deep"), "USER:\ndo y\n\nASSISTANT:\ndone y"],
            ),
            patch.object(mode_radar, "classify_turn", return_value=("execution", "execution")),
            patch.object(mode_radar, "write_scores"),
        ):
            summary = mode_radar.run(24, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=False)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["scored"], 1)

    def test_run_counts_fetch_failures_in_failed_total(self) -> None:
        turns = [{"id": "obs-1", "traceId": "tr-1", "input": "do x", "output": ""}]

        def fake_fetch(hours: int, failures: list[int], since: str | None = None) -> list[dict]:
            failures.append(2)
            return turns

        with (
            patch.object(mode_radar, "fetch_turns", side_effect=fake_fetch),
            patch.object(mode_radar, "fetch_existing_scores", return_value=set()),
            patch.object(mode_radar, "classify_turn") as mock_classify,
        ):
            summary = mode_radar.run(24, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=False)
        self.assertEqual(summary["failed"], 2)
        self.assertEqual(summary["skipped"], 1)
        self.assertEqual(summary["scored"], 0)
        mock_classify.assert_not_called()

    def test_run_counts_per_turn_failure_and_continues(self) -> None:
        turns = [
            {"id": "obs-1", "traceId": "tr-1", "input": "do x", "output": "done x"},
            {"id": "obs-2", "traceId": "tr-2", "input": "do y", "output": "done y"},
        ]

        with (
            patch.object(mode_radar, "fetch_turns", return_value=turns),
            patch.object(mode_radar, "fetch_existing_scores", return_value=set()),
            patch.object(
                mode_radar,
                "classify_turn",
                side_effect=[OSError("laya down"), ("execution", "execution")],
            ),
            patch.object(mode_radar, "write_scores"),
        ):
            summary = mode_radar.run(24, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=False)
        self.assertEqual(summary["failed"], 1)
        self.assertEqual(summary["scored"], 1)

    def test_run_duplicate_turn_written_once_counts_once(self) -> None:
        turn = {"id": "obs-1", "traceId": "tr-1", "input": "do x", "output": "done x"}
        turns = [dict(turn), dict(turn)]
        with (
            patch.object(mode_radar, "fetch_turns", return_value=turns),
            patch.object(mode_radar, "fetch_existing_scores", return_value=set()),
            patch.object(
                mode_radar, "classify_turn", return_value=("execution", "scaffolding")
            ) as mock_classify,
            patch.object(mode_radar, "write_scores") as mock_write,
        ):
            summary = mode_radar.run(24, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=False)
        self.assertEqual(summary["scored"], 1)
        self.assertEqual(summary["already_scored"], 1)
        self.assertEqual(summary["mismatches"], 1)
        mock_classify.assert_called_once()
        mock_write.assert_called_once()

    def test_run_shares_one_window_start_between_fetches(self) -> None:
        seen: dict[str, str] = {}

        def fake_fetch(hours: int, failures: list[int], since: str | None = None) -> list[dict]:
            seen["turns"] = since or ""
            return []

        def fake_scores(hours: int, since: str | None = None) -> set[object]:
            seen["scores"] = since or ""
            return set()

        with (
            patch.object(mode_radar, "fetch_turns", side_effect=fake_fetch),
            patch.object(mode_radar, "fetch_existing_scores", side_effect=fake_scores),
        ):
            summary = mode_radar.run(24, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=True)
        self.assertEqual(summary["turns"], 0)
        self.assertTrue(seen["turns"])
        self.assertEqual(seen["turns"], seen["scores"])

    def test_nonpositive_hours_rejected(self) -> None:
        with self.assertRaises(ValueError):
            mode_radar.run(0, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=True)
        with self.assertRaises(ValueError):
            mode_radar.run(-5, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=True)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            mode_radar.main(["--hours", "0"])
        self.assertEqual(caught.exception.code, 2)

    def test_main_exits_nonzero_when_any_turn_failed(self) -> None:
        summary = {"turns": 1, "scored": 0, "mismatches": 0, "skipped": 0, "failed": 1, "already_scored": 0}
        out = io.StringIO()
        with patch.object(mode_radar, "run", return_value=summary):
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as caught:
                mode_radar.main([])
        self.assertEqual(caught.exception.code, 1)
        self.assertEqual(json.loads(out.getvalue()), summary)

    def test_main_exits_zero_without_failures(self) -> None:
        summary = {"turns": 1, "scored": 1, "mismatches": 0, "skipped": 0, "failed": 0, "already_scored": 0}
        out = io.StringIO()
        with patch.object(mode_radar, "run", return_value=summary):
            with contextlib.redirect_stdout(out):
                mode_radar.main([])
        self.assertEqual(json.loads(out.getvalue()), summary)

    def test_run_skips_invalid_labels(self) -> None:
        turns = [{"id": "obs-1", "traceId": "tr-1", "input": "do x", "output": "done x"}]
        with (
            patch.object(mode_radar, "fetch_turns", return_value=turns),
            patch.object(mode_radar, "fetch_existing_scores", return_value=set()),
            patch.object(mode_radar, "classify_turn", return_value=("free text", "execution")),
            patch.object(mode_radar, "write_scores") as mock_write,
        ):
            summary = mode_radar.run(24, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=False)
        self.assertEqual(summary["skipped"], 1)
        self.assertEqual(summary["scored"], 0)
        mock_write.assert_not_called()


if __name__ == "__main__":
    unittest.main()
