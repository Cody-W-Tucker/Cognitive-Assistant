source: host:
let
  inherit (host) config options;
  lib = host.lib or host.pkgs.lib or host._module.args.pkgs.lib;
  prefix = source + "/";
  ours = file: !(lib.hasPrefix "/nix/store/" file) || lib.hasPrefix prefix file;
  where = file: lib.removePrefix prefix file;
  attempt =
    value: fallback:
    let
      result = builtins.tryEval value;
    in
    if result.success then result.value else fallback;

  unwrap =
    value:
    if lib.isAttrs value && value ? _type then
      if value._type == "if" then
        lib.optionals (attempt value.condition false) (unwrap value.content)
      else if value._type == "merge" then
        lib.concatMap unwrap value.contents
      else if value._type == "override" || value._type == "order" then
        unwrap value.content
      else
        [ ]
    else
      [ value ];

  definitions = option: attempt (option.definitionsWithLocations or [ ]) [ ];
  mine = option: builtins.filter (d: ours (toString d.file)) (definitions option);
  values =
    option:
    lib.concatMap (
      d:
      map (value: {
        inherit value;
        at = where (toString d.file);
      }) (unwrap d.value)
    ) (mine option);

  enabled =
    path: opts: cfg:
    lib.concatLists (
      lib.mapAttrsToList (
        name: option:
        let
          switch = attempt (
            lib.isAttrs option && !(lib.isOption option) && option ? enable && lib.isOption option.enable
          ) false;
          set = if switch then mine option.enable else [ ];
        in
        lib.optional (set != [ ] && attempt (cfg.${name}.enable or false) false == true) {
          root = "${path}.${name}";
          at = map (d: where (toString d.file)) set;
        }
      ) (attempt opts { })
    );

  named =
    path: option:
    let
      foreign = lib.concatMap (d: if lib.isAttrs d.value then lib.attrNames d.value else [ ]) (
        builtins.filter (d: !ours (toString d.file)) (definitions option)
      );
      own = builtins.filter (d: lib.isAttrs d.value) (values option);
    in
    lib.concatMap (
      d:
      map (name: {
        root = "${path}.${name}";
        at = [ d.at ];
      }) (builtins.filter (name: !builtins.elem name foreign) (lib.attrNames d.value))
    ) own;

  packages =
    path: option:
    lib.concatMap (
      d:
      lib.optionals (lib.isList d.value) (
        map (package: {
          root = "${path}.${attempt (lib.getName package) "unknown"}";
          at = [ d.at ];
        }) d.value
      )
    ) (values option);

  merged =
    entries:
    lib.mapAttrsToList (root: found: {
      inherit root;
      at = lib.unique (lib.concatMap (e: e.at) found);
    }) (lib.groupBy (e: e.root) entries);

  hostRoots = merged (
    enabled "services" options.services config.services
    ++ enabled "programs" options.programs config.programs
    ++ enabled "virtualisation" options.virtualisation config.virtualisation
    ++ named "systemd.services" options.systemd.services
    ++ named "systemd.timers" options.systemd.timers
    ++ named "systemd.user.services" options.systemd.user.services
    ++ named "systemd.user.timers" options.systemd.user.timers
    ++ named "virtualisation.oci-containers.containers" (
      options.virtualisation.oci-containers.containers or { }
    )
    ++ packages "environment.systemPackages" options.environment.systemPackages
  );

  users = attempt (options.home-manager.users.valueMeta.attrs or { }) { };

  userRoots = lib.concatLists (
    lib.mapAttrsToList (
      user: meta:
      let
        inherit (meta.configuration) config options;
        path = "home-manager.users.${user}";
      in
      merged (
        enabled "${path}.services" options.services config.services
        ++ enabled "${path}.programs" options.programs config.programs
        ++ named "${path}.systemd.user.services" options.systemd.user.services
        ++ named "${path}.systemd.user.timers" options.systemd.user.timers
        ++ packages "${path}.home.packages" options.home.packages
      )
    ) users
  );

  declared =
    path: needs:
    lib.mapAttrsToList (name: need: {
      inherit name;
      inherit (need) experience;
      partOf = need.partOf or null;
      at = need.at or [ ];
      servedBy = map (s: if path == "" then s else "${path}.${s}") need.servedBy;
    }) needs;

  covers = prefix: at: at == prefix || lib.hasPrefix "${lib.removeSuffix "/" prefix}/" at;

  servedHere = need: root: lib.any (at: lib.any (prefix: covers prefix at) need.at) root.at;

  needs =
    declared "" (config.playbook.needs or { })
    ++ lib.concatLists (
      lib.mapAttrsToList (
        user: meta: declared "home-manager.users.${user}" (meta.configuration.config.playbook.needs or { })
      ) users
    );

  roots = hostRoots ++ userRoots;
  names = map (r: r.root) roots;
  servedBy =
    need: lib.unique (need.servedBy ++ map (r: r.root) (builtins.filter (servedHere need) roots));
  served = lib.concatMap servedBy needs;
  parentNames = lib.unique (lib.concatMap (n: if n.partOf == null then [ ] else [ n.partOf ]) needs);
  dangling = n: builtins.filter (s: !builtins.elem s names) n.servedBy;
  empty = builtins.filter (
    n: (servedBy n) == [ ] && !(builtins.elem n.name parentNames) && dangling n == [ ]
  ) needs;
in
{
  roots = builtins.length roots;
  names = names;
  needs = map (n: {
    inherit (n) name experience partOf;
    roots = builtins.filter (r: builtins.elem r names) (servedBy n);
  }) needs;
  unserved = builtins.filter (r: !builtins.elem r.root served) roots;
  lost =
    lib.concatMap (
      n:
      map (missing: {
        need = n.name;
        inherit missing;
      }) (dangling n)
    ) needs
    ++ map (n: {
      need = n.name;
      missing = "(no roots serve it)";
    }) empty;
}
