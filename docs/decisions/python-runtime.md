# Python runtime decisions

The Python CLI is intentionally limited to deterministic support for the
harness workflow: `situation` validates, grades and stores append-only records
under CA home; `doctor` reports missing or stale inputs and suggests the next
workflow skill. `list-profiles` prints registered profile names.

The CLI does not gather evidence, compile personas, call models, or access
external services. The harness agent uses the workflow skills for those jobs.
