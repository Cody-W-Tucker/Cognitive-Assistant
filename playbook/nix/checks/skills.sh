read -ra skills <<<"$PLAYBOOK_SKILLS"
for dir in "${skills[@]}"; do
  name=$(basename "$dir")
  file="$dir/SKILL.md"
  if [ ! -f "$file" ]; then
    echo "skills/$name has no SKILL.md, so no harness can load it." >&2
    exit 1
  fi
  parsed=$(playbook_skill_frontmatter "$file") || exit 1
  if ! jq -e --arg name "$name" '.name == $name' <<<"$parsed" >/dev/null; then
    echo "skills/$name/SKILL.md must open with frontmatter whose name is $name, or harnesses load it under the wrong name." >&2
    exit 1
  fi
  if ! jq -e '.description | test("\\S")' <<<"$parsed" >/dev/null; then
    echo "skills/$name/SKILL.md needs a description; it is all a harness shows before the skill is invoked." >&2
    exit 1
  fi
  case " $MODEL_INVOCABLE_SKILLS " in
    *" $name "*)
      if ! jq -e '."disable-model-invocation" == false' <<<"$parsed" >/dev/null; then
        echo "skills/$name/SKILL.md must set disable-model-invocation: false, because the agent doing the work is the one that notices when to offer it." >&2
        exit 1
      fi
      ;;
    *)
      if ! jq -e '."disable-model-invocation" == true' <<<"$parsed" >/dev/null; then
        echo "skills/$name/SKILL.md must set disable-model-invocation: true. A loop skill runs only when a person invokes it, so the agent doing the work never runs the flywheel in its own session." >&2
        exit 1
      fi
      ;;
  esac
done
