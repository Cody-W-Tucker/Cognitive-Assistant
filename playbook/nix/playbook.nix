{ lib }:
let
  root = ../.;
  source =
    files:
    lib.fileset.toSource {
      inherit root;
      fileset = lib.fileset.unions files;
    };
  prose = lib.fileset.fileFilter (file: file.hasExt "md") root;
  skillNames = lib.attrNames (
    lib.filterAttrs (_: type: type == "directory") (builtins.readDir ../skills)
  );
  skills = lib.genAttrs skillNames (
    name:
    let
      dir = ../skills + "/${name}";
    in
    "${
      source (
        [ dir ]
        ++ lib.optional (builtins.pathExists (dir + "/rules")) ../checks/rules
        ++ lib.optional (builtins.pathExists (dir + "/submission.md")) ../submission.md
      )
    }/skills/${name}"
  );
  lessonFiles = lib.filterAttrs (name: type: type == "regular" && lib.hasSuffix ".json" name) (
    builtins.readDir ../lessons
  );
  lessonMechanisms = lib.concatMap (
    name:
    let
      record = builtins.fromJSON (builtins.readFile (../lessons + "/${name}"));
      paths = record.mechanism or [ ];
    in
    map (lib.path.append root) (builtins.filter lib.path.subpath.isValid paths)
  ) (builtins.attrNames lessonFiles);
in
{
  inherit
    root
    source
    prose
    skills
    ;
  skillDirs = lib.concatStringsSep " " (lib.attrValues skills);
  modelInvocableSkills = [
    "playbook-report-issue"
    "playbook-request-feature"
    "playbook-workarounds"
  ];
  integrations = source [ ../integrations ] + "/integrations";

  integrationSkills = lib.pipe ../integrations [
    builtins.readDir
    builtins.attrNames
    (builtins.filter (lib.hasSuffix ".json"))
    (map (file: lib.importJSON (../integrations + "/${file}")))
    (builtins.filter (record: record.status != "retired" && record ? skill))
    (lib.concatMapStringsSep " " (record: "${record.skill}:${record.program}"))
  ];
  rules = ../checks/rules;
  tests = ../checks/tests;
  lessons = "${
    source ([ ../lessons ] ++ builtins.filter builtins.pathExists lessonMechanisms)
  }/lessons";
}
