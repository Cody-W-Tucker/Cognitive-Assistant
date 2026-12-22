{
  endpoint,
  listenAddress ? "127.0.0.1:4318",
  authEnvVar ? "LANGFUSE_OTEL_AUTH",
}:
{ pkgs, ... }:
let
  pipeline = builtins.fromJSON (builtins.readFile ./pipeline-commands.json);
  operation = ''cache["pipeline"]["operation"]'';
in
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
                ''replace_pattern(name, "^execute_tool\\s+", "")''
              ]
              ++ pkgs.lib.mapAttrsToList (
                canonical: aliases:
                let
                  matches = map (alias: "name == ${builtins.toJSON alias}") aliases;
                in
                "set(name, ${builtins.toJSON canonical}) where ${builtins.concatStringsSep " or " matches}"
              ) (builtins.fromJSON (builtins.readFile ./tool-aliases.json));
            }
            {
              context = "span";
              conditions = [
                (
                  ''attributes["langfuse.observation.type"] == "tool" and (''
                  + builtins.concatStringsSep " or " (map (s: "name == ${builtins.toJSON s}") pipeline.shells)
                  + ")"
                )
              ];
              statements = [
                ''set(cache["input"], attributes["langfuse.observation.input"])''
                ''set(cache["input"], attributes["gen_ai.tool.call.arguments"]) where cache["input"] == nil''
                ''set(cache["args"], ParseJSON(cache["input"])) where IsString(cache["input"])''
              ]
              ++ map (
                pattern:
                ''set(cache["pipeline"], ExtractPatterns(cache["args"]["command"], ${
                  builtins.toJSON (pipeline.prefix + pattern)
                })) where IsString(cache["args"]["command"]) and ${operation} == nil''
              ) pipeline.commands
              ++ [
                ''set(attributes["langfuse.observation.metadata.operation"], ${operation}) where ${operation} != nil''
                ''set(attributes["langfuse.observation.metadata.category"], "pipeline") where ${operation} != nil''
                ''set(name, "no_mistakes") where ${operation} != nil''
              ];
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
