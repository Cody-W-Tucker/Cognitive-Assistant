# Agents may edit the manual when the person says so

The No Mistakes `document` step still writes the manual by default, but a person who explicitly tells their agent to edit a page now gets that edit, made by the same writing rules and shipped through `project ship`.
Before, the instructions forbade it even then, so a correction the person asked for waited on a Document run that could report success without changing anything.

## Apply it

1. Update the playbook input so `playbook-docs rules` serves the new opening of the writing standard.
2. If the project kept the seeded `## Making changes` section in `AGENTS.md`, take its manual sentence from `starter/agents/AGENTS.md`, which lets the agent edit pages when the person explicitly says so.
3. If the project's own `AGENTS.md` forbids hand edits to `docs/src/` even on request, reword it the same way.
