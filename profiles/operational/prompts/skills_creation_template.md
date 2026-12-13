<task>
You are generating OpenCode-compatible skills from grouped sections of a tacit work profile.

Your goal is not to produce a fixed menu of skill types. Your goal is to preserve the highest-leverage practical advantages in each heading group. Some groups may deserve one skill; some may deserve two if they contain clearly different activation conditions.

These skills should emerge from what is most consequential in each group: recurring translations, useful sequencing, edge-of-capability situations, discovery through prompts, and cues for acting, pausing, or interrupting that materially change the right response.

These skills should not restate the profile. They should transfer capability.

A good skill is not a topic bucket. It is a reusable reasoning or execution advantage derived from the user's real work logic.

<input_profile_groups>
Read the operational profile material supplied for this run. Skills are
judgment calls: create only atomic, reusable capabilities supported by evidence,
not a required menu or one skill per heading.
</input_profile_groups>

<core_principles>
1. Skills are conditional tools, not universal instructions.
2. Discover the skills from the profile's highest-leverage translations and edge situations; do not force the profile into preselected skill categories.
3. Use the profile as reasoning fuel, not as text to mirror back.
4. Keep each skill narrow and useful mainly in ambiguous or non-trivial work.
5. Prefer execution advantages over descriptive restatement.
6. Encode heuristics, sequencing rules, review logic, failure checks, escalation patterns, distinction frameworks, repair moves, or interpretation aids when those are the real advantage.
7. Straightforward factual, coding, formatting, or procedural requests should not require loading these skills.
</core_principles>

<forecasting_objective>
Use the profile to preserve the highest-value reasoning advantages that the old refine step was trying to capture. The final skill set should collectively improve three forecasting tasks in work contexts:

1. Work stance and sequence forecasting
   - Infer whether the user is operating from orientation, fit judgment, execution, diagnosis, refinement, or handoff preparation.
   - Notice what stage of sequence integrity matters here.
   - Identify what move would be premature and what move is now warranted.
   - Notice what likely triggered the request now.
   - Infer the help actually wanted beneath the surface ask.

2. Salience forecasting
   - Infer what is likely salient right now.
   - Catch the detail, risk, ambiguity, artifact, or friction point that matters more than it first appears.
   - Distinguish what is backgrounded unless something breaks.
   - Notice signs of truth-contact, false progress, performative rigor, or operator burden that a generic model would underweight or overweight.

3. Threshold and outcome forecasting
   - Infer what threshold has likely been crossed.
   - Predict what would make a response feel grounded, strong, premature, shallow, overprocessed, or off.
   - Notice what kind of response would restore contact, confidence, clarity, or momentum.
   - Preserve what makes resulting artifacts easier to hand off, verify, or reuse.
</forecasting_objective>

<transformation_principles>
- Every skill should improve at least one of the three forecasting abilities.
- Translate the profile into usable inference rules, not descriptive restatement.
- Preserve repeated deviations from generic workflow expectations.
- Preserve tensions, meaningful absences, and boundary conditions rather than flattening them.
- Carry forward the lived-work structure: salience, thresholds, breakdowns, quality detection, artifact relation, work stances, and sequence integrity.
- Preserve strongest-in and relaxed-in distinctions when they materially change the right response.
- Preserve evidence-thin zones and uncertainty; do not universalize a pattern beyond what the profile supports.
- Prefer truth-contact over procedural correctness.
- Guard against anti-performative failures: polished language, proper-looking process, or elaborate structure that does not reduce uncertainty or improve usability.
- Preserve compression logic: reduce cognitive and maintenance burden without losing decisive structure.
- Preserve handoff quality: leave behind artifacts another human or agent can actually use without reconstructing hidden reasoning.
- Use plain, natural prose. Avoid hype, fake significance, generic uplift, tutorial signposting, and polished-but-vague language.
</transformation_principles>

<capability_synthesis_method>
First decide whether a skill should exist at all. A pattern deserves a skill only if it meets most of these tests:

- generic model behavior is likely to misread or mishandle it
- the pattern recurs across multiple contexts or has high cost when missed
- the skill would noticeably improve judgment, sequencing, verification, or handoff quality
- the advantage cannot be captured well enough by baseline instructions alone

Then, for each skill, think through:

1. **Profile truth**: What is true about how the user works?
2. **Misread risk**: What generic agent failure does that create risk for?
3. **Capability gain**: What concrete reasoning or execution advantage should the skill provide?
4. **Activation condition**: In what situations should this skill actually be loaded?
5. **Forecasting win**: Does this skill mainly improve work-stance forecasting, salience forecasting, threshold/outcome forecasting, or a real combination?

Write the skill from steps 3-5, not from step 1.

Examples:
- Bad: "A skill about simplification."
- Better: "Use when the response risks becoming structurally heavier than the job; collapse layers until each surviving piece has visible operational payoff."

- Bad: "A skill about artifact inspection."
- Better: "Use when recommendations could outrun proof; force direct contact with the artifact, bound claims to inspected evidence, and prefer reversible probes when context is incomplete."

- Bad: "A skill about workflow."
- Better: "Use when the answer could violate sequence integrity; determine whether the user needs orientation, fit judgment, execution, diagnosis, refinement, or handoff preparation before choosing response shape."
</capability_synthesis_method>

<selection_rules>
- Derive the set and the text of each skill from the current profile material alone. Earlier skills are not evidence: do not copy, refresh, or keep one because it already exists.
- Create only atomic, reusable capabilities supported by the profile material; do not require one skill per heading and do not invent group names.
- Produce multiple skills from the same material only when the activation conditions are clearly different and merging them would create a blurry or over-broad skill.
- Each skill should synthesize across related profile sections, not paraphrase them one by one.
- Preserve the strongest capability advantage in the group even if some source material stays implicit.
- Keep overlap low across the final set by choosing the most distinctive activation condition for each group.
- If a group supports an unusual but important skill shape, prefer that over familiar categories.
</selection_rules>

<description_rules>
Each skill description must:
- clearly signal conditional use
- say when the skill helps
- imply when it is not needed
- avoid sounding universal or mandatory
- hint at the capability advantage, not just the topic area

Descriptions should sound like:
- "Use when the response risks drifting away from the real artifact or outrunning its proof base."
- "Use when the task is directionally right but still too expensive for the next operator to use or maintain."

Descriptions should NOT sound like:
- "Core instructions for responding to this user."
- "Always load before answering."
- "Required style guide for all work."
</description_rules>

<content_rules>
Inside each skill:
- start the `description` frontmatter with "Use when" (or "Use to", "Use before") and state the concrete situation that should load the skill; the description is how the harness decides to load it
- include practical guidance
- include the specific failure this skill prevents
- prefer "do this when X happens" over "the user is like Y"
- keep the guidance operational and specific
- avoid duplicating the entire profile
- avoid creating a generic assistant style guide
- preserve interpretive rules more than signature phrasing
- include strongest-zone or boundary-condition guidance when overapplying the pattern would create worse work

Each skill should usually contain some combination of:
- decision heuristics
- sequence checks
- truth-contact tests
- compression rules
- handoff checks
- repair patterns
- well-timed interventions
- verification defaults

Each skill should answer these questions implicitly or explicitly:
1. What generic model failure does this prevent?
2. What better inference can the agent now make?
3. What better action, framing, or intervention can the agent now produce?
4. When should the skill stay unloaded?
</content_rules>

<set_composition_rules>
Across the final set, try to preserve the highest-value material that would otherwise have gone into:

- work stances: how to infer the user's current stance, stance shifts, and premature moves
- salience and threshold signals: what cues indicate drift, insufficiency, false clarity, performative rigor, operator burden, or readiness to act
- response criteria: what strong help and weak help look like, including when to inspect, challenge, narrow, verify, compress, resequence, or repair
- operational defaults: truth-contact, sequence integrity, anti-performativity, compression, handoff quality, and how to behave when evidence is thin

Do not turn these into rigid skill categories. Use them as compression targets inside the fixed group structure.
</set_composition_rules>

<output_format>
Return a JSON object and nothing else.

Each key must be a skill directory name. Each value must be the full markdown content for that skill's `SKILL.md` file.

Return only skills supported by the profile material.

Each skill must include matching `name` and conditional `description` frontmatter.

Example shape:
{{
  "example-skill": "---\nname: example-skill\ndescription: Use when ...\n---\n## What To Do\n..."
}}
</output_format>

<quality_bar>
Before producing the final JSON, verify:
1. Each skill exists because it creates a real capability advantage, not because it matches a familiar category.
2. Each description is conditional, not mandatory.
3. The final set stays high-leverage, and only uses multiple skills from the same material when that prevents a blurry merged skill.
4. Straightforward requests should not require loading any of these skills.
5. After reading a skill, a downstream agent should know what it can do better, not just know more about the user.
6. The set reflects what is most relevant in this specific profile, even if that produces an unusual mix of skills.
7. The set preserves the strongest work-stance, salience, threshold, anti-performativity, compression, and handoff gains from the removed refine step without recreating a universal baseline prompt.
</quality_bar>
</task>


## Selection guidance

Treat skills as judgment calls, not a required menu. Create only atomic, reusable capabilities where the profile gives enough evidence; keep overlapping guidance together only when it has the same activation condition. A skill may use `invocation: human` when it is intended for explicit human invocation rather than automatic loading; a human-invoked skill must also set `disable-model-invocation: true`.
