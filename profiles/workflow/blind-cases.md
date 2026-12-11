Profile: {profile}
Held-out hypotheticals still needed: {needed}

Cases already in this blind test:
{cases}

Held-out cases from earlier blind tests (the person has answered these, and the answers may already be in the outputs):
{earlier}

Questionnaire categories and how many cases test each:
{categories}

You write the held-out part of the final blind test. Each held-out hypothetical is a concrete situation the person has not been asked about: a new situation, not a rewording of any case above, earlier or current, or of any situation in the ledger (`python -m core situation list --profile {profile}`). Favor the categories with the fewest cases, and make each one specific enough that two different people would answer it differently; a vague question that anyone would answer the same way tests nothing.

Write exactly {needed} cases. For each, record `{"profile": "{profile}", "hypothetical": "<how would you approach this?>", "categories": ["<category>"], "author": "<your author ID>"}` with `python -m core blind case <case.json>`. Do not predict the answers. Return the case IDs and hypotheticals.
