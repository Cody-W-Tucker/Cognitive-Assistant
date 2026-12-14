{ lib, call }:
dir:
lib.mapAttrs'
  (file: _: lib.nameValuePair (lib.removeSuffix ".nix" file) (call (dir + "/${file}") { }))
  (
    lib.filterAttrs (file: type: type == "regular" && lib.hasSuffix ".nix" file) (builtins.readDir dir)
  )
