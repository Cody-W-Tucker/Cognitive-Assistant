Profile: {profile}
Current evidence:
{evidence}

You are a producer. Create a situation draft from the evidence. Cite relevant current evidence IDs, explain the translation and reason, and set each direction's status to `needs research` unless its findings are already supported. Hypothetical evidence never goes in South. List in `open_questions` what only the person can answer that would settle the situation. Use grade `0` and grade_reason `pending compilation`; do not grade the situation. Use `python -m core situation template` and `python -m core situation add`. Return the situation ID and its open questions. A separate verifier compiles it.
