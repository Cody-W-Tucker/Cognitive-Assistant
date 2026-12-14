# Update flake inputs every week

The playbook ships a reusable GitHub workflow that updates a project's flake inputs, runs the project's check on the new lock and opens a pull request. When the check fails, the pull request opens as a draft that lists the updated inputs, the builds that failed and the end of the check's log, so whoever picks it up starts from what broke instead of rerunning the update.

This is a one-time opt-in, like the PR gate.

## Apply it

1. Run `project update-workflow <full-dev-templates-commit-SHA>` and save the output as `.github/workflows/update-inputs.yml`. The caller runs every Sunday at 00:00 UTC and on demand.
2. When `nix flake check` does not prove the project, pass the command that does as `with: check:`, such as a script that builds every host.
3. For private flake inputs, add a repository secret with read access and pass it as `secrets: nix-access-tokens: github.com=${{ secrets.<NAME> }}`. The value is written to Nix's configuration on the runner, never to the log.
4. The pull request comes from `github-actions[bot]` on `update/flake-lock` (change it with `with: branch:`). A project that requires the shared PR gate exempts exactly that author and branch in its `playbook-pr.yml` caller, updating the `head.ref` value to match a custom branch:

   ```yaml
   with:
     exempt-authors: ${{ github.event.pull_request.head.repo.full_name == github.repository && github.event.pull_request.head.ref == 'update/flake-lock' && 'github-actions[bot]' || '' }}
   ```

5. Remove any older scheduled update job once the new one has opened a pull request.

## What changes for the project

- A pull request opened with the workflow's token does not trigger the project's other pull request workflows; the check inside the update job is what proves the lock, so pick it with care.
- A failing update leaves a red run and a draft pull request; nothing merges on its own.
