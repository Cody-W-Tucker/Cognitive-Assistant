---
name: persona-workflow
description: Use when the person asks to build, resume, or replay their persona. Runs the PsychoScript workflow, delegates independent work, and conducts the interview.
---

## Run the workflow

Run `ca-workflow plan` from the checkout (`nix run .#ca-workflow -- plan`
when using the flake), with the same `CA_HOME` and writable `CA_REPO` for this
session and every subagent. The result is one JSON event. Keep tool output and
background work out of the person-facing conversation.

| Event | Main agent action |
| --- | --- |
| `dispatch` | Run all `tasks` together in separate subagent sessions. For each, supply its skill and only: "Run `python -m core card <id>` and follow it. Return only the one line it asks for." When workers return, call `plan` again. |
| `wait` | The `running` IDs are claimed. Let active workers finish. On resume, check those IDs against the harness before retrying a worker that is known to have stopped. Do not poll or dispatch a second copy. |
| `compose` | Use the context to choose one question testing the most relevant open roots across profiles or resolving the blocking gap. Pipe `{"title":"...","question":"...","roots":["..."]}` to `ca-workflow propose`. Do not pose it until the driver emits `ask`. |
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
