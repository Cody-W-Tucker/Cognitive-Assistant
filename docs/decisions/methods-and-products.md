# Methods stay; products move downstream

Decided 2026-12-16.

## Decision

Cognitive-Assistant holds the expertise to create, evaluate and improve agent
systems without prescribing what they produce. Its methods stay here; the
implementations and generated products live downstream.

| Stays here | Lives downstream |
| --- | --- |
| The persona methodology and interview | Persona artifacts in the private prompts repository |
| How to develop a playbook, extract lessons, build checks and verification, evaluate practices and design language templates | The playbook product: rules, checks, templates, verification pipelines, skills for working in a project, and adoption and bootstrap tooling in `dev-templates` |
| Evaluation methods and the Langfuse client | Each person's harness configuration in their system configuration |
| Minimal harness integration glue | Provider and model choices, hooks, settings and installed skills in the harness |

Skills split by audience: skills for improving the system stay here, and skills
for working inside a project belong with the product. A product must be usable
without Cognitive-Assistant.

Cognitive-Assistant consumes `dev-templates` as its own `playbook` flake input
for development. It forwards only the narrow integration packages
`packages.langfuse` and `packages.project` for its prompts dev shell and
provides `packages.turn-check` for its own use; the rest of the product stays
downstream. Projects take the playbook directly from `dev-templates`.

## Why

Maintaining a development-environment distribution, an engineering standards
product, a personal harness configuration and a persona system in one
repository coupled every product to every method change. A better method
should change Cognitive-Assistant; applying it should change the downstream
product. Keeping implementations out also prevents one person's preferences
from becoming assumptions embedded in the methodology.

This supersedes the consolidation boundary in the 2026-12-14
[system map](../../STRATEGY.md) where `dev-templates` moved into the
playbook and harness configuration lived here.

The prompts repository is now public by choice, so the "private prompts
repository" in the table above is the wording at the time of the
decision. See [Where private and public data live](../src/persona-interview.md#where-private-and-public-data-live).
