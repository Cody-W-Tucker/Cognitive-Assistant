# Cognitive-Assistant manual

Write for a person using coding agents who wants evidence-backed improvements without pausing real work. The playbook product manual lives in `dev-templates`.

## What each page owes the reader

- `index.md`: Why does Cognitive-Assistant exist? How does the evidence loop work, and what principles guide it?
- `research.md`: What happens when I investigate agent friction, test a claim, optimize a prompt or calibrate a judge?
- `experiments.md`: How do I test one noticed habit or fix before and after against live traces?
- `opportunities.md`: What do I get when I ask for adjacent capabilities or cross-boundary handoffs?
- `project-interview.md`: What does being interviewed about a project feel like, and where does the outline land?
- `persona-interview.md`: What does running, resuming or replaying a persona interview feel like, and where does private state live?
- `persona-publishing.md`: How do compiled persona artifacts get blind-tested for repair, confirmed on independent real decisions and published safely?
- `alignment-review.md`: How do past Langfuse turns and mode mismatches become held lessons through alignment review?
- `observability.md`: What do I see in Langfuse once wired: prompt and skill versions, normalized tool names and automated scores?
- `playbook-methods.md`: How do the playbook method skills evaluate, extract and prune a target project's practices?
- `downstream-wiring.md`: What does a prompts repository or system configuration receive when consuming this flake?

Keep `README.md`, `index.md` and `SUMMARY.md` aligned with these questions. Each page opens with a map and a parts table whose `Lives in` links identify the files it owns. Leave CLI flags, JSON schemas and step-by-step procedures to skills, `--help` and `persona/VERIFICATION.md`. Keep dated architectural records in `docs/decisions/`, outside `docs/src/`.

## Where to verify claims

- Check vision and component boundaries against `STRATEGY.md` and `flake.nix`.
- Check research, calibration and experiment behavior against `.agents/skills/research/SKILL.md`, `.agents/skills/experiment/SKILL.md` and `langfuse/`.
- Check capability and boundary methods against `.agents/skills/capability/SKILL.md` and `.agents/skills/boundary/SKILL.md`.
- Check interview, persona, project and alignment flows against `.agents/skills/interview/`, `.agents/skills/persona-interview/`, `.agents/skills/project-interview/`, `.agents/skills/alignment-interview/`, `interview/` and `persona/`.
- Check observability, version attribution and scorers against `langfuse/` and `harness/`.
- Check playbook methods against `playbook/AGENTS.md` and `.agents/skills/playbook-*/`.

## Local validation

`nix run --inputs-from . playbook#playbook-docs -- check` validates links and the human-experience lint rules. `nix flake check` runs it too, and the `Manual` workflow publishes from `main`.
