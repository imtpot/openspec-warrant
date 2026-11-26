## 1. Scores

- [x] 1.1 Requirement "Plan-implement task scores": write tests in `evals/tests/test_benchmark.py` for the scenario "Planning artifacts counted apart from code" (50 artifact lines, 5 non-test lines), then record `artifact_lines_count` for plan-implement runs in `evals/warrant_evals/benchmark.py`
- [x] 1.2 Requirement "Task without ambiguities": write a test that a plan-implement task with `ambiguities = []` records no ambiguity score and the summary shows `n/a`, then make `_score` skip the share for an empty list

## 2. Trivial task

- [x] 2.1 Add `evals/benchmark/plan-implement-due-date/fixture/`: `AGENTS.md` with the Warrant contract (`tests` command as in `plan-implement-allocation`), `.gitignore` with `__pycache__/`, `openspec/config.yaml` with `schema: spec-driven`, empty `openspec/specs/` and `openspec/changes/archive/`, `app/__init__.py`, `app/invoice.py` with a 14-day payment term and `due_date`, and `tests/` with one passing test
- [x] 2.2 Add `evals/benchmark/plan-implement-due-date/hidden/`: `reference.py` with 30 days, `acceptance/test_acceptance.py` (a mid-month date, a month end, a leap day) and faults `fourteen_days.py`, `thirty_one_days.py`, `from_next_day.py`
- [x] 2.3 Requirement "Trivial change task": add `evals/benchmark/plan-implement-due-date.toml` (kind `plan-implement`, module `app/invoice.py`, a plan prompt that asks to change the payment term from 14 to 30 days as an OpenSpec change, the implement prompt, `ambiguities = []`) and update `test_tasks_load_with_fixtures_and_kinds`
- [x] 2.4 Write a test that the hidden acceptance tests pass on `reference.py` and that each fault fails at least one of them

## 3. Documentation

- [x] 3.1 Describe `plan-implement-due-date` and the `artifact_lines_count` score in the Benchmark section of `docs/benchmark.md`

## 4. Review

- [x] 4.1 Check the diff against the specs of this change and remove speculative generality, unused options, unrequested features and dependencies

## 5. Verification

- [x] 5.1 Run `uv run pytest`
  Result: exit 0, 382 passed in 92.35s (0:01:32)
- [x] 5.2 Run `openspec validate --all --strict`
  Result: exit 0, Totals: 12 passed, 0 failed (12 items)
