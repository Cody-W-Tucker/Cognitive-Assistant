---
name: playbook-prune
description: Audit agent instructions, skills and docs, replace prose with checks, and run a blinded context ablation to decide what to delete.
disable-model-invocation: true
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

Draft a minimal root router: use the exact trigger, helper or rule ID, pitfall and destination. Follow links from the root to every surviving vocabulary and rule doc. Preserve mandatory delivery and external boundaries in every arm.

## Blind the comparison

1. Pick one or two real, representative changes with runnable checks. Before seeing outputs, freeze the tasks, covered instructions, time/tool limits, worker and judge families, eight binary probe points and two binary judge points per task in a timestamped scratch manifest. Reserve the probes and answers for grading. Use the decision rule below without retuning it.
2. Export one clean tracked tree with enforcement in place and original text restored. Strip Git metadata, branch and revision clues, history, caches, answers and escaping links identically. Preserve functional dependency pins. Make A (full original text), B (router plus domain candidates), C (minimal root only). Compare file hashes and modes; allow differences only at manifest text paths. Run baseline probes in each export; repair broken fixtures before scoring.
3. Randomize opaque run IDs and order. Keep the key outside worker and judge access. For each task run **three fresh workers per arm** (nine per task), same prompt, model, settings and budget. Give each an independent disposable sandbox with only its export and required tools. Disable inherited instructions, memory, sibling access and history retrieval. Capture injected context, actual file reads including shell reads, usage, final diff and artifacts separately.
4. Grade the result against frozen external probes. Give a fresh judge from a different model family only the task rubric and shuffled, neutrally labeled diffs or artifacts. Strip identifying paths and metadata without changing the substance. No transcripts, source tree, condition key or probe scores. Lock grades before unblinding. Audit traces for leaks, separating injected, opened, unopened and unknown. Replace contaminated runs under the frozen protocol; count genuine task failures.
5. If isolation, trace evidence, independent judging or complete scoring is unavailable, report the gap and defer empirical deletions. Never substitute a self-grade or count an unread file as evidence of harm.

## Decide and report

Join grades to the private key as CSV `task,run,arm,probes,judge` with unique run IDs. Run `python3 <skill-dir>/scripts/score.py < "$scratch/grades.csv"`. Per task start with C; consider B then A, replacing the winner only for a median gain of at least **2/10**. Retain the smallest tested set covering all task winners. Delete losing additions within the tested scope. A group win cannot credit a single file; isolate disputed subsets in another preregistered comparison.

Turn recurring failures into checks, rerun the project gates and link checks, stage the intended changes and repeat the inventory. Report before/after files, LOC and bytes by bucket, evidence and exceptions, every run and median, judge family, winner, unopened paths, measured input and cached tokens per arm and savings. Separate estimates from measured usage. Return the private evidence location to the person.
