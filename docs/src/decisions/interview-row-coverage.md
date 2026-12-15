# Interview coverage is recorded by questionnaire row

Superseded 2026-12-11 by [the interview and situation discovery loop](interview-situation-loop.md): questionnaire categories seed situations, and no answer is tracked against rows.

Interview questions are composed by category rather than asked one-for-one.
The evidence subagent marks every questionnaire row substantively answered by
each notes entry. Row IDs are stable slugs of `Category/Goal`; except for an
explicit none record below, an entry counts
as covered only when it has both evidence and an interview coverage record.

An entry that substantively answers no questionnaire row (a skip, refusal, or
procedural aside) is recorded explicitly with `interview answered --none
--reason`, stored as a coverage record with zero rows plus the reason. Such a
none record counts as coverage for that notes entry on its own, so no evidence
record is required for it.
