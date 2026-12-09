# Python runtime decisions

## Journal compatibility

The journal reader continues to accept `artifact_compiled` records even though
the current runtime no longer emits them. Existing journals are durable user
state, so removing a historical event type from the reader would make those
records unreadable.

Journal payloads may contain identifiers and counts that include a raw stem
only when the key has an explicitly safe reference suffix (`_id`, `_ids`,
`_count`, `_counts`, `_ref`, or `_refs`). Those fields are references, not raw
session content; all other content remains subject to the journal's forbidden
key checks.

## Generation attribution

Each SOUL generation records its parent, added and removed experience record
IDs, and whether the bootstrap changed. Outcome evaluation uses this lineage to
attribute a regression to the records introduced by the generation rather
than to unrelated earlier or later changes.

When the current generation adds no records and does not change the bootstrap,
outcome evaluation walks back to the nearest generation that did. The sessions
from those unchanged generations ran with the same records, so they are pooled
as evidence for that change. A settled verdict stops the walk; settled results
are not reopened by later unchanged generations.
