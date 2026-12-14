{ astGrep, script }:
script (
  astGrep
  // {
    name = "playbook-lint";
    files = astGrep.files ++ [ ../../scripts/lint.sh ];
  }
)
