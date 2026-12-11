Profile: {profile}
Unlinked current evidence:
{evidence}

Create a situation draft from the evidence. Cite relevant current evidence IDs, explain the translation and reason, and set each direction's status to `needs research` unless its findings are already supported. Use grade `0` and grade_reason `pending compilation`; do not grade the situation. Use `python -m core situation template` and `python -m core situation add`. Return the situation ID. The workflow will gather any needed direction briefs and then dispatch a separate compass compiler.
