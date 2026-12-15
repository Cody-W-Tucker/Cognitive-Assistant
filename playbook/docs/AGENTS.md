# Dev templates and the playbook

## What each page owes the reader

- `start-template.md`: What do I get with my choice of template? Which tools and checks do I see in the new project?
- `adopt-playbook.md`: What changes in an existing project? Which findings need a decision, and which offers can I decline?
- `ship-changes.md`: When does review pause for my answer? Why is a green pull request still open, and what does my approval cover?
- `add-manual.md`: When does my request become a page? What can I read before the merge, and when does the published book change?

Keep the README, introduction and summary aligned with the reader's questions. Leave command examples and walkthroughs to skills.

## Where to verify the experience

- Check template coverage against `nix/templates.nix` and the actual `src/*/flake.nix` shells. Template names are not shell names.
- Check adoption against `skills/playbook-bootstrap` and `scripts/doctor.sh`. Distinguish optional integration offers from findings. Do not promise that declining silences future reports.
- Check delivery against the root `AGENTS.md`. The agent relays review questions in conversation, potentially before a PR exists. An expired wait requires reattachment.
- Check publication against both docs workflows. Distinguish readable Markdown in a PR from a deployed preview. Only changes that affect the user or explicit docs requests need page edits.

## Local validation

Run `nix run ..#playbook-docs -- check` from `playbook/`. The `Playbook manual` workflow publishes from `main`.
