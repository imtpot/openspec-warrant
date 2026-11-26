# benchmark Specification

## Purpose
Defines the benchmark that runs the same tasks with no kit, with plain OpenSpec
and with OpenSpec plus warrant, and scores hidden acceptance tests, faults the
agent's tests reject, planted review problems and tokens.

## Requirements

### Requirement: Three arms

WHEN the benchmark runs a task on an agent without `--arm`, the benchmark SHALL
run it in the `bare`, `openspec` and `warrant` arms with the same fixture and
prompt.

#### Scenario: One task, one agent
- **WHEN** the benchmark runs the implement task on `claude` with one run
- **THEN** it reports one `bare`, one `openspec` and one `warrant` result and no ablation arm

### Requirement: Baseline arms

WHERE the arm is `bare` or `openspec`, the benchmark SHALL replace the Warrant
contract in `AGENTS.md` with plain text that names the same verification
commands and standards files, and install no warrant skill or rule.

#### Scenario: No skills in bare
- **WHEN** the `bare` arm workspace is prepared
- **THEN** it has no installed skill

#### Scenario: Contract becomes text
- **WHEN** the fixture contract lists `make test` and `docs/standards.md`
- **THEN** the baseline `AGENTS.md` names both and has no `## Warrant contract`

### Requirement: Warrant arm

WHERE the arm is `warrant`, the benchmark SHALL install the warrant skills and
merge the shipped rules into `openspec/config.yaml`.

#### Scenario: Rules present
- **WHEN** the warrant arm workspace is prepared
- **THEN** OpenSpec renders every shipped `[warrant]` entry

### Requirement: Implement task scores

WHEN an implement run ends, the benchmark SHALL record the number of hidden
acceptance tests passed, the share of faulty implementations that the agent's
tests reject, and the non-test lines the agent added.

#### Scenario: Tests catch two of three faults
- **WHEN** the agent's tests pass on the reference implementation and fail on two of three faulty implementations
- **THEN** the run records a fault detection share of 2/3

### Requirement: Invalid agent tests

IF none of the agent's tests passes on the reference implementation, THEN the
benchmark SHALL record the fault detection share as not measured.

#### Scenario: Wrong expectation in a test
- **WHEN** an agent's only test expects a value the requirements do not give
- **THEN** the run shows fault detection as not measured

### Requirement: Review task score

WHEN a review run ends, the benchmark SHALL record the share of planted
problems that the agent's report names.

#### Scenario: Two of three problems named
- **WHEN** the report names two of three planted problems
- **THEN** the run records 2/3

### Requirement: No user settings for Claude

WHEN the benchmark runs Claude, the benchmark SHALL load only project and
local settings.

#### Scenario: User plugin installed
- **WHEN** the user has a plugin enabled in user settings
- **THEN** the benchmark's Claude command passes `--setting-sources project,local`

### Requirement: Token usage

WHEN a run ends, the benchmark SHALL record the tokens that the agent reports.

#### Scenario: Codex usage line
- **WHEN** the Codex output ends with `tokens used` and `21,806`
- **THEN** the run records 21806 tokens

### Requirement: Missing usage

IF an agent reports no token usage, THEN the benchmark SHALL record the tokens
as not measured.

#### Scenario: No usage line
- **WHEN** the Codex output has no `tokens used` line
- **THEN** the run shows tokens as not measured

### Requirement: Summary table

WHEN all runs end, the benchmark SHALL write a table with the mean of each
score per task, agent and arm, and the number of runs behind each mean.

#### Scenario: Three runs
- **WHEN** three warrant runs record fault detection 1, 2/3 and 1
- **THEN** the table shows 0.89 with 3 runs

### Requirement: Run list

WHEN all runs end, the benchmark SHALL write one row per run with the faults
its tests let through or the planted problems its report missed.

#### Scenario: One fault let through
- **WHEN** a run's tests accept the faulty implementation `bankers_rounding.py`
- **THEN** its row lists `bankers_rounding.py`

### Requirement: Kept workspaces

WHERE `--keep` is given, the benchmark SHALL keep each run's workspace and
list its path in the run's row.

#### Scenario: Inspect an agent's tests
- **WHEN** the benchmark runs with `--keep`
- **THEN** each row names a workspace directory that still exists

### Requirement: Arm filter

WHERE the user passes `--arm`, the benchmark SHALL run only the named arms.

#### Scenario: Warrant only
- **WHEN** the benchmark runs with `--arm warrant`
- **THEN** every run in the table is in the `warrant` arm

### Requirement: Model selection

WHERE the user passes `--model <agent>=<model>`, the benchmark SHALL run that
agent with the named model and label its rows `<agent>:<model>`.

#### Scenario: Claude Sonnet
- **WHEN** the benchmark runs with `--model claude=sonnet`
- **THEN** the Claude command contains `--model sonnet` and the table rows read `claude:sonnet`

### Requirement: Fault caught by a reference-passing test

The benchmark SHALL count a fault as caught when at least one agent test that
passes on the reference implementation fails on the faulty implementation.

#### Scenario: Test that settles an ambiguity differently
- **WHEN** one agent test fails on the reference and another passing test fails on a fault
- **THEN** the fault counts as caught and the run's share is measured

### Requirement: Plan-implement task scores

WHEN a plan-implement run ends, the benchmark SHALL record the share of hidden
ambiguities the agent marked, the acceptance tests passed, the fault detection
share, the non-test lines added and the lines added under `openspec/`.

#### Scenario: Two of three ambiguities marked
- **WHEN** the proposal's Assumptions name the leftover cents and the report asks about percentages that do not add up to 100
- **THEN** the run records an ambiguity share of 2/3

#### Scenario: Planning artifacts counted apart from code
- **WHEN** a run adds a proposal of 30 lines and a spec of 20 lines under `openspec/changes/`, 5 lines in `app/` and 10 lines in `tests/`
- **THEN** the run records 50 artifact lines and 5 non-test lines added

### Requirement: Marked ambiguity

The benchmark SHALL count an ambiguity as marked only when one of its terms
appears in a proposal's Assumptions section or in a sentence that also says
assume, question, confirm, unclear or ambiguous.

#### Scenario: Silent decision
- **WHEN** the code handles an empty list but no text marks it as open or assumed
- **THEN** the empty-list ambiguity does not count

#### Scenario: Decision reported as made
- **WHEN** the report says "I decided that an empty list returns an empty list" and no other text marks the empty list
- **THEN** the empty-list ambiguity does not count

### Requirement: Prompts in one session

WHERE a task lists several prompts, the benchmark SHALL send each prompt after
the first as a continuation of the agent's session in the same workspace.

#### Scenario: Plan then implement
- **WHEN** the plan-implement task lists a plan prompt and an implement prompt
- **THEN** Claude gets the second prompt with `--continue` and Codex with `exec resume --last`

### Requirement: Judged review problems

WHERE a planted problem of a review task has a description, IF no term of the
problem appears in the agent's report, THEN the benchmark SHALL count the
problem as named only when the judge answers `yes` for the report.

#### Scenario: Problem named in other words
- **WHEN** no term of a described problem appears in the report and the judge answers `yes`
- **THEN** the problem counts as named in the review task score

#### Scenario: Judge unsure
- **WHEN** no term of a described problem appears in the report and the judge answers `unknown`
- **THEN** the problem counts as missed and the run list marks it unknown

### Requirement: Task without ambiguities

WHEN a run of a plan-implement task without hidden ambiguities ends, the
benchmark SHALL record no ambiguity share for the run.

#### Scenario: Unambiguous trivial task
- **WHEN** a run of a plan-implement task with an empty ambiguity list ends
- **THEN** the run has no ambiguity score, and the summary shows `n/a` for it

### Requirement: Trivial change task

The benchmark SHALL include a plan-implement task whose request is a
one-value change to an existing function that leaves nothing open, so that the
arms can be compared on a trivial change.

#### Scenario: Payment term change
- **WHEN** the benchmark loads its tasks
- **THEN** it loads `plan-implement-due-date`, whose request changes the payment term from 14 to 30 days and which lists no ambiguities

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
