embedding:
{ inputs, lib, pkgs, ... }:
let
  upstreamDeja = inputs.llm-agents.packages.${pkgs.stdenv.hostPlatform.system}.deja-vu;
  deja = upstreamDeja.overrideAttrs (old: {
    postPatch = (old.postPatch or "") + ''
      substituteInPlace cmd/deja/mcp_instructions.go \
        --replace-fail 'const prefix = " Active project: "' \
          'tail = "; recall before planning or debugging."; const prefix = " Active project: "'
    '';
  });
  dejaMcp = pkgs.writeShellApplication {
    name = "deja-mcp";
    runtimeInputs = [ pkgs.sqlite ];
    text = ''
      ${lib.concatStringsSep "\n" (
        lib.mapAttrsToList (name: value: "export ${name}=${lib.escapeShellArg value}") embedding
      )}
      exec ${lib.getExe deja} mcp
    '';
  };
in
{
  playbook.workarounds.deja-live-session-count = {
    reason = "deja's MCP instructions end with the project's live session count and date, so the text changes as sessions are indexed. The deja override patches the trailer. No version signals the fix, but --replace-fail stops the build once the patched line changes.";
    upstream = "https://github.com/vshulcz/deja-vu/blob/v0.25.6/cmd/deja/mcp_instructions.go#L114-L119";
    reviewBy = "2027-02-15";
    breaks = "OpenCode sends deja's full instructions again in the middle of a session each time the count changes.";
    undo = "In harness/deja.nix, bind deja to upstreamDeja's package directly and delete the overrideAttrs patch and this entry.";
  };
  home = {
    sessionVariables = embedding;
    packages = [
      deja
      pkgs.sqlite
    ];
  };
  codyos.harness.skills.deja-search = "${deja.src}/skills/deja-search";
  programs.mcp.servers.deja.command = lib.getExe dejaMcp;
  programs.opencode.settings.plugins = [
    {
      package = "${deja.src}/extensions/opencode";
      options = {
        autoRecall = false;
        tools = false;
      };
    }
  ];
}
