{
  experiment = import ./experiment.nix;
  langfuse = import ./langfuse.nix;
  otel = import ./otel.nix;
  skills = {
    boundary = ../.agents/skills/boundary;
    capability = ../.agents/skills/capability;
    experiment = ../.agents/skills/experiment;
    research = ../.agents/skills/research;
  };
}
