# Adopt the playbook checks

Adoption adds the locked starter rules to an existing project. Your own rules stay in `checks/rules`.

## What changes in your project

A `checks/playbook.yml` file appears in your project after the first dev shell. It names the adopted languages. You commit it.

No rule copy lives in your repository. The rules run from the locked playbook. Your editor shows them while you edit. `nix flake check` runs them with your rules.

Every template in [`src/`](../../../playbook/src/) already wires this baseline. In a project started from a template, the first dev shell writes `checks/playbook.yml` for you. In an existing project, adoption adds the same file through the bootstrap. Each rule origin lives in [`lessons/`](../../../playbook/lessons/).

## Which findings need a decision

The turn check reports untracked `.nix` files and hosts that no longer evaluate. You see its report at the end of the agent turn.

A workaround warning names its removal steps and the affected files. It stays visible while the entry is obsolete or past review. You decide when removal is safe.

A new root without a need reaches you as a review question. You decide whether the root serves an experience worth recording.

## Which offers you can decline

Some findings are decisions, not faults. You switch a rule off with its reason in `checks/playbook.yml`. You answer a review question about a root with the experience it serves, or accept leaving it unexplained.

Separately, the doctor offers optional integrations: outside tools that apply to your project and are not on the dev shell yet. Bootstrap's Integrate step asks whether you take each one. You take only the ones you want; the doctor keeps offering the rest.

## Changing it

| To change | File |
| --- | --- |
| Starter rules | [checks/rules](../../../playbook/checks/rules/) |
| Rule origins | [lessons/](../../../playbook/lessons/) |
| Workaround options | [nix/workarounds.nix](../../../playbook/nix/workarounds.nix) |
| Need options | [nix/needs.nix](../../../playbook/nix/needs.nix) |
