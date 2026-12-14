# Integrate

An integration is an outside tool the playbook packages because it gives the loop a place it lacks, such as somewhere to keep judgment that is loaded only where it applies.
Each one has a record in the playbook's `integrations` directory: what it serves, what kind of judgment it `holds`, when a project is offered it, and its status.
An integration on `trial` is one the playbook is still learning about; a project that takes it is how the playbook learns where it applies, before it is `settled` with that nuance or `retired`.

## Offer

The doctor prints an `offer` line for each integration that applies to this project and is not on its dev shell yet.
Show each one to the person with its status, and say plainly when it is on trial.
Take only the ones they accept; the doctor keeps offering the rest, and that is fine.

## Wire

For each accepted integration, add the playbook's package named in its record to the default dev shell's `packages`, as `inputs.playbook.packages.${system}.<package>`.
That is all the wiring there is:

- `playbook-skills`, already in the shell hook, links the integration's skill into `.agents/skills` and `.claude/skills` whenever its package is on the shell, and unlinks it once it is not.
- When the record names a `check`, add `nix develop --command nix run --inputs-from . playbook#playbook-integrations -- run` to the `lint` command in `.no-mistakes.yaml`; it runs the integration's own check once the path its record calls `ready` exists.

Run the doctor again; the integration reads `ok`, with a `note` that it is not set up yet.

## Hand off

Setting an integration up needs the person, not this session: an integration that holds judgment holds the person's decisions, and a draft an agent makes up is not them.
End the report with each accepted integration's `setup` from its record, as the next thing to do in a new session.
