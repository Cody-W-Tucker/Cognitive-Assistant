{ lib, ... }:
let
  inherit (lib) mkOption types;
in
{
  key = "github:Cody-W-Tucker/Cognitive-Assistant?dir=playbook#needs";
  options.playbook.needs = mkOption {
    description = "Why a root is here: the experience someone outside the project relies on it for, which nothing in the code can show. Declare one only where the reason is not obvious; `playbook-roots` lists the roots no need explains.";
    default = { };
    type = types.attrsOf (
      types.submodule {
        options = {
          experience = mkOption {
            type = types.str;
            description = "What its user sees, hears or does, in their terms, such as \"Photos taken on a phone appear in the library within a minute.\" Verify drives this when the need changes.";
          };
          servedBy = mkOption {
            type = types.listOf types.str;
            default = [ ];
            description = "Roots that serve it from somewhere `at` does not cover, as `playbook-roots` names them, such as \"services.example\" or \"environment.systemPackages.ripgrep\"; in a Home Manager configuration, relative to the user.";
          };
          at = mkOption {
            type = types.listOf types.str;
            default = [ ];
            description = "Locations whose roots serve it, as `playbook-roots` prints them after each root: a file such as \"hosts/server.nix\", a directory such as \"modules/web/\", or a label a module was given. A root declared at one of them, or below it, serves this need without being listed in `servedBy`.";
          };
          partOf = mkOption {
            type = types.nullOr types.str;
            default = null;
            description = "The need this one is a part of, so `playbook-roots needs` shows it under its whole.";
          };
        };
      }
    );
  };
}
