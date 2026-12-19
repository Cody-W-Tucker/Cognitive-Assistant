repository:
let
  directory =
    if builtins.pathExists (repository + "/harness/context.json") then
      repository + "/harness"
    else
      repository;
  declared = builtins.fromJSON (builtins.readFile (directory + "/context.json"));
  compose = builtins.foldl' (
    text: intent: text + builtins.readFile (directory + "/context/${intent}.md") + "\n"
  ) "";
in
builtins.mapAttrs (_: compose) declared.prompts
