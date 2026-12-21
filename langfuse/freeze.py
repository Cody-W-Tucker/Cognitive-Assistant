"""Freeze a replay manifest into an immutable, versioned Langfuse dataset."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

TIMEOUT = 30
PAGE = 100
SCHEMA = 1
SPLITS = ("search", "held_out")
DATASETS = "/api/public/v2/datasets"
ITEMS = "/api/public/dataset-items"
TOP_LEVEL = {"name", "baseline", "cases"}


class Failure(Exception):
    pass


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def sha256(value: Any) -> str:
    try:
        encoded = canonical(value).encode("utf-8")
    except (TypeError, ValueError) as error:
        raise Failure(f"value is not finite JSON data: {error}") from error
    return hashlib.sha256(encoded).hexdigest()


def copy_json(value: Any, label: str) -> Any:
    try:
        return json.loads(canonical(value))
    except (TypeError, ValueError) as error:
        raise Failure(f"{label} must be finite JSON data: {error}") from error


def segment(value: str) -> str:
    return urllib.parse.quote(value, safe="")


def manifest_fields(manifest: Any) -> tuple[str, str, list[Any]]:
    if not isinstance(manifest, dict):
        raise Failure("manifest must be an object")
    keys = set(manifest)
    if keys != TOP_LEVEL:
        parts = []
        if missing := sorted(TOP_LEVEL - keys):
            parts.append(f"missing {', '.join(missing)}")
        if extra := sorted(keys - TOP_LEVEL):
            parts.append(f"unexpected {', '.join(extra)}")
        raise Failure("manifest: " + "; ".join(parts))
    name, baseline, raw_cases = manifest["name"], manifest["baseline"], manifest["cases"]
    if not isinstance(name, str) or not name.strip():
        raise Failure("manifest name must be a non-empty string")
    if not isinstance(baseline, str) or not baseline.strip():
        raise Failure("manifest baseline must be a non-empty string")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise Failure("manifest cases must be a non-empty list")
    return name, baseline, raw_cases


def validate_case(case: dict[str, Any], index: int) -> tuple[str, str, str]:
    identifier = case.get("id")
    if not isinstance(identifier, str) or not identifier.strip():
        raise Failure(f"case {index}: id must be a non-empty string")
    if len(identifier) > 255:
        raise Failure(f"case {identifier!r}: id exceeds Langfuse's 255-character limit")
    family = case.get("family")
    if not isinstance(family, str) or not family.strip():
        raise Failure(f"case {identifier}: family must be a non-empty string")
    split = case.get("split")
    if split not in SPLITS:
        raise Failure(f"case {identifier}: split must be one of {', '.join(SPLITS)}")
    for field in ("input", "expected"):
        if field not in case:
            raise Failure(f"case {identifier}: missing {field}")
        if not isinstance(case[field], dict):
            raise Failure(f"case {identifier}: {field} must be an object")
    if "case_sha256" in case:
        raise Failure(f"case {identifier}: case_sha256 is reserved")
    return identifier, family, split


def prepare(manifest: Any) -> dict[str, Any]:
    name, baseline, raw_cases = manifest_fields(manifest)
    seen: set[str] = set()
    families: dict[str, str] = {}
    splits: dict[str, list[str]] = {split: [] for split in SPLITS}
    cases: list[dict[str, Any]] = []
    for index, raw in enumerate(raw_cases):
        if not isinstance(raw, dict):
            raise Failure(f"case {index} must be an object")
        case = copy_json(raw, f"case {index}")
        identifier, family, split = validate_case(case, index)
        if identifier in seen:
            raise Failure(f"duplicate case id: {identifier}")
        seen.add(identifier)
        if family in families and families[family] != split:
            raise Failure(f"family {family!r} appears in both search and held_out")
        families[family] = split
        splits[split].append(identifier)
        cases.append({"case": case, "case_sha256": sha256(case)})
    for split in SPLITS:
        if not splits[split]:
            raise Failure(f"{split} split is empty")

    normalized = {"name": name, "baseline": baseline, "cases": [item["case"] for item in cases]}
    return {
        "name": name,
        "baseline": baseline,
        "cases": cases,
        "manifest": normalized,
        "manifest_sha256": sha256(normalized),
        "splits": splits,
        "families": {family: families[family] for family in sorted(families)},
    }


def build_packet(prepared: dict[str, Any]) -> dict[str, Any]:
    manifest_sha256 = prepared["manifest_sha256"]
    return {
        "schema": SCHEMA,
        "name": prepared["name"],
        "baseline": prepared["baseline"],
        "version": manifest_sha256,
        "manifest_sha256": manifest_sha256,
        "splits": {split: list(prepared["splits"][split]) for split in SPLITS},
        "cases": [{**item["case"], "case_sha256": item["case_sha256"]} for item in prepared["cases"]],
    }


def dataset_metadata(prepared: dict[str, Any], packet_sha256: str) -> dict[str, Any]:
    manifest_sha256 = prepared["manifest_sha256"]
    return {
        "schema": SCHEMA,
        "name": prepared["name"],
        "baseline": prepared["baseline"],
        "version": manifest_sha256,
        "manifest_sha256": manifest_sha256,
        "packet_sha256": packet_sha256,
        "immutable": True,
        "splits": {split: len(prepared["splits"][split]) for split in SPLITS},
        "families": dict(prepared["families"]),
    }


def item_metadata(prepared: dict[str, Any], item: dict[str, Any], packet_sha256: str) -> dict[str, Any]:
    case = item["case"]
    reserved = {"id", "family", "split", "input", "expected"}
    extra = {key: value for key, value in case.items() if key not in reserved}
    manifest_sha256 = prepared["manifest_sha256"]
    metadata: dict[str, Any] = {
        "schema": SCHEMA,
        "split": case["split"],
        "family": case["family"],
        "baseline": prepared["baseline"],
        "version": manifest_sha256,
        "manifest_sha256": manifest_sha256,
        "packet_sha256": packet_sha256,
        "case_sha256": item["case_sha256"],
    }
    if extra:
        metadata["extra"] = extra
    return metadata


def metadata_by_id(prepared: dict[str, Any], packet_sha256: str) -> dict[str, dict[str, Any]]:
    return {
        item["case"]["id"]: item_metadata(prepared, item, packet_sha256)
        for item in prepared["cases"]
    }


def packet_cases(raw_cases: Any) -> list[dict[str, Any]]:
    if not isinstance(raw_cases, list) or not raw_cases:
        raise Failure("replay packet cases must be a non-empty list")
    cases = []
    for raw in raw_cases:
        if not isinstance(raw, dict):
            raise Failure("replay packet case must be an object")
        stored = raw.get("case_sha256")
        if not isinstance(stored, str):
            raise Failure("replay packet case is missing case_sha256")
        case = {key: value for key, value in raw.items() if key != "case_sha256"}
        if sha256(case) != stored:
            raise Failure(f"replay packet case {case.get('id')!r} integrity check failed")
        cases.append(case)
    return cases


def verify_packet(packet: Any, packet_sha256: Any) -> dict[str, Any]:
    if not isinstance(packet, dict):
        raise Failure("replay packet must be an object")
    if not isinstance(packet_sha256, str) or not packet_sha256:
        raise Failure("packet_sha256 must be a non-empty string")
    if sha256(packet) != packet_sha256:
        raise Failure("replay packet integrity check failed: hash mismatch")
    expected_keys = {"schema", "name", "baseline", "version", "manifest_sha256", "splits", "cases"}
    if set(packet) != expected_keys:
        raise Failure("replay packet has unexpected fields")
    if packet.get("schema") != SCHEMA:
        raise Failure(f"replay packet schema must be {SCHEMA}")
    cases = packet_cases(packet.get("cases"))
    prepared = prepare({"name": packet.get("name"), "baseline": packet.get("baseline"), "cases": cases})
    if prepared["manifest_sha256"] != packet.get("manifest_sha256"):
        raise Failure("replay packet manifest hash does not match its cases")
    if packet.get("version") != prepared["manifest_sha256"]:
        raise Failure("replay packet version does not match its manifest hash")
    if packet.get("splits") != prepared["splits"]:
        raise Failure("replay packet splits do not match its cases")
    return packet


class Client:
    def __init__(self) -> None:
        names = ("LANGFUSE_BASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")
        missing = [name for name in names if not os.environ.get(name)]
        if missing:
            raise Failure(f"set {', '.join(missing)}")
        base, public, secret = (os.environ[name] for name in names)
        self.base = base.rstrip("/")
        self.authorization = "Basic " + base64.b64encode(f"{public}:{secret}".encode()).decode()

    def request(
        self,
        method: str,
        path: str,
        query: dict[str, str] | None = None,
        body: dict[str, Any] | None = None,
        missing_ok: bool = False,
    ) -> Any:
        url = self.base + path
        if query:
            url += "?" + urllib.parse.urlencode(query)
        request = urllib.request.Request(url, method=method)
        request.add_header("Authorization", self.authorization)
        if body is not None:
            request.data = json.dumps(body, allow_nan=False).encode("utf-8")
            request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code == 404 and missing_ok:
                return None
            raise Failure(f"{method} {path}: HTTP {error.code}") from error
        except json.JSONDecodeError as error:
            raise Failure(f"{method} {path}: response is not JSON") from error
        except OSError as error:
            raise Failure(f"{method} {path}: {error}") from error


def list_items(client: Client, name: str) -> list[dict[str, Any]]:
    page = 1
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    while True:
        body = client.request(
            "GET", ITEMS, {"datasetName": name, "page": str(page), "limit": str(PAGE)}
        )
        if not isinstance(body, dict) or not isinstance(body.get("data"), list):
            raise Failure(f"GET {ITEMS}: response has no data list")
        data = body["data"]
        for row in data:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                raise Failure(f"GET {ITEMS}: response contains an invalid item")
            if row["id"] in seen:
                raise Failure(f"GET {ITEMS}: duplicate item {row['id']!r}")
            seen.add(row["id"])
            rows.append(row)
        meta = body.get("meta")
        total = meta.get("totalPages") if isinstance(meta, dict) else None
        if type(total) is int:
            if page >= total:
                break
        elif not data or len(data) < PAGE:
            break
        page += 1
        if page > 10000:
            raise Failure(f"GET {ITEMS}: too many pages")
    return rows


def verify_dataset(existing: Any, prepared: dict[str, Any], expected: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(existing, dict) or not isinstance(existing.get("id"), str) or not existing["id"]:
        raise Failure(f"GET {DATASETS}: unexpected dataset response for {prepared['name']!r}")
    if existing.get("name") != prepared["name"]:
        raise Failure(f"GET {DATASETS}: unexpected dataset name {existing.get('name')!r}")
    if existing.get("metadata") != expected:
        raise Failure(
            f"dataset {prepared['name']!r} already exists with different frozen provenance; refusing to modify it"
        )
    return existing


def verify_item(
    remote: Any,
    item: dict[str, Any],
    dataset_id: str,
    metadata: dict[str, Any],
    name: str,
) -> dict[str, Any]:
    case = item["case"]
    identifier = case["id"]
    if not isinstance(remote, dict):
        raise Failure(f"dataset item {identifier!r}: unexpected response")
    problems = []
    if remote.get("id") != identifier:
        problems.append("id")
    if remote.get("datasetId") != dataset_id:
        problems.append("datasetId")
    if remote.get("datasetName") != name:
        problems.append("datasetName")
    if remote.get("status") != "ACTIVE":
        problems.append("status")
    if remote.get("input") != case["input"]:
        problems.append("input")
    if remote.get("expectedOutput") != case["expected"]:
        problems.append("expectedOutput")
    if remote.get("metadata") != metadata:
        problems.append("metadata")
    if problems:
        raise Failure(f"dataset item {identifier!r} differs in {', '.join(problems)}; refusing to modify frozen data")
    return remote


def check_item_ids(client: Client, items: list[dict[str, Any]]) -> None:
    for item in items:
        identifier = item["case"]["id"]
        found = client.request("GET", f"{ITEMS}/{segment(identifier)}", missing_ok=True)
        if found is not None:
            owner = found.get("datasetName") if isinstance(found, dict) else "another dataset"
            raise Failure(f"dataset item id {identifier!r} already exists in {owner!r}; refusing to reuse it")


def create_dataset(client: Client, prepared: dict[str, Any], metadata: dict[str, Any]) -> dict[str, Any]:
    body = {
        "name": prepared["name"],
        "description": f"Immutable frozen replay dataset {prepared['name']} ({prepared['manifest_sha256'][:12]})",
        "metadata": metadata,
    }
    created = client.request("POST", DATASETS, body=body)
    if not isinstance(created, dict) or not isinstance(created.get("id"), str) or not created["id"]:
        raise Failure(f"POST {DATASETS}: response has no dataset id")
    if created.get("name") != prepared["name"]:
        raise Failure(f"POST {DATASETS}: response has unexpected dataset name")
    if created.get("metadata") != metadata:
        raise Failure(f"POST {DATASETS}: dataset metadata was not stored as sent")
    return created


def create_items(
    client: Client,
    prepared: dict[str, Any],
    dataset: dict[str, Any],
    metadata: dict[str, dict[str, Any]],
    items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows = []
    for item in items:
        case = item["case"]
        identifier = case["id"]
        body = {
            "datasetName": prepared["name"],
            "id": identifier,
            "input": case["input"],
            "expectedOutput": case["expected"],
            "metadata": metadata[identifier],
            "status": "ACTIVE",
        }
        created = client.request("POST", ITEMS, body=body)
        rows.append(verify_item(created, item, dataset["id"], metadata[identifier], prepared["name"]))
    return rows


def verify_existing_items(
    rows: list[dict[str, Any]],
    prepared: dict[str, Any],
    dataset: dict[str, Any],
    metadata: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    by_id = {row["id"]: row for row in rows}
    expected_ids = {item["case"]["id"] for item in prepared["cases"]}
    extra = sorted(set(by_id) - expected_ids)
    if extra:
        raise Failure(
            f"dataset {prepared['name']!r} items differ from the frozen manifest (extra {', '.join(extra)}); "
            "refusing to modify it"
        )
    for item in prepared["cases"]:
        identifier = item["case"]["id"]
        if identifier in by_id:
            verify_item(by_id[identifier], item, dataset["id"], metadata[identifier], prepared["name"])
    return [item for item in prepared["cases"] if item["case"]["id"] not in by_id]


def langfuse_provenance(client: Client, dataset: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    versions = {row["id"]: row.get("version") for row in rows}
    return {
        "base_url": client.base,
        "project_id": dataset.get("projectId"),
        "dataset_id": dataset.get("id"),
        "dataset_name": dataset.get("name"),
        "dataset_created_at": dataset.get("createdAt"),
        "item_versions": {identifier: versions[identifier] for identifier in sorted(versions)},
    }


def freeze(manifest: dict[str, Any], publish: bool = False) -> dict[str, Any]:
    if type(publish) is not bool:
        raise Failure("publish must be a boolean")
    prepared = prepare(manifest)
    packet = build_packet(prepared)
    packet_sha256 = sha256(packet)
    meta = metadata_by_id(prepared, packet_sha256)
    status = "planned"
    langfuse = None
    if publish:
        client = Client()
        expected_dataset = dataset_metadata(prepared, packet_sha256)
        existing = client.request("GET", f"{DATASETS}/{segment(prepared['name'])}", missing_ok=True)
        if existing is not None:
            dataset = verify_dataset(existing, prepared, expected_dataset)
            rows = list_items(client, prepared["name"])
            missing = verify_existing_items(rows, prepared, dataset, meta)
            if missing:
                check_item_ids(client, missing)
                create_items(client, prepared, dataset, meta, missing)
                rows = list_items(client, prepared["name"])
                if verify_existing_items(rows, prepared, dataset, meta):
                    raise Failure(f"dataset {prepared['name']!r} is still incomplete after completing it")
                status = "completed"
            else:
                status = "existing"
            langfuse = langfuse_provenance(client, dataset, rows)
        else:
            check_item_ids(client, prepared["cases"])
            dataset = create_dataset(client, prepared, expected_dataset)
            rows = create_items(client, prepared, dataset, meta, prepared["cases"])
            status = "created"
            langfuse = langfuse_provenance(client, dataset, rows)
    provenance = {
        "schema": SCHEMA,
        "name": prepared["name"],
        "baseline": prepared["baseline"],
        "version": prepared["manifest_sha256"],
        "manifest_sha256": prepared["manifest_sha256"],
        "packet_sha256": packet_sha256,
        "splits": {split: len(prepared["splits"][split]) for split in SPLITS},
        "families": dict(prepared["families"]),
        "langfuse": langfuse,
    }
    return {
        "schema": SCHEMA,
        "status": status,
        "published": publish,
        "wrote": status in {"created", "completed"},
        "version": prepared["manifest_sha256"],
        "manifest_sha256": prepared["manifest_sha256"],
        "packet_sha256": packet_sha256,
        "provenance": provenance,
        "packet": packet,
    }
