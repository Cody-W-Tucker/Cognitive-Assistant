repository:
let
  declared = builtins.fromJSON (builtins.readFile (repository + "/context.json"));
  directory = intent: if declared.intents ? ${intent} then repository + "/context" else ./context;
  compose = builtins.foldl' (
    text: intent: text + builtins.readFile (directory intent + "/${intent}.md") + "\n"
  ) "";
in
builtins.mapAttrs (_: compose) declared.prompts
