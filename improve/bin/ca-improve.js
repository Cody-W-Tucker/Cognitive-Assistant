#!/usr/bin/env node

import { runOutcome } from "../src/outcome.js";
import { runPipeline } from "../src/pipeline.js";
import { runSynthesizeResume } from "../src/resume.js";
import { startTui } from "../src/tui.js";

const USAGE = `usage:
  ca-improve run (--headless|--tui) --state-dir D --soul-path S [--experience-file E] [--posture-path P]
                 [--since 30d] [--idle-hours 12] [--analyzer model|mock] [--min-gap-evidence N] [--max-sessions N] [--harness X]...
  ca-improve synthesize --state-dir D --soul-path S [--min-gap-evidence N]
  ca-improve outcome --state-dir D [--since 70d] [--limit N] [--mature-days 3] [--dry-run] [--rescore] [--analyzer model|mock]`;

const VALUE_FLAGS = new Set([
  "state-dir", "soul-path", "experience-file", "posture-path", "since", "idle-hours", "analyzer",
  "min-gap-evidence", "max-sessions", "harness", "limit", "mature-days",
]);

function parseFlag(args, index, flags) {
  const arg = args[index];
  if (["--headless", "--tui", "--dry-run", "--rescore"].includes(arg)) {
    flags[arg.slice(2)] = true;
    return index;
  }
  if (!arg.startsWith("--")) throw new Error(`unexpected argument ${JSON.stringify(arg)}`);
  const name = arg.slice(2);
  if (!VALUE_FLAGS.has(name)) throw new Error(`unknown flag ${arg}`);
  const value = args[index + 1];
  if (value === undefined || value.startsWith("--")) throw new Error(`${arg} requires a value`);
  if (name === "harness") flags.harness.push(value);
  else flags[name] = value;
  return index + 1;
}

function parseFlags(args, command) {
  const flags = { harness: [] };
  for (let i = 0; i < args.length; i += 1) i = parseFlag(args, i, flags);
  for (const required of command === "outcome" ? ["state-dir"] : ["state-dir", "soul-path"]) {
    if (!flags[required]) throw new Error(`--${required} is required`);
  }
  return flags;
}

function validateMode(command, flags) {
  if (command === "run" && Boolean(flags.headless) === Boolean(flags.tui)) {
    throw new Error("pass exactly one of --headless (JSON only) or --tui (live stderr progress + JSON stdout)");
  }
}

async function runCommand(command, flags, tui) {
  const minGapEvidence = flags["min-gap-evidence"] ?? 2;
  const since = flags.since || "30d";
  const analyzer = flags.analyzer || "model";
  if (command === "run") {
    return runPipeline({
      stateDir: flags["state-dir"],
      soulPath: flags["soul-path"],
      posturePath: flags["posture-path"] || null,
      experiencePath: flags["experience-file"] || null,
      since,
      idleHours: flags["idle-hours"] ?? 12,
      maxSessions: flags["max-sessions"] ?? null,
      harnesses: flags.harness.length ? flags.harness : null,
      analyzer,
      minGapEvidence,
      progress: tui?.event,
    });
  }
  if (command === "outcome") {
    return runOutcome({
      stateDir: flags["state-dir"],
      since: flags.since || "all",
      limit: flags.limit ?? null,
      matureDays: flags["mature-days"] ?? 3,
      dryRun: !!flags["dry-run"],
      rescore: !!flags.rescore,
      analyzer,
    });
  }
  return runSynthesizeResume({ stateDir: flags["state-dir"], soulPath: flags["soul-path"], minGapEvidence });
}

async function main() {
  const [, , command, ...rest] = process.argv;
  if (!["run", "synthesize", "outcome"].includes(command)) {
    process.stderr.write(`ca-improve: unknown command "${command || ""}"\n${USAGE}\n`);
    return 2;
  }
  let flags;
  try {
    flags = parseFlags(rest, command);
    validateMode(command, flags);
  } catch (err) {
    process.stderr.write(`ca-improve ${command}: ${err.message}\n${USAGE}\n`);
    return 2;
  }
  const since = flags.since || "30d";
  const tui = flags.tui ? startTui({ since }) : null;
  try {
    const proposal = await runCommand(command, flags, tui);
    tui?.stop();
    const output = command === "outcome" ? { runId: proposal.runId, preview: proposal.preview, selected: proposal.selected, scored: proposal.scored, unscored: proposal.unscored } : proposal;
    process.stdout.write(`${JSON.stringify(output)}\n`);
    return 0;
  } catch (err) {
    tui?.stop();
    process.stderr.write(`ca-improve ${command}: ${err.message}\n`);
    return 1;
  }
}

process.exitCode = await main();
