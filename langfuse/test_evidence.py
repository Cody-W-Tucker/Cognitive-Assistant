import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import evidence

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
END = START + timedelta(days=1)
MID = START + timedelta(hours=8)


class PlainTests(unittest.TestCase):
    def test_strips_reasoning_and_preserves_visible_json(self):
        assistant = json.dumps([
            {"role": "assistant", "content": [
                {"type": "reasoning", "text": "hidden"},
                {"type": "text", "text": "Visible"},
            ]}
        ])
        self.assertEqual(evidence.plain(assistant), "Visible")
        hermes = json.dumps({"content": "Done.", "reasoning": "hidden", "tool_calls": []})
        self.assertEqual(evidence.plain(hermes), "Done.")
        pi = json.dumps({"role": "assistant", "content": '{"title": "Kept"}'})
        self.assertEqual(evidence.plain(pi), '{"title": "Kept"}')


class PaginationTests(unittest.TestCase):
    def test_version_history_folds_daily_batches_without_losing_later_revision(self):
        def page(query):
            revision = 1 if query["fromStartTime"] == START.isoformat() else 2
            return {"data": [{"traceId": "one", "promptName": "root", "promptVersion": revision}]}

        with patch.object(evidence, "fetch", side_effect=page), patch.object(evidence, "MAX_ROWS", 1):
            self.assertEqual(evidence.versions_by_trace(START, END + timedelta(days=1)), {"one": {"root": 2}})

    def test_bad_response_is_not_an_empty_population(self):
        with patch.object(evidence, "fetch", return_value={"error": "unavailable"}):
            with self.assertRaises(evidence.Failure):
                evidence.all_pages({})

    def test_recovery_stops_at_study_cutoff(self):
        with patch.object(evidence, "fetch", return_value={"data": []}) as fetch:
            evidence.generation_answer("trace", MID.isoformat(), END)
        self.assertEqual(fetch.call_args.args[0]["toStartTime"], END.isoformat())

    def test_follows_cursor_from_empty_page(self):
        pages = [
            {"data": [{"id": "1"}], "meta": {"cursor": "c1"}},
            {"data": [], "meta": {"cursor": "c2"}},
            {"data": [{"id": "2"}], "meta": {}},
        ]
        seen = []

        def fetch(query):
            seen.append(dict(query))
            return pages.pop(0)

        with patch.object(evidence, "fetch", side_effect=fetch):
            rows = evidence.observations(
                START, "core", ("name", "=", "opencode.turn"), end=START + timedelta(hours=1),
            )
        self.assertEqual([row["id"] for row in rows], ["1", "2"])
        self.assertEqual([query.get("cursor") for query in seen], [None, "c1", "c2"])

    def test_repeated_cursor_fails(self):
        def fetch(query):
            return {"data": [], "meta": {"cursor": "same"}}

        with patch.object(evidence, "fetch", side_effect=fetch):
            with self.assertRaises(evidence.Failure):
                evidence.all_pages({"limit": "1"})

    def test_page_limit_fails(self):
        counter = iter(range(10))

        def fetch(query):
            return {"data": [], "meta": {"cursor": f"c{next(counter)}"}}

        with patch.object(evidence, "MAX_PAGES", 2), patch.object(evidence, "fetch", side_effect=fetch):
            with self.assertRaises(evidence.Failure):
                evidence.all_pages({"limit": "1"})


class SessionTests(unittest.TestCase):
    def test_normalizes_sessions_provenance_and_gaps(self):
        roots = [
            {
                "id": "o3", "traceId": "t3", "sessionId": "s1",
                "startTime": (MID + timedelta(minutes=10)).isoformat(),
                "name": "opencode.turn", "isRootObservation": True, "release": "r1",
                "input": json.dumps([{"role": "user", "content": [
                    {"type": "text", "text": "second"}]}]),
                "output": json.dumps([{"role": "assistant", "content": [
                    {"type": "reasoning", "text": "secret"},
                    {"type": "text", "text": "Second answer"}]}]),
                "metadata": {"promptVersions.agents/root": 2},
            },
            {
                "id": "o1", "traceId": "t1", "sessionId": "s1", "startTime": MID.isoformat(),
                "name": "opencode.turn", "isRootObservation": True, "release": "r1",
                "input": json.dumps([{"role": "user", "content": [
                    {"type": "text", "text": "first"}]}]),
                "output": json.dumps([{"role": "assistant", "content": [
                    {"type": "tool-call", "input": {}}]}]),
                "metadata": {},
            },
            {
                "id": "o2", "traceId": "t2", "sessionId": "s2",
                "startTime": (MID - timedelta(minutes=30)).isoformat(),
                "name": "Conversational Turn", "isRootObservation": True,
                "input": json.dumps({"role": "user", "content": "Pi question"}),
                "output": json.dumps({"role": "assistant", "content": '{"answer": "Pi visible"}'}),
                "metadata": {},
            },
            {
                "id": "o4", "traceId": "t4", "sessionId": "s2",
                "startTime": (MID - timedelta(minutes=20)).isoformat(),
                "name": "Hermes turn", "isRootObservation": True,
                "input": "",
                "output": json.dumps({"content": "", "reasoning": "hidden"}),
                "metadata": {},
            },
            {
                "id": "o5", "traceId": "t5",
                "startTime": (MID + timedelta(hours=2)).isoformat(),
                "name": "Conversational Turn", "isRootObservation": True,
                "input": json.dumps({"role": "user", "content": "Solo"}),
                "output": json.dumps({"role": "assistant", "content": "Solo answer"}),
                "metadata": {},
            },
        ]
        generations = [
            {
                "id": "g1", "traceId": "t1", "name": "opencode.generation",
                "startTime": (MID + timedelta(minutes=1)).isoformat(),
                "promptName": "agents/root", "promptVersion": 1,
                "output": json.dumps({"role": "assistant", "content": "Recovered answer"}),
            },
            {
                "id": "g2", "traceId": "t3", "name": "opencode.generation",
                "startTime": (MID + timedelta(minutes=11)).isoformat(),
                "metadata": {"promptVersions.agents/root": 2},
            },
        ]
        queries = []

        def fetch(query):
            queries.append(dict(query))
            filters = json.loads(query["filter"])
            trace_id = query.get("traceId")
            if filters and filters[0].get("column") == "name" and filters[0]["value"] == evidence.GENERATION:
                rows = generations
            elif filters and filters[0].get("column") == "isRootObservation":
                rows = roots
            else:
                rows = []
            if trace_id:
                rows = [row for row in rows if row.get("traceId") == trace_id]
            since, until = (datetime.fromisoformat(query[key]) for key in ("fromStartTime", "toStartTime"))
            return {"data": [
                row for row in rows
                if since <= datetime.fromisoformat(row["startTime"]) < until
            ]}

        with patch.object(evidence, "fetch", side_effect=fetch):
            result = evidence.sessions(START, END)

        self.assertEqual([session["id"] for session in result], ["s2", "s1", "t5"])
        by_id = {session["id"]: session for session in result}
        first = by_id["s1"]
        self.assertEqual([turn["trace_id"] for turn in first["turns"]], ["t1", "t3"])
        self.assertEqual(first["turns"][0]["output"], "Recovered answer")
        self.assertTrue(first["turns"][0]["recovered"])
        self.assertEqual(first["turns"][0]["versions"], {"agents/root": 1})
        self.assertEqual(first["turns"][1]["output"], "Second answer")
        self.assertNotIn("secret", first["turns"][1]["output"])
        self.assertEqual(first["turns"][1]["time"], (MID + timedelta(minutes=10)).isoformat())
        self.assertEqual(first["turns"][1]["input"], "second")
        self.assertEqual(first["turns"][1]["release"], "r1")
        self.assertEqual(first["turns"][1]["harness"], "opencode")
        self.assertEqual(first["versions"], {"agents/root": 2})
        self.assertEqual(first["gaps"], [])
        second = by_id["s2"]
        self.assertEqual(second["turns"][0]["output"], '{"answer": "Pi visible"}')
        self.assertEqual(second["turns"][0]["harness"], "pi")
        self.assertEqual(second["turns"][1]["harness"], "hermes")
        self.assertEqual(
            {(gap["trace_id"], gap["field"]) for gap in second["gaps"]},
            {("t4", "input"), ("t4", "output")},
        )
        solo = by_id["t5"]
        self.assertEqual(solo["turns"][0]["output"], "Solo answer")
        self.assertEqual(solo["gaps"][0]["field"], "session")
        root_queries = [
            query for query in queries
            if json.loads(query["filter"]) == [
                {"type": "boolean", "column": "isRootObservation", "operator": "=", "value": True}
            ]
        ]
        self.assertEqual(len(root_queries), 1)

    def test_rejects_bad_windows(self):
        with self.assertRaises(evidence.Failure):
            evidence.sessions(START.replace(tzinfo=None), END)
        with self.assertRaises(evidence.Failure):
            evidence.sessions(END, START)
        with self.assertRaises(evidence.Failure):
            evidence.sessions(START, END + evidence.MAX_RANGE)

    def test_recovery_limit_fails(self):
        roots = [
            {
                "id": "a1", "traceId": "a1", "sessionId": "a", "startTime": MID.isoformat(),
                "name": "opencode.turn", "isRootObservation": True, "input": "one", "output": "",
            },
            {
                "id": "a2", "traceId": "a2", "sessionId": "b",
                "startTime": (MID + timedelta(minutes=1)).isoformat(),
                "name": "opencode.turn", "isRootObservation": True, "input": "two", "output": "",
            },
        ]

        def fetch(query):
            filters = json.loads(query["filter"])
            if filters and filters[0].get("column") == "isRootObservation":
                return {"data": roots}
            return {"data": []}

        with patch.object(evidence, "MAX_RECOVERIES", 1), patch.object(evidence, "fetch", side_effect=fetch):
            with self.assertRaises(evidence.Failure):
                evidence.sessions(START, END)


if __name__ == "__main__":
    unittest.main()
