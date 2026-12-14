let
  templates =
    builtins.mapAttrs
      (name: description: {
        path = ../src + "/${name}";
        inherit description;
      })
      {
        astro = "Astro development environment";
        bun = "Bun development environment";
        elixir = "Elixir development environment";
        empty = "Empty dev template that you can customize at will";
        go = "Go (Golang) development environment";
        nix = "Nix development environment";
        nextjs = "Next.js development environment";
        nixos-vps = "NixOS VPS configuration with deploy and secrets";
        node = "Node.js development environment";
        python = "Python development environment";
        shell = "Shell script development environment";
      };
in
templates // { default = templates.empty; }
