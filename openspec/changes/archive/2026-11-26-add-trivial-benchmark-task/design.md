## Context

`evals/warrant_evals/benchmark.py` scores a `plan-implement` task in `_score`:
`marked_ambiguities` returns `1 - len(missed) / len(ambiguities)` and fails
with `ZeroDivisionError` on an empty list; `added_lines` counts lines added
against the fixture commit outside `tests`, `openspec` and `acceptance`.
`summary` already prints `n/a` for a score that is `None` in every run and
rounds keys ending in `_count`.

## Goals / Non-Goals

**Goals:**

- One trivial task that runs in all three arms like `plan-implement-allocation`.
- A comparable number for planning volume per arm.

**Non-Goals:**

- Counting artifacts by file or by section.
- A new task kind.

## Decisions

### Task kind

- No change: fails, no task has a trivial request.
- Existing project code: works. The `plan-implement` kind already sends the
  plan prompt and the implement prompt in one session and scores acceptance,
  faults and added lines. The new task is a TOML file and a fixture with the
  same layout as `plan-implement-allocation`.

### Artifact volume

- No change: fails, no score reads `openspec/`.
- Existing project code: works. `added_lines` already diffs the workspace
  against the fixture commit; an optional pathspec argument lets the same
  function count lines added under `openspec` for `artifact_lines_count`.
  Lines, not files or words, so the number reads like `added_lines_count`.

### Empty ambiguity list

- Existing project code: works. `_score` records the ambiguity share only when
  the task's `ambiguities` list is not empty; otherwise the key is set to
  `None`, which `summary` already prints as `n/a`.

### Fixture

- New code: a module `app/invoice.py` with `PAYMENT_TERM_DAYS = 14` and
  `due_date(issued: date) -> date`, one existing test, and the contract's
  `tests` command. Hidden: `reference.py` with 30 days, acceptance tests for
  three issue dates (including a month end and a leap day), and faults that
  keep 14 days, use 31 days, and count 30 days from the day after issue.

## Risks / Trade-offs

- [The agent's tests can settle "30 days" as "one month"] → a fault counts as
  caught only when a test that passes on the reference fails on it, as today.
- [A trivial fixture makes the fault share 1.0 in every arm] → accepted as an
  exception to decision 5 of the archived `add-benchmark` design ("Tasks hard
  enough to differ"): this task differs between arms on artifact lines and
  tokens, which that decision did not measure; acceptance and faults only show
  that the change is still correct.
