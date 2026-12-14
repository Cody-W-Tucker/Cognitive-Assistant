{
  pkgs,
  playbook,
  playbook-skills,
  ...
}:
pkgs.runCommandLocal "playbook-skills-link"
  {
    nativeBuildInputs = [
      pkgs.coreutils
      pkgs.git
    ];
    PLAYBOOK_SKILLS = playbook.skillDirs;
  }
  ''
    bash ${./skills-link.sh} ${pkgs.lib.getExe playbook-skills}
    touch "$out"
  ''
