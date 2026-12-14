# Needs cover roots by location and nest into a tree

A need no longer has to list its roots. Its `at` names locations, as `playbook-roots` prints them after each root, and every root declared at one of them or below it serves the need: a file such as `hosts/server.nix`, a directory such as `modules/web/`, or a label a module was given. A need names the need it is a part of in `partOf`, and `playbook-roots needs [NAME]` prints them as a tree with each experience and the roots that serve it on every host. A need that no root serves and that has no parts is reported with the others.

## Apply it

1. Where a `servedBy` list repeats every root of one file, directory or module, replace it with `at`, keeping `servedBy` for roots declared elsewhere.
2. Where one need is part of a larger one, give it `partOf`.
3. If the project's own structure already says what each part is for, compute its needs from that structure in the project, and keep each experience beside the part that serves it.
4. Run `playbook-roots needs` and check that every non-obvious root sits under the need that explains it, then run `playbook-doctor`.
