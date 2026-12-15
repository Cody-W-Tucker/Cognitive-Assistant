{ lib }:
workspaces:
let
  directories =
    path: builtins.attrNames (lib.filterAttrs (_: type: type == "directory") (builtins.readDir path));
  categorized = workspaces + "/skills";
  files = lib.listToAttrs (
    lib.concatMap (
      category:
      map (name: {
        inherit name;
        value = builtins.readFile (categorized + "/${category}/${name}/SKILL.md");
      }) (directories (categorized + "/${category}"))
    ) (directories categorized)
  );
  profile = name: {
    humanProfile = workspaces + "/${name}/artifacts/human_profile.md";
  };
  alignment = workspaces + "/alignment/artifacts";
in
{
  alignment = {
    spec = alignment + "/alignment_spec.md";
    translationLayer = alignment + "/SOUL.md";
    interactionPosture = alignment + "/INTERACTION_POSTURE.md";
  };
  existential = profile "existential";
  operational = profile "operational" // {
    toolSpecs = {
      memory = categorized + "/tools/memory/SKILL.md";
      tasks = categorized + "/tools/tasks/SKILL.md";
    };
  };
  skills = {
    names = builtins.attrNames files;
    inherit categorized files;
  };
}
