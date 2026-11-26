## Why

The most common complaint against spec-driven tools is overhead on small
changes: "a sledgehammer to crack a nut" (Böckeler, Thoughtworks; repeated by
cameronsjo/spec-compare and felipefontoura/spec-driven-development-book). The
benchmark's four tasks are all medium-sized, so it cannot show how much
planning text and cost warrant adds to a trivial, unambiguous change compared
with no kit and plain OpenSpec.

## Why code is needed

No existing task measures a trivial change, and no score measures the volume
of planning artifacts. A new task needs a fixture, hidden acceptance tests and
faults, and the artifact volume needs a score in
`evals/warrant_evals/benchmark.py`; neither configuration nor documentation
can produce the measurement.

## What Changes

- New benchmark task `plan-implement-due-date` of the existing kind
  `plan-implement`: a small invoicing module whose payment term changes from
  14 to 30 days. The request is unambiguous; it lists no hidden ambiguities.
- Every plan-implement run also records `artifact_lines_count`: the lines the
  agent added under `openspec/` against the fixture commit.
- A plan-implement task without ambiguities records no ambiguity share
  instead of dividing by zero.
- `docs/benchmark.md` describes the task and the new score.

## Out of scope

This change adds one measurement; it does not change any skill or rule to
reduce overhead.

- Results tables in `README.md` and `docs/benchmark.md` (they need a real
  benchmark run, which uses model quota and runs manually).
- A trivial change without the words "OpenSpec change" in the request.
- Cost in dollars as a score.
- Other change sizes, such as emergency hotfixes.

## Assumptions

- The request names OpenSpec ("Plan it as an OpenSpec change"), as in
  `plan-implement-allocation`, so the task measures the overhead of the kits
  when they are used, not whether an agent chooses to use them. Owner:
  requester.
- The trivial change is a payment term of 14 to 30 days in a function that
  computes a due date. Owner: requester.
- "Artifact volume" is measured as lines added under `openspec/`, the same way
  `added_lines` counts code. Owner: requester.
- `tokens` stays the cost measure; dollar cost stays out of the scores.
  Owner: requester.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark`: plan-implement runs record artifact lines; a plan-implement
  task without ambiguities records no ambiguity share.

## Impact

- `evals/benchmark/plan-implement-due-date.toml` and
  `evals/benchmark/plan-implement-due-date/` (fixture, hidden acceptance
  tests, reference and faults).
- `evals/warrant_evals/benchmark.py`.
- `evals/tests/test_benchmark.py`.
- `docs/benchmark.md`.
