# Python runtime decisions

## CLI dispatch

The Python CLI keeps bootstrap stages behind a shared requirement check and
lazy-loads stage modules only when their command runs. `review-queue` remains
an independent Langfuse consumer for routing-mode labels; it is not a session
learning pipeline.
