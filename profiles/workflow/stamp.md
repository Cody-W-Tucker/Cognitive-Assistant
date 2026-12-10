Stamp: {stamp}
Targets: {targets}

Place the exact current stamp in each generated artifact required by doctor. Run `python -m core doctor --stamp` to obtain the stamp and `python -m core doctor --stage compile` to verify. Replace any existing `<!-- ca-compiled: ... -->` stamp in each target so each file carries exactly one stamp as its last line.
