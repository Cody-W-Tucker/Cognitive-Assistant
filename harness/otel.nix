{
  endpoint,
  listenAddress ? "127.0.0.1:4318",
  authEnvVar ? "LANGFUSE_OTEL_AUTH",
}:
{ pkgs, ... }:
{
  services.opentelemetry-collector = {
    enable = true;
    package = pkgs.opentelemetry-collector-contrib;
    settings = {
      receivers.otlp.protocols.http = {
        endpoint = listenAddress;
        traces_url_path = "/api/public/otel/v1/traces";
      };
      processors = {
        batch = { };
        "transform/normalize_tools" = {
          error_mode = "ignore";
          trace_statements = [
            {
              context = "span";
              conditions = [
                ''attributes["langfuse.observation.type"] == "tool"''
              ];
              statements = [
                ''set(attributes["langfuse.observation.metadata.raw_tool"], name) where attributes["langfuse.observation.metadata.raw_tool"] == nil''
                ''set(name, ConvertCase(name, "lower"))''
                ''replace_pattern(name, "^tool:\\s*", "")''
              ]
              ++ pkgs.lib.mapAttrsToList (
                canonical: aliases:
                let
                  matches = map (alias: "name == ${builtins.toJSON alias}") aliases;
                in
                "set(name, ${builtins.toJSON canonical}) where ${builtins.concatStringsSep " or " matches}"
              ) (builtins.fromJSON (builtins.readFile ./tool-aliases.json));
            }
          ];
        };
      };
      exporters."otlphttp/langfuse" = {
        traces_endpoint = "${pkgs.lib.removeSuffix "/" endpoint}/api/public/otel/v1/traces";
        headers.Authorization = "Basic \${env:${authEnvVar}}";
      };
      service.telemetry.metrics.level = "none";
      service.pipelines.traces = {
        receivers = [ "otlp" ];
        processors = [
          "transform/normalize_tools"
          "batch"
        ];
        exporters = [ "otlphttp/langfuse" ];
      };
    };
  };
}
