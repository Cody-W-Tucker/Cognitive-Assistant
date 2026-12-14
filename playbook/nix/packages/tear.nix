{
  lib,
  rustPlatform,
  fetchFromGitHub,
  makeWrapper,
  bun,
}:

rustPlatform.buildRustPackage {
  pname = "tear";
  version = "0.3.1";

  src = fetchFromGitHub {
    owner = "anomalyco";
    repo = "tear";
    rev = "ab8703c1ab15d3626a98dd42e90226ad270f20b1";
    hash = "sha256-ZRBHvmz7d6RaMtZFXY+0rbtHv3jXzsoSQTYTJumGYpU=";
  };

  cargoHash = "sha256-63xM+v2enO4cUM8qFsIluVptDMbgVo9ECUTe13LenyM=";

  cargoBuildFlags = [
    "--package"
    "tear-cli"
  ];
  doCheck = false;

  nativeBuildInputs = [ makeWrapper ];

  postInstall = ''
    find $out/bin -type f ! -name tear -delete
    wrapProgram $out/bin/tear --prefix PATH : ${lib.makeBinPath [ bun ]}
    mkdir -p $out/share/skills
    cp -r $src/skills/tear $out/share/skills/tear
  '';

  meta = {
    description = "Model-based and property-based tests that drive the real program, shrink failures and replay them, with the tear agent skill";
    homepage = "https://github.com/anomalyco/tear";
    license = with lib.licenses; [
      mit
      asl20
    ];
    mainProgram = "tear";
    platforms = lib.platforms.linux;
  };
}
