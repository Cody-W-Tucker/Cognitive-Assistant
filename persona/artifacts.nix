{ lib }:
repository:
let
  directory = repository + "/skills";
  names =
    if builtins.pathExists directory then
      builtins.attrNames (lib.filterAttrs (_: type: type == "directory") (builtins.readDir directory))
    else
      [ ];
in
{
  soul = repository + "/SOUL.md";
  skills = {
    inherit directory names;
    files = lib.genAttrs names (name: builtins.readFile (directory + "/${name}/SKILL.md"));
  };
}
