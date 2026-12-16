{
  agents = import ./agents.nix;
  antigravity = import ./antigravity.nix;
  deja = import ./deja.nix;
  dejaDesktop.xdg.configFile."deja/exclude".text = "harness:pi\n";
  desktop = import ./desktop.nix;
  experiment = import ./experiment.nix;
  hindsight = import ./hindsight.nix;
  inbox = import ./inbox.nix;
  langfuse = import ./langfuse.nix;
  mcp = import ./mcp.nix;
  opencode = import ./opencode.nix;
  pi = import ./pi.nix;
  playbook.programs.playbook = {
    enable = true;
    grok = true;
    shell = true;
  };
  runtime = import ./runtime.nix;
  skills = import ./skills.nix;
}
