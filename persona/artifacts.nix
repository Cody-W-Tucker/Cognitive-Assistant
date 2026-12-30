{ lib }:
repository:
let
  directory = repository + "/hermes/skills";
  names =
    if builtins.pathExists directory then
      let
        entries = builtins.readDir directory;
      in
      builtins.filter (name: entries.${name} == "directory") (builtins.attrNames entries)
    else
      [ ];
in
{
  soul = repository + "/hermes/SOUL.md";
  skills = {
    inherit directory names;
    files = lib.genAttrs names (name: builtins.readFile (directory + "/${name}/SKILL.md"));
  };
}
