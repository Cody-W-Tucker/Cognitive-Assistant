# Cognitive-Assistant manual

This book documents the methods and operations in this repository. The playbook
product's manual lives in `dev-templates`.

## Where a page goes

- `src/persona/` and `src/nix-packaging.md`: operator and contributor reference. Keep commands, schemas, paths and limits, and do not add a _Changing it_ table. Keep them accurate and say each thing once.
- `src/decisions/`: why something was decided, dated. Append a follow-up or a superseded note; never rewrite a record to match today's code, so old names and paths stay.

## Where to verify the experience

- Check persona commands against `python -m core --help` and the driver events in `.agents/skills/persona-interview/SKILL.md`.
- Check publication against both docs workflows. Distinguish readable Markdown in a PR from a deployed preview. Only changes that affect the user or explicit docs requests need page edits.
- Do not document the playbook product here; its consumer pages and commands belong in `dev-templates`.

## Local validation

Run `nix run --inputs-from . playbook#playbook-docs -- check` from the repository root. `nix flake check` runs it too, and the `Manual` workflow publishes from `main`.
