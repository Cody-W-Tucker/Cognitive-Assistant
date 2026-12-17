import csv
import sys
from statistics import median


def score(rows):
    tasks = {}
    seen = set()
    for row in rows:
        task, run, arm = (row[key].strip() for key in ("task", "run", "arm"))
        if not task or not run or run in seen or arm not in ("A", "B", "C"):
            raise ValueError(f"Invalid task, duplicate run or unknown arm: {row}")
        seen.add(run)
        probes, judge = int(row["probes"]), int(row["judge"])
        if not (0 <= probes <= 8 and 0 <= judge <= 2):
            raise ValueError(f"Expected probes 0–8 and judge 0–2: {row}")
        tasks.setdefault(task, {"A": [], "B": [], "C": []})[arm].append(probes + judge)
    if len(tasks) not in (1, 2):
        raise ValueError("Expected one or two tasks")
    for task, arms in tasks.items():
        if any(len(values) != 3 for values in arms.values()):
            raise ValueError(f"{task}: expected three runs per arm")
    for task, arms in tasks.items():
        medians = {arm: median(values) for arm, values in arms.items()}
        winner = "C"
        for arm in ("B", "A"):
            if medians[arm] >= medians[winner] + 2:
                winner = arm
        print(task, arms, "medians", medians, "retain", winner)


if __name__ == "__main__":
    score(csv.DictReader(sys.stdin))
