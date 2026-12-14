# Agent instructions

This project started from the playbook `node` template.

## Checks

- `playbook-lint` runs the playbook starter checks this project takes, plus its own rules, such as no comments in TypeScript, JavaScript, Nix and shell files.
  The language server shows them while you edit, and `nix flake check` runs them in the No Mistakes lint; when it reports something, follow its message instead of working around it.
- `checks/playbook.yml` names the languages whose starter checks this project takes; they run from the locked playbook, so nothing of them is copied here.
  Switch one off with `playbook-rules off <id> <reason>`, or `take <id>` to copy it into `checks/rules` and change it there; `nix run --inputs-from . playbook#playbook-rules -- status` lists every rule and how each taken copy compares with the playbook.
- `checks/rules` holds the rules this project learned and the copies it took, with their tests in `checks/tests`; `playbook-lint` also runs the tests.
- `ast-grep-ignore` is refused in any file a rule checks; change the code so the check passes.

## Map and needs

The code is the map: `npx knip` lists files, exports and dependencies nothing uses; add it to `devDependencies` so `playbook-roots` runs it.
A root is what nothing in the project uses because its user is outside it, such as a command a person runs or an entry point another program calls.
`playbook-roots` lists what nothing calls, minus the `servedBy` names in `needs.nix`: each is dead, so delete it, or a root whose need is undeclared.
Declare a need in `needs.nix` only where someone outside the project relies on a root and the reason is not obvious: `<name> = { experience = "What its user sees, hears or does."; servedBy = [ "<the name playbook-roots shows>" ]; };`.
Verify drives a need's experience when a change touches what serves it, and a workaround that protects one names it in `keeps`.

## Decisions

Code carries no comments.
Record a decision the project must keep in `docs/decisions.md`, one entry per decision with its reason.

## Reporting

- Before you report work done, check each thing the person asked for against evidence you opened in this session.
- Before a summary or a commit, read `git status` and the full diff of every changed path, not `--stat`, and name the files you changed.
- Report a check as passed only from its exit status and its output. Do not pipe it through `head` or `tail`, which hide the status; a check still running has not passed.

## Done

A change is done when `nix flake check` and the project's own tests pass.

Temporary workarounds are declared in `workarounds.nix` with a reason, upstream, reviewBy, breaks, undo and files; `nix flake check` warns with the removal steps once one is obsolete, past its review date or its probe stops reproducing.
