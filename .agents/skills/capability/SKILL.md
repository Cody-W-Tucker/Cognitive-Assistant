---
name: capability
description: Use when looking for a new ability that is one intervention away from working, or asking what adjacent capability existing demonstrated parts could unlock.
---

# Capability

Find an adjacent ability one intervention away: components that already work
in traces, where one concrete connection, translation or missing step keeps a
new end-to-end outcome from existing. Follow the shared research protocol in
[research](../research/SKILL.md) and use the `langfuse` skill for empirical
exploration by default. Do not propose a capability assembled from aspiration
or unproven parts.

## Find the adjacent capability

1. **Name the outcome and baseline.** State the new end-to-end outcome and
   what people do instead today. Define the affected tasks and how the new
   outcome would be verified against the current manual or partial workaround.
2. **Sample and contrast.** Run
   `ca-research discover --window 30d --sample 30 --seed 42 --application capability [--clue TEXT] > packet.json`.
   Read full traces for components that demonstrably worked, near misses,
   manual recovery and the current workaround. Use
   `ca-research contrast --candidate SESSION_ID < packet.json` to test whether
   a candidate really needs one intervention rather than several.
3. **Establish one intervention away.** Name each demonstrated component and
   cite the trace that proves it works. State what exists today and the single
   missing connection or step. If several independent pieces are still
   missing, it is not one intervention away: return the gaps and the closest
   supported outcome instead.
4. **Deliver numbered interventions.** Rank the strongest first and number
   each distinct option so the person can reply "do 1 2 7". Each option must
   be executable on its own without requiring another option, with a named
   actor and concrete next action.
5. **Validate and review.** Write options as JSON and check them with
   `ca-research validate --application capability`; use keys `action`,
   `unlock`, `evidence`, `verification`, `uncertainty`, `mechanism` and
   `limit`, with all fields strings except `evidence`, a nonempty list of
   trace IDs. Validation only checks structure and leaves `review: pending`.
   Have an independent reviewer check
   that the components are demonstrated, the mechanism is plausible, the
   outcome is genuinely new and the verification compares against the current
   baseline. If none is supported, say why with a `reason` and an empty
   `options` list.
6. **Try and measure.** After action, bring back the actual result and whether
   the verification changed the decision. Use `experiment` for a live
   before/after change; use `research` and a frozen evaluation for replay.

## Report each option

- **Limit:** the end-to-end outcome nobody can achieve today and the workaround
  in use.
- **Mechanism:** the demonstrated components with trace IDs and the single
  intervention connecting them; why the capability is adjacent rather than
  built from scratch.
- **Action:** the smallest concrete intervention and who can take it.
- **Unlock:** the new observable outcome, clearly different from the current
  workaround.
- **Evidence:** trace IDs for each working component and for the gap. Separate
  observations from predictions and include a failed attempt or counterexample.
- **Verification:** compare the new end-to-end outcome with the current manual
  or partial baseline on real tasks, and name a result that would overturn the
  claim.
- **Uncertainty:** missing outcomes, unproven components and what would resolve
  them.
