Draft one distinct candidate for profile {profile}.
Read `{draft_prompt}` and save the candidate as `{run_dir}/candidate-<unique-label>.md`.
Candidates still needed: {remaining}. Labels already used: {labels}.
Use the source evidence, preserve uncertainty, and write a complete human profile.
Make `<!-- ca-candidate-complete -->` the file's last line, and add it only once the whole profile is written: a candidate without it counts as interrupted.

Never read `workspaces/{profile}/data/blind-test-notes.md`: those answers test the outputs and must not shape them.

Return one line only: the path you wrote, or the error that stopped you.
