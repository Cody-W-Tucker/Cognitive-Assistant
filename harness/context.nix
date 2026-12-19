repository:
let
  declared = builtins.fromJSON (builtins.readFile (repository + "/context.json"));
  compose = builtins.foldl' (
    text: intent: text + builtins.readFile (repository + "/context/${intent}.md") + "\n"
  ) "";
in
builtins.mapAttrs (_: compose) declared.prompts
