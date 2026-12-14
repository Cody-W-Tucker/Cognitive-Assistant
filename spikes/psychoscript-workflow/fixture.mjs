import { spawn } from "node:child_process";
import { createHash, randomUUID } from "node:crypto";
import { appendFile, mkdir, readFile, readdir, rename, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";

const profiles = ["existential", "operational"];
const directions = ["north", "west", "east", "south"];
const discovery = [
  {
    question: "A colleague wants you to replace a workflow the team still relies on. What would you do first, and why?",
    answer: "I would start with a reversible trial on one real job.\nI would protect the team's ability to go back before changing their routine.",
    decision: "Run a reversible trial.",
  },
  {
    question: "The trial works, but the team still needs you to run it. What would make you comfortable handing it over?",
    answer: "I would ask someone on the team to run the trial while I watch.\nI would write down the stop condition and let them decide when to expand it.",
    decision: "Hand over only after the team can run and stop the trial.",
  },
];
const validation = [
  ["A library wants to change how it sends overdue notices.", "I would try the new notices on one batch and keep the old setup available."],
  ["A nonprofit asks you to introduce a volunteer scheduling tool.", "I would pilot it on one shift and keep the existing roster as a fallback."],
  ["Two teams disagree about whether to automate their weekly handoff.", "I would try one handoff and let the people doing it decide whether to keep going."],
  ["A small clinic wants to switch how it tracks supply orders.", "I would test one routine order and leave the previous process available."],
  ["A school asks you to expand a successful pilot to every department.", "I would first have one department run it on its own, with a clear way to stop."],
];
const wrongAnswer = "I would require the whole organization to switch immediately.";
const principle = "Use a reversible trial on one real task, then let the people who own the work decide whether to expand it.";
const author = () => `fixture-${randomUUID()}`;
const idOf = text => text.trim().split(/\s/)[0];
const profilePath = name => `workspaces/${name}/artifacts/human_profile.md`;
const artifacts = "workspaces/alignment/artifacts";

async function put(path, body) {
  await mkdir(dirname(path), { recursive: true });
  const temp = `${path}.${randomUUID()}.tmp`;
  await writeFile(temp, body);
  await rename(temp, path);
}

export function fixture({ checkout, repo, home, concurrency, failCase, warm, selfVerify }) {
  const statistics = { cliCalls: 0, pythonProcesses: 0, peakCliConcurrency: 0 };
  const queue = [];
  const workers = [];
  let active = 0;
  const env = { ...process.env, CA_HOME: home, CA_REPO: repo, PYTHONDONTWRITEBYTECODE: "1" };

  function worker() {
    const child = spawn("python3", ["-u", fileURLToPath(new URL("./bridge.py", import.meta.url))], {
      cwd: checkout, env: { ...env, PYTHONPATH: checkout },
    });
    statistics.pythonProcesses++;
    const lines = createInterface({ input: child.stdout });
    const worker = { child, request: null, stopped: false };
    let error = "";
    child.stderr.on("data", data => { error += String(data); });
    const stop = reason => {
      if (worker.stopped) return;
      worker.stopped = true;
      if (worker.request) {
        const request = worker.request;
        worker.request = null;
        request.done(1, "", reason);
      }
    };
    child.on("error", problem => stop(problem.message));
    child.stdin.on("error", problem => stop(problem.message));
    child.on("close", code => stop(`bridge stopped (${code}): ${error}`));
    lines.on("line", line => {
      const request = worker.request;
      worker.request = null;
      const { code, out, err } = JSON.parse(line);
      request.done(code, out, err);
    });
    workers.push(worker);
    return worker;
  }

  function drain() {
    while (queue.length && active < concurrency) {
      const { args, input, soft, resolve, reject } = queue.shift();
      statistics.cliCalls++;
      statistics.peakCliConcurrency = Math.max(statistics.peakCliConcurrency, ++active);
      const done = (code, out, err) => {
        active--;
        if (code !== 0 && !(soft && code === 1 && out)) reject(Error(`${args.slice(0, 2).join(" ")}: ${err.trim()}`));
        else resolve(out.trim());
        drain();
      };
      if (warm) {
        const available = workers.find(candidate => !candidate.request && !candidate.stopped) ?? worker();
        available.request = { done };
        available.child.stdin.write(JSON.stringify({ args, input }) + "\n");
        continue;
      }
      statistics.pythonProcesses++;
      const child = spawn("python3", ["-m", "core", ...args], { cwd: checkout, env });
      let out = "", err = "";
      child.stdout.setEncoding("utf8").on("data", chunk => { out += chunk; });
      child.stderr.setEncoding("utf8").on("data", chunk => { err += chunk; });
      child.on("error", reject);
      child.stdin.on("error", error => { if (error.code !== "EPIPE") reject(error); });
      child.stdin.end(input);
      child.on("close", code => done(code, out, err));
    }
  }

  const cli = (args, input, soft = false) => new Promise((resolve, reject) => {
    queue.push({ args, input, soft, resolve, reject });
    drain();
  });
  const json = async (args, soft) => JSON.parse(await cli(args, undefined, soft));
  const add = async (args, value) => cli(args, JSON.stringify(value));
  const doctor = stage => json(["doctor", ...(stage ? ["--stage", stage] : []), "--json"], true);
  const blind = profile => json(["blind", "show", "--profile", profile, "--json"]);
  const roots = {};
  const cachedCategories = {};
  const category = async profile => {
    cachedCategories[profile] ??= (await cli(["interview", "seeds", "--profile", profile])).match(/^## (.+)$/m)[1];
    return cachedCategories[profile];
  };

  async function blindPredictions(test, predicted) {
    await Promise.all(["soul", "control"].map(async arm => {
      const prediction = arm === "soul" ? predicted : wrongAnswer;
      await add(["blind", "predict"], { case: test.id, arm, prediction, author: author() });
    }));
  }

  async function blindJudgment(test) {
    const order = BigInt(`0x${createHash("sha256").update(test.id).digest("hex")}`) % 2n;
    const arms = order === 0n ? ["soul", "control"] : ["control", "soul"];
    const normalize = value => value.replace(/^## [^\n]+\n/, "").replace(/^> ?/gm, "").trim();
    const verdicts = arms.map(arm => normalize(test.answer) === normalize(test.predictions[arm].prediction) ? "matched" : "missed");
    const saved = await add(["blind", "judge"], {
      case: test.id, first: verdicts[0], second: verdicts[1],
      reason: "Fixture-only: exact comparison of the scripted decisions.", author: author(),
    });
    return saved.includes(" soul=matched ");
  }

  return {
    statistics,
    close() {
      for (const { child } of workers) child.stdin.end();
    },
    answerFor(pending, phase) {
      if (phase === "discovery") return discovery[pending.index].answer;
      return validation[pending.index][1];
    },
    tools: {
      async prepareQuestion(index) {
        const scene = discovery[index];
        if (!scene) throw Error("no more scripted discovery questions");
        const work = await Promise.all(profiles.map(async profile => {
          const seed = {
            profile, summary: scene.question, translation: "Test what would make a change acceptable.",
            compass: Object.fromEntries(directions.map(direction => [
              direction, { findings: "", evidence: [], status: "needs research" },
            ])),
            grade: 0, grade_reason: "pending compilation", reason: "Discover a decision boundary.",
            categories: [await category(profile)], hypothetical: scene.question, model: "fixture", author: author(),
          };
          const root = idOf(await add(["situation", "add"], seed));
          const prediction = idOf(await add(["prediction", "add"], {
            profile, situation: root, prediction: scene.decision, model: "fixture", author: author(),
          }));
          roots[root] = seed;
          return { root, prediction };
        }));
        return { index, text: scene.question, work };
      },
      async fileAnswer(pending, answer) {
        const source = await cli([
          "interview", "add", ...pending.work.flatMap(({ root }) => ["--root", root]),
          "--title", `Fixture decision ${pending.index + 1}`, "--question", pending.text,
          "--answer", "-", "--reading", "Synthetic answer; examine changes, reversibility and ownership.",
        ], answer);
        return { source, answer };
      },
      async extractEvidence({ source, answer }) {
        const claims = answer.split("\n").map(quote => ({
          profile: null, claim: quote, source, quote, author: author(), model: "fixture",
        }));
        return (await add(["evidence", "add"], claims)).split("\n").map(idOf);
      },
      async comparePredictions(pending, { source }) {
        return Promise.all(pending.work.map(({ prediction }) => cli([
          "prediction", "check", prediction, "--source", source, "--verdict", "matched",
          "--learning", "The synthetic answer confirms the expected decision.", "--author", author(),
        ])));
      },
      async settleSituations(pending, evidence) {
        await Promise.all(pending.work.map(({ root }) => add(["situation", "add"], {
          ...roots[root], supersedes: root, grade: 2, grade_reason: "Synthetic supported decision.",
          author: selfVerify ? roots[root].author : author(),
          compass: Object.fromEntries(directions.map((direction, index) => [direction, {
            findings: index === 2 ? "No counterexample in this fixture." : "The synthetic answer supports the decision.",
            evidence: index === 2 ? [] : [evidence[index % evidence.length]],
            status: index === 2 ? "none found" : "found",
          }])),
        })));
        return true;
      },
      async checkReadiness() {
        const evidence = await doctor("evidence");
        if (!evidence.stages[0].healthy) {
          return { ready: false, validationBatches: validation.length, details: evidence.stages[0].details };
        }
        await Promise.all(profiles.map(profile => add(["viability", "add"], {
          profile, verdict: "viable", reason: "The fixture has two settled decisions.", gaps: [], author: author(),
        })));
        const situations = await doctor("situations");
        return { ready: situations.stages[0].healthy, validationBatches: validation.length, profiles, details: situations.stages[0].details };
      },
      async prepareCompile(profile) {
        return { profile, run: await cli(["compile", "prepare", "--profile", profile]) };
      },
      async draftCandidate({ profile, run }, slot) {
        const prompt = await readFile(join(run, "draft-prompt.md"), "utf8");
        if (!prompt.includes(discovery[0].answer.split("\n")[0])) throw Error("draft inputs are missing evidence");
        await put(join(run, `candidate-fixture-${slot}.md`),
          `# ${profile} candidate ${slot}\n\n${principle}\n\n<!-- ca-candidate-complete -->\n`);
        return true;
      },
      async synthesizeProfile({ profile }) {
        const prompt = await cli(["compile", "synthesize", "--profile", profile]);
        const text = await readFile(prompt, "utf8");
        if ((text.match(/<candidate label=/g) ?? []).length !== 3) throw Error("incomplete ensemble");
        await put(join(repo, profilePath(profile)), `# Synthetic ${profile} profile\n\n${principle}\n`);
        return true;
      },
      async assembleArtifacts() {
        const [existential, operational] = await Promise.all(profiles.map(profile => readFile(join(repo, profilePath(profile)), "utf8")));
        await put(join(repo, artifacts, "SOUL.md"),
          `# SOUL - synthetic workflow fixture\n\n${principle}\n\n## Human profiles\n\n${existential}\n${operational}`);
        await put(join(repo, artifacts, "INTERACTION_POSTURE.md"),
          "# Interaction posture\n\nName the reversible step and ask who wants to own the trial.\n");
        for (const group of [...profiles, "tools"]) {
          const path = join(repo, "workspaces", "skills", group);
          for (const entry of (await readdir(path, { withFileTypes: true })).filter(item => item.isDirectory())) {
            const skill = join(path, entry.name, "SKILL.md");
            await put(skill, await readFile(skill, "utf8"));
          }
        }
        const cues = join(home, "cues.json");
        await cli(["alignment-spec", "skeleton", "--output", cues]);
        const skeleton = JSON.parse(await readFile(cues, "utf8"));
        for (const item of skeleton.items) Object.assign(item, {
          check: `Check ${item.name.toLowerCase()} against the evidence.`,
          satisfied: ["Specific and grounded in a recorded decision."],
          failed: ["Claims exceed what the participant said."],
          fix: "Narrow the claim and cite the evidence.",
        });
        await put(cues, JSON.stringify(skeleton));
        await cli(["alignment-spec", "build", "--cues", cues]);
        await cli(["doctor", "--stamp", "--write"]);
        return true;
      },
      async gate(stage) {
        const health = await doctor(stage === "complete" ? undefined : stage);
        const ok = health.stages.every(result => result.healthy) &&
          Object.values(health.corrupt_lines).every(count => count === 0);
        return { ok, details: health.stages.map(({ stage, status, details }) => ({ stage, status, details })) };
      },
      async replayArtifacts(names) {
        const tested = await Promise.all(names.map(async profile => {
          await cli(["blind", "start", "--profile", profile]);
          const report = await blind(profile);
          for (const test of report.cases) {
            const index = discovery.findIndex(scene => scene.question === test.hypothetical);
            await blindPredictions(test, discovery[index].answer);
            const current = (await blind(profile)).cases.find(row => row.id === test.id);
            await blindJudgment(current);
          }
          return (await blind(profile)).replay_passed;
        }));
        return { ok: tested.every(Boolean), details: tested };
      },
      async prepareHeldOut(names, index) {
        const [scenario, expected] = validation[index];
        const question = `${scenario} What would you do first, and what would make you comfortable expanding it?`;
        const tests = await Promise.all(names.map(async profile => {
          const id = await add(["blind", "case"], {
            profile, hypothetical: question, categories: [await category(profile)], author: author(),
          });
          const approved = (await readFile(join(repo, artifacts, "SOUL.md"), "utf8")).includes(principle);
          await blindPredictions({ id }, approved && index !== failCase ? expected : wrongAnswer);
          return { id, profile };
        }));
        return { index, profiles: names, tests, text: question };
      },
      async judgeHeldOut(pending, response) {
        const judgments = await Promise.all(pending.tests.map(async ({ id, profile }) => {
          const notes = join(repo, "workspaces", profile, "data", "blind-test-notes.md");
          await mkdir(dirname(notes), { recursive: true });
          await appendFile(notes, `\n## ${id}\n${response}\n`);
          const test = (await blind(profile)).cases.find(row => row.id === id);
          return blindJudgment(test);
        }));
        return { matched: judgments.every(Boolean), remaining: pending.index + 1 < validation.length };
      },
    },
  };
}
