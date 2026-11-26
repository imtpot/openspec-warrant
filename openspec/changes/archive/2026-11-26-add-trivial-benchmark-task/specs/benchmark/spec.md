## MODIFIED Requirements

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

## ADDED Requirements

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
