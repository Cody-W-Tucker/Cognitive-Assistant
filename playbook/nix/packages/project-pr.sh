project_error() {
  printf 'project: %s\n' "$*" >&2
  exit 1
}

project_usage() {
  case "$1" in
    start) echo "Usage: project start <branch> [directory]" ;;
    ship) echo "Usage: project ship [--] '<what the user asked for>' | project ship --intent-file <path> | project ship (reattach to the branch's run)" ;;
    status) echo "Usage: project status [PR number]" ;;
    finish) echo "Usage: project finish <PR number> <full reviewed head SHA>" ;;
    pr-workflow) echo "Usage: project pr-workflow <full Cognitive-Assistant commit SHA>" ;;
    update-workflow) echo "Usage: project update-workflow <full Cognitive-Assistant commit SHA>" ;;
    docs-workflow) echo "Usage: project docs-workflow <full Cognitive-Assistant commit SHA>" ;;
    protect) echo "Usage: project protect [--status|--apply]" ;;
  esac
}

project_primary() {
  local entry
  IFS= read -r -d '' entry < <(git worktree list --porcelain -z) ||
    project_error "Run this inside a Git working copy."
  printf '%s\n' "${entry#worktree }"
}

project_start() {
  [ "$#" -ge 1 ] && [ "$#" -le 2 ] || project_error "$(project_usage start)"
  local branch=$1 primary remote_head base target
  if [[ "$branch" == -* ]] || ! git check-ref-format "refs/heads/$branch"; then
    project_error "Use a valid branch name."
  fi
  primary=$(project_primary)
  remote_head=$(git ls-remote --symref origin HEAD)
  if [[ "$remote_head" =~ ^ref:\ (refs/heads/[^[:space:]]+)[[:space:]]+HEAD$'\n' ]]; then
    base=${BASH_REMATCH[1]}
  else
    project_error "origin has no default branch. Push the initial project before starting work."
  fi
  [ "$base" != "refs/heads/$branch" ] || project_error "Use a feature branch, not origin's default branch."
  target=${2:-"${primary}.worktrees/$branch"}
  git fetch origin "$base:refs/remotes/origin/${base#refs/heads/}"
  git worktree add --no-track -b "$branch" -- "$target" "refs/remotes/origin/${base#refs/heads/}"
}

project_ship() {
  local intent=() root primary changes branch status
  if [ "$#" -eq 0 ]; then
    :
  elif [ "${1-}" = --intent-file ]; then
    [ "$#" -eq 2 ] || project_error "$(project_usage ship)"
    [ -f "$2" ] && [ -r "$2" ] || project_error "No readable intent file at $2."
    grep -q '[^[:space:]]' < "$2" || project_error "The intent file $2 is empty; write what the user asked for in it."
    intent=(--intent-file "$(realpath -- "$2")")
  else
    if [ "${1-}" = -- ]; then
      shift
    elif [[ "${1-}" == -* ]]; then
      project_error "$(project_usage ship)"
    fi
    [ "$#" -eq 1 ] && [[ "$1" =~ [^[:space:]] ]] || project_error "$(project_usage ship)"
    intent=(--intent "$1")
  fi
  root=$(git rev-parse --show-toplevel)
  primary=$(project_primary)
  [ "$root" != "$primary" ] || project_error "Use project start and work in the separate working copy."
  branch=$(git symbolic-ref --short --quiet HEAD) || project_error "Use a named feature branch."
  command -v no-mistakes >/dev/null || project_error "Install and initialize No Mistakes first."
  cd "$root"
  if [ "${#intent[@]}" -eq 0 ]; then
    printf 'Reattaching to the No Mistakes run for %s\n' "$branch" >&2
  else
    changes=$(git status --porcelain)
    [ -z "$changes" ] || project_error "Commit your work before submitting it."
    project_catch_up "$branch"
    if [ "${intent[0]}" = --intent-file ]; then
      printf 'Submitting to No Mistakes with the intent in %s\n' "${intent[1]}" >&2
    else
      printf 'Submitting to No Mistakes with intent: %s\n' "${intent[1]}" >&2
    fi
  fi
  status=0
  no-mistakes axi run "${intent[@]}" || status=$?
  no-mistakes axi sync >/dev/null 2>&1 || true
  return "$status"
}

project_catch_up() {
  local branch=$1 pushed
  pushed=$(git ls-remote origin "refs/heads/$branch" 2>/dev/null | cut -f1) || return 0
  [ -n "$pushed" ] || return 0
  git merge-base --is-ancestor "$pushed" HEAD 2>/dev/null && return 0
  no-mistakes axi sync >/dev/null 2>&1 || true
  git merge-base --is-ancestor "$pushed" HEAD 2>/dev/null && return 0
  git fetch -q origin "refs/heads/$branch" ||
    project_error "Could not fetch origin's $branch to bring in the commits No Mistakes pushed."
  pushed=$(git rev-parse FETCH_HEAD)
  if git rebase -q "$pushed" >/dev/null 2>&1; then
    printf 'Brought in the commits on origin'\''s %s and put yours on top of them.\n' "$branch" >&2
    return 0
  fi
  git rebase --abort
  project_error "Your commits conflict with ones on origin's $branch, such as No Mistakes' own fixes, so nothing was submitted and your branch is unchanged. Run git rebase $pushed, resolve the conflicts, then ship again."
}

project_repo() {
  local url
  url=$(git remote get-url origin)
  if [[ "$url" =~ ^(https://github\.com/|git@github\.com:|ssh://git@github\.com/)([[:alnum:]_.-]+/[[:alnum:]_.-]+)$ ]]; then
    printf '%s\n' "${BASH_REMATCH[2]%.git}"
  else
    project_error "Use an origin URL pointing to a repository on github.com."
  fi
}

project_finish() {
  [ "$#" -eq 2 ] && [[ "$1" =~ ^[1-9][0-9]*$ && "$2" =~ ^[0-9a-f]{40}$ ]] ||
    project_error "$(project_usage finish)"
  local repo pr base head primary result worktree
  repo=$(project_repo)
  pr=$(gh api --hostname github.com "repos/$repo/pulls/$1")
  base=$(jq -er '.base.repo.default_branch' <<<"$pr")
  jq -e --arg base "$base" --arg sha "$2" \
    '.state == "open" and (.draft | not) and .base.ref == $base and .head.sha == $sha' <<<"$pr" >/dev/null ||
    project_error "The PR must be open, ready for review, aimed at the default branch, and still at the reviewed SHA."
  head=$(jq -er --arg repo "$repo" 'select((.head.repo.full_name | ascii_downcase) == ($repo | ascii_downcase)) | .head.ref' <<<"$pr") ||
    head=""
  primary=$(project_primary)
  result=$(gh api --hostname github.com --method PUT "repos/$repo/pulls/$1/merge" -f merge_method=squash -f "sha=$2")
  jq -e '.merged == true' <<<"$result" >/dev/null || project_error "GitHub did not merge the PR."
  printf 'Merged https://github.com/%s/pull/%s\n' "$repo" "$1"
  if project_update_primary "$primary" "$base"; then
    project_after_merge "$primary"
  elif [ -f "$primary/flake.nix" ]; then
    printf 'Any after-merge package did not run. Once the main checkout has the merge, run cd %q && nix run .#after-merge if the flake has one.\n' "$primary" >&2
  fi
  worktree=""
  if [ -n "$head" ]; then
    worktree=$(git -C "$primary" worktree list --porcelain |
      awk -v ref="branch refs/heads/$head" '/^worktree /{path=substr($0, 10)} $0 == ref {print path}')
  fi
  if [ -n "$worktree" ]; then
    printf 'The work for this PR is still in %s on %s. Remove both with git -C %q worktree remove %q and git -C %q branch -D %q once it holds nothing the PR lacks; if it does, ask the person.\n' \
      "$worktree" "$head" "$primary" "$worktree" "$primary" "$head"
  fi
}

project_update_primary() {
  local primary=$1 base=$2 current
  current=$(git -C "$primary" symbolic-ref --short --quiet HEAD || true)
  if [ "$current" != "$base" ]; then
    printf 'Left the main checkout at %s on %s; switch it to %s and pull to get the merge.\n' \
      "$primary" "${current:-a detached HEAD}" "$base" >&2
    return 1
  elif git -C "$primary" pull -q --ff-only origin "$base"; then
    printf 'Updated %s in %s to include the merge.\n' "$base" "$primary"
  else
    printf 'Left %s in %s as it was, because Git could not fast-forward it (see above). Resolve that, then run git -C %q pull --ff-only.\n' \
      "$base" "$primary" "$primary" >&2
    return 1
  fi
}

project_after_merge() {
  local primary=$1 exposed
  [ -f "$primary/flake.nix" ] || return 0
  if exposed=$(PROJECT_FLAKE=$primary nix eval --impure --json --expr \
    "((builtins.getFlake (builtins.getEnv \"PROJECT_FLAKE\")).packages.\${builtins.currentSystem} or { }) ? after-merge"); then
    [ "$exposed" = true ] || return 0
    (cd "$primary" && nix run .#after-merge) && return 0
  fi
  printf 'WARNING: the PR is merged, but the after-merge step failed (see above). Retry with cd %q && nix run .#after-merge\n' "$primary" >&2
}

project_status() {
  [ "$#" -le 1 ] && [[ "${1-}" =~ ^([1-9][0-9]*)?$ ]] || project_error "$(project_usage status)"
  local repo branch number pr sha ref tip missing
  repo=$(project_repo)
  if [ -n "${1-}" ]; then
    number=$1
  else
    branch=$(git symbolic-ref --short --quiet HEAD) || project_error "$(project_usage status)"
    number=$(gh api --hostname github.com "repos/$repo/pulls?state=open&head=${repo%%/*}:$branch" --jq '.[0].number // empty')
    [ -n "$number" ] || project_error "No open PR for $branch yet; submit it with project ship."
  fi
  pr=$(gh api --hostname github.com "repos/$repo/pulls/$number")
  sha=$(jq -er '.head.sha' <<<"$pr")
  ref=$(jq -er '.head.ref' <<<"$pr")
  printf 'PR:    https://github.com/%s/pull/%s (%s)\n' "$repo" "$number" \
    "$(jq -r 'if .merged then "merged" elif .state != "open" then .state elif .draft then "draft" else "open" end' <<<"$pr")"
  printf 'Head:  %s\n' "$sha"
  if tip=$(git rev-parse --verify --quiet "refs/heads/$ref^{commit}"); then
    if ! git cat-file -e "$sha^{commit}" 2>/dev/null &&
      ! git fetch -q origin "refs/pull/$number/head" 2>/dev/null; then
      printf 'Could not fetch the head to compare it with the local %s.\n' "$ref"
    else
      missing=$(git log --format='  %h %s' "$tip..$sha")
      if [ -n "$missing" ]; then
        printf 'On the PR but not in the local %s; read them before merging. project ship brings them in under any new commits:\n%s\n' "$ref" "$missing"
      fi
      missing=$(git log --format='  %h %s' "$sha..$tip")
      if [ -n "$missing" ]; then
        printf 'In the local %s but not on the PR; ship them before merging:\n%s\n' "$ref" "$missing"
      fi
    fi
  fi
  if jq -e '.state == "open" and (.draft | not) and .base.ref == .base.repo.default_branch' <<<"$pr" >/dev/null; then
    printf 'Once the person approves this head: project finish %s %s\n' "$number" "$sha"
  else
    printf 'Not ready to finish: the PR must be open, ready for review and aimed at the default branch.\n'
  fi
}

project_pr_workflow() {
  [ "$#" -eq 1 ] && [[ "$1" =~ ^[0-9a-f]{40}$ ]] ||
    project_error "$(project_usage pr-workflow)"
  cat <<EOF
name: Playbook PR
on:
  pull_request:
    types: [opened, edited, reopened, synchronize, ready_for_review]
permissions:
  contents: read
  pull-requests: read
jobs:
  pr-gate:
    name: Playbook PR gate
    uses: Cody-W-Tucker/Cognitive-Assistant/.github/workflows/pr-gate.yml@$1
EOF
}

project_update_workflow() {
  [ "$#" -eq 1 ] && [[ "$1" =~ ^[0-9a-f]{40}$ ]] ||
    project_error "$(project_usage update-workflow)"
  cat <<EOF
name: Update flake inputs
on:
  workflow_dispatch:
  schedule:
    - cron: "0 0 * * 0"
permissions:
  contents: write
  pull-requests: write
jobs:
  update:
    name: Update flake inputs
    uses: Cody-W-Tucker/Cognitive-Assistant/.github/workflows/update-inputs.yml@$1
EOF
}

project_docs_workflow() {
  [ "$#" -eq 1 ] && [[ "$1" =~ ^[0-9a-f]{40}$ ]] ||
    project_error "$(project_usage docs-workflow)"
  cat <<EOF
name: Docs
on:
  push:
    branches: [main]
    paths: ["docs/**", ".github/workflows/docs.yml"]
  pull_request:
    paths: ["docs/**", ".github/workflows/docs.yml"]
  workflow_dispatch:
permissions:
  contents: read
  pages: write
  id-token: write
jobs:
  docs:
    name: Docs
    uses: Cody-W-Tucker/Cognitive-Assistant/.github/workflows/docs.yml@$1
    with:
      publish: \${{ github.event_name != 'pull_request' }}
EOF
}

project_protect() {
  local mode=${1:---plan} repo desired listed id settings
  local name='Playbook PR protection'
  local context='Playbook PR gate / No Mistakes'
  [ "$#" -le 1 ] || project_error "$(project_usage protect)"
  case "$mode" in
    --plan | --status | --apply) ;;
    *) project_error "$(project_usage protect)" ;;
  esac
  desired=$(jq -n --arg name "$name" --arg context "$context" '{
    name: $name, target: "branch", enforcement: "active", bypass_actors: [],
    conditions: {ref_name: {include: ["~DEFAULT_BRANCH"], exclude: []}},
    rules: [
      {type: "deletion"},
      {type: "non_fast_forward"},
      {type: "pull_request", parameters: {
        allowed_merge_methods: ["squash"], required_approving_review_count: 0,
        dismiss_stale_reviews_on_push: false, require_code_owner_review: false,
        require_last_push_approval: false, required_review_thread_resolution: false
      }},
      {type: "required_status_checks", parameters: {
        strict_required_status_checks_policy: false,
        required_status_checks: [{context: $context, integration_id: 15368}]
      }}
    ]
  }')
  if [ "$mode" = --plan ]; then
    printf '%s\n' "$desired"
    return
  fi

  repo=$(project_repo)
  settings=$(gh api --hostname github.com "repos/$repo")
  jq -e '.allow_squash_merge' <<<"$settings" >/dev/null ||
    project_error "Enable squash merges in GitHub settings first."
  listed=$(gh api --hostname github.com --paginate --slurp "repos/$repo/rulesets?includes_parents=false")
  id=$(jq -er --arg name "$name" '[.[][] | select(.name == $name) | .id] |
    if length > 1 then error("multiple Playbook PR rulesets") else .[0] // "" end' <<<"$listed")
  if [ -z "$id" ]; then
    [ "$mode" = --apply ] || project_error "No Playbook PR ruleset on $repo."
    gh api --hostname github.com --method POST "repos/$repo/rulesets" --input - <<<"$desired" >/dev/null
  else
    gh api --hostname github.com "repos/$repo/rulesets/$id" |
      jq -e --argjson expected "$desired" '
        .target == $expected.target and .enforcement == $expected.enforcement and
        .bypass_actors == [] and .conditions.ref_name == $expected.conditions.ref_name and
        ([.rules[].type] | contains(["deletion", "non_fast_forward"])) and
        any(.rules[]; .type == "pull_request" and .parameters.allowed_merge_methods == ["squash"]) and
        any(.rules[]; .type == "required_status_checks" and
          (.parameters.required_status_checks | contains($expected.rules[3].parameters.required_status_checks)))
      ' >/dev/null || project_error "The existing ruleset differs from the baseline or cannot be fully read. Review it on GitHub; it was not overwritten."
  fi

  if [ "$mode" = --apply ]; then
    gh api --hostname github.com --method PATCH "repos/$repo" -F delete_branch_on_merge=true >/dev/null
  else
    jq -e '.delete_branch_on_merge' <<<"$settings" >/dev/null ||
      project_error "Enable automatic branch deletion in GitHub settings."
  fi
  printf 'Playbook PR ruleset is active on %s.\n' "$repo"
}
