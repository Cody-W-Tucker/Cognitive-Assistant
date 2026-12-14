# Agent instructions

This project started from the playbook `nixos-vps` template: NixOS servers on a provider's NixOS image, deployed over SSH.

## Layout

- `modules/` holds what every server gets, behind `vps.*` options: the admin account and SSH hardening, Tailscale, Cloudflare Tunnel, and nginx with Let's Encrypt.
- `hosts/<name>/` is one server. Each directory becomes `nixosConfigurations.<name>`; `hardware.nix` and `provider.nix` come from the provider's image.
- `secrets/<name>.yaml` is that server's sops file, encrypted for the person's age key and the server's SSH host key, as listed in `.sops.yaml`.
- Every `.nix` file in `hosts/<name>/` is part of that server; `vps-tunnel` writes `cloudflared.nix` there.
- Add an application as a module under `modules/` with its own `vps.*` enable option, or in a host's `default.nix` when only that server runs it.
- Publish a site by adding its hostname to `vps.cloudflared.ingress` and asking the person to run `vps-tunnel <name>`, which needs their Cloudflare login; serve it from nginx through `vps.web.sites` only when it must not go through Cloudflare.

## Checks

- `playbook-lint` runs the playbook starter checks this project takes, plus its own rules, such as no comments in Nix and shell files.
  The language server shows them while you edit, and `nix flake check` runs them in the No Mistakes lint; when it reports something, follow its message instead of working around it.
- `checks/playbook.yml` names the languages whose starter checks this project takes; they run from the locked playbook, so nothing of them is copied here.
  Switch one off with `playbook-rules off <id> <reason>`, or `take <id>` to copy it into `checks/rules` and change it there; `nix run --inputs-from . playbook#playbook-rules -- status` lists every rule and how each taken copy compares with the playbook.
- `checks/rules` holds the rules this project learned and the copies it took, with their tests in `checks/tests`; `playbook-lint` also runs the tests.
- `ast-grep-ignore` is refused in any file a rule checks; change the code so the check passes.
- `nix flake check` also builds every host, so a module's assertions refuse a server that would lock its admin out.
- A temporary workaround, such as a version pin, a patch awaiting upstream, a permitted insecure package or a temporary `mkForce`, declares `playbook.workarounds.<name>` beside it with its `reason`, `upstream` link, `reviewBy` date, `breaks` text and, where its consumer shows one, an `obsolete` predicate, plus a `probe` where the breakage reproduces in a build sandbox; every build then warns when it is due or no longer needed.

## Map and needs

The code is the map: evaluation shows what each host turns on, `nix why-depends` and `nix-tree` show why one package pulls in another, and `deadnix` lists unused bindings.
A root is what the modules turn on that nothing on the server uses because its user is outside it: a service a browser reaches, a package the admin runs, a container another machine calls.
`playbook-roots` lists every host's roots that no `playbook.needs` entry explains, and `playbook-roots added` the ones a change adds, which the pipeline's review raises as questions for the person.
Declare `playbook.needs.<name> = { experience = "What its user sees, hears or does."; servedBy = [ "services.nginx" ]; };` beside the module that serves it, only where someone relies on it and the reason is not obvious.
Verify drives a need's experience when a change touches what serves it, and a workaround that protects one names it in `keeps`.

## Secrets

Secret values live only in `secrets/<name>.yaml`; Nix names them with `sops.secrets.<key>` and reads them from `config.sops.secrets.<key>.path` at runtime.
Never write a secret value into a Nix file, a container `environment`, or a commit.
Cloudflare Tunnel reads `cloudflared-credentials`, which `vps-tunnel` writes; Tailscale keeps its login on the server and needs no secret.
`README.md` shows how a service reads a secret and how to rotate one.

## Decisions

Code carries no comments.
Record a decision the project must keep in `docs/decisions.md`, one entry per decision with its reason.

## Reporting

- Before you report work done, check each thing the person asked for against evidence you opened in this session.
- Before a summary or a commit, read `git status` and the full diff of every changed path, not `--stat`, and name the files you changed.
- Report a check as passed only from its exit status and its output. Do not pipe it through `head` or `tail`, which hide the status; a check still running has not passed.

## Done

Do not evaluate or build hosts yourself to check your work: when your turn ends and `.nix` files or `flake.lock` changed since the previous turn, the turn check evaluates every host and reports any that no longer evaluates. `nix flake check` and every changed host's build run in the No Mistakes pipeline.
The project keeps no test suite; a change is tried once on the real server after the person deploys it.
Deploying with `vps-deploy` changes a live server, so it waits for the person.

Temporary workarounds are declared beside the code with `playbook.workarounds`, each with a reason, upstream, reviewBy, breaks, undo and files; `nix flake check` warns with the removal steps once one is obsolete, past its review date or its probe stops reproducing.
