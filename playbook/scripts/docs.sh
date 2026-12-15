usage() {
  cat <<'EOF'
Usage: playbook-docs init
       playbook-docs rules
       playbook-docs check

init   Seed docs/ with the playbook's book once: local instructions in
       docs/AGENTS.md, book.toml, a first page, the link checker and
       diagram support. The project owns the copies afterwards. Prints
       the pipeline instructions and the flake check to add.
rules  Print the locked writing standard followed by this project's docs/AGENTS.md.
check  Build the book and fail on a dead link to a page or a repository file.
EOF
}

docs_error() {
  printf 'playbook-docs: %s\n' "$*" >&2
  exit 1
}

docs_root() {
  if [ -f docs/book.toml ]; then
    pwd -P
    return
  fi
  git rev-parse --show-toplevel 2>/dev/null || pwd -P
}

github_url() {
  local remote path
  remote=$(git remote get-url origin 2>/dev/null) || return 0
  case "$remote" in
    git@github.com:*) path=${remote#git@github.com:} ;;
    ssh://git@github.com/*) path=${remote#ssh://git@github.com/} ;;
    https://github.com/*) path=${remote#https://github.com/} ;;
    *) return 0 ;;
  esac
  printf 'https://github.com/%s\n' "${path%.git}"
}

default_branch() {
  local head
  head=$(git symbolic-ref -q --short refs/remotes/origin/HEAD 2>/dev/null) || head=origin/main
  printf '%s\n' "${head#origin/}"
}

docs_init() {
  local root name url branch
  root=$(git rev-parse --show-toplevel 2>/dev/null) ||
    docs_error "run it inside the project's Git repository."
  cd "$root"
  if [ -d docs ] && [ -n "$(ls -A docs)" ]; then
    docs_error "docs/ already has files; init seeds a new book once and never overwrites one."
  fi
  mkdir -p docs
  cp -R "$PLAYBOOK_DOCS/." docs/
  chmod -R u+w docs
  name=$(basename "$root")
  url=$(github_url)
  branch=$(default_branch)
  {
    printf '[book]\ntitle = "%s"\nlanguage = "en"\nsrc = "src"\n\n' "$name"
    printf '[build]\ncreate-missing = false\n\n'
    printf '[preprocessor.source-links]\ncommand = "bash source-links.sh"\nbranch = "%s"\n\n' "$branch"
    printf '[output.html]\n'
    if [ -n "$url" ]; then
      printf 'site-url = "/%s/"\n' "${url##*/}"
      printf 'git-repository-url = "%s"\n' "$url"
      printf 'edit-url-template = "%s/edit/%s/docs/{path}"\n' "$url" "$branch"
    fi
    printf 'additional-js = ["mermaid-init.js"]\nadditional-css = ["diagrams.css"]\n'
  } >docs/book.toml
  printf 'book/\n' >docs/.gitignore
  git add docs
  cat <<EOF
Seeded docs/ and staged it. Include what users do in the project ship intent.
Make sure the root AGENTS.md assigns docs/src/ to the No Mistakes document
step, including the first page, unless the person explicitly tells the agent
to edit pages itself. Keep only
project-specific guidance in docs/AGENTS.md. The locked playbook supplies the standard.

Add the document and review instructions to .no-mistakes.yaml:

$(cat "$PLAYBOOK_DOCS_PIPELINE")

Add a flake check, so nix flake check fails on a dead link:

  docs = pkgs.runCommandLocal "docs" { } ''
    cd \${self}
    \${inputs.playbook.packages.\${system}.playbook-docs}/bin/playbook-docs check
    touch \$out
  '';

Publish it with the caller that project docs-workflow <Cognitive-Assistant-commit-SHA> prints.
EOF
}

docs_rules() {
  local file
  file=$(docs_root)/docs/AGENTS.md
  [ -f "$file" ] || docs_error "missing docs/AGENTS.md; add the project's manual instructions."
  cat "$PLAYBOOK_DOCS_WRITING"
  printf '\n'
  cat "$file"
}

docs_check() {
  local root out
  root=$(docs_root)
  [ -f "$root/docs/book.toml" ] || docs_error "no docs/book.toml here; run playbook-docs init first."
  out=$(mktemp -d)
  trap 'rm -rf -- "$out"' EXIT
  mdbook build "$root/docs" --dest-dir "$out"
}

case "${1:-}" in
  init) docs_init ;;
  rules) docs_rules ;;
  check) docs_check ;;
  -h | --help) usage ;;
  *)
    usage >&2
    exit 2
    ;;
esac
