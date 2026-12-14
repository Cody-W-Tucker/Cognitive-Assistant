{
  lib,
  buildNpmPackage,
  fetchFromGitHub,
  fetchzip,
  nodejs_24,
}:
let
  skills = fetchFromGitHub {
    owner = "langfuse";
    repo = "skills";
    rev = "efefd931f34be4107f69350d258af7f88e9b07cd";
    hash = "sha256-nasTarME9gese164ktx3rhX9O3eQhsqEBW1+bqplxLw=";
  };
in
buildNpmPackage rec {
  pname = "langfuse";
  version = "1.4.0";

  nodejs = nodejs_24;

  src = fetchzip {
    url = "https://registry.npmjs.org/@langfuse/cli/-/cli-${version}.tgz";
    hash = "sha256-Ad2MSKwtJBCyOz/8TiRiEENkbTTaK5SRv8BuOHY0JyQ=";
  };

  npmDepsHash = "sha256-0EYphbIWvz6KlyxCdLMvOW9C9o0UxZvDoTByzKPKe/Q=";
  forceEmptyCache = true;

  postPatch = ''
    cp ${./langfuse-package-lock.json} package-lock.json
    sed -i '/"devDependencies"/,/^  },$/d' package.json
    mkdir -p node_modules
  '';

  dontNpmBuild = true;

  postInstall = ''
    mkdir -p $out/share/skills
    ln -s ${skills}/skills/langfuse $out/share/skills/langfuse
  '';

  meta = {
    description = "Query LangFuse traces, prompts and scores from the command line, with the LangFuse agent skill";
    homepage = "https://github.com/langfuse/langfuse-cli";
    license = lib.licenses.mit;
    mainProgram = "langfuse";
    platforms = lib.platforms.linux;
  };
}
