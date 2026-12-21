"""Unit tests for mode_radar.py."""

import unittest
from unittest.mock import patch

import mode_radar


class ModeRadarTests(unittest.TestCase):
    def test_build_state_requires_input_and_output(self) -> None:
        self.assertIsNone(mode_radar.build_state({"input": "", "output": "hi"}))
        self.assertIsNone(mode_radar.build_state({"input": "hi", "output": None}))
        state = mode_radar.build_state({"input": {"text": "fix bug"}, "output": "fixed"})
        self.assertEqual(state, "USER:\nfix bug\n\nASSISTANT:\nfixed")

    def test_extract_label_handles_string_and_dict(self) -> None:
        self.assertEqual(mode_radar.extract_label("execution"), "execution")
        self.assertEqual(mode_radar.extract_label({"value": "scaffolding", "confidence": 0.9}), "scaffolding")
        self.assertIsNone(mode_radar.extract_label({}))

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

    def test_run_dry_run_skips_writes(self) -> None:
        turns = [
            {"id": "obs-1", "traceId": "tr-1", "input": "do x", "output": "planned x"},
            {"id": "obs-2", "traceId": "tr-2", "input": "", "output": "empty"},
        ]
        with (
            patch.object(mode_radar, "fetch_turns", return_value=turns),
            patch.object(mode_radar, "classify_turn", return_value=("execution", "scaffolding")),
            patch.object(mode_radar, "write_score") as mock_write,
        ):
            summary = mode_radar.run(24, "http://127.0.0.1:18091", "ca-mode-radar", dry_run=True)
        self.assertEqual(summary, {"turns": 2, "scored": 1, "mismatches": 1, "skipped": 1})
        mock_write.assert_not_called()


if __name__ == "__main__":
    unittest.main()
