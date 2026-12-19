---
name: research
description: Investigate how agents work. Use to discover recurring friction, test a claim about agent behavior, decide whether to keep, change or remove a capability such as memory, delegation, a skill, a prompt or a model, or iteratively optimize a prompt or skill over many candidates on a replay dataset.
---

# Research

Name the decision the evidence would change, the affected tasks and the
outcome the person cares about. Start at the question asked. Read the linked
methods as you reach them.

- **Explore:** "Where am I doing work the agent could have done?"
  [Select evidence](references/evidence-selection.md) and
  [discover patterns](references/discovery.md). Return candidates and
  counterexamples. Do not change the system during discovery.
- **Investigate:** "Does the agent use decisions it retrieves?"
  [Test the claim](references/hypothesis-testing.md) on
  [selected evidence](references/evidence-selection.md).
  Before counting a behavior, [define a detector](references/detector-design.md)
  and [validate it independently](references/evaluator-validation.md).
- **Compare:** "Would we do as well without retrieval?"
  [Design a comparison](references/experimental-design.md) using validated
  measures and [assess the intervention](references/intervention-assessment.md).
  For multi-candidate iterative search over prompt or skill edits on a replayable
  Langfuse dataset, follow
  [iterative search](references/experimental-design.md#iterative-search-on-a-replay-dataset).
  For a noticed habit, a single-change replay test or a live before/after change,
  use the `experiment` skill directly. Follow its agreement, recording and
  delayed judgment rules.
- **Graduate:** When trace analysis surfaces a recurring failure, route it to
  the tightest enforcement tier instead of piling prose into `AGENTS.md` (see
  [assess the intervention](references/intervention-assessment.md)): `ratchet`
  `PreToolUse` rules for deterministic terminal or tool-call mistakes,
  `ast-grep` rules (`checks/rules`) for deterministic code-structure mistakes,
  and `prompts` or `AGENTS.md` (validated via `experiment`) for
  judgment or behavior patterns.

Use the `langfuse` skill for trace access, datasets, annotation, scores and
replays. Keep evidence there. Cite IDs instead of copying private transcripts
into files. If access or a needed signal is missing, name the gap and how to
resolve it. Distinguish a proposed study from one you ran.

Finish each route with a [research review](references/research-review.md).
