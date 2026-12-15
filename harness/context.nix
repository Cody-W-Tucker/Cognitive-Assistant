let
  context =
    shell:
    builtins.replaceStrings [ "@environment@" ] [ (builtins.readFile shell) ] (
      builtins.readFile ./context/agents.md
    );
  managed = context ./context/managed-shell.md;
in
{
  managed-shell = managed;
  minimal-shell = context ./context/minimal-shell.md;
  opencode = builtins.readFile ./context/rtk.md + "\n" + managed;
  explore-agent = builtins.readFile ./context/explore-agent.md;
}
