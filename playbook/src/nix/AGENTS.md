# Agent instructions

This project started from the playbook `nix` template.

## Checks

- `playbook-lint` runs the playbook starter checks this project takes, plus its own rules, such as no comments in Nix and shell files.
  The language server shows them while you edit, and `nix flake check` runs them in the No Mistakes lint; when it reports something, follow its message instead of working around it.
- `checks/playbook.yml` names the languages whose starter checks this project takes; they run from the locked playbook, so nothing of them is copied here.
  Switch one off with `playbook-rules off <id> <reason>`, or `take <id>` to copy it into `checks/rules` and change it there; `nix run --inputs-from . playbook#playbook-rules -- status` lists every rule and how each taken copy compares with the playbook.
- `checks/rules` holds the rules this project learned and the copies it took, with their tests in `checks/tests`; `playbook-lint` also runs the tests.
- `ast-grep-ignore` is refused in any file a rule checks; change the code so the check passes.

## Map and needs

The code is the map: `deadnix` lists unused bindings, and `nix why-depends` and `nix-tree` show why one package pulls in another.
A root is what nothing in the project uses because its user is outside it, such as a command a person runs or an entry point another program calls.
Run these tools by hand: `playbook-roots` reports code only for Python, Go and JavaScript, and NixOS hosts from evaluation.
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

Do not evaluate or build outputs yourself to check your work: the turn check reports untracked `.nix` files when your turn ends, and `nix flake check` and every changed output's build run in the No Mistakes pipeline.

Temporary workarounds are declared in `workarounds.nix` with a reason, upstream, reviewBy, breaks, undo and files; `nix flake check` warns with the removal steps once one is obsolete, past its review date or its probe stops reproducing.
