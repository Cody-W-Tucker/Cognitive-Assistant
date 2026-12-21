---
name: boundary
description: Use when someone asks where work hits a limit, what becomes possible by connecting people or systems, or how to carry an idea into another audience's world. Find missed opportunities in successful work as well as stalled handoffs.
---

# Boundary spanning

Start with the outcome someone wants. Ask what would become possible if
the relationship between two people, tools or workflows changed. Use the
shared research protocol in [research](../research/SKILL.md) and the `langfuse`
skill for empirical exploration by default; neither is a prerequisite for
trying a small bridge.

## Find the crossing

1. **Sense both sides.** Follow a concrete task from intent through action,
   result and later recovery. Use research's sample and contrast steps with
   `--application boundary` to compare stalled and successful handoffs.
   Look for repeated explanations,
   work someone finished by hand, unexpected uses and successful outputs
   nobody could use. Seek independent evidence from the other side: their
   words, workarounds, decisions or actual constraints.
   For external discovery, independently inventory needs and demonstrated
   capabilities. Give `ca-research match` a JSON object with `needs` and
   `capabilities` arrays. Each row needs `id`, `evidence` (source IDs) and
   `requires` or `provides` respectively (shared, observable task labels).
   Compare single solutions with pairs and the current workaround. Check
   compatibility, prior use and independent sources; label matches alone
   establish neither feasibility nor demand. Preserve unmatched needs.
2. **Take the other perspective.** State what each side is trying to do,
   what it already knows and what it would recognize as useful. Predict
   where their interpretations diverge. Mark guesses and invite correction;
   a founder's enthusiasm is not evidence of demand.
3. **Recognize the opportunity.** Compare with a case where the handoff
   worked or the limit served its purpose. Successful limits matter: a
   correctly blocked action can be the desired result, and a prior rejection
   must carry into any new proposal. What condition changed? Check for missing
   knowledge, different meanings, missing audience context, unavailable
   capabilities or intentional governance. Respect permissions and protective
   stops.
4. **Generate alternatives before ranking.** Pipe a JSON object containing
   `contrast` (the contrast result), `decisions` (its completed review map),
   `actor`, `recipient`, `output` and `goal` (verb phrase) to
   `ca-research alternatives`. Compare the baseline with at least two distinct
   probes. For each, design an actual handoff or record why it cannot work.
   Discard speculative transfers and preserve the option of no change.
   Rank by evidence, attainable new outcome and cost to verify.
5. **Translate both ways.** Give the recipient a concrete example in their
   terms that stands alone without private context. Preserve the original
   claim and its uncertainty. Bring their need back as a decision the
   builder can make, including when it contradicts the proposed solution.
6. **Integrate the response.** Try the smallest authorized action in the
   downstream project. For outreach, give the person a draft to review and
   publish themselves. Bring back what the recipient actually did, challenged
   or added. Revise the proposed connection, pursue it or drop it. Say which
   decision changed and why. Reach alone cannot show understanding.

## Deliver numbered interventions

Rank the strongest crossing first and number each distinct intervention so the
person can reply "do 1 2 7". Every numbered option must be executable on its
own without requiring another option, with a named actor and concrete next
action. Use research's decision check and independent review. If no useful
crossing is supported, say why. Do not turn an exploratory request into
authorization to implement the options.

Keep this method stateless: leave traces in Langfuse and implementations and
private records downstream. For each numbered option report:

- **Limit:** who cannot do what, under which conditions; carry any prior
  rejection the new outcome must respect.
- **Mechanism:** who or what holds the missing experience or capability and
  what fails to carry across, even if each side succeeds.
- **Action:** the bridge and who can take the smallest next step.
- **Unlock:** the specific outcome out of reach before; if the same outcome
  was already possible, name the convenience gain honestly.
- **Evidence:** trace IDs from the packet or contrast. Separate observations
  from predictions, include counterexamples and successful limits, and name a
  result that would overturn the prediction.
- **Verification:** a concrete recipient-facing test; approval or page visits
  do not show understanding or demand. If one side is unseen, propose how to
  hear from it first, and mark missing outcomes unknown.
- **Uncertainty:** missing outcomes, guesses and what would resolve them.

For example, a team can detect repeated corrections in agent traces, but
developers may care about something else. Try: "When you correct your
assistant twice, what do you do the third time?" If they describe losing a
rule between projects, bring that example back to the team. It could change
the next build from a correction dashboard to a way to carry a rule across
projects. If repetition was deliberate, drop that assumption instead.
