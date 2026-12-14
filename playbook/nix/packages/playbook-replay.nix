{
  pkgs,
  astGrep,
  script,
  ...
}:
script (
  astGrep
  // {
    name = "playbook-replay";
    runtimeInputs =
      astGrep.runtimeInputs
      ++ (with pkgs; [
        jq
        sqlite
        util-linux
      ]);
    files = astGrep.files ++ [
      ../../scripts/lib/languages.sh
      ../../scripts/replay.sh
    ];
  }
)
