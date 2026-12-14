cd "$PLAYBOOK_CHECKS"
ast-grep test --skip-snapshot-tests
status=0
while read -r file; do
  if [ -z "$(rule_meta "$file" lesson)" ]; then
    echo "checks/$file has no metadata.lesson, so a project cannot tell which lesson it carries or send a change to it home." >&2
    status=1
  fi
  if [ -n "$(rule_meta "$file" playbook)" ]; then
    echo "checks/$file carries metadata.playbook; playbook-rules stamps it when a project copies the rule, so the master never does." >&2
    status=1
  fi
done < <(rule_files rules)
[ "$status" -eq 0 ] || exit "$status"

findings() {
  grep -c "error\[$1\]" <<<"$2" || true
}

cd "$TMPDIR"
git init -q project
(
  cd project
  printf '# fixture\n{}\n' >probe.nix
  playbook-rules init nix
  test ! -e checks/rules
  test ! -e checks/sgconfig.yml
  grep -qx '  - nix' checks/playbook.yml
  output=$(playbook-lint probe.nix 2>&1) || true
  [ "$(findings no-comments-nix "$output")" -eq 1 ]

  playbook-rules take no-comments-nix
  grep -q '^  playbook: ' checks/rules/nix/no-comments-nix.yml
  test -f checks/tests/nix/no-comments-nix-test.yml
  sed -i 's/^severity: error$/severity: warning/' checks/rules/nix/no-comments-nix.yml
  output=$(playbook-lint probe.nix 2>&1) || true
  [ "$(findings no-comments-nix "$output")" -eq 0 ]
  [[ "$output" == *'warning[no-comments-nix]'* ]]
  playbook-rules status --tsv | grep -q $'^modified\tno-comments-nix\t'
  playbook-rules drop no-comments-nix
  test ! -e checks/rules

  if playbook-rules off no-comments-nix 2>/dev/null; then
    echo "playbook-rules switched a rule off without a reason" >&2
    exit 1
  fi
  playbook-rules off no-comments-nix this fixture keeps its comments
  playbook-lint probe.nix
  playbook-rules status --tsv | grep -q $'^off\tno-comments-nix\t'
  sed -i 's/: ".*"$/: ""/' checks/playbook.yml
  if output=$(playbook-lint probe.nix 2>&1); then
    echo "playbook-lint accepted a rule switched off without a reason" >&2
    exit 1
  fi
  [[ "$output" == *'switched off without saying why'* ]]
  playbook-rules on no-comments-nix
  playbook-rules off no-comments-nix 'a "quoted" reason: kept'
  [ "$(declared_off | cut -f1-2)" = $'no-comments-nix\ta "quoted" reason: kept' ]
  [ -n "$(declared_off | cut -f3)" ]
  sed -i '/^    playbook: /d' checks/playbook.yml
  playbook-rules status --tsv | grep -q $'^off-behind\tno-comments-nix\t'
  playbook-rules on no-comments-nix
  playbook-rules off no-comments-nix 'a "quoted" reason: kept'
  playbook-rules status --tsv | grep -q $'^off\tno-comments-nix\t'
  git add .
  git -c user.name=Playbook -c user.email=playbook@example.invalid commit -qm 'Keep comments'
)
git clone -q project checkout
(
  cd checkout
  playbook-rules init bash nix
  if grep -q bash checks/playbook.yml; then
    echo "playbook-rules init changed a baseline the project had already named" >&2
    exit 1
  fi
  playbook-lint probe.nix
)

cd "$TMPDIR"
git init -q parallel
(
  cd parallel
  printf 'echo hi\n' >run.sh
  git add .
  playbook-rules init bash
  if playbook-rules off no-comments-bash $'a\treason' 2>/dev/null; then
    echo "playbook-rules switched a rule off with a tab in its reason, which splits status --tsv" >&2
    exit 1
  fi
  playbook-rules off no-checker-suppression-bash first reason
  playbook-rules on no-checker-suppression-bash &
  first=$!
  playbook-rules off no-comments-bash second reason &
  second=$!
  wait "$first"
  wait "$second"
  playbook-rules take no-checker-suppression-bash &
  first=$!
  playbook-rules take no-checker-suppression-bash &
  second=$!
  wait "$first"
  wait "$second"
  playbook-rules status --tsv >status.tsv
  grep -q $'^off\tno-comments-bash\t' status.tsv
  grep -q $'^same\tno-checker-suppression-bash\t' status.tsv
)

cd "$TMPDIR"
git init -q legacy
(
  cd legacy
  mkdir -p checks/rules/nix checks/tests/nix checks/rules/bash checks/tests/bash
  printf 'ruleDirs:\n  - rules\ntestConfigs:\n  - testDir: tests\n' >checks/sgconfig.yml
  for id in no-comments-nix no-comments-bash; do
    language=${id##*-}
    cp "$PLAYBOOK_CHECKS/rules/$language/$id.yml" "checks/rules/$language/"
    cp "$PLAYBOOK_CHECKS/tests/$language/$id-test.yml" "checks/tests/$language/"
    chmod u+w "checks/rules/$language/$id.yml" "checks/tests/$language/$id-test.yml"
    rule_stamp "checks/rules/$language/$id.yml" "$(rule_hash "checks/rules/$language/$id.yml")" "$(file_hash "checks/tests/$language/$id-test.yml")"
  done
  sed -i 's/^severity: error$/severity: warning/' checks/rules/bash/no-comments-bash.yml
  printf '# fixture\n{}\n' >probe.nix
  git add .
  playbook-rules migrate
  test ! -e checks/rules/nix
  test -f checks/rules/bash/no-comments-bash.yml
  grep -qx '  - nix' checks/playbook.yml
  grep -qx '  - bash' checks/playbook.yml
  test -f checks/sgconfig.yml
  output=$(playbook-lint probe.nix 2>&1) || true
  [ "$(findings no-comments-nix "$output")" -eq 1 ]
  grep -q '^    reason: "not carried when this project moved' checks/playbook.yml
)

cd "$TMPDIR"
git init -q fit
cd fit
mkdir -p checks/rules checks/tests docs vendored .agents/skills/demo
printf 'ruleDirs:\n  - rules\ntestConfigs:\n  - testDir: tests\n' >checks/sgconfig.yml
sed 's/^language: nix$/language: nix\nignores: ["vendored\/**"]/' "$PLAYBOOK_CHECKS/rules/nix/no-comments-nix.yml" >checks/rules/no-comments-nix.yml
cp "$PLAYBOOK_CHECKS/tests/nix/no-comments-nix-test.yml" checks/tests/
printf '# a comment\necho hi\n' >script.sh
printf '{ }\n' >probe.nix
directive=ast-grep-ignore
printf 'Never write # %s in code.\n' "$directive" >docs/lint.md
printf -- '---\nname: demo\ndescription: A demo.\n---\n# %s\n' "$directive" >.agents/skills/demo/SKILL.md
printf '{ a = 1; /* %s */ }\n' "$directive" >vendored/upstream.nix
git add .
output=$(playbook-fit)
[[ "$output" == *"covered  nix"* ]]
[[ "$output" == *"open     bash (this project does not load the playbook's no-comments-bash"* ]]
playbook-lint
ast-grep test --config checks/sgconfig.yml --update-all >/dev/null
test -s checks/tests/__snapshots__/no-comments-nix-snapshot.yml
playbook-lint
sed -i '0,/start: [0-9]*/s//start: 999/' checks/tests/__snapshots__/no-comments-nix-snapshot.yml
if output=$(playbook-lint 2>&1); then
  echo "playbook-lint passed a rule whose output no longer matches its snapshot" >&2
  exit 1
fi
[[ "$output" == *"no longer matches its snapshot"* ]]
rm -r checks/tests/__snapshots__
printf '{ a = 1; }\n# %s\n' "$directive" >banned.nix
if output=$(playbook-lint 2>&1); then
  echo "playbook-lint let an ast-grep-ignore through in a file a rule checks" >&2
  exit 1
fi
[[ "$output" == *"banned.nix:2:"* ]]
[[ "$output" != *"docs/lint.md:1:"* && "$output" != *"vendored/upstream.nix:1:"* ]]
rm banned.nix

printf '# kept\n{ }\n' >probe.nix
ledger=$TMPDIR/ledger.json
playbook-comments inventory probe.nix >"$ledger"
jq -e 'length == 1 and .[0].kept == null' "$ledger" >/dev/null
jq '.[0] += {outcome: "decision", where: "docs/missing.md", kept: "Kept in the decisions."}' "$ledger" >"$ledger.new"
if output=$(playbook-comments verify "$ledger.new" 2>&1); then
  echo "playbook-comments accepted a where that resolves nowhere" >&2
  exit 1
fi
[[ "$output" == *"no file in the project"* ]]
jq '.[0] += {outcome: "decision", where: "memory: decision-42", kept: ""}' "$ledger" >"$ledger.new"
if playbook-comments verify "$ledger.new" 2>/dev/null; then
  echo "playbook-comments accepted a decision that says nothing about what was kept" >&2
  exit 1
fi
for where in "memory: decision-42" "docs/lint.md:1" "docs/lint.md#lint" "https://example.org/issues/1"; do
  jq --arg where "$where" '.[0] += {outcome: "decision", where: $where, kept: "Nix files carry no comments."}' "$ledger" >"$ledger.new"
  playbook-comments verify "$ledger.new" >/dev/null
done
playbook-comments show "$ledger.new" | grep -q 'kept    | Nix files carry no comments.'

cd "$TMPDIR"
git init -q skills
(
  cd skills
  mkdir -p skills/good skills/colon skills/bare skills/untyped
  printf -- '---\nname: good\ndescription: "Use when: a value holds a colon."\n---\nBody.\n' >skills/good/SKILL.md
  git add .
  playbook-lint

  printf -- '---\nname: colon\ndescription: Use when: a value holds a colon.\n---\n' >skills/colon/SKILL.md
  playbook-lint
  git add .
  if output=$(playbook-lint 2>&1); then
    echo "playbook-lint passed a SKILL.md whose frontmatter is not valid YAML" >&2
    exit 1
  fi
  [[ "$output" == *"skills/colon/SKILL.md:3: the frontmatter is not valid YAML"*"Quote the value"* ]]
  [[ "$output" != *"skills/good/"* ]]
  playbook-lint skills/good
  git rm -qf skills/colon/SKILL.md

  printf 'Body.\n' >skills/bare/SKILL.md
  printf -- '---\nname: untyped\ndescription: [a list]\n---\n' >skills/untyped/SKILL.md
  git add .
  if output=$(playbook-lint 2>&1); then
    echo "playbook-lint passed a SKILL.md without frontmatter" >&2
    exit 1
  fi
  [[ "$output" == *"skills/bare/SKILL.md:1: this skill has no frontmatter"* ]]
  [[ "$output" == *"skills/untyped/SKILL.md:1: the frontmatter must be a mapping"* ]]
  rm -rf .git
  if playbook-lint 2>/dev/null; then
    echo "playbook-lint skipped SKILL.md files in a tree without git" >&2
    exit 1
  fi
)
