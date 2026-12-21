"""Decide a paired search promotion and one held-out confirmation from scored JSON.

The record is independently scored data for a frozen replay split. Candidate
edits are assumed to come from search failure traces only; this module never
uses held-out scores when choosing the winner. Held-out scores are sealed: only
"base" and the search winner may be scored on `held_out`. Any other arm there,
including "base-repeat", is rejected.

Input:
    {
        "splits": {
            "search": ["task-a", "task-b"],
            "held_out": ["task-c", "task-d"]
        },
        "gates": ["gate-name", ...],
        "budget": {"max_iterations": 4, "max_spend": 10.0},
        "candidates": [{"id": "edit-1", "cost": 2.5}, ...],
        "runs": [
            {
                "split": "search",
                "arm": "base",
                "task": "task-a",
                "score": 0.7,
                "gates": {"gate-name": true}
            }, ...
        ]
    }

Splits must be disjoint, frozen task lists. Arms are "base", "base-repeat", and
candidate ids. Multiple runs for one arm and task are retries and are averaged
before pairing. A declared hard gate passes only when every run for that arm
has it explicitly true; a missing gate status fails it. Search candidates are
considered in order within the iteration and spend caps. A candidate is
promoted only from a paired-complete search comparison, after passing every
hard gate, with mean per-task gain over base strictly above the baseline
noise floor; gains equal within floating-point tolerance do not promote or
break a tie. The winner is the eligible candidate with the largest gain (the
earlier candidate breaks ties).

When search promotes a winner but no held-out scores are supplied, the
decision is "awaiting_confirmation" and held-out is not checked. Held-out
confirmation applies the same gate, pairing, and noise-floor test once to the
winner and yields "confirmed" or "discarded". A confirmed result still requires
human release.
"""

from __future__ import annotations

import math
from typing import Any

BASE = "base"
BASE_REPEAT = "base-repeat"
SEARCH = "search"
HELD_OUT = "held_out"
SPLITS = (SEARCH, HELD_OUT)
TOLERANCE = 1e-12


def _number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number")
    return float(value)


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value


def _tasks(value: Any, label: str) -> list[str]:
    if not isinstance(value, list) or not value:
        raise ValueError(f"{label} must be a non-empty list of task ids")
    tasks = [_text(task, f"{label} task") for task in value]
    if len(set(tasks)) != len(tasks):
        raise ValueError(f"{label} contains duplicate task ids")
    return tasks


def _validate_splits(record: dict[str, Any]) -> dict[str, list[str]]:
    splits = record.get("splits")
    if not isinstance(splits, dict) or set(splits) != set(SPLITS):
        raise ValueError("splits must contain exactly search and held_out")
    parsed = {name: _tasks(splits[name], f"splits.{name}") for name in SPLITS}
    if set(parsed[SEARCH]) & set(parsed[HELD_OUT]):
        raise ValueError("search and held_out splits must be disjoint")
    return parsed


def _validate_gates(record: dict[str, Any]) -> list[str]:
    gates = record.get("gates")
    if not isinstance(gates, list):
        raise ValueError("gates must be a list of hard gate names")
    parsed = [_text(gate, "gate") for gate in gates]
    if len(set(parsed)) != len(parsed):
        raise ValueError("gates contains duplicate gate names")
    return parsed


def _validate_budget(record: dict[str, Any]) -> tuple[int, float]:
    budget = record.get("budget")
    if not isinstance(budget, dict):
        raise ValueError("budget must set max_iterations and max_spend")
    max_iterations = budget.get("max_iterations")
    if type(max_iterations) is not int or max_iterations < 0:
        raise ValueError("budget.max_iterations must be a non-negative integer")
    max_spend = _number(budget.get("max_spend"), "budget.max_spend")
    if max_spend < 0:
        raise ValueError("budget.max_spend must be non-negative")
    return max_iterations, max_spend


def _validate_candidates(record: dict[str, Any]) -> list[dict[str, Any]]:
    candidates = record.get("candidates")
    if not isinstance(candidates, list):
        raise ValueError("candidates must be a list")
    parsed = []
    seen: set[str] = set()
    for index, candidate in enumerate(candidates):
        if not isinstance(candidate, dict):
            raise ValueError(f"candidates[{index}] must be an object")
        identifier = _text(candidate.get("id"), f"candidates[{index}].id")
        if identifier in (BASE, BASE_REPEAT):
            raise ValueError(f"candidate id {identifier!r} is reserved")
        if identifier in seen:
            raise ValueError(f"duplicate candidate id {identifier!r}")
        seen.add(identifier)
        cost = _number(candidate.get("cost"), f"candidates[{index}].cost")
        if cost < 0:
            raise ValueError(f"candidates[{index}].cost must be non-negative")
        parsed.append({"id": identifier, "cost": cost})
    return parsed


def _validate_run(
    run: Any,
    index: int,
    splits: dict[str, list[str]],
    allowed_arms: set[str],
) -> tuple[str, str, str, float, dict[str, bool]]:
    if not isinstance(run, dict):
        raise ValueError(f"runs[{index}] must be an object")
    split = run.get("split")
    if split not in SPLITS:
        raise ValueError(f"runs[{index}].split must be search or held_out")
    arm = _text(run.get("arm"), f"runs[{index}].arm")
    if arm not in allowed_arms:
        raise ValueError(f"runs[{index}].arm {arm!r} is not base, base-repeat, or a candidate")
    task = _text(run.get("task"), f"runs[{index}].task")
    if task not in splits[split]:
        raise ValueError(f"runs[{index}].task {task!r} is not in the {split} split")
    score = _number(run.get("score"), f"runs[{index}].score")
    statuses = run.get("gates")
    if statuses is None:
        statuses = {}
    if not isinstance(statuses, dict) or any(
        not isinstance(name, str) or not isinstance(passed, bool) for name, passed in statuses.items()
    ):
        raise ValueError(f"runs[{index}].gates must map gate names to booleans")
    return split, arm, task, score, statuses


def _validate(record: Any) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ValueError("record must be an object")
    splits = _validate_splits(record)
    gates = _validate_gates(record)
    max_iterations, max_spend = _validate_budget(record)
    candidates = _validate_candidates(record)
    runs = record.get("runs")
    if not isinstance(runs, list):
        raise ValueError("runs must be a list")
    allowed_arms = {BASE, BASE_REPEAT, *(candidate["id"] for candidate in candidates)}
    scores: dict[tuple[str, str, str], list[float]] = {}
    gate_failures: dict[tuple[str, str], set[str]] = {}
    arm_present: set[tuple[str, str]] = set()
    for index, run in enumerate(runs):
        split, arm, task, score, statuses = _validate_run(run, index, splits, allowed_arms)
        scores.setdefault((split, arm, task), []).append(score)
        arm_present.add((split, arm))
        failed = gate_failures.setdefault((split, arm), set())
        for gate in gates:
            if statuses.get(gate) is not True:
                failed.add(gate)
    return {
        "splits": splits,
        "gates": gates,
        "max_iterations": max_iterations,
        "max_spend": max_spend,
        "candidates": candidates,
        "scores": scores,
        "gate_failures": gate_failures,
        "arm_present": arm_present,
    }


def _task_means(
    scores: dict[tuple[str, str, str], list[float]], split: str, arm: str, tasks: list[str]
) -> dict[str, float]:
    means: dict[str, float] = {}
    for task in tasks:
        values = scores.get((split, arm, task))
        if values:
            means[task] = math.fsum(values) / len(values)
    return means


def _pair(
    scores: dict[tuple[str, str, str], list[float]],
    split: str,
    tasks: list[str],
    base: str,
    other: str,
) -> dict[str, Any]:
    base_means = _task_means(scores, split, base, tasks)
    other_means = _task_means(scores, split, other, tasks)
    paired = [task for task in tasks if task in base_means and task in other_means]
    differences = {task: other_means[task] - base_means[task] for task in paired}
    mean_gain = math.fsum(differences.values()) / len(differences) if differences else None
    return {
        "paired": len(paired),
        "excluded": len(tasks) - len(paired),
        "paired_complete": len(paired) == len(tasks),
        "mean_paired_gain": mean_gain,
        "differences": differences,
    }


def _gate_result(data: dict[str, Any], split: str, arm: str) -> tuple[bool | None, list[str]]:
    if (split, arm) not in data["arm_present"]:
        return None, []
    failed = data["gate_failures"].get((split, arm), set())
    return not failed, [gate for gate in data["gates"] if gate in failed]


def _describe(value: float | None) -> str:
    return "none" if value is None else f"{value:.6g}"


def _exceeds(value: float | None, bound: float | None) -> bool:
    if value is None or bound is None:
        return False
    return value > bound and not math.isclose(value, bound, rel_tol=TOLERANCE, abs_tol=TOLERANCE)


def _candidate_result(identifier: str, cost: float, tasks: int) -> dict[str, Any]:
    return {
        "id": identifier,
        "cost": cost,
        "evaluated": False,
        "gates_passed": None,
        "failed_gates": [],
        "paired": 0,
        "excluded": tasks,
        "paired_complete": False,
        "mean_paired_gain": None,
        "eligible": False,
        "promoted": False,
        "reasons": [],
    }


def _held_out_result(winner: str | None, tasks: int) -> dict[str, Any]:
    return {
        "winner": winner,
        "checked": False,
        "gates_passed": None,
        "failed_gates": [],
        "paired": 0,
        "excluded": tasks,
        "paired_complete": False,
        "mean_paired_gain": None,
        "confirmed": False,
        "reasons": [],
    }


def _apply_comparison(
    result: dict[str, Any],
    comparison: dict[str, Any],
    gates_passed: bool | None,
    failed_gates: list[str],
) -> None:
    result.update({
        "gates_passed": gates_passed,
        "failed_gates": failed_gates,
        "paired": comparison["paired"],
        "excluded": comparison["excluded"],
        "paired_complete": comparison["paired_complete"],
        "mean_paired_gain": comparison["mean_paired_gain"],
    })


def _baseline(data: dict[str, Any]) -> tuple[dict[str, Any], float | None, list[str]]:
    tasks = data["splits"][SEARCH]
    pair = _pair(data["scores"], SEARCH, tasks, BASE, BASE_REPEAT)
    if pair["paired_complete"]:
        floor = math.fsum(abs(value) for value in pair["differences"].values()) / pair["paired"]
        reasons = [f"search noise floor {_describe(floor)} from {pair['paired']} paired base/base-repeat tasks"]
    else:
        floor = None
        reasons = [
            "base/base-repeat is not paired-complete on search: "
            f"{pair['paired']} of {len(tasks)} tasks paired, "
            f"{pair['excluded']} excluded for a missing arm; noise floor not established"
        ]
    result = {
        "paired": pair["paired"],
        "excluded": pair["excluded"],
        "paired_complete": pair["paired_complete"],
        "mean_absolute_paired_difference": floor,
        "reasons": reasons,
    }
    return result, floor, reasons


def _candidate(data: dict[str, Any], identifier: str, cost: float, floor: float | None) -> dict[str, Any]:
    tasks = data["splits"][SEARCH]
    gates_passed, failed_gates = _gate_result(data, SEARCH, identifier)
    comparison = _pair(data["scores"], SEARCH, tasks, BASE, identifier)
    gain = comparison["mean_paired_gain"]
    result = _candidate_result(identifier, cost, len(tasks))
    _apply_comparison(result, comparison, gates_passed, failed_gates)
    result["evaluated"] = True
    if gates_passed is False:
        result["reasons"].append(f"failed hard gates on search: {', '.join(failed_gates)}")
    if not comparison["paired_complete"]:
        result["reasons"].append(
            f"not paired-complete on search: {comparison['paired']} of {len(tasks)} tasks paired, "
            f"{comparison['excluded']} excluded for a missing arm"
        )
    elif not _exceeds(gain, floor):
        result["reasons"].append(
            f"mean paired gain {_describe(gain)} does not exceed search noise floor {_describe(floor)}"
        )
    result["eligible"] = gates_passed is True and comparison["paired_complete"] and _exceeds(gain, floor)
    return result


def _search(
    data: dict[str, Any], floor: float | None
) -> tuple[list[dict[str, Any]], str | None, int, float, str | None]:
    tasks = len(data["splits"][SEARCH])
    results: list[dict[str, Any]] = []
    iterations = 0
    spend = 0.0
    stop: str | None = None
    for candidate in data["candidates"]:
        identifier, cost = candidate["id"], candidate["cost"]
        if stop is None:
            if floor is None:
                stop = "search stopped: noise floor not established"
            elif iterations >= data["max_iterations"]:
                stop = "search stopped: iteration budget exhausted"
            elif _exceeds(spend + cost, data["max_spend"]):
                stop = "search stopped: spend budget exhausted"
        if stop is not None:
            result = _candidate_result(identifier, cost, tasks)
            result["reasons"].append(stop)
            results.append(result)
            continue
        iterations += 1
        spend += cost
        results.append(_candidate(data, identifier, cost, floor))

    winner: str | None = None
    best_gain: float | None = None
    for result in results:
        gain = result["mean_paired_gain"]
        if result["eligible"] and (best_gain is None or _exceeds(gain, best_gain)):
            winner = result["id"]
            best_gain = gain
    if winner is not None:
        for result in results:
            if result["id"] == winner:
                result["promoted"] = True
                result["reasons"].append(
                    f"promoted on search: mean paired gain {_describe(result['mean_paired_gain'])} "
                    f"exceeds noise floor {_describe(floor)}"
                )
            elif result["eligible"]:
                result["reasons"].append(
                    f"eligible on search but not chosen; winner {winner} has the larger paired gain"
                )
    return results, stop, iterations, spend, winner


def _reject_sealed_held_out(data: dict[str, Any], winner: str | None) -> None:
    allowed = {BASE, winner} if winner is not None else {BASE}
    sealed = sorted(
        arm for split, arm in data["arm_present"] if split == HELD_OUT and arm not in allowed
    )
    if sealed:
        raise ValueError(
            "held_out scores are sealed: only base and the search winner may appear there "
            f"(found {', '.join(sealed)})"
        )


def _held_out(
    data: dict[str, Any], winner: str | None, floor: float | None
) -> tuple[dict[str, Any], str, list[str]]:
    tasks = data["splits"][HELD_OUT]
    result = _held_out_result(winner, len(tasks))
    if floor is None:
        result["reasons"] = ["held-out not checked: search noise floor was not established"]
        return result, "stopped", []
    if winner is None:
        result["reasons"] = ["held-out not checked: no candidate was promoted on search"]
        return result, "stopped", ["no candidate met every hard gate and beat the search noise floor within budget"]
    if not any(split == HELD_OUT for split, _ in data["arm_present"]):
        result["reasons"] = ["held-out not checked: no held-out scores supplied"]
        return result, "awaiting_confirmation", [f"promoted {winner} on search; awaiting held-out confirmation"]

    result["checked"] = True
    gates_passed, failed_gates = _gate_result(data, HELD_OUT, winner)
    comparison = _pair(data["scores"], HELD_OUT, tasks, BASE, winner)
    _apply_comparison(result, comparison, gates_passed, failed_gates)
    gain = comparison["mean_paired_gain"]
    reasons = result["reasons"]
    if gates_passed is False:
        reasons.append(f"winner {winner} failed hard gates on held_out: {', '.join(failed_gates)}")
    if not comparison["paired_complete"]:
        reasons.append(
            f"winner {winner} vs base is not paired-complete on held_out: "
            f"{comparison['paired']} of {len(tasks)} tasks paired, "
            f"{comparison['excluded']} excluded for a missing arm"
        )
    elif not _exceeds(gain, floor):
        reasons.append(
            f"held-out mean paired gain {_describe(gain)} does not exceed the search noise floor {_describe(floor)}"
        )
    confirmed = gates_passed is True and comparison["paired_complete"] and _exceeds(gain, floor)
    if confirmed:
        reasons.append(
            f"winner {winner} passed hard gates and exceeded the noise floor on held_out; release requires human review"
        )
        result["confirmed"] = True
        return result, "confirmed", [f"confirmed {winner} on held_out; release requires human review"]
    return result, "discarded", [f"discarded {winner}: {reason}" for reason in reasons]


def evaluate(record: dict[str, Any]) -> dict[str, Any]:
    """Return the search promotion and held-out confirmation decision."""
    data = _validate(record)
    baseline, floor, baseline_reasons = _baseline(data)
    candidates, stop, iterations, spend, winner = _search(data, floor)
    _reject_sealed_held_out(data, winner)
    held_out, decision, reasons = _held_out(data, winner, floor)
    if floor is None:
        reasons = list(baseline_reasons)
    return {
        "decision": decision,
        "promoted": winner,
        "confirmed": decision == "confirmed",
        "release": "human_review" if decision == "confirmed" else None,
        "noise_floor": floor,
        "budget": {
            "max_iterations": data["max_iterations"],
            "max_spend": data["max_spend"],
            "iterations_used": iterations,
            "spend_used": spend,
            "exhausted": stop is not None,
        },
        "reasons": reasons,
        "search": {
            "noise_floor": floor,
            "baseline": baseline,
            "candidates": candidates,
        },
        "held_out": held_out,
    }
