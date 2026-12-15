let
  inherit (builtins.fromJSON (builtins.readFile ./context.json)) prompts;
  compose = builtins.foldl' (
    text: intent: text + builtins.readFile (./context + "/${intent}.md") + "\n"
  ) "";
in
builtins.mapAttrs (_: compose) prompts
// {
  explore-agent = builtins.readFile ./context/explore-agent.md;
}
