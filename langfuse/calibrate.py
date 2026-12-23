"""Calibrate a binary or categorical detector against human ground-truth labels."""

from __future__ import annotations

import math
from typing import Any

KINDS = ("binary", "categorical")
BINARY_THRESHOLDS = ("min_examples", "min_precision", "min_recall", "min_specificity", "min_accuracy", "min_kappa")
CATEGORICAL_THRESHOLDS = ("min_examples", "min_accuracy", "min_macro_f1", "min_kappa")
TOLERANCE = 1e-12


def _ratio(numerator: int, denominator: int) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator


def _f1(precision: float | None, recall: float | None) -> float | None:
    if precision == 0.0 or recall == 0.0:
        return 0.0
    if precision is None or recall is None:
        return None
    return 2.0 * precision * recall / (precision + recall)


def _finite_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    return float(value)


def _non_empty_str(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def _parse_label(value: Any, kind: str, label: str, allowed: set[str] | None) -> bool | str:
    if kind == "binary":
        if type(value) is not bool:
            raise ValueError(f"{label} must be a boolean for binary calibration")
        return value
    parsed = _non_empty_str(value, label)
    if allowed is not None and parsed not in allowed:
        raise ValueError(f"{label} {parsed!r} is not in declared labels")
    return parsed


def _parse_labels(document: dict[str, Any], kind: str) -> list[str] | None:
    raw = document.get("labels")
    if raw is None:
        return None
    if kind != "categorical":
        raise ValueError("labels is only valid for categorical calibration")
    if not isinstance(raw, list) or len(raw) < 2:
        raise ValueError("labels must be a list of at least two unique strings")
    parsed = [_non_empty_str(item, "labels item") for item in raw]
    if len(set(parsed)) != len(parsed):
        raise ValueError("labels contains duplicates")
    return parsed


def _parse_thresholds(document: dict[str, Any], kind: str) -> dict[str, Any]:
    raw = document.get("thresholds")
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError("thresholds must be an object")
    allowed = BINARY_THRESHOLDS if kind == "binary" else CATEGORICAL_THRESHOLDS
    unknown = sorted(set(raw) - set(allowed))
    if unknown:
        raise ValueError(f"unsupported threshold(s) for {kind}: {', '.join(unknown)}")
    parsed: dict[str, Any] = {}
    for key, value in raw.items():
        if key == "min_examples":
            if type(value) is not int or value < 1:
                raise ValueError("thresholds.min_examples must be a positive integer")
            parsed[key] = value
            continue
        number = _finite_number(value, f"thresholds.{key}")
        low = -1.0 if key == "min_kappa" else 0.0
        if not low <= number <= 1.0:
            raise ValueError(f"thresholds.{key} must be between {low} and 1.0")
        parsed[key] = number
    return parsed


def _parse_population(document: dict[str, Any], kind: str) -> dict[str, Any] | None:
    raw = document.get("population")
    if raw is None:
        return None
    if kind != "binary":
        raise ValueError("population prevalence correction is only supported for binary calibration")
    if not isinstance(raw, dict):
        raise ValueError("population must be an object")
    rate = raw.get("predicted_positive_rate")
    count = raw.get("count")
    positives = raw.get("predicted_positives")
    if count is not None and (type(count) is not int or count < 1):
        raise ValueError("population.count must be a positive integer")
    if positives is not None and (type(positives) is not int or positives < 0 or (count is not None and positives > count)):
        raise ValueError("population.predicted_positives must be an integer between 0 and count")
    if rate is not None:
        parsed_rate = _finite_number(rate, "population.predicted_positive_rate")
        if not 0.0 <= parsed_rate <= 1.0:
            raise ValueError("population.predicted_positive_rate must be between 0 and 1")
        if positives is not None and count is not None and abs(parsed_rate - positives / count) > 0.5 / count + TOLERANCE:
            raise ValueError("population.predicted_positive_rate disagrees with predicted_positives/count")
    elif positives is not None and count is not None:
        parsed_rate = positives / count
    else:
        raise ValueError("population needs predicted_positive_rate or both predicted_positives and count")
    return {"predicted_positive_rate": parsed_rate, "count": count}


def _parse_cases(
    document: dict[str, Any], kind: str, declared_labels: list[str] | None
) -> tuple[list[dict[str, Any]], list[str]]:
    raw_cases = document.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise ValueError("cases must be a non-empty list")
    allowed = set(declared_labels) if declared_labels is not None else None
    seen: set[str] = set()
    resolved_cases: list[dict[str, Any]] = []
    unresolved_ids: list[str] = []
    for index, raw in enumerate(raw_cases, 1):
        if not isinstance(raw, dict):
            raise ValueError(f"case {index} must be an object")
        case_id = _non_empty_str(raw.get("id"), f"case {index}.id")
        if case_id in seen:
            raise ValueError(f"duplicate case id: {case_id}")
        seen.add(case_id)
        resolved = raw.get("resolved", True)
        if type(resolved) is not bool:
            raise ValueError(f"case {case_id}.resolved must be a boolean")
        stratum = "default" if raw.get("stratum") is None else _non_empty_str(raw.get("stratum"), f"case {case_id}.stratum")
        predicted = _parse_label(raw.get("predicted"), kind, f"case {case_id}.predicted", allowed)
        if not resolved:
            unresolved_ids.append(case_id)
            continue
        human = _parse_label(raw.get("human"), kind, f"case {case_id}.human", allowed)
        resolved_cases.append({"id": case_id, "stratum": stratum, "human": human, "predicted": predicted})
    return resolved_cases, unresolved_ids


def _cohen_kappa(matrix: list[list[int]], total: int) -> float | None:
    if total == 0:
        return None
    observed = sum(matrix[idx][idx] for idx in range(len(matrix))) / total
    expected = sum(
        (sum(matrix[idx]) * sum(matrix[row][idx] for row in range(len(matrix))))
        for idx in range(len(matrix))
    ) / (total * total)
    denom = 1.0 - expected
    if abs(denom) <= TOLERANCE:
        return None
    return (observed - expected) / denom


def _binary_metrics(cases: list[dict[str, Any]]) -> dict[str, Any]:
    tp = sum(1 for item in cases if item["human"] and item["predicted"])
    fp = sum(1 for item in cases if (not item["human"]) and item["predicted"])
    fn = sum(1 for item in cases if item["human"] and (not item["predicted"]))
    tn = sum(1 for item in cases if (not item["human"]) and (not item["predicted"]))
    total = tp + fp + fn + tn
    precision = _ratio(tp, tp + fp)
    recall = _ratio(tp, tp + fn)
    specificity = _ratio(tn, tn + fp)
    return {
        "counts": {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "tn": tn,
            "total": total,
            "actual_positive": tp + fn,
            "actual_negative": tn + fp,
            "predicted_positive": tp + fp,
            "predicted_negative": tn + fn,
        },
        "precision": precision,
        "recall": recall,
        "specificity": specificity,
        "f1": _f1(precision, recall),
        "accuracy": _ratio(tp + tn, total),
        "kappa": _cohen_kappa([[tp, fn], [fp, tn]], total),
        "prevalence": _ratio(tp + fn, total),
    }


def _categorical_metrics(cases: list[dict[str, Any]], labels: list[str]) -> dict[str, Any]:
    index_by_label = {name: idx for idx, name in enumerate(labels)}
    size = len(labels)
    grid = [[0] * size for _ in range(size)]
    for item in cases:
        grid[index_by_label[item["human"]]][index_by_label[item["predicted"]]] += 1
    total = len(cases)
    correct = sum(grid[idx][idx] for idx in range(size))
    per_class: dict[str, dict[str, Any]] = {}
    f1_values: list[float] = []
    for idx, name in enumerate(labels):
        tp = grid[idx][idx]
        row_sum = sum(grid[idx])
        col_sum = sum(grid[row][idx] for row in range(size))
        precision = _ratio(tp, col_sum)
        recall = _ratio(tp, row_sum)
        f1 = _f1(precision, recall)
        if row_sum > 0 and f1 is not None:
            f1_values.append(f1)
        per_class[name] = {
            "tp": tp,
            "fp": col_sum - tp,
            "fn": row_sum - tp,
            "support": row_sum,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }
    supported = sum(1 for info in per_class.values() if info["support"] > 0)
    macro_f1 = (sum(f1_values) / supported) if supported and len(f1_values) == supported else None
    matrix = {
        row_label: {col_label: grid[r][c] for c, col_label in enumerate(labels)}
        for r, row_label in enumerate(labels)
    }
    return {
        "labels": labels,
        "total": total,
        "accuracy": _ratio(correct, total),
        "macro_f1": macro_f1,
        "kappa": _cohen_kappa(grid, total),
        "per_class": per_class,
        "matrix": matrix,
    }


def _rogan_gladen(metrics: dict[str, Any], population: dict[str, Any]) -> dict[str, Any]:
    rate = population["predicted_positive_rate"]
    tpr = metrics["recall"]
    tnr = metrics["specificity"]
    if tpr is None or tnr is None:
        return {
            "predicted_positive_rate": rate,
            "count": population["count"],
            "raw_prevalence": None,
            "estimated_prevalence": None,
            "status": "unknown",
            "reason": "recall and specificity are both required for Rogan-Gladen correction",
        }
    j_index = tpr + tnr - 1.0
    if j_index <= TOLERANCE:
        return {
            "predicted_positive_rate": rate,
            "count": population["count"],
            "raw_prevalence": None,
            "estimated_prevalence": None,
            "status": "uninformative",
            "reason": f"Youden J ({j_index:.4f}) must be positive for Rogan-Gladen correction",
        }
    raw = (rate + tnr - 1.0) / j_index
    clamped = min(1.0, max(0.0, raw))
    return {
        "predicted_positive_rate": rate,
        "count": population["count"],
        "youden_j": j_index,
        "raw_prevalence": raw,
        "estimated_prevalence": clamped,
        "clamped": raw != clamped,
        "status": "ok",
    }


def _evaluate_gate(
    metrics: dict[str, Any], total: int, thresholds: dict[str, Any]
) -> tuple[str, list[str]]:
    metric_keys = set(thresholds) - {"min_examples"}
    if not metric_keys:
        return ("provisional", ["no calibration metric thresholds declared"])
    provisional_reasons: list[str] = []
    failure_reasons: list[str] = []
    min_examples = thresholds.get("min_examples")
    if min_examples is not None and total < min_examples:
        provisional_reasons.append(f"resolved examples {total} < min_examples {min_examples}")
    mapping = {
        "min_precision": "precision",
        "min_recall": "recall",
        "min_specificity": "specificity",
        "min_accuracy": "accuracy",
        "min_macro_f1": "macro_f1",
        "min_kappa": "kappa",
    }
    for key, metric_name in mapping.items():
        if key not in thresholds:
            continue
        actual = metrics.get(metric_name)
        target = thresholds[key]
        if actual is None:
            provisional_reasons.append(f"{metric_name} is unknown (zero denominator)")
        elif actual + TOLERANCE < target:
            failure_reasons.append(f"{metric_name} {actual:.4f} < {key} {target:.4f}")
    if failure_reasons:
        return ("failed", failure_reasons + provisional_reasons)
    if provisional_reasons:
        return ("provisional", provisional_reasons)
    return ("calibrated", [])


def evaluate(document: dict[str, Any]) -> dict[str, Any]:
    """Compute confusion matrices, agreement, stratum breakdowns, and calibration gate."""
    if not isinstance(document, dict):
        raise ValueError("document must be an object")
    name = _non_empty_str(document.get("name"), "name")
    kind = document.get("kind")
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {', '.join(KINDS)}")
    declared_labels = _parse_labels(document, kind)
    thresholds = _parse_thresholds(document, kind)
    population = _parse_population(document, kind)
    cases, unresolved_ids = _parse_cases(document, kind, declared_labels)

    if kind == "binary":
        overall = _binary_metrics(cases)
        total = overall["counts"]["total"]
    else:
        labels = declared_labels or sorted(
            {str(item["human"]) for item in cases} | {str(item["predicted"]) for item in cases}
        )
        overall = _categorical_metrics(cases, labels)
        total = overall["total"]

    strata_groups: dict[str, list[dict[str, Any]]] = {}
    for item in cases:
        strata_groups.setdefault(item["stratum"], []).append(item)
    by_stratum = {
        stratum: (_binary_metrics(group) if kind == "binary" else _categorical_metrics(group, overall["labels"]))
        for stratum, group in sorted(strata_groups.items())
    }

    status, reasons = _evaluate_gate(overall, total, thresholds)
    result: dict[str, Any] = {
        "schema": "cognitive-assistant.langfuse.calibrate/1",
        "name": name,
        "kind": kind,
        "status": status,
        "reasons": reasons,
        "thresholds": thresholds,
        "resolved_count": total,
        "unresolved_count": len(unresolved_ids),
        "unresolved_ids": unresolved_ids,
        "overall": overall,
        "by_stratum": by_stratum,
    }
    if population is not None:
        result["population"] = _rogan_gladen(overall, population)
    return result
