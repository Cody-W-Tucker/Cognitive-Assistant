# Example: a coherence run on the playbook

The first run read the playbook's own rules: its strategy, its instruction file, eight skills with their references, nine lessons, twelve update notes, five rule messages, the seeded delivery section and eleven template instruction files, about 2,100 lines.

## What each pass found

- **References.** 335 names in backticks; one pointed nowhere: the instruction file told contributors to follow the pattern in a template's `flake.nix` for special tooling, and listed notes for two templates. `git log -S` showed one change had removed both templates and left all three lines behind.
- **Facts about the project.** The instruction file said templates carry no lock files; nine templates committed one. Its note on the Node template listed a tool the template no longer installed.
- **Antecedents.** The no-comments message sends a reason "where AGENTS.md says the project records decisions". Ten templates name that place; the Next.js template did not, and neither did the delivery section seeded into a project that adopts the rules into its own files.
- **Two readings.** Both found that two update notes of the same date disagreed: the first told projects to build a probe with a library function, the second said that function was gone, and the update skill ordered notes only by date. Both found that the bootstrap guide sent the agent to the verify skill, whose description allowed it only when the person asks for verification work. The person chose which rule won.
- **Pointedness.** Every "aligns" clause was served; the one about changing a check in small comparable steps by only six rules. Both "resist" clauses had enforcing rules. The 37 rules in the second half of the instruction file served none, and three of the faults sat there: that half was written before the playbook's vision.

## What did not work

A solver over model-typed rules found nothing: 661 rules came out as 559 different actions, so no two said the same thing in the same words, while the readings found two real conflicts.
Names a model extracted as references were mostly wrong; the names in backticks were the reliable ones.
A first reading returned one finding each time until sent back to go file by file.
