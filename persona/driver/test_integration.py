"""Exercise the shipped driver with scripted workers and the real Python commands."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PROFILES = ("existential", "operational")
ANSWER = "I would test one real task.\nI would keep the fallback.\nThe team decides whether to expand."
QUESTION = "What would you do before replacing an established workflow?"


class WorkflowTest(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory(prefix="ca-workflow-test-")
        self.addCleanup(workspace.cleanup)
        self.repo = Path(workspace.name) / "repo"
        self.home = Path(workspace.name) / "home"
        self.env = {**os.environ, "CA_REPO": str(self.repo), "CA_HOME": str(self.home), "PYTHONPATH": str(ROOT / "persona"), "PYTHONDONTWRITEBYTECODE": "1"}
        self.write(self.repo / "skills/by-hand/SKILL.md", "By hand.\n")
        self.seeds: dict[str, dict[str, Any]] = {}
        self.roots: dict[str, str] = {}
        self.source = ""
        self.exchanges = 0

    def command(self, args: list[str], payload: Any = None, *, check: bool = True) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(args, cwd=ROOT, env=self.env, text=True, capture_output=True,
                                input=json.dumps(payload) if payload is not None else "", timeout=30)
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def tool(self, *args: str, payload: Any = None) -> str:
        return self.command(["python3", "-m", "core", *args], payload).stdout.strip()

    def driver(self, kind: str = "plan", payload: Any = None) -> dict[str, Any]:
        return json.loads(self.command(["node", "persona/driver/cli.mjs", kind], payload).stdout)

    def write(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def seed(self, profile: str, author: str) -> None:
        categories = re.findall(r"^## (.+)$", self.tool("interview", "seeds", "--profile", profile), re.M)
        seed = {
            "profile": profile, "author": author, "model": "fixture", "summary": QUESTION,
            "translation": "Make a real, reversible trial.", "reason": "Discover the rule.",
            "categories": categories, "hypothetical": QUESTION, "grade": 0, "grade_reason": "pending compilation",
            "compass": {direction: {"status": "needs research", "findings": "", "evidence": []}
                        for direction in ("north", "west", "east", "south")},
        }
        self.seeds[profile] = seed
        self.roots[profile] = self.tool("situation", "add", payload=seed).split()[0]

    def discover(self, label: str, profile: str, author: str, prompt: str) -> None:
        if label.startswith("seed situations"):
            self.seed(profile, author)
        elif label.startswith("predict the person"):
            self.tool("prediction", "add", payload={"profile": profile, "situation": self.roots[profile], "prediction": ANSWER, "author": author})
        elif label.startswith("file interview entry"):
            self.assertIn(f"`{self.home}/{self.source.split(':')[0]}`", prompt)
            rows = self.tool("evidence", "add", payload=[
                {"profile": None, "claim": line, "quote": line, "source": self.source, "author": author}
                for line in ANSWER.splitlines()
            ])
            evidence = [line.split()[0] for line in rows.splitlines()]
            for name, seed in self.seeds.items():
                compass = {direction: {**item, "evidence": evidence} for direction, item in seed["compass"].items()}
                self.tool("situation", "add", payload={**seed, "supersedes": self.roots[name], "author": author, "compass": compass})
        elif label.startswith("compare"):
            for row in json.loads(self.tool("prediction", "list", "--json")):
                if row["check"] is None:
                    self.tool("prediction", "check", row["id"], "--source", self.source, "--verdict", "matched",
                              "--learning", "The answer confirmed the decision.", "--author", author)
        elif "viability" in label or "readiness" in label:
            self.tool("viability", "add", payload={"profile": profile, "author": author, "verdict": "viable",
                                                  "reason": "A settled fixture decision.", "gaps": [], "readiness": True})
        elif "compass" in label or "compile" in label:
            evidence = [row["id"] for row in json.loads(self.tool("evidence", "list", "--json"))]
            seed = self.seeds[profile]
            situations = json.loads(self.tool("situation", "list", "--profile", profile, "--json"))
            target = next(row["id"] for row in situations if row["root"] == self.roots[profile])
            row = {**seed, "supersedes": target, "author": author, "grade": 2, "grade_reason": "Supported fixture decision.",
                   "compass": {direction: {"status": "found", "findings": "Fixture evidence supports the decision.", "evidence": evidence}
                               for direction in seed["compass"]}}
            self.tool("situation", "add", payload=row)
        else:
            self.fail(label)

    def compile(self, label: str, profile: str, prompt: str) -> None:
        alignment = self.home / "workspaces/alignment/artifacts"
        if label == "draft candidate profiles":
            target = Path(re.search(r"`([^`]+/candidate-workflow-[1-3]\.md)`", prompt)[1])
            self.assertFalse(target.exists())
            self.write(target, "# Fixture candidate\n\nTrial the task.\n\n<!-- ca-candidate-complete -->\n")
        elif label == "synthesize human profile":
            self.write(self.home / f"workspaces/{profile}/artifacts/human_profile.md", "# Fixture profile\n\nTrial the task.\n")
        elif label in {"create SOUL", "create interaction posture"}:
            name = "SOUL.md" if label == "create SOUL" else "INTERACTION_POSTURE.md"
            self.write(alignment / name, "# Fixture\n\nTrial a real task with a fallback.\n")
        elif label in {"create profile skills", "create operational tool skills"}:
            group = profile if label == "create profile skills" else "tools"
            for name in ("memory", "tasks") if group == "tools" else (f"{group}-trial",):
                self.write(self.home / f"workspaces/skills/{group}/{name}/SKILL.md",
                           f"---\nname: {name}\ndescription: Use when a fixture decision needs a real trial.\n---\n\n# Fixture\n\n" + "Trial the task with a fallback.\n" * 20)
        elif label == "fill and build alignment specification":
            cues = self.home / "cues.json"
            self.tool("alignment-spec", "skeleton", "--output", str(cues))
            data = json.loads(cues.read_text())
            for item in data["items"]:
                item.update(check="Check the claim.", satisfied=["Evidence supports it."], failed=["No evidence."], fix="Narrow the claim.")
            self.write(cues, json.dumps(data))
            self.tool("alignment-spec", "build", "--cues", str(cues))
        else:
            self.fail(label)

    def validate(self, label: str, profile: str, author: str) -> None:
        rows = json.loads(self.tool("blind", "show", "--profile", profile, "--json"))["cases"]
        if label == "write held-out hypotheticals":
            for i in range(5):
                self.tool("blind", "case", payload={"profile": profile, "author": author,
                          "categories": self.seeds[profile]["categories"][:1], "hypothetical": f"What would you do in {profile} case {i}?"})
        elif label.endswith("predictions") and label != "judge blind predictions":
            phase, arm, _ = label.split()
            for row in rows:
                if row["origin"] == phase and arm not in row["predictions"]:
                    self.tool("blind", "predict", payload={"case": row["id"], "arm": arm, "author": author,
                              "prediction": ANSWER if arm == "soul" else "Replace everything at once."})
        elif label == "judge blind predictions":
            for row in rows:
                if row["judgment"] or not row["answer"] or len(row["predictions"]) != 2:
                    continue
                soul_first = int(hashlib.sha256(row["id"].encode()).hexdigest(), 16) % 2 == 0
                self.tool("blind", "judge", payload={"case": row["id"], "author": author, "reason": "Fixture decision comparison.",
                          "first": "matched" if soul_first else "missed", "second": "missed" if soul_first else "matched"})
        else:
            self.fail(label)

    def run_workers(self, event: dict[str, Any]) -> None:
        for task in event["tasks"]:
            label, profile = task["label"], task["profile"]
            prompt = self.tool("card", task["id"])
            match = re.search(r"^Author: (\S+)$", prompt, re.M)
            if task["role"] == "compile":
                self.compile(label, profile, prompt)
            elif task["role"] == "blind":
                self.validate(label, profile, match[1])
            else:
                self.discover(label, profile, match[1], prompt)

    def test_fresh_workflow_reaches_validated_artifact(self) -> None:
        event = self.driver()
        self.assertEqual(event["kind"], "dispatch")
        self.assertEqual(len(event["tasks"]), 2)
        waiting = self.driver()
        self.assertEqual(waiting["kind"], "wait")
        self.assertCountEqual(waiting["running"], [task["id"] for task in event["tasks"]])
        retry = self.driver("retry", {"id": event["tasks"][0]["id"]})
        self.assertEqual([task["id"] for task in retry["tasks"]], [event["tasks"][0]["id"]])
        for _ in range(60):
            kind = event["kind"]
            if kind == "dispatch":
                self.run_workers(event)
                event = self.driver()
            elif kind == "compose":
                event = self.driver("propose", {"title": "Fixture trial", "question": QUESTION, "roots": list(self.roots.values())})
            elif kind == "ask":
                self.exchanges += 1
                self.assertEqual(self.driver(), event)
                payload = {"offer": event["offer"], "answers": {row["id"]: ANSWER for row in event["questions"]}}
                discovery = event["phase"] == "interview"
                if discovery:
                    payload["reading"] = "Look for reversibility and ownership."
                event = self.driver("reply", payload)
                if discovery:
                    note = self.home / "workspaces/interview/data/persona-interview-notes.md"
                    lines = note.read_text().splitlines()
                    start = max(index for index, line in enumerate(lines, 1) if line.startswith("## "))
                    self.source = f"workspaces/interview/data/persona-interview-notes.md:{start}-{len(lines)}"
                    before = note.read_bytes()
                    self.driver("reply", payload)
                    self.assertEqual(note.read_bytes(), before)
            elif kind == "complete":
                self.assertEqual(self.exchanges * 2 + 1, event["messages"])
                self.assertLessEqual(event["messages"], 15)
                self.assertEqual(json.loads(self.tool("doctor", "--json"))["current_stage"], "complete")
                self.assertEqual(Path(event["soul"]), (self.repo / "SOUL.md").resolve())
                published = {str(path.relative_to(self.repo)) for path in self.repo.rglob("*") if path.is_file()}
                self.assertEqual(published, {"SOUL.md", *(f"skills/{name}/SKILL.md" for name in
                                 ("by-hand", "existential-trial", "memory", "operational-trial", "tasks"))})
                self.write(self.repo / "SOUL.md", "Edited by hand.\n")
                self.write(self.home / "workspaces/alignment/artifacts/SOUL.md", "Rebuilt.\n")
                refused = self.command(["python3", "-c", "from core.publish import publish; publish()"], check=False)
                self.assertIn("edited outside the build", refused.stderr)
                self.assertEqual((self.repo / "SOUL.md").read_text(), "Edited by hand.\n")
                return
            else:
                self.fail(event)
        self.fail("the workflow did not reach an endpoint")

    def test_corrupt_ledger_blocks_and_does_not_publish(self) -> None:
        self.write(self.home / "ledger/evidence.jsonl", "{malformed\n")
        event = self.driver()
        self.assertEqual(event["kind"], "blocked")
        self.assertEqual(event["health"]["corrupt_lines"]["evidence"], 1)
        self.assertEqual(self.driver(), event)
        self.assertNotIn("soul", event)


if __name__ == "__main__":
    unittest.main()
