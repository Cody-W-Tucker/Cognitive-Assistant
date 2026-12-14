{ astGrep, script }:
script (
  astGrep
  // {
    name = "playbook-lsp";
    files = astGrep.files ++ [ ../../scripts/lsp.sh ];
  }
)
