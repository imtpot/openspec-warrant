## Context

`prepare_arm` sets up each arm: `bare` commits the fixture, `openspec`
installs the cached OpenSpec skills, `warrant` appends `rules.yaml` to the
fixture's `openspec/config.yaml` and installs the repository's skills plus
OpenSpec's. `openspec_skills()` clones OpenSpec once per version into
`~/.cache/warrant-evals/`. `ARMS` drives both the default run and the
`--arm` choices. `skills/warrant-setup/rules.yaml` holds `rules:` and
`operations:` as top-level keys; each entry is one quoted line.

## Goals / Non-Goals

**Goals:**

- Each ablation arm differs from `warrant` or `openspec` in exactly one part.
- A default run keeps its cost.

**Non-Goals:**

- A general mechanism to switch any entry of `rules.yaml` on or off.

## Decisions

### Arm lists

- Existing project code: works. `ARMS` stays the default list; a new
  `ABLATION_ARMS` list is added to the `--arm` choices and to the sort order of
  the summary table.

### Partial rules

- No change: fails, `prepare_arm` appends the whole file.
- Standard library: works. The arm builds the text to append from
  `rules.yaml` by lines: `warrant-rules-only` keeps the lines from `rules:` up
  to `operations:`; `warrant-no-subagents` drops the two entries that start with
  "[warrant] Implement each task group in a separate, fresh context" and
  "[warrant] If you can choose a sub-agent's model", and replaces the entry
  that starts with "[warrant] After each sub-agent reports" with the wording in
  the proposal's Assumptions. Entries are matched by their start, because all
  three contain "sub-agent". A YAML parser is not needed and is not installed.

### Superpowers skills

- Existing project code: works. `openspec_skills()` already clones a tagged
  repository into the cache; it becomes a small helper used for both
  OpenSpec (tag from `openspec --version`) and superpowers (tag `v7.0.2`).
  The arm calls `prepare_workspace(workspace, openspec, extra=[superpowers])`.

## Risks / Trade-offs

- [`warrant-no-subagents` matches entries by text, so a reworded rules.yaml
  breaks it silently] → a test asserts that the arm removes exactly two
  entries and replaces exactly one.
- [superpowers' `brainstorming` and `writing-plans` compete with OpenSpec's
  propose workflow for the plan prompt] → that competition is part of what the
  arm measures; the run list shows which skills loaded.
- [superpowers without its session-start hook may load fewer skills than in
  its plugin install] → stated in docs/benchmark.md next to the arm.
