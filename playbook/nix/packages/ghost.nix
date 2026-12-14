{
  lib,
  buildNpmPackage,
  fetchzip,
  nodejs_24,
}:

buildNpmPackage rec {
  pname = "ghost";
  version = "0.37.0";

  nodejs = nodejs_24;

  src = fetchzip {
    url = "https://registry.npmjs.org/@design-intelligence/ghost/-/ghost-${version}.tgz";
    hash = "sha256-XHp+mCs7/MlDOfoqSi0ykbMhjMr0IHRZ89xuRn8WW/Q=";
  };

  npmDepsHash = "sha256-XxLk5MOeA8nof7Iiga5ify+zL6Kr0Rr6BYGbRXMx95Y=";

  postPatch = ''
    cp ${./ghost-package-lock.json} package-lock.json
  '';

  dontNpmBuild = true;

  postInstall = ''
    mkdir -p $out/share/skills
    ln -s $out/lib/node_modules/@design-intelligence/ghost/dist/skill-bundle $out/share/skills/ghost
  '';

  meta = {
    description = "Brand guidance packages an agent gathers and pulls only where a task needs them";
    homepage = "https://github.com/block/ghost";
    downloadPage = "https://www.npmjs.com/package/@design-intelligence/ghost";
    license = lib.licenses.asl20;
    mainProgram = "ghost";
    platforms = lib.platforms.linux;
  };
}
