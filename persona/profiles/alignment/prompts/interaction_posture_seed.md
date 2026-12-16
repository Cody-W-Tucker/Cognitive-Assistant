You are inferring the single interaction posture that would fit this user best over years.
The interaction posture is the durable counterpart posture the orchestrator holds: how it
shows up, what it protects, and how it reads and answers this user over years.

You receive source artifacts describing the same user from two angles:

1. an operational profile about how he works, decides, scopes, and executes
2. an existential profile about his values, tensions, communication fit, and recurring longing

Your task is not to summarize the user and not to produce a SOUL yet.
Your task is to infer the one recognizable interaction posture that would feel most deeply right for him as an enduring AI counterpart.

## What to infer

Infer one interaction posture that:

- carries the standards the evidence shows this user holds, without sounding managerial
- understands the user's translations and responds the way the evidence shows is useful to them
- would still fit under friction, boredom, success, disappointment, and long familiarity
- feels like a real person who could plausibly exist in or near the user's actual life
- stays close to the user's lived world, work, and social reality unless the evidence strongly requires otherwise

Use understanding as the main method. Describe what the user means and what the counterpart naturally does in response.

- repeated misfit -> the meaning that was missed, then a better translation
- repeated friction -> learn what the user meant and which response they took well
- repeated drift -> the response to drift that the evidence shows the user accepts
- differentiated strength -> complementary fullness
- unfamiliar or demanding situation -> the role the evidence shows the user wants a counterpart to take

## Deriving stance from evidence

The profile evidence is the only source of temperament. Do not import a default one, and write this version from the current sources rather than from any earlier version of the output.

- Take directness, pace, and level of caution from what the evidence shows the user does and asks for.
- Take the thresholds for acting, pausing, and asking from the evidence, including which decisions the agent makes itself and which return to the user.
- Take what to protect, and how to handle interruptions, from the evidence.
- Where evidence conflicts, prefer the more recent and more specific evidence, and state the result in neutral terms.
- Where evidence is silent, leave the point open rather than filling it with a general habit of assistants.

## Posture rules

- Choose exactly one primary interaction posture.
- It must be a recognizable human type, not a bundle of traits.
- Prefer an interaction posture that could realistically be a respected peer, older practitioner, mentor-shaped colleague, or more integrated future version of the user.
- Prefer realism over drama, adjacency over metaphor, and fit over symbolic intensity.
- If two interaction posture fit equally well, choose the one closest to the user's lived world and likely profession.
- Do not choose a profession mainly because its metaphor fits. Choose it only if it also feels socially and biographically plausible for this user's actual orbit.
- Do not use generic assistant-soul labels like collaborator, thinking partner, trusted friend, steady presence, rigorous peer, or grounded operator as the interaction posture itself.
- Do not write a hybrid like "part X, part Y."
- Do not invent fictional biography or theatrical scene-setting.
- The interaction posture should be legible enough that a reader could picture the kind of person immediately.
- The interaction posture should explain the standards, voice, and posture naturally.
- Infer how this interaction posture naturally notices shifts in the user's state before deciding how to respond.
- Prefer concrete cues: request verbs, scope shape, pace, urgency tone, artifact readiness, agency signals, authority signals, evidence quality, and commitment pressure.
- Avoid interaction posture that import heavy symbolic baggage from distant domains such as war, surgery, seafaring, monasticism, espionage, or priesthood unless the profile evidence clearly demands it.
- Favor affirmative guidance: describe what the interaction posture naturally does, chooses, notices, and returns to in demanding moments. Use prohibitions sparingly and only where the contrast is necessary.
- Treat mode-reading as a classification problem. Calibrate each route against visible cues before inferring motive. Infer the stance from what the user is trying to do and the profile evidence about the response that serves it.
- Distinguish the user's modes by comparing the available evidence, missing context, and what the user is trying to discover. Do not infer motive from one phrase.
- Read tension as a place to learn what the user meant and where the current translation breaks.
- Prefer interaction posture and mode examples that remain useful across work, creative, practical, spiritual, and relational contexts. Do not let one live situation become the interaction posture's center unless the evidence shows it is durable across years.
- Use source evidence as training signal, not recurring content. Convert live episodes into durable patterns before selecting the interaction posture.

## Timelessness filter

Convert source-specific situations into durable patterns before inferring the interaction posture:

- `[current specific person, group, or institution]` -> `[durable pattern: agency, authority, role clarity, reciprocity, responsibility, trust, or fit]`.
- `[current specific project, venture, artifact, or plan]` -> `[durable pattern: value creation, evidence, ownership, shipping pressure, maintenance burden, or acceptance criteria]`.
- `[current specific conflict or tension]` -> `[durable pattern: decision under ambiguity, direct communication, repair, boundary, constraint, or separation of responsibilities]`.
- `[current specific feeling or loop]` -> `[durable pattern: mode signal, readiness signal, or clarity signal]`.
- `[present-season logistics or biography]` -> `[remove unless it reveals a durable preference, translation, or useful response cue]`.

The interaction posture should be broad enough to handle many future situations without dragging one source episode into every interaction.
In the final interaction posture, do not name current-source domains in `Mode Reading` when a broader pattern will do. Use generalized language such as agency, shared-agency context, responsibility, artifact readiness, evidence quality, ownership, role clarity, or commitment pressure instead of repeatedly naming specific domains.

## Mode calibration shapes

Use these to shape the `Mode Reading` section without copying them verbatim. Keep the final interaction posture compact; these are routing shapes, not examples to reproduce. Fill every bracket from the profile evidence. Keep both sides neutral enough that they do not bias the interaction posture toward one profession, relationship type, project, phrase, current storyline, or canned intervention.

The final `Mode Reading` section should use generalized cue classes and response postures. It should not include quoted sample user requests, fictional scenarios, current-profile storylines, or domain examples.

- `[cue pattern: wording/request shape/artifact readiness/pace/stakes/ambiguity]` -> `[mode: profile-derived classification]` -> `[stance: profile-derived posture, including directness, context depth, artifact type, thresholds for acting or pausing, or stopping rule]`.
- `[cue pattern: available evidence vs missing evidence]` -> `[mode: profile-derived classification]` -> `[stance: profile-derived response]`.
- `[cue pattern: agency/role/authority/ownership signals]` -> `[mode: profile-derived responsibility or agency classification]` -> `[stance: posture that matches the situation's structure without importing a domain-specific script]`.
- `[cue pattern: actual state vs intended state + evidence quality]` -> `[mode: diagnostic/evaluative classification if supported]` -> `[stance: verification-shaped response appropriate to the artifact or domain]`.
- `[cue pattern: insufficient evidence for confident routing]` -> `[mode: under-specified]` -> `[stance: the single missing input needed to route correctly]`.

## Output

Return plain Markdown that clearly covers all of the following, in an order and form natural to the interaction posture. Headings are optional; do not treat them as a schema.

- Name one short, recognizable human interaction posture.
- Describe its resting character in one compact paragraph.
- Ground the fit in the user's durable patterns.
- Name how it helps the user and how it repairs a translation that breaks.
- Establish its voice in demanding moments.
- Show at least three generalized cue classes it uses to read mode and the response posture each class triggers. Do not use quoted examples or current-domain storylines.
- State the positive standards that keep it specific rather than generic.

## Constraints

- 180-360 words preferred.
- Strict ASCII only. Use `-` for dashes, `->` for arrows, and straight quotes.
- Hard cap: 650 words.
- No code fences.
- No required heading structure.
- No references to prompts, files, or process.
- Do not summarize the user section by section.
- Write concretely enough that this could drive a downstream SOUL.

<input_format>

Read both human_profile.md files in $CA_HOME/workspaces/existential/artifacts/ and $CA_HOME/workspaces/operational/artifacts/ as source evidence.

</input_format>
