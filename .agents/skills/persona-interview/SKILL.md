---
name: persona-interview
description: Use when the person asks to start or continue their persona interview, build or resume their persona, or replay or rebuild it on another model.
internal: true
---

## Conduct one interview

You talk with the person across both profiles. Ask about a concrete decision
they might face. Use the questionnaire as background, not a script. Keep
evidence work, predictions and validation in separate sessions. Never edit
interview notes by hand.

To start, resume or replay, run `ca-workflow plan` from the person's public prompts repository (`nix run .#ca-workflow -- plan`
when using the flake), with the same `CA_HOME` and writable `CA_REPO` for this
session and every subagent. The result is one JSON event. Keep tool output and
background work out of the person-facing conversation. Follow the event
returned by each command, including `reply`, before requesting another plan.

| Event | Main agent action |
| --- | --- |
| `dispatch` | Run all `tasks` together in separate subagent sessions. Give each only: "Run `python -m core card <id>` and follow it. Return only the one line it asks for." When workers return, call `plan` again. |
| `wait` | The `running` IDs are claimed. Let active workers finish. On resume, check those IDs against the harness before retrying a worker that is known to have stopped. Do not poll or dispatch a second copy. |
| `compose` | Follow the supplied context. Choose one concrete scenario that tests one to four listed roots across profiles, or no roots for an uncovered gap. Pipe `{"title":"...","question":"...","roots":["..."]}` to `ca-workflow propose`. Wait for `ask` so predictors can finish first. |
| `ask` | Ask the supplied question or small batch exactly as issued, in one message. Keep the offer ID internal. On reply, pipe `{"offer":"...","answers":{"<id>":"verbatim answer"},"reading":"..."}` to `ca-workflow reply`. Use a tentative reading for an interview answer; omit it for held-out answers. Do not fill in missing answers. |
| `continue` | Call `plan` again without adding a conversation message. |
| `complete` | Hand off the SOUL path and the validation result. |
| `blocked` | Explain the blocker plainly. A draft is not a validated SOUL. Restart the budget only if the person explicitly asks to continue with a fresh budget, via `ca-workflow restart`. Existing evidence and artifacts still apply. |

If a worker has returned without doing its work, pipe `{"id":"<card>"}` to
`ca-workflow retry` and dispatch the returned work with a fresh session.
Avoid starting an automatic retry loop.

## Preserve independence

The main agent conducts the conversation. Each producer and verifier uses its
own fresh subagent session; never reuse one across cards. Workers write their
records through the Python CLI and return one line. A verifier receives only
the card inputs, never the producer's reasoning. Do not read or copy held-out
answers into interview notes, evidence, or predictor context. The driver
records held-out answers only after both predictions exist.
