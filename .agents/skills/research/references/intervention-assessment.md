# Assess an intervention

Decide before looking whether the question is adoption, change or removal and
what would change the decision. Judge the agreed outcomes, not only the metric
that moved. Report benefits and harms by task type.

For keeping or changing, weigh the effect against uncertainty and cost. A small
gain with an interval spanning harm is not evidence for adoption. If evidence is
incomplete, keep the capability while a bounded study runs.

For removal, ask whether the simpler system is noninferior: the upper bound of
the harm interval stays within a margin agreed in advance. Failure to find a
benefit is not noninferiority. A removal test needs enough cases to bound the
difference and must include tasks most likely to depend on the capability. If
harm beyond the margin cannot be ruled out, keep it and say what would settle
the question. Record the decision, conditions and review trigger.

## Route recurring failures

Graduate recurring trace failures to the tightest enforcement tier instead of
piling prose into `AGENTS.md`. Create a blocking rule only once the failure
recurs: the same deterministic failure seen at least twice, in separate
sessions or tasks, and a check against near-miss legitimate calls found none
the pattern would block. A single occurrence stays prose or a note until it
recurs:

- Deterministic terminal or tool-call mistakes (forbidden commands, wrong flags,
  editing outside a worktree): `ratchet` `PreToolUse` rule (`.ratchet/checks.yaml`
  or global `~/.config/ratchet/`).
- Deterministic code-structure mistakes: `ast-grep` rule (`checks/rules`).
- Judgment or behavior patterns: `prompts` or `AGENTS.md`, validated via
  `experiment` or `hillclimb`.
