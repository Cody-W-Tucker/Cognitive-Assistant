"""Join independently observed needs to demonstrated capabilities, without scoring demand."""

from itertools import combinations


def _index(rows: list, field: str) -> dict[str, tuple[set[str], set[str]]]:
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError("supply up to 100 records per inventory")
    index = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("expected inventory object")
        key = row.get("id")
        if not isinstance(key, str) or not key.strip() or key in index:
            raise ValueError("supply distinct nonempty inventory IDs")
        for name in (field, "evidence"):
            values = row.get(name)
            if not isinstance(values, list) or not 1 <= len(values) <= 64 or not all(
                isinstance(x, str) and x.strip() for x in values
            ):
                raise ValueError(f"{key}: supply 1-64 nonempty strings in {name}")
        index[key] = set(row[field]), set(row["evidence"])
    return index


def match(document: dict) -> dict:
    needs = _index(document["needs"], "requires")
    capabilities = _index(document["capabilities"], "provides")
    results = []
    for name, (required, sources) in needs.items():
        # Do not let a need serve as its own evidence of supply.
        parts = {key: tags & required for key, (tags, refs) in capabilities.items()
                 if tags & required and sources.isdisjoint(refs)}
        singles = sorted(key for key, tags in parts.items() if tags == required)
        partial = sorted(set(parts) - set(singles))
        pairs = [pair for pair in combinations(partial, 2) if parts[pair[0]] | parts[pair[1]] == required]
        results.append({
            "need": name, "single": singles, "pairs": pairs[:20], "pairs_omitted": max(0, len(pairs) - 20),
            "unsupported": sorted(required.difference(*parts.values())),
        })
    return {"matches": results, "status": "hypotheses only; verify compatibility and recipient response"}
