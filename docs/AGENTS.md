# Cognitive-Assistant manual

## Where a page goes

- `src/playbook/`: what someone using the playbook in a project meets. The shared standard applies in full.
- `src/persona/`, `src/nix-packaging.md` and `src/playbook/architecture.md`: operator and contributor reference. These are exceptions to the shared standard: keep commands, schemas, paths and limits, and do not add a _Changing it_ table. Keep them accurate and say each thing once.
- `src/decisions/`: why something was decided, dated. Append a follow-up or a superseded note; never rewrite a record to match today's code, so old names and paths stay.

## What each playbook page owes the reader

- `start-template.md`: What do I get with my choice of template? Which tools and checks do I see in the new project?
- `adopt-playbook.md`: What changes in an existing project? Which findings need a decision, and which offers can I decline?
- `ship-changes.md`: When does review pause for my answer? Why is a green pull request still open, and what does my approval cover?
- `add-manual.md`: When does my request become a page? What can I read before the merge, and when does the published book change?

Keep the README, introduction and summary aligned with the reader's questions. Leave command examples and walkthroughs to skills.

## Where to verify the experience

- Check template coverage against `playbook/nix/templates.nix` and the actual `playbook/src/*/flake.nix` shells. Template names are not shell names.
- Check adoption against `playbook/skills/playbook-bootstrap` and `playbook/scripts/doctor.sh`. Distinguish optional integration offers from findings. Do not promise that declining silences future reports.
- Check delivery against the root `AGENTS.md`. The agent relays review questions in conversation, potentially before a PR exists. An expired wait requires reattachment.
- Check persona commands against `python -m core --help` and the driver events in `.agents/skills/persona-interview/SKILL.md`.
- Check publication against both docs workflows. Distinguish readable Markdown in a PR from a deployed preview. Only changes that affect the user or explicit docs requests need page edits.

## Local validation

Run `nix run .#playbook-docs -- check` from the repository root. `nix flake check` runs it too, and the `Manual` workflow publishes from `main`.
