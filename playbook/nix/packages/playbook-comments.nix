{
  astGrep,
  jq,
  script,
  util-linux,
}:
script (
  astGrep
  // {
    name = "playbook-comments";
    runtimeInputs = astGrep.runtimeInputs ++ [
      jq
      util-linux
    ];
    files = astGrep.files ++ [ ../../scripts/comments.sh ];
  }
)
