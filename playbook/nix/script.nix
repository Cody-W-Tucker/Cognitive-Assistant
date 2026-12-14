{ pkgs }:
{
  name,
  runtimeInputs ? [ ],
  env ? { },
  files,
}:
let
  package = pkgs.writeShellApplication {
    inherit name runtimeInputs;
    bashOptions = [
      "errexit"
      "pipefail"
    ];
    runtimeEnv = env;
    excludeShellChecks = pkgs.lib.optional (builtins.length files > 1) "SC2329";
    text = pkgs.lib.concatMapStrings builtins.readFile files;
  };
in
package
// {
  meta = package.meta // {
    license = pkgs.lib.licenses.mpl20;
  };
}
