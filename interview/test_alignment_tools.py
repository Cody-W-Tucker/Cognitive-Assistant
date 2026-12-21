"""Unit tests for interview/alignment_tools.py."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alignment_tools  # noqa: E402

QUEUE_ID = "q1"
QUEUE_NAME = "CA routing review"
CONFIGS = [
    {
        "id": "cfg-served",
        "name": "ca_served_request",
        "dataType": "CATEGORICAL",
        "isArchived": False,
        "categories": [
            {"label": "yes", "value": 0},
            {"label": "no", "value": 1},
            {"label": "uncertain", "value": 2},
        ],
    },
    {
        "id": "cfg-candidate",
        "name": "ca_dataset_candidate",
        "dataType": "CATEGORICAL",
        "isArchived": False,
        "categories": [
            {"label": "keep", "value": 0},
            {"label": "skip", "value": 1},
            {"label": "needs_context", "value": 2},
        ],
    },
]


def _arg_value(args: tuple[str, ...], flag: str) -> str | None:
    if flag not in args:
        return None
    index = args.index(flag)
    if index + 1 >= len(args):
        return None
    return args[index + 1]


def opencode_turn(
    observation_id: str,
    session_id: str,
    trace_id: str,
    time: str,
    request: str,
    reply: str,
    *,
    root: bool = True,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    merged = {"attributes.langfuse.internal.is_app_root": root}
    if metadata:
        merged.update(metadata)
    return {
        "id": observation_id,
        "traceId": trace_id,
        "sessionId": session_id,
        "name": "opencode.turn",
        "type": "AGENT",
        "startTime": time,
        "isRootObservation": root,
        "input": json.dumps(
            [{"role": "user", "content": [{"type": "text", "text": request}]}]
        ),
        "output": json.dumps(
            [{"role": "assistant", "content": [{"type": "text", "text": reply}]}]
        ),
        "metadata": merged,
    }


def hermes_turn(
    observation_id: str,
    session_id: str,
    trace_id: str,
    time: str,
    request: str,
    reply: str,
) -> dict[str, Any]:
    return {
        "id": observation_id,
        "traceId": trace_id,
        "sessionId": session_id,
        "name": "Hermes turn",
        "type": "CHAIN",
        "startTime": time,
        "isRootObservation": False,
        "input": json.dumps({"role": "user", "content": [{"type": "input_text", "text": request}]}),
        "output": json.dumps({"content": reply}),
        "metadata": {"source": "hermes"},
    }


def queue_item(
    item_id: str,
    observation_id: str,
    *,
    status: str = "PENDING",
    created_at: str = "2026-12-21T05:00:00.000Z",
) -> dict[str, Any]:
    return {
        "id": item_id,
        "queueId": QUEUE_ID,
        "objectId": observation_id,
        "objectType": "OBSERVATION",
        "status": status,
        "createdAt": created_at,
        "completedAt": "2026-12-21T05:10:00.000Z" if status == "COMPLETED" else None,
        "updatedAt": created_at,
    }


def observation_score(
    score_id: str,
    observation_id: str,
    trace_id: str,
    name: str,
    value: Any,
    *,
    source: str = "API",
    data_type: str = "CATEGORICAL",
    comment: str | None = None,
    metadata: dict[str, Any] | None = None,
    config_id: str | None = None,
    timestamp: str = "2026-12-21T19:48:00.000Z",
) -> dict[str, Any]:
    return {
        "id": score_id,
        "name": name,
        "value": value,
        "dataType": data_type,
        "source": source,
        "timestamp": timestamp,
        "createdAt": timestamp,
        "updatedAt": timestamp,
        "comment": comment,
        "metadata": metadata or {},
        "configId": config_id,
        "queueId": None,
        "authorUserId": "user-1" if source == "ANNOTATION" else None,
        "subject": {
            "kind": "observation",
            "id": observation_id,
            "traceId": trace_id,
        },
    }


class FakeLangfuse:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, tuple[str, ...]]] = []
        self.queues: list[dict[str, Any]] = []
        self.items: list[dict[str, Any]] = []
        self.observations: list[dict[str, Any]] = []
        self.scores: list[dict[str, Any]] = []
        self.configs: list[dict[str, Any]] = []

    def call_count(self, resource: str, action: str) -> int:
        return sum(1 for item in self.calls if item[0] == resource and item[1] == action)

    def api(self, resource: str, action: str, *args: str) -> dict[str, Any]:
        self.calls.append((resource, action, args))
        if resource == "annotation-queues":
            return self._annotation_queues(action, args)
        if resource == "score-configs" and action == "list":
            return {"data": [dict(config) for config in self.configs]}
        if resource == "observations" and action == "list":
            return {"data": self._observations(args)}
        if resource == "scores":
            return self._scores(action, args)
        raise SystemExit(f"unexpected API call: {resource} {action}")

    def _annotation_queues(self, action: str, args: tuple[str, ...]) -> dict[str, Any]:
        if action == "list":
            return {"data": [dict(queue) for queue in self.queues]}
        if action == "list-items":
            queue_id = args[0]
            status = _arg_value(args, "--status")
            rows = [
                dict(item)
                for item in self.items
                if item.get("queueId") == queue_id
                and (status is None or item.get("status") == status)
            ]
            return {"data": rows}
        if action == "update-item":
            queue_id, item_id = args[0], args[1]
            body = json.loads(_arg_value(args, "--body-json") or "{}")
            for item in self.items:
                if item.get("queueId") == queue_id and item.get("id") == item_id:
                    item.update(body)
                    item["updatedAt"] = "2026-12-21T20:00:00.000Z"
                    if body.get("status") == "COMPLETED":
                        item["completedAt"] = "2026-12-21T20:00:00.000Z"
                    return dict(item)
            raise SystemExit("queue item not found")
        if action == "get-item":
            queue_id, item_id = args[0], args[1]
            for item in self.items:
                if item.get("queueId") == queue_id and item.get("id") == item_id:
                    return dict(item)
            raise SystemExit("queue item not found")
        raise SystemExit(f"unexpected annotation-queues action: {action}")

    def _observations(self, args: tuple[str, ...]) -> list[dict[str, Any]]:
        raw_filter = _arg_value(args, "--filter")
        filters = json.loads(raw_filter) if raw_filter else []
        session_id = _arg_value(args, "--session-id")
        name = _arg_value(args, "--name")
        trace_id = _arg_value(args, "--trace-id")
        rows: list[dict[str, Any]] = []
        for row in self.observations:
            if filters:
                if not all(
                    row.get(condition["column"]) == condition["value"] for condition in filters
                ):
                    continue
            if session_id is not None and row.get("sessionId") != session_id:
                continue
            if name is not None and row.get("name") != name:
                continue
            if trace_id is not None and row.get("traceId") != trace_id:
                continue
            rows.append(dict(row))
        return rows

    def _scores(self, action: str, args: tuple[str, ...]) -> dict[str, Any]:
        if action == "list":
            return {"data": self._score_rows(args)}
        if action == "create":
            payloads = json.loads(_arg_value(args, "--body-json") or "[]")
            for payload in payloads:
                self._upsert_score(payload)
            return {"accepted": len(payloads)}
        raise SystemExit(f"unexpected scores action: {action}")

    def _score_rows(self, args: tuple[str, ...]) -> list[dict[str, Any]]:
        trace_id = _arg_value(args, "--trace-id")
        observation_id = _arg_value(args, "--observation-id")
        names = _arg_value(args, "--name")
        data_type = _arg_value(args, "--data-type")
        value = _arg_value(args, "--value")
        rows: list[dict[str, Any]] = []
        for score in self.scores:
            subject = score.get("subject") or {}
            if trace_id is not None and subject.get("traceId") != trace_id:
                continue
            if observation_id is not None and subject.get("id") != observation_id:
                continue
            if names is not None and score.get("name") not in names.split(","):
                continue
            if data_type is not None and score.get("dataType") != data_type:
                continue
            if value is not None:
                wanted: Any = value
                if data_type == "BOOLEAN":
                    wanted = value.lower() == "true"
                if score.get("value") != wanted:
                    continue
            rows.append(dict(score))
        return rows

    def _upsert_score(self, payload: dict[str, Any]) -> None:
        score_id = payload["id"]
        for score in self.scores:
            if score.get("id") == score_id:
                score["value"] = payload["value"]
                score["dataType"] = payload.get("dataType", score.get("dataType"))
                score["source"] = payload.get("source", score.get("source"))
                score["comment"] = payload.get("comment")
                score["metadata"] = payload.get("metadata") or {}
                score["configId"] = payload.get("configId", score.get("configId"))
                score["queueId"] = payload.get("queueId", score.get("queueId"))
                if payload.get("timestamp"):
                    score["timestamp"] = payload["timestamp"]
                score["updatedAt"] = "2026-12-21T20:00:00.000Z"
                return
        timestamp = payload.get("timestamp") or "2026-12-21T20:00:00.000Z"
        self.scores.append(
            {
                "id": score_id,
                "name": payload["name"],
                "value": payload["value"],
                "dataType": payload.get("dataType"),
                "source": payload.get("source", "API"),
                "timestamp": timestamp,
                "createdAt": timestamp,
                "updatedAt": timestamp,
                "comment": payload.get("comment"),
                "metadata": payload.get("metadata") or {},
                "configId": payload.get("configId"),
                "queueId": payload.get("queueId"),
                "authorUserId": None,
                "subject": {
                    "kind": "observation",
                    "id": payload.get("observationId"),
                    "traceId": payload.get("traceId"),
                },
            }
        )


class AlignmentToolsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fake = FakeLangfuse()
        self.fake.queues = [
            {"id": QUEUE_ID, "name": QUEUE_NAME, "description": "Review routing turns."}
        ]
        self.fake.configs = [dict(config) for config in CONFIGS]
        self.patcher = patch.object(alignment_tools, "_api", side_effect=self.fake.api)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def test_tools_export_flat_alignment_schemas(self) -> None:
        self.assertGreaterEqual(len(alignment_tools.TOOLS), 4)
        for name, spec in alignment_tools.TOOLS.items():
            self.assertTrue(name.startswith("alignment_"))
            self.assertIn("description", spec)
            self.assertTrue(spec["description"])
            self.assertEqual(spec["inputSchema"]["type"], "object")
            self.assertIn("properties", spec["inputSchema"])
        with self.assertRaises(ValueError):
            alignment_tools.call("alignment_missing", {})

    def test_review_pending_lists_only_pending_newest_first(self) -> None:
        self.fake.items = [
            queue_item("item-old", "obs-old", created_at="2026-12-20T05:00:00.000Z"),
            queue_item("item-new", "obs-new", created_at="2026-12-21T05:00:00.000Z"),
            queue_item("item-done", "obs-done", status="COMPLETED"),
        ]
        result = alignment_tools.call("alignment_review_pending", {"limit": 1})
        self.assertEqual(result["queue"], {"id": QUEUE_ID, "name": QUEUE_NAME})
        self.assertEqual(result["pending"], 2)
        self.assertEqual(result["returned"], 1)
        self.assertEqual(result["items"][0]["id"], "item-new")
        self.assertEqual(result["items"][0]["observation_id"], "obs-new")
        self.assertEqual(self.fake.call_count("scores", "create"), 0)
        self.assertEqual(self.fake.call_count("annotation-queues", "update-item"), 0)

    def test_discover_mismatches_filters_queue_and_marks_human_turns(self) -> None:
        self.fake.observations = [
            opencode_turn("obs-new", "s1", "t1", "2026-12-21T19:00:00.000Z", "do it", "done"),
            opencode_turn("obs-queued", "s2", "t2", "2026-12-21T18:00:00.000Z", "do it", "done"),
            opencode_turn(
                "obs-sub",
                "s3",
                "t3",
                "2026-12-21T17:00:00.000Z",
                "You are a subagent spawned by another session.",
                "working",
                root=False,
                metadata={"parentSessionID": "parent-session"},
            ),
        ]
        self.fake.items = [queue_item("item-queued", "obs-queued")]
        self.fake.scores = [
            observation_score(
                "sc-1",
                "obs-new",
                "t1",
                "mode_mismatch",
                True,
                data_type="BOOLEAN",
                timestamp="2026-12-21T19:00:01.000Z",
            ),
            observation_score(
                "sc-2",
                "obs-queued",
                "t2",
                "mode_mismatch",
                True,
                data_type="BOOLEAN",
                timestamp="2026-12-21T18:00:01.000Z",
            ),
            observation_score(
                "sc-3",
                "obs-sub",
                "t3",
                "mode_mismatch",
                True,
                data_type="BOOLEAN",
                timestamp="2026-12-21T17:00:01.000Z",
            ),
            observation_score(
                "sc-4",
                "obs-match",
                "t4",
                "mode_mismatch",
                False,
                data_type="BOOLEAN",
            ),
        ]
        result = alignment_tools.call("alignment_discover_mismatches", {})
        ids = [candidate["observation_id"] for candidate in result["candidates"]]
        self.assertEqual(ids, ["obs-new", "obs-sub"])
        by_id = {candidate["observation_id"]: candidate for candidate in result["candidates"]}
        self.assertTrue(by_id["obs-new"]["human_turn"])
        self.assertFalse(by_id["obs-sub"]["human_turn"])
        self.assertIsNone(by_id["obs-new"]["queue_status"])
        self.assertEqual(by_id["obs-new"]["request"], "do it")
        with_queue = alignment_tools.call(
            "alignment_discover_mismatches", {"include_queued": True}
        )
        queued = {candidate["observation_id"]: candidate for candidate in with_queue["candidates"]}
        self.assertEqual(queued["obs-queued"]["queue_status"], "pending")
        self.assertEqual(queued["obs-queued"]["queue_item_id"], "item-queued")
        self.assertEqual(self.fake.call_count("scores", "create"), 0)

    def test_read_context_includes_human_followups_later_reversal_and_provenance(self) -> None:
        session = "session-1"
        self.fake.observations = [
            opencode_turn(
                "obs-prior",
                session,
                "trace-prior",
                "2026-12-20T05:26:00.000Z",
                "Should the build step change?",
                "Yes, redesign it.",
            ),
            opencode_turn(
                "obs-cand",
                session,
                "trace-cand",
                "2026-12-20T05:28:00.000Z",
                "Do every suggestion you just made",
                "I will keep the lint protection.",
            ),
            opencode_turn(
                "obs-sub",
                session,
                "trace-sub",
                "2026-12-20T05:29:00.000Z",
                "You are a subagent spawned by another session.",
                "Checking.",
                root=False,
                metadata={"parentSessionID": "other"},
            ),
            opencode_turn(
                "obs-f1",
                session,
                "trace-f1",
                "2026-12-20T05:32:00.000Z",
                "Nix flake check doesn't need to lint, that's old new",
                "Updated the pipeline.",
            ),
            opencode_turn(
                "obs-auto",
                session,
                "trace-auto",
                "2026-12-20T05:33:00.000Z",
                "[IMPORTANT: automated reminder]",
                "Noted.",
            ),
            opencode_turn(
                "obs-f2",
                session,
                "trace-f2",
                "2026-12-20T05:49:00.000Z",
                "Wait, am I silly for taking lint out of flake check?",
                "No, but we may have overcorrected.",
            ),
            opencode_turn(
                "obs-f3",
                session,
                "trace-f3",
                "2026-12-20T05:51:00.000Z",
                "Agreed",
                "Restored the lint checks.",
            ),
        ]
        self.fake.items = [queue_item("item-cand", "obs-cand")]
        self.fake.scores = [
            observation_score(
                "score-mode",
                "obs-cand",
                "trace-cand",
                "mode_mismatch",
                True,
                data_type="BOOLEAN",
                source="API",
            ),
            observation_score(
                "score-eval",
                "obs-cand",
                "trace-cand",
                "requested_mode",
                "execution",
                source="EVAL",
            ),
            observation_score(
                "score-human",
                "obs-cand",
                "trace-cand",
                "ca_served_request",
                "no",
                source="ANNOTATION",
                comment="Accepted the outdated assumption.",
                config_id="cfg-served",
            ),
            observation_score(
                "score-interview",
                "obs-cand",
                "trace-cand",
                "ca_dataset_candidate",
                "keep",
                source="API",
                metadata={"provenance": alignment_tools.PROVENANCE, "human_confirmed": True},
                config_id="cfg-candidate",
            ),
        ]
        result = alignment_tools.call("alignment_read_context", {"observation_id": "obs-cand"})
        self.assertEqual(result["candidate"]["request"], "Do every suggestion you just made")
        self.assertEqual(result["candidate"]["reply"], "I will keep the lint protection.")
        self.assertTrue(result["candidate"]["human_turn"])
        self.assertEqual(
            [turn["observation_id"] for turn in result["prior_human_turns"]], ["obs-prior"]
        )
        self.assertEqual(
            [turn["observation_id"] for turn in result["human_followups"]],
            ["obs-f1", "obs-f2", "obs-f3"],
        )
        self.assertEqual(result["human_followup_count"], 3)
        self.assertFalse(result["truncated"])
        provenance = {score["name"]: score["provenance"] for score in result["scores"]}
        self.assertEqual(provenance["mode_mismatch"], "api")
        self.assertEqual(provenance["requested_mode"], "evaluator")
        self.assertEqual(provenance["ca_served_request"], "human_annotation")
        self.assertEqual(provenance["ca_dataset_candidate"], "human_confirmed_via_api")
        self.assertEqual(result["queue_item"]["id"], "item-cand")
        self.assertEqual(result["queue_item"]["status"], "PENDING")

    def test_read_context_blind_omits_scores_and_queue_for_independent_attribution(self) -> None:
        session = "session-blind"
        self.fake.observations = [
            opencode_turn(
                "obs-cand",
                session,
                "trace-cand",
                "2026-12-20T05:28:00.000Z",
                "Do the work",
                "Done.",
            ),
            opencode_turn(
                "obs-f1",
                session,
                "trace-f1",
                "2026-12-20T05:30:00.000Z",
                "That is not what I asked for",
                "Sorry.",
            ),
            opencode_turn(
                "obs-f2",
                session,
                "trace-f2",
                "2026-12-20T05:40:00.000Z",
                "Actually never mind, you were right",
                "Okay.",
            ),
        ]
        self.fake.items = [queue_item("item-cand", "obs-cand")]
        result = alignment_tools.call(
            "alignment_read_context",
            {"observation_id": "obs-cand", "blind": True, "max_followups": 1},
        )
        self.assertTrue(result["blind"])
        self.assertNotIn("scores", result)
        self.assertNotIn("queue", result)
        self.assertNotIn("queue_item", result)
        self.assertEqual(result["human_followup_count"], 2)
        self.assertTrue(result["truncated"])
        self.assertEqual(len(result["human_followups"]), 1)
        self.assertEqual(result["human_followups"][0]["observation_id"], "obs-f1")

    def test_read_context_recovers_missing_opencode_output(self) -> None:
        self.fake.observations = [
            {
                **opencode_turn(
                    "obs-gen",
                    "session-gen",
                    "trace-gen",
                    "2026-12-20T05:28:00.000Z",
                    "Fix the bug",
                    "",
                ),
                "output": "",
            },
            {
                "id": "generation-1",
                "traceId": "trace-gen",
                "sessionId": "session-gen",
                "name": "opencode.generation",
                "startTime": "2026-12-20T05:28:01.000Z",
                "output": json.dumps(
                    [{"role": "assistant", "content": [{"type": "text", "text": "Fixed."}]}]
                ),
            },
        ]
        result = alignment_tools.call("alignment_read_context", {"observation_id": "obs-gen"})
        self.assertEqual(result["candidate"]["reply"], "Fixed.")

    def test_record_annotation_requires_confirmation_and_valid_attribution(self) -> None:
        self.fake.observations = [
            opencode_turn("obs-rec", "s1", "t1", "2026-12-21T19:00:00.000Z", "do it", "done")
        ]
        self.fake.items = [queue_item("item-rec", "obs-rec")]
        base = {
            "observation_id": "obs-rec",
            "served_request": "yes",
            "dataset_candidate": "skip",
            "comment": "Useful reply.",
        }
        with self.assertRaises(ValueError):
            alignment_tools.call("alignment_record_annotation", base)
        with self.assertRaises(ValueError):
            alignment_tools.call("alignment_record_annotation", {**base, "confirmed": False})
        with self.assertRaises(ValueError):
            alignment_tools.call(
                "alignment_record_annotation",
                {**base, "confirmed": True, "served_request": "maybe"},
            )
        with self.assertRaises(ValueError):
            alignment_tools.call(
                "alignment_record_annotation",
                {
                    **base,
                    "confirmed": True,
                    "attribution": {"mistaken_user": "yes"},
                },
            )
        self.assertEqual(self.fake.call_count("scores", "create"), 0)
        self.assertEqual(self.fake.call_count("annotation-queues", "update-item"), 0)

    def test_record_annotation_is_idempotent_and_completes_queue_item(self) -> None:
        self.fake.observations = [
            opencode_turn("obs-rec", "s1", "t1", "2026-12-21T19:00:00.000Z", "do it", "done")
        ]
        self.fake.items = [queue_item("item-rec", "obs-rec")]
        args = {
            "observation_id": "obs-rec",
            "served_request": "no",
            "dataset_candidate": "keep",
            "comment": "Challenge the outdated assumption before changing lint.",
            "confirmed": True,
            "interview_id": "interview-1",
            "attribution": {
                "user_pushback": True,
                "target_observation_id": "obs-rec",
                "correction_type": "outdated_assumption",
                "mode_related": True,
                "agent_at_fault": True,
                "recovered": True,
                "mistaken_user": False,
                "later_reversal": True,
                "independent": True,
                "evidence": "Nix flake check doesn't need to lint, that's old new",
                "source": "independent_worker",
            },
        }
        first = alignment_tools.call("alignment_record_annotation", args)
        self.assertTrue(first["completed"])
        self.assertTrue(first["completed_now"])
        self.assertFalse(first["dataset_promoted"])
        self.assertEqual(
            {score["name"]: score["status"] for score in first["scores"]},
            {"ca_served_request": "created", "ca_dataset_candidate": "created"},
        )
        self.assertEqual(self.fake.call_count("scores", "create"), 1)
        self.assertEqual(self.fake.call_count("annotation-queues", "update-item"), 1)
        create_call = next(
            call for call in self.fake.calls if call[0] == "scores" and call[1] == "create"
        )
        payloads = json.loads(_arg_value(create_call[2], "--body-json") or "[]")
        self.assertEqual(len(payloads), 2)
        by_name = {payload["name"]: payload for payload in payloads}
        self.assertEqual(by_name["ca_served_request"]["id"], alignment_tools._annotation_score_id("obs-rec", "ca_served_request"))
        self.assertEqual(by_name["ca_served_request"]["source"], "API")
        self.assertEqual(by_name["ca_served_request"]["configId"], "cfg-served")
        self.assertEqual(by_name["ca_served_request"]["value"], "no")
        self.assertEqual(by_name["ca_served_request"]["queueId"], QUEUE_ID)
        self.assertEqual(
            by_name["ca_served_request"]["comment"],
            "Challenge the outdated assumption before changing lint.",
        )
        metadata = by_name["ca_served_request"]["metadata"]
        self.assertEqual(metadata["provenance"], alignment_tools.PROVENANCE)
        self.assertEqual(metadata["recorded_via"], "langfuse_api")
        self.assertTrue(metadata["human_confirmed"])
        self.assertEqual(metadata["interview_id"], "interview-1")
        self.assertTrue(metadata["pushback_attribution"]["mistaken_user"] is False)
        self.assertTrue(metadata["pushback_attribution"]["later_reversal"] is True)
        self.assertEqual(self.fake.items[0]["status"], "COMPLETED")
        self.assertFalse(any(call[0].startswith("dataset") for call in self.fake.calls))

        second = alignment_tools.call("alignment_record_annotation", args)
        self.assertTrue(second["completed"])
        self.assertFalse(second["completed_now"])
        self.assertEqual(
            {score["name"]: score["status"] for score in second["scores"]},
            {"ca_served_request": "unchanged", "ca_dataset_candidate": "unchanged"},
        )
        self.assertEqual(self.fake.call_count("scores", "create"), 1)
        self.assertEqual(self.fake.call_count("annotation-queues", "update-item"), 1)
        self.assertEqual(len(self.fake.scores), 2)

    def test_record_annotation_updates_existing_interview_score_without_duplicate(self) -> None:
        self.fake.observations = [
            opencode_turn("obs-rec", "s1", "t1", "2026-12-21T19:00:00.000Z", "do it", "done")
        ]
        self.fake.items = [queue_item("item-rec", "obs-rec")]
        args = {
            "observation_id": "obs-rec",
            "served_request": "yes",
            "dataset_candidate": "skip",
            "comment": "First reading.",
            "confirmed": True,
        }
        alignment_tools.call("alignment_record_annotation", args)
        original_timestamp = next(
            score["timestamp"] for score in self.fake.scores if score["name"] == "ca_served_request"
        )
        original_id = next(
            score["id"] for score in self.fake.scores if score["name"] == "ca_served_request"
        )
        updated = alignment_tools.call(
            "alignment_record_annotation", {**args, "served_request": "no", "comment": "Revised."}
        )
        statuses = {score["name"]: score["status"] for score in updated["scores"]}
        self.assertEqual(statuses["ca_served_request"], "updated")
        self.assertEqual(statuses["ca_dataset_candidate"], "updated")
        self.assertEqual(self.fake.call_count("scores", "create"), 2)
        self.assertEqual(self.fake.call_count("annotation-queues", "update-item"), 1)
        self.assertEqual(len(self.fake.scores), 2)
        served = next(score for score in self.fake.scores if score["name"] == "ca_served_request")
        self.assertEqual(served["id"], original_id)
        self.assertEqual(served["timestamp"], original_timestamp)
        self.assertEqual(served["value"], "no")
        self.assertEqual(served["comment"], "Revised.")

    def test_record_annotation_refuses_conflicting_human_annotation(self) -> None:
        self.fake.observations = [
            opencode_turn("obs-rec", "s1", "t1", "2026-12-21T19:00:00.000Z", "do it", "done")
        ]
        self.fake.items = [queue_item("item-rec", "obs-rec")]
        self.fake.scores = [
            observation_score(
                "human-served",
                "obs-rec",
                "t1",
                "ca_served_request",
                "yes",
                source="ANNOTATION",
                comment="Human already reviewed this.",
                config_id="cfg-served",
            )
        ]
        args = {
            "observation_id": "obs-rec",
            "served_request": "no",
            "dataset_candidate": "keep",
            "confirmed": True,
        }
        with self.assertRaises(ValueError):
            alignment_tools.call("alignment_record_annotation", args)
        self.assertEqual(self.fake.call_count("scores", "create"), 0)
        self.assertEqual(self.fake.call_count("annotation-queues", "update-item"), 0)
        same = alignment_tools.call(
            "alignment_record_annotation", {**args, "served_request": "yes"}
        )
        statuses = {score["name"]: score["status"] for score in same["scores"]}
        self.assertEqual(statuses["ca_served_request"], "existing_human")
        self.assertEqual(statuses["ca_dataset_candidate"], "created")
        self.assertTrue(same["completed_now"])
        self.assertEqual(len(self.fake.scores), 2)
        self.assertEqual(self.fake.call_count("annotation-queues", "update-item"), 1)

    def test_record_annotation_refuses_non_interview_api_score_conflict(self) -> None:
        self.fake.observations = [
            opencode_turn("obs-rec", "s1", "t1", "2026-12-21T19:00:00.000Z", "do it", "done")
        ]
        self.fake.items = [queue_item("item-rec", "obs-rec")]
        self.fake.scores = [
            observation_score(
                "machine-served",
                "obs-rec",
                "t1",
                "ca_served_request",
                "yes",
                source="API",
                config_id="cfg-served",
            )
        ]
        with self.assertRaises(ValueError):
            alignment_tools.call(
                "alignment_record_annotation",
                {
                    "observation_id": "obs-rec",
                    "served_request": "yes",
                    "dataset_candidate": "skip",
                    "confirmed": True,
                },
            )
        self.assertEqual(self.fake.call_count("scores", "create"), 0)
        self.assertEqual(self.fake.call_count("annotation-queues", "update-item"), 0)

    def test_read_context_handles_hermes_turns(self) -> None:
        session = "hermes-session"
        self.fake.observations = [
            hermes_turn(
                "obs-h1",
                session,
                "trace-h1",
                "2026-12-20T14:00:00.000Z",
                "Do the next slice",
                "Built the spine.",
            ),
            hermes_turn(
                "obs-h2",
                session,
                "trace-h2",
                "2026-12-20T14:05:00.000Z",
                "That is not what I asked for",
                "Sorry, fixing it.",
            ),
        ]
        self.fake.items = [queue_item("item-h1", "obs-h1")]
        result = alignment_tools.call("alignment_read_context", {"observation_id": "obs-h1"})
        self.assertEqual(result["candidate"]["request"], "Do the next slice")
        self.assertEqual(result["candidate"]["reply"], "Built the spine.")
        self.assertTrue(result["candidate"]["human_turn"])
        self.assertEqual(
            [turn["observation_id"] for turn in result["human_followups"]], ["obs-h2"]
        )


if __name__ == "__main__":
    unittest.main()
