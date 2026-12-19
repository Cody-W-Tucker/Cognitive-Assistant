# Playbook methods

Paths here are relative to `playbook/`. Follow the Playbook section of the [repository root's AGENTS.md](../AGENTS.md) for the delivery route; its Verification section holds the verification rules.

This folder holds the methods for creating and improving a playbook: reading its rules together, evaluating practices, extracting lessons into deterministic checks, pruning prose and docs, designing language templates and building verification. The playbook product itself lives in `dev-templates`: its starter rules, checks, language templates, starter instructions, lessons, integrations, release notes, project tools and skills for working in a project. A project receives that product through its locked `playbook` flake input.

## What belongs here

- Guidance and conventions for creating and improving a playbook; the method skills (`playbook-*`) live in `../.agents/skills/`, with the references and helper scripts they need.
- Helpers that take the target project from the working directory and its external inputs. They must not hardcode this repository or `dev-templates` paths.

Do not add product assets here: starter rules or tests, language templates, starter instructions or docs, lesson records, integration records, release notes, product packages, or skills for working in a project. A change to the product belongs in `dev-templates`.

## Reaching the product

Run product tools from the target project's locked playbook input:

```sh
nix run --inputs-from . playbook#<tool>
```

A target project takes the product as a flake input named `playbook`, as `dev-templates` supplies it. Method skills call product tools and skills this way; they do not vendor or reimplement them here.

## Changing a method

- Keep `SKILL.md` frontmatter strict YAML with string `name` and `description`, and keep its references and scripts beside it.
- Code carries no comments. Put a reason the repository must keep in the skill text or the commit message.
- Scripts operate on the project in the working directory and never write into this repository.
- Verify changes by the rules in the [repository root's AGENTS.md](../AGENTS.md).
