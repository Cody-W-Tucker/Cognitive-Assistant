{
  nixpkgs,
  llm-agents,
  iets,
}:
let
  supportedSystems = [
    "x86_64-linux"
    "aarch64-linux"
  ];
  inherit (nixpkgs) lib;
  playbook = import ./playbook.nix { inherit lib; };
  templates = import ./templates.nix;
  workarounds = import ./workarounds.nix;
  perSystem = lib.genAttrs supportedSystems (
    system:
    let
      pkgs = nixpkgs.legacyPackages.${system};
      scope = {
        inherit pkgs playbook templates;
        iets = iets.packages.${system}.default;
        script = import ./script.nix { inherit pkgs; };
        astGrep = import ./ast-grep.nix { inherit pkgs playbook; };
      };
      call = lib.callPackageWith (pkgs // scope // packages);
      load = import ./import-dir.nix { inherit lib call; };
      packages = load ./packages;
    in
    {
      inherit packages;
      checks = lib.mapAttrs' (name: lib.nameValuePair "playbook-${name}") (load ./checks);
      devShell = call ./dev-shell.nix { };
      formatter = pkgs.nixfmt;
    }
  );
  output = name: lib.mapAttrs (_: outputs: outputs.${name}) perSystem;
in
{
  inherit templates;
  devShells = output "devShell";
  formatter = output "formatter";
  packages = output "packages";
  checks = output "checks";
  inherit (playbook) skills;
  homeManagerModules = {
    default = import ./home-manager {
      inherit playbook;
      packages = output "packages";
      llmAgents = llm-agents.packages;
    };
    workarounds = workarounds.module;
    needs = ./needs.nix;
  };
  nixosModules = {
    workarounds = workarounds.module;
    needs = ./needs.nix;
  };
  lib = {
    inherit (workarounds) workaround workaroundChecks workaroundProbes;
    turnCheck = import ./turn-check.nix { packages = output "packages"; };
  };
}
