---
name: playbook-prune
description: Audit agent instructions, skills and docs, replace prose with checks, and delete what the code or a check already says.
disable-model-invocation: true
internal: true
---

# Prune

Work in the invoking project's change route. Keep the ledger, snapshots, prompts and results outside the checkout. Start in a fresh session if you wrote the instructions under review.

## Account for every file

From the repo root run `python3 <skill-dir>/scripts/inventory.py > "$scratch/before.json"` with an absolute private scratch directory. It measures tracked working files, Git dates and likely referring paths. Check `git ls-files -s` for links, submodules and missing files; add custom instruction locations, generated routes, editor globs, harness auto-loads and references the literal scan missed. Distinguish PR screenshots from product assets. Verify the audience and consumers of published docs, fixtures and vendored content before proposing removal.

Read every candidate. Record a primary bucket per file, split mixed passages, and give each a disposition and evidence:

| Bucket | Evidence required |
| --- | --- |
| Dead plan, archive or PR screenshot | Match each open item to shipped code or a live tracker issue. Keep unresolved items if the tracker is unavailable or work is missing. Once accounted for, delete; Git preserves the history. |
| Restatement | Point to the type, schema, implementation or passing check that already answers it. Delete the duplicate. |
| Enforceable | Name the failing example, enforcement point and passing counterexample. |
| Keep candidate | Identify the taste/design/copy judgment, surprising trap or decision rationale, or external operations boundary a reader cannot recover from code. |

## Enforce before deleting

Use `playbook-extract` for rule ownership and lesson records. Prefer types and existing linters, then a focused AST rule or CI probe. Show the violation fails and a valid case passes through the actual pipeline. Land checks before removing their prose.

Remove directions to append per-PR summaries.

Draft a minimal root router: use the exact trigger, helper or rule ID, pitfall and destination. Follow links from the root to every surviving vocabulary and rule doc. Preserve mandatory delivery and external boundaries.

## Decide

Delete a passage once its bucket's evidence is in the ledger: shipped or accounted-for plans, restatements, and prose a passing check now carries.
Keep a passage when its value rests on judgment a reader cannot recover from the code.
Show the person any passage you cannot settle from evidence, with the case for each side.
When they want it tested, follow [the blinded comparison](references/ablation.md); it costs at least nine worker runs per task, so use it only for text that is loaded often or disputed.

## Report

Turn recurring failures into checks, rerun the project gates and link checks, stage the intended changes and repeat the inventory. Report before/after files, LOC and bytes by bucket, with evidence and exceptions, and where the private ledger is. If a comparison ran, add every run and median, judge family, winner, unopened paths and measured tokens per arm. Separate estimates from measured usage.
