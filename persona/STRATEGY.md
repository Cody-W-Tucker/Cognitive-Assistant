# Cognitive-Assistant persona Strategy

## Vision

<!-- vision: author-approved 2026-12-09 -->

`Cognitive-Assistant` exists so that what a person has taught their agents survives the next model.
Right now prompt and persona guidance goes stale about every 30 days, because models change, harnesses change, and what used to work loses its flavor.
`Cognitive-Assistant` keeps the reason behind each persona or prompt change along with the change itself, so it can be replayed when a new model comes out.
Replaying it moves the person onto the new model by the difference between them and that model, so they don't start from zero.
Models and harnesses already ship broadly aligned from training on large groups of people, but they carry no personal guidance.
`Cognitive-Assistant` is the personal layer that covers the last mile from a well-aligned model to one particular person.
It assumes there is more behind a person's prompt than they know how to explain, rather than that something underlying is wrong with the harness, the tools, or the model.
Those tacit, unexamined parts are worth something because they are human.
It owns exactly one thing: the persona-level translation between a person and whatever model they work with, and the evidence behind every change to it.

### The persona is a decoding rubric

A model compresses and predicts, so the same tokens can mean different things depending on how they get decoded.
The persona prompt is the decoding rubric.
With it in place, the person's words look to the model like what the person meant, and the outputs change.
The guidance writes down what the person turned out to mean by what they said, and builds the rubric from those translations.
The rubric describes, in positive terms, the persona that would have naturally understood and acted on what the person meant all along.
A pathology list of everything wrong with the person does not automatically correct into an ideal partner.
It turns the model into an overprotective guard instead of a partner that helps the person act at the limits of what they can currently do.

### Read what the prompt is for

Most guidance treats a request as if the person already sees the whole situation.
Often they don't, and the prompt is how they find out.
What a person is trying to do with a prompt varies, and the guidance learns it for each person.
For one person, a prompt is a way to see the next slice of work, uncovering what they don't know step by step until they can act with confidence.
Sometimes the agent should act on its translation without stopping to confirm, including when it speaks for the person in email and chat, and sometimes it should stop.
This repo's job is to build the situational evidence list that lets a model tell the difference.
Flow comes first, and the guidance also learns which interruptions are worth breaking it for.
The model's general alignment already covers real harm, and this repo issues guidance on how the model acts at the personal edge cases.
The agent is becoming the person's main interface, so what matters is how the person acts toward the agent, since the rest of their world reaches it through the agent anyway.

### Situations at the edge

The system learns from situations, and a correction only matters as part of one.
The most valuable situations sit at the edge of what is possible for the person.
Every situation is read through one fixed vocabulary, the compass, so situations from different sessions and models can be compared.
North is where it came from, the context that holds its underlying aspects.
West is what's similar, what keeps coming back over time, and which parts of it matter most.
East is what opposes it, where it breaks, and its edge cases.
South is where it leads, meaning how the person actually acted on it afterwards.
A separate subagent can gather each direction.
Every situation carries an evidence grade, and anything below the bar stays out of the handoff.

### Prediction is the grade

The bet is that once the translation layer is in place, a different class of outputs becomes possible.
The model gets to work at the ceiling of what's possible for the person, instead of spending its effort patching the basic places where it diverges from them.
The first check is a classifier, because exact prediction asks too much right now.
A small classifier that trains itself tracks the person's modes, and the agent routes on them.
Guidance gets better as those reads of what the person is trying to do come true more often.
Sometimes acting on a read means the agent goes first and offers the next useful step before anyone asks.
When the reads hold up, the agent can run at scale with the person, and the learning loop can spend its time on the edge cases of what's possible for them.

### The loop runs downstream

This repo describes the learning loop in prose and leaves running it to someone else.
It picks out the most valuable ledger items and the kinds of situations to look for, and hands them to whatever harness or agent runs the loop.
That consumer gets a prompt with the context, plus tools to search for more examples on the positive and negative side.
The mode classifier is the one check that stays in this repo, so the agent being graded doesn't grade itself.
The repo can ship reference consumers to show the handoff carries enough, and no harness gets special treatment.
The first persona comes from an agent-led interview built as skills, and the original questionnaire is only raw material for rewriting those questions.
The ledger records what happened and why, so any step can be re-run on a new model.
People switch models in their harness whenever they like, so replaying the ledger is triggered from the harness side.
Machinery that carries more weight than it lifts comes out of the repo, which is what the old improvement runtime taught us.

### Scope

`Cognitive-Assistant` is a translation engine for persona-level guidance, and the persona the agent runs with is how it does that.
A person can point at something that feels right ("I saw someone do this, and it looked like it worked for them") and ask what it means for them.
The agent works out, from what it knows about the person, what they are after, then helps them apply it in real life.
Anyone can run it on themselves, because the goal is a mechanism for personal layers in general.
It sits closer to the person than to any harness, and harness-specific integration belongs to the harnesses.

A change aligns when it makes the translation from what the person says to what they are trying to do more accurate, and the mode reads improve as a result.
A change aligns when it surfaces more valuable situations, sharpens the context handed downstream, or keeps the ledger replayable on a new model.
A change should be resisted when it assumes the person already sees the whole picture, describes the person as a list of faults, or only chases basic divergence and never reaches the person's ceiling.
A change should be resisted when it runs the loop inside this repo, ties the persona to one harness, or loses the record of why a change was made.
