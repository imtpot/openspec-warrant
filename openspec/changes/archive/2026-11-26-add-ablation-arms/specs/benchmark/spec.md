## MODIFIED Requirements

### Requirement: Three arms

WHEN the benchmark runs a task on an agent without `--arm`, the benchmark SHALL
run it in the `bare`, `openspec` and `warrant` arms with the same fixture and
prompt.

#### Scenario: One task, one agent
- **WHEN** the benchmark runs the implement task on `claude` with one run
- **THEN** it reports one `bare`, one `openspec` and one `warrant` result and no ablation arm

## ADDED Requirements

### Requirement: Ablation arms on request

WHERE the user passes `--arm` with `warrant-rules-only`, `warrant-no-subagents`
or `openspec-superpowers`, the benchmark SHALL run the named arms with the
same fixture and prompt as the default arms.

#### Scenario: One ablation arm
- **WHEN** the benchmark runs with `--arm warrant --arm warrant-rules-only`
- **THEN** the table has `warrant` and `warrant-rules-only` rows and no other arm

### Requirement: Rules-only arm

WHERE the arm is `warrant-rules-only`, the benchmark SHALL merge only the
shipped `rules` entries into `openspec/config.yaml`, keep the Warrant contract
in `AGENTS.md`, and install the OpenSpec skills and no warrant skill.

#### Scenario: No skills, no guidance
- **WHEN** the `warrant-rules-only` workspace is prepared
- **THEN** `openspec/config.yaml` has the `[warrant]` rules entries, no `operations` key, and only OpenSpec skills are installed

### Requirement: No-subagents arm

WHERE the arm is `warrant-no-subagents`, the benchmark SHALL prepare the
workspace as in the `warrant` arm, without the apply guidance entries that ask
for a sub-agent per task group and for a smaller model, and with the
verify-before-check-off entry worded per task group.

#### Scenario: Guidance without sub-agents
- **WHEN** the `warrant-no-subagents` workspace is prepared
- **THEN** no `[warrant]` entry in `openspec/config.yaml` contains "sub-agent", and the apply guidance still asks for `warrant-verify` before check-off

### Requirement: Superpowers arm

WHERE the arm is `openspec-superpowers`, the benchmark SHALL install the
OpenSpec skills and the skills of obra/superpowers at tag `v7.0.2`, replace
the Warrant contract with plain text as in the baseline arms, and add no
warrant skill or rule.

#### Scenario: Two skill sets
- **WHEN** the `openspec-superpowers` workspace is prepared
- **THEN** the OpenSpec skills and the superpowers skills are installed, `AGENTS.md` has no `## Warrant contract`, and `openspec/config.yaml` has no `[warrant]` entry
