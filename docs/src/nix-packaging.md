# Nix Packaging and Distribution

The root flake exposes Cognitive-Assistant's own outputs:

- `lib.harness.experiment` takes a records directory and returns a Home Manager
  module for the `experiment` and `ca-research` commands. The checkout
  supplies the `boundary`, `capability`, `experiment` and `research` skills
  in `.agents/skills/`. Ask `boundary`
  to find what becomes possible by changing a relationship across a limit;
  it is stateless and neither `research` nor `experiment` gates a small try.
  Ask `capability` to find an ability one intervention away from demonstrated
  parts. Ask `research` to discover recurring friction, investigate a claim,
  compare agents with and without a capability, or iteratively optimize a
  prompt or skill over many candidates on a replay dataset. These skills use
  empirical methods and numbered, independently executable interventions.
  They use Langfuse for evidence and hand live before/after changes to
  `experiment`.
  `lib.harness.langfuse` takes
  the Claude plugin package and wires observation into Claude Code, OpenCode
  and Pi. Import only the integrations your configuration supports.
- `lib.harness.skills` exposes the downstream operational skills `boundary`,
  `capability`, `experiment` and `research` as store paths to their
  directories in `.agents/skills/`, for a NixOS harness to ship directly.
  Repo-local and interview skills are not exported this way.
- `lib.harness.otel` takes a Langfuse `endpoint`, an optional `listenAddress`
  (default `127.0.0.1:4318`) and an optional `authEnvVar` (default
  `LANGFUSE_OTEL_AUTH`), and returns a NixOS module enabling
  `opentelemetry-collector-contrib`. It receives OTLP HTTP traces at
  `/api/public/otel/v1/traces` and forwards them to
  `<endpoint>/api/public/otel/v1/traces` with a `Basic` authorization header
  read from that environment variable. It disables the collector's internal
  metrics (`service.telemetry.metrics.level = "none"`), so it binds no
  internal telemetry port. For tool spans
  (`langfuse.observation.type == "tool"`), it preserves the original name in
  `langfuse.observation.metadata.raw_tool` when unset, lowercases the name,
  strips a leading `tool:` prefix, strips a leading space-separated
  `execute_tool` prefix, and maps each alias in
  [`harness/tool-aliases.json`](../../harness/tool-aliases.json) to the canonical name keying it there.
  Distinct providers and tools stay distinct entries; only
  a listed alias collapses to its canonical name. `bash` and `terminal`
  spans therefore take the canonical name `shell`. A `shell`, `bash` or
  `terminal` tool span whose command matches a pattern in
  [`harness/pipeline-commands.json`](../../harness/pipeline-commands.json)
  (project `ship`, `status` and `finish`, and No Mistakes pipeline commands)
  instead takes the name `no_mistakes`. Its
  `langfuse.observation.metadata.operation` holds the matched operation, and
  its `langfuse.observation.metadata.category` is `pipeline`. The original
  shell name stays in `raw_tool`, and the span duration is unchanged, so a
  pipeline wait no longer reads as ordinary shell latency.

- `packages.ca` and `packages.default`: the `ca` CLI.
- `packages.interview`: the reusable interview CLI (`schema` and `call NAME`
  over JSON stdin/stdout). It runs the shared loop and the bundled consumers
  a project selects through `.interviews/consumers.json` or
  `CA_INTERVIEW_CONSUMERS`; state is scoped per directory under `$CA_HOME`.
- `packages.interview-opencode`: the OpenCode plugin bundle for the interview
  CLI, at `lib/interview-opencode`. Each setup registers `interview_search`
  and `interview_execute`; the model writes a confined PsychoScript program
  and the plugin never routes the conversation. A call is limited to 90
  seconds, a program to 180 seconds, 32 CLI calls and 4 concurrent CLI runs
  across all directories. The schema reloads per request, so a project can
  change consumers without restarting. The plugin resolves the CLI directory
  from the session only and refuses when it cannot determine it, or when the
  call context names a different directory. The
  bundle also carries `bin/interview`, the shared `interview` skill under
  `share/skills/`, and one consumer skill directory per bundled
  `*-interview` skill under `share/consumers/<name>/`.
- `packages.turn-check`: the harness turn check, provided for this repository's own use.
- `packages.langfuse` and `packages.project`: forwarded from the `playbook` input for integration, including the prompts repository development shell.
- `packages.langfuse-push`: pushes tracked prompts and skills to Langfuse as new versions (`--list` is offline, `--dry-run` is read-only, `--label dev` is for local experiments). A skill whose frontmatter sets `internal: true` is not published: this repository's own workflow skills carry that marker, and their history lives in git. A prompts repository passes `--source NAME`, which names its root instructions `agents/NAME` and keeps its entries in the version cache separate from the library's. In a prompts repository, each `bots/<name>/SOUL.md` publishes as the prompt `bots/<name>/SOUL` and each `bots/<name>/skills/<slug>/SKILL.md` publishes as a bot-layer skill under its slug, so bot skill loads link to the published versions; a slug that duplicates another published skill name fails the push. Each `hermes/suffix/<job>.md` publishes as `hermes/suffix/<job>`, like `hermes/prefix/<job>.md`. The legacy `hermes/soul-suffix.md` still publishes as `hermes/soul-suffix`. Context intents publish as `harness/intent/<name>` prompts, composed into `harness/context/<client>`, from `harness/context.json` when present and otherwise the legacy root `context.json`; see [Workspaces](persona/workspaces.md). A Nix-only prompts repository without `context.json` passes `--harness-manifest PATH` instead: the Nix-generated JSON carries `intents` (each intent's `scope`), `prompts` (each client prompt's intent list) and `composed` (each client prompt's composed text, published verbatim as `harness/context/<client>`). Each named intent must have a tracked `harness/context/<slug>.md` file, whose text publishes as `harness/intent/<name>`; a missing or untracked intent file fails the push. When `--harness-manifest` is passed, it takes precedence over any `context.json`. For a production push, a manifest inside the repository must be committed; an untracked or ignored in-repository manifest fails the push, while a manifest outside the repository does not.
- `packages.langfuse-opencode`: the pinned OpenCode V2 exporter with version
  attribution. Configure its `lib/langfuse-opencode` directory as the plugin
  instead of loading a second exporter. Each observation and its trace carry
  `cognitiveAssistantRevision` metadata for the deployed package revision.
  Without a consumer release, the plugin uses
  `cognitive-assistant-langfuse-opencode@<revision>` as the release. A
  consumer release stays unchanged. A package without a known revision
  attributes neither. A successful production push refreshes
  `$XDG_CACHE_HOME/cognitive-assistant/langfuse-versions.json` (default cache
  `~/.cache`) on the machine that ran it. Run `nix run .#after-merge` from
  the clean, merged checkout to populate or refresh that machine's cache.
  It contains version numbers and hashes scoped to the server and project.
  Generations and skill loads link only installed skills matching the published
  files. Matching system instructions appear in generation metadata; the
  single prompt link prefers `agents/root`. Missing or stale entries leave
  the corresponding versions unreported. Check a generation's Preview > Skills
  and the skill version's Usage tab after a successful skill call.
  OpenCode combines instruction files into one block, so attribution checks
  their named headers and current contents; it also checks the running skill
  body because on-disk updates can differ from what the harness has loaded.
  Since Langfuse permits one prompt link per generation, all matching versions
  are also recorded in metadata. The same manifest links Hermes skill loads:
  [`langfuse/patch-hermes.py`](../../langfuse/patch-hermes.py) patches the packaged
  Hermes plugin at package build time, and a successful `skill_view` links only
  when the installed files match the published files for the same server and
  project. A mismatch or missing entry leaves the ordinary tool trace unlinked.
  The packaged SDK predates native skill attribution, so the patch appends
  standard-library-only linking code to the entry point (which Hermes can load
  without a package namespace) and sets the span attribute Langfuse reads for a
  skill load. Hermes deployment wiring on NixOS follows separately.

  OpenCode sets up the plugin per location but each setup hears every session.
  The shared client and shared version snapshots keep each call to one record.
  A step can start before its context hook, and the prior generation can end
  after the next hook starts, so attribution uses the final snapshot and retains
  the previous one until replaced. Invalid tool input must not interrupt the
  exporter, and an unavailable or invalid cache must not block model requests.
  The upstream bundle patch uses exact, single matches and fails if the pinned
  bundle changes instead of silently patching the wrong code.
- `packages.langfuse-pi`: the pinned Pi observability plugin with the same
  promptVersions stamping, patched at build time by `langfuse/patch-pi.mjs`.
  Configure its `lib/langfuse-pi` directory as the Pi package instead of
  loading the stock npm plugin. It reads the same
  `$XDG_CACHE_HOME/cognitive-assistant/langfuse-versions.json` manifest:
  the composed `harness/context/<client>` text and the `agents/root`
  instructions match against the prompt Pi delivered, composed-context
  intents expand into the recorded versions, and the generation links the
  preferred primary prompt.
- `packages.experiment`: counts a conversation pattern in Langfuse, and records and measures a change before and after. Records go to `experiments/` in the prompts repository (`$CA_REPO`). `experiment check` shows the expected, before, and actual (after) outcomes, with the prompt name and version when present. When `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY`, and `LANGFUSE_SECRET_KEY` are set, `start`, `check` (including judged records), and `judge` also sync the record as a Langfuse v4 experiment span (via `/api/public/otel/v1/traces`) with a `hit_rate` score (`/api/public/scores`), so it appears in the Experiments tab; a failed sync warns and does not fail the command.
- `packages.ca-research`: prepares deterministic Langfuse evidence and checks decisions, with no model calls. It reads and writes JSON only. `discover` samples sessions (default `--window 7d --sample 10 --seed 42`, `--population requests` unless `--population all`). In `requests` mode, injected memory and context blocks are stripped first, and backpass, subagent, autonomous-loop, scheduled, exact-reply probe and shell-probe turns do not count as requests. Session reconstruction reads a turn's harness from `attributes.asq.source` metadata when present, falling back to the live span name. Some backfilled root spans keep the ask as their name (see [Backfilling Langfuse from session stores](decisions/langfuse-backfill.md)), so they read back under their real harness from that metadata instead. Prompt versions come from `GENERATION`-type observations carrying `promptVersions` metadata or a linked prompt, and recovered OpenCode answers also come from `GENERATION`-type observations, not only legacy `opencode.generation` spans. A Hermes `NO_REPLY` reads as no visible output, by source or by span name; `contrast` compares one candidate with a packet; `match` joins needs to demonstrated capabilities; `frontier` merges dated question updates; `alternatives` returns unranked intervention probes; `validate --application boundary|capability` checks option structure and leaves review pending. `freeze` previews a replay manifest (`name`, `baseline`, disjoint `search` and `held_out` case families) and `--publish` creates or verifies the Langfuse dataset, completing only hash-verified missing items and refusing extra or differing items. `inputs --sha256 HASH [--split search|held_out]` emits one split's inputs only. `evaluate` decides paired promotion within budget and gates, seals held-out scoring to base and the search winner, and can return `awaiting_confirmation`, `confirmed`, `discarded` or `stopped`. `calibrate` reads `{name, kind, cases}` on stdin (`kind` is `binary` or `categorical`; each case carries `id`, `human`, `predicted`, optional `stratum` and `resolved`) and returns confusion counts, precision, recall, specificity, F1, accuracy and Cohen's kappa for binary detectors (a label matrix, per-class metrics, accuracy, macro-F1 and kappa for categorical ones), with per-stratum breakdowns and `resolved: false` cases counted separately as unresolved. Declared `thresholds` (`min_examples`, `min_precision`, `min_recall`, `min_specificity`, `min_accuracy`, `min_kappa` for binary; `min_examples`, `min_accuracy`, `min_macro_f1`, `min_kappa` for categorical) gate the result as `calibrated`, `failed` when a declared metric is below its minimum, or `provisional` when no metric threshold is declared, resolved examples fall short of `min_examples`, or a declared metric is unknown from a zero denominator. For binary detectors, an optional `population` block (`predicted_positive_rate`, or `predicted_positives` with `count`) adds a Rogan-Gladen prevalence estimate, reported `unknown` or `uninformative` when recall or specificity is missing or Youden's J is not positive. Methods stay stateless; packets, datasets, records and private study data stay in Langfuse or downstream.
- `packages.memory-observe`: records deterministic scores on Deja and Hindsight tool observations (`memory_source`, `memory_overhead`, `memory_retrieved`). Run `memory-observe [--hours 1..168] [--apply]`; the default 24-hour dry run submits nothing, and `--apply` writes only missing scores. Unknown outcomes and `deja blame` calls on `/tmp/` paths get no `memory_retrieved` score. It requires unarchived, unambiguous Langfuse score configs of those names and types, with `memory_source` categories `deja` and `hindsight`; it exits without scoring when they are missing or incompatible.
- `packages.mode-radar`: scores recent Langfuse turns with a local Laya gateway (default `http://127.0.0.1:18091`, classifier `ca-mode-radar`) for after-hours triage. Run `mode-radar [--hours N] [--laya-url URL] [--classifier NAME] [--dry-run]`; `--hours` defaults to 24 and must be at least 1. It classifies Hermes and OpenCode turns only. It also fetches backfilled root turns by `attributes.asq.source` (`opencode`, `hermes`) and merges them with the live name queries, dropping duplicates. A backfilled OpenCode turn with no visible root output recovers its answer from a `GENERATION`-type observation. A Hermes `NO_REPLY` counts as no answer, so the turn is skipped. It writes `requested_mode` and `delivered_mode` categorical scores (`execution`, `scaffolding`, `diagnosis` or `support`) plus a boolean `mode_mismatch` (true when they differ) under deterministic IDs, so a fully scored turn is skipped on a later run and `--dry-run` writes nothing. It exits non-zero when any turn or fetch fails, so a nightly run that scored nothing does not report success.
- `packages.after-merge`: runs `langfuse-push` from the merged checkout; `project finish` from the playbook input runs it when the flake exposes it.
- `lib.layaClassifiers`: the Laya classifier specs in [`langfuse/laya-classifier.nix`](../../langfuse/laya-classifier.nix), currently `ca-mode-radar` with `requested_mode` and `delivered_mode` choice questions over the four modes above.
- `lib.mkArtifacts`: takes the root of a prompts repository and returns its SOUL
  and skills.
- `lib.mkContext`: takes the root of a prompts repository and returns the text each coding agent client receives. It reads the `harness/` context layout, with the legacy root layout as fallback; see [Workspaces](persona/workspaces.md).
- `lib.interviewOpenCode`: takes a `system` and optional `consumers` names and
  returns the OpenCode `plugins` and `skills` paths from
  `packages.interview-opencode` — the shared interview skill plus each
  selected consumer skill.
- `checks`: repository checks only — `docs`, which builds the manual,
  `lint`, which runs the playbook lint together with the ASCII check and
  native Ruff/ShellCheck lint, and `otel`, which validates the generated
  Langfuse collector config from `harness/otel.nix` against the real
  collector. The former `langfuse` check was removed with the automated
  suites.
- `devShells.default`: development tools including `interview` and the
  `ca-research` package, with the playbook tools from the locked `playbook`
  input.

The `playbook` input is `github:Cody-W-Tucker/dev-templates`. It supplies the
`playbook-*` tools this repository uses for its own development and the
`langfuse` and `project` integration packages; the root flake provides
`turn-check` for its own use. There is no blanket product re-export: the root
flake does not expose the playbook's `templates`, `skills`, Home Manager or
NixOS modules, `lib`, checks or dev shell. Projects and harness configurations
take the playbook directly from `dev-templates`.

In the result of `lib.mkArtifacts`, `soul` is the path of `SOUL.md`, and `skills` exposes `names`,
`files` (each skill's text) and `directory`. The loop skill is stored separately in
`.agents/skills/` and is not part of the shipped skill store.

Enter the development environment with `nix develop`. Downstream flakes can
read artifacts with `builtins.readFile` or reference their store paths.
