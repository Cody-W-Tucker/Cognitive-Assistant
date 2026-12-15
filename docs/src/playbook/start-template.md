# Start a project from a template

Each template gives you a project directory with a dev shell for its language.

## What your choice gives you

Your choice sets the language toolchain in the new project. The project directory holds the template files. The dev shell holds the packages for that language.

The shell opens with those packages on `PATH`. Your edits stay ordinary project files.

## Which tools and checks you see

Each shell carries its language tools and its lint. The lint runs in the No Mistakes pipeline.

| For | Template identifier |
| --- | --- |
| [Astro](../../../playbook/src/astro/) | `astro` |
| [Bun](https://bun.sh) | `bun` |
| [Elixir](https://elixir-lang.org) | `elixir` |
| Anything, from scratch | [`empty`](../../../playbook/src/empty/) |
| [Go](https://go.dev) | `go` |
| [Nix](https://nixos.org) | `nix` |
| [Next.js](https://nextjs.org) | `nextjs` |
| [NixOS VPS](../../../playbook/src/nixos-vps/README.md) | `nixos-vps` |
| [Node.js](https://nodejs.org) | `node` |
| [Python](https://python.org) | `python` |
| Shell scripts | [`shell`](../../../playbook/src/shell/) |

The linked directory shows what its shell carries. The identifier names the template, not the shell. Adopted templates also carry the playbook checks from [Adopt the playbook checks](adopt-playbook.md).

## Changing it

| To change | File |
| --- | --- |
| Template list | [nix/templates.nix](../../../playbook/nix/templates.nix) |
| Template shell contents | [src/go/flake.nix](../../../playbook/src/go/flake.nix) |
