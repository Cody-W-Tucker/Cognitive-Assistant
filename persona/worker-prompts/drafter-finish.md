Finish an interrupted candidate for profile {profile}.
`{candidate}` has no `<!-- ca-candidate-complete -->` last line, so its drafter may have stopped partway.
Read `{draft_prompt}`, then read the candidate. If it is a complete human profile that follows the draft prompt, append `<!-- ca-candidate-complete -->` as its last line. Otherwise rewrite the whole file at the same path as a complete, distinct candidate, ending with that line.

Never read `$CA_HOME/workspaces/{profile}/data/blind-test-notes.md`: those answers test the outputs and must not shape them.

Return one line only: the path you wrote, or the error that stopped you.
