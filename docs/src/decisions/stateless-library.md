# Stateless library, private prompts repository

## Decision

This repository is a public library that holds functionality only. Everything
produced for one person lives in a private repository of theirs, which takes
this one as a flake input: the compiled persona, persona skills and experiment
records. Interview notes, blind-test notes and ledgers stay out of both
repositories, in `$CA_HOME`, where the person chooses how to back them up. The
ledgers cite the notes, so the two are kept together.

The process prompts stay here: questionnaires, worker instructions and compile
templates are the same for everyone and the workflow cannot run without them.

`lib.artifacts` is replaced by `lib.mkArtifacts`, which builds the same set from
a path to `persona/workspaces`. A consumer reads the result from the prompts
repository instead of from here.

The private repository keeps the `persona/workspaces/` layout, so the source
paths recorded in the ledgers stay valid. Blind-test digests use paths relative
to `persona/`, so a tested artifact keeps its digest in any checkout. Digests
recorded before this change used absolute paths and do not match, so a blind
test result from before it does not carry over.

Both repositories publish to one Langfuse project. Persona prompts and skills
keep their names and so their version history. Each repository owns its own
entries in the version cache, because a push that replaced the whole cache
removed the other repository's versions from traces.

## Why

The repository was public and tracked one person's profile, which its own
strategy ruled out. Keeping personal output here also meant nobody else could
use the library without carrying it. Ignoring the outputs in git would have
dropped the version history Langfuse publishing depends on.
