---
name: experiment
description: Use when the person notices something about how agents work with them that they want fixed, such as a habit, a repeated correction or needless back and forth, or asks whether an earlier fix worked. Finds the pattern in Langfuse, agrees one change, and measures it before and after.
---

# Experiment

Turn something the person noticed into one change whose effect can be measured.
The `experiment` command reads Langfuse and keeps the records; `experiment --help` lists its options.

## 1. Hear what they noticed

Ask for one recent moment when it happened, unless they already gave one.
Ask at most one more question, and only when the answer changes what you would search for.
Do the rest yourself.

## 2. Find its shape

Describe what the pattern looks like in a transcript: what the agent said, and what the person replied.
Search for it and read the examples:

```bash
experiment look --reply '<pattern>' --answer '<pattern>' --project /path/to/project --sample 20
```

- Patterns ignore case. `--reply` sees the whole message, so anchor it with `^` and `$` to keep short approvals apart from long replies.
- Use `--exclude` for automated sessions, matched by their opening message.
- Read every example. When more than about one in five is something else, tighten the pattern and look again.
- Run it for each project they work in. Where it happens decides where the fix goes.

It covers OpenCode, Hermes and Pi. OpenCode and Pi record prompt versions and project paths; Hermes does not. Leave `--project` and `prompt` out for Hermes. Say so when the person works mostly in another harness.

Then tell the person what you found: how often, where, and one typical example.
When there is no pattern, say that and stop. A single bad moment is worth a correction, not an experiment.
When the cause is that agents misread what the person means, offer the `persona-interview` skill instead.

## 3. Agree one change

Find the cause before the fix: read what the agent had been told when it did this, and whether an instruction asked for it.
An instruction is often the cause.

Pick the smallest change that removes the cause, and the test that fits it:

| The change | The test |
| --- | --- |
| Something a program can decide | Write the check. It needs no experiment. |
| Wording, where the same input can be replayed | A Langfuse dataset and experiment; load the `langfuse` skill |
| A habit that depends on real work | Before and after, below |

Work out how much evidence it takes. A rare pattern can need months to show a change; when it does, say so and look for a project where it is common.

Tell the person the change, where it goes, what you expect and when it can be judged.
Get their agreement before changing what an agent may do without asking.

## 4. Make it and record it

Make the change by that repository's normal route. Once it is live, record it:

```bash
experiment start - <<'JSON'
{
  "id": "short-name",
  "noticed": "what the person noticed, in general terms",
  "cause": "why it happens",
  "change": "what changed, with its pull request",
  "expect": "what should be different",
  "direction": "down",
  "changed_at": "2026-01-31T12:00:00+00:00",
  "enough": 100,
  "detector": {"reply": "...", "project": "/path/to/project"}
}
JSON
```

- `changed_at` is when agents began receiving the change, not when it merged.
- `enough` is the number of exchanges afterwards before anyone judges. `experiment start` refuses a number too small to show any difference and prints the least that could. That least assumes the trouble vanishes; ask for more when it should only become rarer.
- Add `"prompt": {"name": "agents/root", "version": 6}` when Langfuse tags the changed prompt, so work still running on the old version counts as before.
- Records are committed and may be public. Never put quotes, names or client details in them.

Change one thing at a time for a pattern, or the result cannot be read.

## 5. Judge it later

Whoever made the change does not judge it; the command refuses the same session.
In a new session, run `experiment check` to pull the **expected outcome**,
**previous outcome** (`before`), and **actual outcome** (`after`) for every
experiment (synced to Langfuse Experiments via v4 OTLP spans + `hit_rate`
scores so you can also inspect them in the Langfuse **Experiments** tab).
Load the `langfuse` skill and check the current Langfuse v4 docs before
changing any Langfuse API calls. For each one ready to judge, run
`experiment look` with its detector, read recent examples, and ask whether the
trouble went away or only changed its wording.

```bash
experiment judge short-name "worked" "why, from what you read"
```

The results are `worked`, `did not work` and `inconclusive`.
When it did not work, propose undoing the change before trying another.
Commit the record, and tell the person in two sentences.
