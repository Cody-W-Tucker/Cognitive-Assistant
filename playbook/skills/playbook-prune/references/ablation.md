# Blinded comparison

Keep the ledger, snapshots, prompts and results outside the checkout, in the scratch directory the inventory used.

## Run it

1. Pick one or two real, representative changes with runnable checks. Before seeing outputs, freeze the tasks, covered instructions, time/tool limits, worker and judge families, eight binary probe points and two binary judge points per task in a timestamped scratch manifest. Reserve the probes and answers for grading. Use the decision rule below without retuning it.
2. Export one clean tracked tree with enforcement in place and original text restored. Strip Git metadata, branch and revision clues, history, caches, answers and escaping links identically. Preserve functional dependency pins. Make A (full original text), B (router plus domain candidates), C (minimal root only). Compare file hashes and modes; allow differences only at manifest text paths. Run baseline probes in each export; repair broken fixtures before scoring.
3. Randomize opaque run IDs and order. Keep the key outside worker and judge access. For each task run **three fresh workers per arm** (nine per task), same prompt, model, settings and budget. Give each an independent disposable sandbox with only its export and required tools. Disable inherited instructions, memory, sibling access and history retrieval. Capture injected context, actual file reads including shell reads, usage, final diff and artifacts separately.
4. Grade the result against frozen external probes. Give a fresh judge from a different model family only the task rubric and shuffled, neutrally labeled diffs or artifacts. Strip identifying paths and metadata without changing the substance. No transcripts, source tree, condition key or probe scores. Lock grades before unblinding. Audit traces for leaks, separating injected, opened, unopened and unknown. Replace contaminated runs under the frozen protocol; count genuine task failures.
5. If isolation, trace evidence, independent judging or complete scoring is unavailable, report the gap and keep the disputed text. Never substitute a self-grade or count an unread file as evidence of harm.

## Score it

Join grades to the private key as CSV `task,run,arm,probes,judge` with unique run IDs. Run `python3 <skill-dir>/scripts/score.py < "$scratch/grades.csv"`. Per task start with C; consider B then A, replacing the winner only for a median gain of at least **2/10**. Retain the smallest tested set covering all task winners. Delete losing additions within the tested scope. A group win cannot credit a single file; isolate disputed subsets in another preregistered comparison.
