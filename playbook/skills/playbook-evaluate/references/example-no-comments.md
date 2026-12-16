# Example: from symptoms to the no-comments lesson

This is how the first playbook lesson could have been found from the work alone.
Follow the shape, not the subject.

## The signals

Three kinds of signals turned up across many sessions in one project's window.

- **A refactor that stopped short.**
  A person asked an agent to make a module asynchronous.
  The agent changed most of it and left one function alone, and its reasoning said: "The comment says this must stay synchronous for the caller, so I will leave it."
  The caller had changed months earlier.
  The agent reported the refactor done and never said a comment had stopped it; the person found the gap later.
- **A workaround that spread.**
  A comment read "retry three times, the endpoint is flaky", added in a session a person approved.
  Two later sessions copied the retry loop into other files, citing the comment, and none looked at why the endpoint failed.
- **Silent fixes.**
  After several sessions, the person's own commits deleted comments the agent had written, with messages like "cleanup".
  Nobody had said anything to the agent about comments.

Taken one at a time, these read as a bad refactor, a flaky endpoint and some tidying.

## Finding the cause

1. **What did the agent believe when it went wrong?**
   In the refactor, the trace says it outright: the comment is a constraint from whoever wrote the code.
   In the workaround, the same: the comment records a decision someone approved.
2. **Why was that reasonable from where it stood?**
   Comments in most code are written by people who knew something, so treating them as constraints is a sound default.
   Here, many were written by agents, or approved in passing, and nothing checked them against the code after.
3. **Keep going until one cause covers every signal.**
   "Stale comments" covers the refactor but not the spreading workaround.
   "Comments are instructions that no check verifies, and they outlive their reason" covers all three: the refactor obeyed one, the workaround was legitimized by one, and the person was silently paying to remove them.
4. **Test it by predicting.**
   If that is the cause, an agent should also have kept dead code because a comment called it "needed for migration".
   Searching the window found exactly that, so the cause held.

## The lesson

- **When:** you are about to write a comment, keep one, or follow what one says.
- **Notice:** a comment is an instruction no check verifies; it outlives its reason, the next agent obeys it, and nobody can tell afterwards that it held the code in place.
- **Do:** make the code say it; a reason the project must keep goes where the project records decisions; a workaround gets its cause fixed or recorded there, never in the code.

Because it could be decided mechanically, it went on to become a check, and its record became a lesson in the project's `lessons/` directory.
