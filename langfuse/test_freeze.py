"""Unit tests for freezing replay manifests into Langfuse datasets."""

from __future__ import annotations

import copy
import json
import unittest
import urllib.parse
from typing import Any
from unittest import mock

import freeze

DATASET_NAME = "research/freeze-test"
MANIFEST: dict[str, Any] = {
    "name": DATASET_NAME,
    "baseline": "commit-abc123",
    "cases": [
        {
            "id": "task-1",
            "family": "alpha",
            "split": "search",
            "input": {"prompt": "one"},
            "expected": {"answer": "1"},
            "source": "trace-1",
        },
        {
            "id": "task-2",
            "family": "alpha",
            "split": "search",
            "input": {"prompt": "two"},
            "expected": {"answer": "2"},
        },
        {
            "id": "task-3",
            "family": "beta",
            "split": "held_out",
            "input": {"prompt": "three"},
            "expected": {"answer": "3"},
            "note": "sealed",
        },
        {
            "id": "task-4",
            "family": "gamma",
            "split": "held_out",
            "input": {"prompt": "four"},
            "expected": {"answer": "4"},
        },
    ],
}


class FakeClient:
    def __init__(self) -> None:
        self.base = "https://langfuse.example"
        self.datasets: dict[str, dict[str, Any]] = {}
        self.items: dict[str, dict[str, Any]] = {}
        self.calls: list[dict[str, Any]] = []
        self.fail_item_id: str | None = None
        self.dataset_counter = 0
        self.item_counter = 0

    def request(
        self,
        method: str,
        path: str,
        query: dict[str, str] | None = None,
        body: dict[str, Any] | None = None,
        missing_ok: bool = False,
    ) -> Any:
        self.calls.append(
            {
                "method": method,
                "path": path,
                "query": dict(query or {}),
                "body": copy.deepcopy(body),
            }
        )
        if method == "GET":
            return self.get(path, query, missing_ok)
        if method == "POST":
            return self.post(path, body)
        raise AssertionError(f"unexpected request {method} {path}")

    def get(self, path: str, query: dict[str, str] | None, missing_ok: bool) -> Any:
        if path.startswith(freeze.DATASETS + "/"):
            name = urllib.parse.unquote(path[len(freeze.DATASETS) + 1:])
            dataset = self.datasets.get(name)
            if dataset is None:
                if missing_ok:
                    return None
                raise freeze.Failure(f"GET {path}: HTTP 404")
            return copy.deepcopy(dataset)
        if path == freeze.ITEMS:
            params = query or {}
            name = params["datasetName"]
            page = int(params.get("page", "1"))
            limit = int(params.get("limit", str(freeze.PAGE)))
            rows = [row for row in self.items.values() if row["datasetName"] == name]
            total_pages = (len(rows) + limit - 1) // limit
            data = rows[(page - 1) * limit:page * limit]
            return {
                "data": copy.deepcopy(data),
                "meta": {
                    "page": page,
                    "limit": limit,
                    "totalItems": len(rows),
                    "totalPages": total_pages,
                },
            }
        if path.startswith(freeze.ITEMS + "/"):
            identifier = urllib.parse.unquote(path[len(freeze.ITEMS) + 1:])
            row = self.items.get(identifier)
            if row is None:
                if missing_ok:
                    return None
                raise freeze.Failure(f"GET {path}: HTTP 404")
            return copy.deepcopy(row)
        raise AssertionError(f"unexpected GET {path}")

    def post(self, path: str, body: dict[str, Any] | None) -> Any:
        assert body is not None
        if path == freeze.DATASETS:
            if body["name"] in self.datasets:
                raise freeze.Failure("dataset already exists")
            self.dataset_counter += 1
            dataset = {
                "id": f"dataset-{self.dataset_counter}",
                "name": body["name"],
                "description": body.get("description"),
                "metadata": copy.deepcopy(body.get("metadata")),
                "projectId": "project-1",
                "inputSchema": None,
                "expectedOutputSchema": None,
                "createdAt": "2026-01-01T00:00:00.000Z",
                "updatedAt": "2026-01-01T00:00:00.000Z",
            }
            self.datasets[body["name"]] = dataset
            return copy.deepcopy(dataset)
        if path == freeze.ITEMS:
            identifier = body["id"]
            if identifier == self.fail_item_id:
                raise freeze.Failure(f"injected failure writing {identifier}")
            if identifier in self.items:
                raise freeze.Failure(f"duplicate item {identifier}")
            dataset = self.datasets.get(body["datasetName"])
            if dataset is None:
                raise freeze.Failure("dataset does not exist")
            self.item_counter += 1
            row = {
                "id": identifier,
                "datasetId": dataset["id"],
                "datasetName": body["datasetName"],
                "status": body.get("status", "ACTIVE"),
                "input": copy.deepcopy(body.get("input")),
                "expectedOutput": copy.deepcopy(body.get("expectedOutput")),
                "metadata": copy.deepcopy(body.get("metadata")),
                "sourceTraceId": body.get("sourceTraceId"),
                "sourceObservationId": body.get("sourceObservationId"),
                "createdAt": "2026-01-01T00:00:00.000Z",
                "updatedAt": "2026-01-01T00:00:00.000Z",
                "version": f"2026-01-01T00:00:{self.item_counter:02d}.000Z",
                "mediaReferences": [],
            }
            self.items[identifier] = row
            return copy.deepcopy(row)
        raise AssertionError(f"unexpected POST {path}")


class FreezeTest(unittest.TestCase):
    def manifest(self) -> dict[str, Any]:
        return copy.deepcopy(MANIFEST)

    def publish(self, manifest: dict[str, Any], client: FakeClient) -> dict[str, Any]:
        with mock.patch.object(freeze, "Client", lambda: client):
            return freeze.freeze(manifest, publish=True)

    def invalid(self, manifest: Any) -> None:
        with self.assertRaises(freeze.Failure):
            freeze.freeze(manifest)

    def test_validation_rejects_bad_manifests(self) -> None:
        def move_search_to_held_out(manifest: dict[str, Any]) -> None:
            for case in manifest["cases"][:2]:
                case.update({"split": "held_out"})

        def move_held_out_to_search(manifest: dict[str, Any]) -> None:
            for case in manifest["cases"][2:]:
                case.update({"split": "search"})

        self.invalid([])
        for mutation in (
            lambda m: m.pop("name"),
            lambda m: m.pop("baseline"),
            lambda m: m.pop("cases"),
            lambda m: m.update({"extra": True}),
            lambda m: m.update({"name": " "}),
            lambda m: m.update({"baseline": ""}),
            lambda m: m.update({"cases": []}),
            lambda m: m["cases"][0].update({"split": "train"}),
            lambda m: m["cases"][0].update({"family": ""}),
            lambda m: m["cases"][0].update({"id": " "}),
            lambda m: m["cases"][0].update({"id": "x" * 256}),
            lambda m: m["cases"][1].update({"id": "task-1"}),
            lambda m: m["cases"][0].update({"input": ["not", "an", "object"]}),
            lambda m: m["cases"][0].update({"expected": "not an object"}),
            lambda m: m["cases"][0].pop("expected"),
            lambda m: m["cases"][0].update({"case_sha256": "reserved"}),
            lambda m: m["cases"][0].update({"input": {"bad": float("nan")}}),
            lambda m: m["cases"][2].update({"family": "alpha"}),
            move_search_to_held_out,
            move_held_out_to_search,
        ):
            with self.subTest(mutation=mutation):
                manifest = self.manifest()
                mutation(manifest)
                self.invalid(manifest)
        with self.assertRaises(freeze.Failure):
            freeze.freeze(self.manifest(), publish=1)  # type: ignore[arg-type]

    def test_dry_run_builds_separate_splits_and_verifies_packet(self) -> None:
        with mock.patch.object(freeze, "Client", side_effect=AssertionError("network used")):
            result = freeze.freeze(self.manifest())
        self.assertEqual(result["status"], "planned")
        self.assertFalse(result["published"])
        self.assertFalse(result["wrote"])
        self.assertEqual(result["version"], result["manifest_sha256"])
        self.assertEqual(result["packet"]["splits"], {"search": ["task-1", "task-2"], "held_out": ["task-3", "task-4"]})
        self.assertEqual(result["provenance"]["splits"], {"search": 2, "held_out": 2})
        self.assertEqual(result["provenance"]["families"], {"alpha": "search", "beta": "held_out", "gamma": "held_out"})
        self.assertIsNone(result["provenance"]["langfuse"])
        self.assertEqual(result["packet_sha256"], freeze.sha256(result["packet"]))
        self.assertEqual(freeze.verify_packet(result["packet"], result["packet_sha256"]), result["packet"])
        json.dumps(result)
        cases = {case["id"]: case for case in result["packet"]["cases"]}
        self.assertEqual(cases["task-1"]["source"], "trace-1")
        self.assertEqual(cases["task-3"]["note"], "sealed")
        for case in cases.values():
            stored = case["case_sha256"]
            raw = {key: value for key, value in case.items() if key != "case_sha256"}
            self.assertEqual(stored, freeze.sha256(raw))
        packet = copy.deepcopy(result["packet"])
        packet["cases"][0]["input"]["prompt"] = "tampered"
        with self.assertRaises(freeze.Failure):
            freeze.verify_packet(packet, result["packet_sha256"])
        with self.assertRaises(freeze.Failure):
            freeze.verify_packet(packet, freeze.sha256(packet))
        reordered = copy.deepcopy(result["packet"])
        reordered["splits"]["search"] = ["task-2", "task-1"]
        with self.assertRaises(freeze.Failure):
            freeze.verify_packet(reordered, freeze.sha256(reordered))

    def test_publish_creates_dataset_and_items(self) -> None:
        client = FakeClient()
        result = self.publish(self.manifest(), client)
        self.assertEqual(result["status"], "created")
        self.assertTrue(result["published"])
        self.assertTrue(result["wrote"])
        dataset = client.datasets[DATASET_NAME]
        metadata = dataset["metadata"]
        self.assertEqual(metadata["name"], DATASET_NAME)
        self.assertEqual(metadata["baseline"], "commit-abc123")
        self.assertEqual(metadata["version"], result["version"])
        self.assertEqual(metadata["manifest_sha256"], result["manifest_sha256"])
        self.assertEqual(metadata["packet_sha256"], result["packet_sha256"])
        self.assertTrue(metadata["immutable"])
        self.assertEqual(metadata["splits"], {"search": 2, "held_out": 2})
        writes = [call for call in client.calls if call["method"] == "POST"]
        dataset_writes = [call for call in writes if call["path"] == freeze.DATASETS]
        item_writes = [call for call in writes if call["path"] == freeze.ITEMS]
        self.assertEqual(len(dataset_writes), 1)
        self.assertEqual(len(item_writes), 4)
        first_post = next(index for index, call in enumerate(client.calls) if call["method"] == "POST")
        preflight = [
            urllib.parse.unquote(call["path"][len(freeze.ITEMS) + 1:])
            for call in client.calls[:first_post]
            if call["method"] == "GET" and call["path"].startswith(freeze.ITEMS + "/")
        ]
        self.assertEqual(set(preflight), {"task-1", "task-2", "task-3", "task-4"})
        cases = {case["id"]: case for case in self.manifest()["cases"]}
        for call in item_writes:
            body = call["body"]
            case = cases[body["id"]]
            self.assertEqual(body["datasetName"], DATASET_NAME)
            self.assertEqual(body["status"], "ACTIVE")
            self.assertEqual(body["input"], case["input"])
            self.assertEqual(body["expectedOutput"], case["expected"])
            self.assertEqual(body["metadata"]["split"], case["split"])
            self.assertEqual(body["metadata"]["family"], case["family"])
            self.assertEqual(body["metadata"]["baseline"], "commit-abc123")
            self.assertEqual(body["metadata"]["version"], result["version"])
            self.assertEqual(body["metadata"]["manifest_sha256"], result["manifest_sha256"])
            self.assertEqual(body["metadata"]["packet_sha256"], result["packet_sha256"])
            raw = {key: value for key, value in case.items() if key not in {"id", "family", "split", "input", "expected"}}
            if raw:
                self.assertEqual(body["metadata"]["extra"], raw)
            else:
                self.assertNotIn("extra", body["metadata"])
        langfuse = result["provenance"]["langfuse"]
        self.assertEqual(langfuse["base_url"], "https://langfuse.example")
        self.assertEqual(langfuse["project_id"], "project-1")
        self.assertEqual(langfuse["dataset_id"], dataset["id"])
        self.assertEqual(langfuse["dataset_name"], DATASET_NAME)
        self.assertEqual(langfuse["item_versions"], {key: client.items[key]["version"] for key in sorted(client.items)})
        self.assertEqual(freeze.verify_packet(result["packet"], result["packet_sha256"]), result["packet"])
        json.dumps(result)

    def test_publish_existing_identical_is_idempotent(self) -> None:
        client = FakeClient()
        first = self.publish(self.manifest(), client)
        before_dataset = copy.deepcopy(client.datasets[DATASET_NAME])
        before_items = copy.deepcopy(client.items)
        client.calls.clear()
        second = self.publish(self.manifest(), client)
        self.assertEqual(second["status"], "existing")
        self.assertTrue(second["published"])
        self.assertFalse(second["wrote"])
        self.assertEqual(second["version"], first["version"])
        self.assertEqual(second["packet_sha256"], first["packet_sha256"])
        self.assertEqual(second["provenance"]["langfuse"]["dataset_id"], first["provenance"]["langfuse"]["dataset_id"])
        self.assertEqual([call for call in client.calls if call["method"] == "POST"], [])
        self.assertEqual(client.datasets[DATASET_NAME], before_dataset)
        self.assertEqual(client.items, before_items)

    def test_fails_closed_on_changed_manifest_for_existing_dataset(self) -> None:
        client = FakeClient()
        self.publish(self.manifest(), client)
        client.calls.clear()
        changed = self.manifest()
        changed["baseline"] = "commit-other"
        changed["cases"][0]["input"]["prompt"] = "changed"
        with self.assertRaises(freeze.Failure):
            self.publish(changed, client)
        self.assertEqual([call for call in client.calls if call["method"] == "POST"], [])
        self.assertEqual(client.items["task-1"]["input"]["prompt"], "one")

    def test_fails_closed_on_tampered_existing_dataset_or_items(self) -> None:
        mutations = (
            lambda c: c.datasets[DATASET_NAME]["metadata"].update({"baseline": "other"}),
            lambda c: c.datasets[DATASET_NAME].update({"metadata": {}}),
            lambda c: c.items["task-1"]["input"].update({"prompt": "changed"}),
            lambda c: c.items["task-1"]["expectedOutput"].update({"answer": "9"}),
            lambda c: c.items["task-1"]["metadata"].update({"split": "held_out"}),
            lambda c: c.items["task-1"].update({"status": "ARCHIVED"}),
            lambda c: c.items.update({
                "task-extra": {
                    **copy.deepcopy(c.items["task-1"]),
                    "id": "task-extra",
                },
            }),
        )
        for mutation in mutations:
            with self.subTest(mutation=mutation):
                client = FakeClient()
                self.publish(self.manifest(), client)
                client.calls.clear()
                mutation(client)
                with self.assertRaises(freeze.Failure):
                    self.publish(self.manifest(), client)
                self.assertEqual([call for call in client.calls if call["method"] == "POST"], [])

    def test_fails_closed_when_item_id_is_used_by_another_dataset(self) -> None:
        client = FakeClient()
        client.items["task-1"] = {
            "id": "task-1",
            "datasetId": "other-dataset",
            "datasetName": "other/dataset",
            "status": "ACTIVE",
            "input": {},
            "expectedOutput": {},
            "metadata": {},
        }
        with self.assertRaises(freeze.Failure):
            self.publish(self.manifest(), client)
        self.assertEqual(client.datasets, {})
        self.assertEqual([call for call in client.calls if call["method"] == "POST"], [])

    def test_partial_write_completes_on_retry(self) -> None:
        client = FakeClient()
        client.fail_item_id = "task-2"
        with self.assertRaises(freeze.Failure) as error:
            self.publish(self.manifest(), client)
        self.assertIn("injected failure", str(error.exception))
        attempted = [
            call["body"]["id"]
            for call in client.calls
            if call["method"] == "POST" and call["path"] == freeze.ITEMS
        ]
        self.assertEqual(attempted, ["task-1", "task-2"])
        self.assertIn("task-1", client.items)
        self.assertNotIn("task-3", client.items)
        client.fail_item_id = None
        client.calls.clear()
        result = self.publish(self.manifest(), client)
        self.assertEqual(result["status"], "completed")
        self.assertTrue(result["published"])
        self.assertTrue(result["wrote"])
        self.assertEqual(set(client.items), {"task-1", "task-2", "task-3", "task-4"})
        self.assertEqual(
            [call for call in client.calls if call["method"] == "POST" and call["path"] == freeze.DATASETS],
            [],
        )
        self.assertEqual(
            [call["body"]["id"] for call in client.calls if call["method"] == "POST" and call["path"] == freeze.ITEMS],
            ["task-2", "task-3", "task-4"],
        )
        self.assertEqual(set(result["provenance"]["langfuse"]["item_versions"]), set(client.items))
        client.calls.clear()
        again = self.publish(self.manifest(), client)
        self.assertEqual(again["status"], "existing")
        self.assertFalse(again["wrote"])
        self.assertEqual([call for call in client.calls if call["method"] == "POST"], [])

    def test_partial_write_with_tampered_present_item_fails_closed(self) -> None:
        client = FakeClient()
        client.fail_item_id = "task-2"
        with self.assertRaises(freeze.Failure):
            self.publish(self.manifest(), client)
        client.fail_item_id = None
        client.items["task-1"]["input"]["prompt"] = "tampered"
        client.calls.clear()
        with self.assertRaises(freeze.Failure):
            self.publish(self.manifest(), client)
        self.assertEqual([call for call in client.calls if call["method"] == "POST"], [])
        self.assertNotIn("task-2", client.items)


if __name__ == "__main__":
    unittest.main()
