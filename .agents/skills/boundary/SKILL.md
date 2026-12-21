---
name: boundary
description: Use when someone asks where work hits a limit, what becomes possible by connecting people or systems, or how to carry an idea into another audience's world. Find missed opportunities in successful work as well as stalled handoffs.
---

# Boundary spanning

Start with the outcome someone wants. Ask what would become possible if
the relationship between two people, tools or workflows changed. Use
`research` to investigate how well an existing approach works and
`experiment` to test a specific change. Neither is a prerequisite for
trying a small bridge.

## Find the crossing

1. **Sense both sides.** Follow a concrete task from intent through action,
   result and later recovery. Use the `langfuse` skill for traces. Look for
   repeated explanations, work someone finished by hand, unexpected uses
   and successful outputs nobody could use. Seek independent evidence from
   the other side: their words, workarounds, decisions or actual constraints.
2. **Take the other perspective.** State what each side is trying to do,
   what it already knows and what it would recognize as useful. Predict
   where their interpretations diverge. Mark guesses and invite correction;
   a founder's enthusiasm is not evidence of demand.
3. **Recognize the opportunity.** Compare with a case where the handoff
   worked or the limit served its purpose. What condition changed? Check
   for missing knowledge, different meanings, missing audience context,
   unavailable capabilities or intentional governance. Respect permissions
   and protective stops. A correctly blocked action can be the desired result.
4. **Translate both ways.** Give the recipient a concrete example in their
   terms that stands alone without private context. Preserve the original
   claim and its uncertainty. Bring their need back as a decision the
   builder can make, including when it contradicts the proposed solution.
5. **Integrate the response.** Try the smallest authorized action in the
   downstream project. For outreach, give the person a draft to review and
   publish themselves. Bring back what the recipient actually did, challenged
   or added. Revise the proposed connection, pursue it or drop it. Say which
   decision changed and why. Reach alone cannot show understanding.

## Report the strongest candidate first

Use these six fields for each distinct crossing. If no useful crossing is
supported, say why. Keep this method stateless: cite evidence IDs, leave
traces in Langfuse and keep implementations and private records downstream.

- **Current limit:** Who cannot do what, under which conditions?
- **Other side:** Who or what holds the missing experience or capability?
- **Mismatch:** What fails to carry across, even if each side succeeds?
- **Bridge:** Who can take the smallest next action? Give the actual handoff.
- **Unlock:** What specific outcome was out of reach before? If the same
  outcome was already possible, name the convenience gain honestly.
- **Evidence:** Separate observations from predictions. Cite the source,
  name a result that would overturn the prediction and mark missing outcomes
  unknown. If one side is unseen, propose a way to hear from it first.

For example, a team can detect repeated corrections in agent traces, but
developers may care about something else. Try: "When you correct your
assistant twice, what do you do the third time?" If they describe losing a
rule between projects, bring that example back to the team. It could change
the next build from a correction dashboard to a way to carry a rule across
projects. If repetition was deliberate, drop that assumption instead.
