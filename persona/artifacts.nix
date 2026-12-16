{ lib }:
repository:
let
  directory = repository + "/skills";
  names = builtins.attrNames (
    lib.filterAttrs (_: type: type == "directory") (builtins.readDir directory)
  );
in
{
  soul = repository + "/SOUL.md";
  skills = {
    inherit directory names;
    files = lib.genAttrs names (name: builtins.readFile (directory + "/${name}/SKILL.md"));
  };
}
