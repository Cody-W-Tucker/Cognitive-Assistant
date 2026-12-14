TEMPLATE_BASE="github:Cody-W-Tucker/Cognitive-Assistant?dir=playbook"

show_help() {
  echo "Usage: project <command> [arguments]"
  echo ""
  echo "Commands:"
  echo "  init <template>       Initialize a flake template in the current directory"
  echo "  new <template> <dir>  Create a new project with the specified template"
  echo "  start <branch> [dir]  Create a worktree from origin's default branch"
  echo "  ship '<what the user asked for>'  Submit committed work to No Mistakes"
  echo "  ship --intent-file <path>          Submit it with a longer intent written to a file"
  echo "  ship                  Reattach to the branch's run after a wait expires"
  echo "  status [pr]           Show a PR's head, what the local branch lacks, and the finish command"
  echo "  finish <pr> <sha>     Squash-merge the reviewed PR head, run after-merge, print cleanup"
  echo "  pr-workflow <sha>     Print a caller for the pinned shared PR gate"
  echo "  update-workflow <sha> Print a caller for the pinned weekly input update"
  echo "  docs-workflow <sha>   Print a caller that builds and publishes the docs book"
  echo "  protect [--status|--apply]  Preview, check or install GitHub protection"
  echo ""
  echo "Available templates:"
  echo "  $PROJECT_TEMPLATES"
}

if [ $# -lt 1 ]; then
  show_help
  exit 1
fi

case "$1" in
  init)
    if [ $# -lt 2 ]; then
      echo "Error: Template name required"
      show_help
      exit 1
    fi
    echo "Initializing $2 template in current directory..."
    nix flake init --template "${TEMPLATE_BASE}#$2"
    echo "Initialized $2 project!"
    echo "Run: direnv allow"
    ;;
  new)
    if [ $# -lt 3 ]; then
      echo "Error: Template name and directory required"
      show_help
      exit 1
    fi
    echo "Creating new $2 project in $3..."
    nix flake new --template "${TEMPLATE_BASE}#$2" "$3"
    echo "Created $2 project in $3"
    echo "Run: cd $3 && direnv allow"
    ;;
  start | ship | status | finish | pr-workflow | update-workflow | docs-workflow | protect)
    command_name=$1
    shift
    case "${1-}" in
      --help | -h) project_usage "$command_name" ;;
      *) "project_${command_name//-/_}" "$@" ;;
    esac
    ;;
  help | --help | -h)
    show_help
    ;;
  *)
    echo "Unknown command: $1"
    show_help
    exit 1
    ;;
esac
