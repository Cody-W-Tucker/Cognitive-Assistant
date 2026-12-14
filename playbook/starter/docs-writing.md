# Playbook manual writing rules

The No Mistakes `document` step writes `docs/src/`, including the first page and `SUMMARY.md`.
Other agents read the book to learn what users expect, and pass a docs request and its expected behavior to `project ship` rather than editing pages.
When the person explicitly tells you to edit the manual yourself, edit it by these rules and ship it the same way.

The book is built with mdBook from `docs/src/`.
It is the manual for the people who use what this project makes, written from what they asked for, not from the code.
The request behind a change says what they will see and do; the diff only confirms names, keys, commands and addresses.
Never invent behavior or numbers. Use `docs/AGENTS.md` for local terms, page ownership and explicit project exceptions.

## What a page records

A page answers “What should I expect?” A skill answers “How do I do it?”
Start with the user's goal. Describe what they see, what choices they face, and what changes as a result.
Keep setup, configuration, operating procedures and troubleshooting recipes in skill files and their references.
The code, the project's memory and its history hold everything below that: the implementation, decisions and their reasons, benchmarks.

Apply two tests to each sentence:

1. **Is it specific to this project?** Delete general knowledge a capable reader or a model already has.
2. **Does the user experience it?** Delete what only the code experiences: option values, port lists, configuration tables, reasons for a choice. The _Changing it_ table links the files for that.

Mention a command, address or key only when the user encounters it directly and needs it to recognize the experience.
Describe flows across machines or services and results that look like a fault but are intended.

Give one-time cleanup and migration steps directly to the user in conversation. Keep them out of the manual.
Group pages by feature. Name a machine or environment only where the user encounters a difference.

Keep pages atomic: one feature per page, named for what it does for the user.
Do not turn a script or skill into a walkthrough, even if every step has a visible result.
Show a shared component on the page of each feature that uses it, not on a page of its own.

Say each thing once.
Describe each experience on one page, and link there from other pages.
Define a term on the page that uses it; there is no glossary.

Keep instructions for agents in the nearest `AGENTS.md`.
Reserve local READMEs for temporary workarounds with a removal condition.
When agreed behavior changes, update the page in the same change.
A number enters a page only when it is part of what the user expects.

## Page shape

Use this structure for every feature page. End with a **Changing it** table linking each change to its repository file.

| Section | Content |
| --- | --- |
| _(intro)_ | One or two sentences: what the user gets |
| Experience sections | What the user notices, when they have a choice, and how they recognize the outcome |
| Changing it | "To change" → file |

State normal behavior as the result of an action, not as a separate list.
A result the user could mistake for a fault, such as a delay or a missing item, belongs in the description of the action that causes it.
Add a small diagram only for a flow the user experiences across components or machines.

## Style

ASD-STE100 writing rules for a technical reader:

- One term for one thing.
- Descriptions: 25 words or fewer per sentence.
- Active voice, present tense. State the condition before its effect.
- Use tables for lookups. Describe events in the order the user experiences them.
- No filler and no marketing words.

Before handing back a page, check each sentence against both tests and the word limits.
If a section reads like instructions to an operator, leave the procedure to the skill.
Check that the reader can tell what to expect without following a recipe.
Verify who acts, where the user sees the result and what has to happen first.
Distinguish optional offers from failures, and a successful check from a published result.
For a requested correction, compare the revised passage with the reported problem. A successful book build checks links, not claims.

## Mechanics

- **Add a page:** create `docs/src/<name>.md` (kebab-case), list it in `docs/src/SUMMARY.md`, and `git add` it. An unlisted page is not published, and a listed page without a file fails the build.
- **Link to a page:** `[Title](page.md)`, with a heading anchor if needed.
- **Link to a repository file:** a path relative to `docs/src/`, such as `../../flake.nix`. The build rewrites it to a link on the repository's host and fails if the file does not exist.
- **Diagrams:** ` ```mermaid ` blocks.
- **Check:** `playbook-docs check` builds the book and fails on a dead link.
- **Preview:** `nix shell nixpkgs#mdbook nixpkgs#jq --command mdbook serve docs --open`.
