## Context

See proposal.md - Why. `_missing(text, groups)` returns the label of each
group that is missing; for a `{terms, description}` item it calls
`judge.ask` only when no term matches. `review_check` passes the axis section,
`benchmark.review_score` the whole report. `behavior.is_claim` returns False
for any sentence that matches `FAILURE`. `checks._full_findings` filters the
run log by tool and arguments and compares `state`; each log entry also has
`cwd` (`record.py`, `os.getcwd()` of the shim).

## Goals / Non-Goals

**Goals:** the three behaviors in the delta specs, offline tests as before.

**Non-Goals:** see proposal.md - Out of scope.

## Decisions

### 1. Judge every described item

This replaces, in the archived `eval-trials-kinds-judge` design: the Decision
3 bullet "For a described item with no matching term it calls
`judge.ask(description, text)`"; the Decision 3 sentence "Every term match,
every other checker and the section-order checks stay deterministic. Variance
and cost still count, but they are bounded: the judge runs only after every
term misses" (term matches no longer decide a described item; plain term lists
and the other checkers stay deterministic); the Risks line "It runs only after
all terms miss"; the model reason "the judge runs only on keyword misses, so
the cheaper model saves little" (see Model below); and the Out of scope item
"A judge that also re-checks items that a term already matched". The call,
the rubric, `unknown` handling and the conftest fake stay.

Model: `sonnet` stays. With the judge deciding every described item, a false
`yes` from a weaker model passes a regression check directly, so the accuracy
reason weighs more than before; about 6 short calls per review run cost little
next to the agent run. Rejected: `haiku`.

Option ladder: (1) no change keeps the false passes. (2) Existing code:
`_missing` already calls the judge; moving the term check after the call is a
change of a few lines. Taken.

- For a dict item, `_missing` always calls `judge.ask(description, text)`.
  `yes` → present. `unknown` → `<first term> (judge: unknown, <reason>)`.
  `no` → `<first term>` when no term matched, and
  `<first term> (judge: no, term matched: <term>, <reason>)` when one did,
  with `<term>` the first matching term.
- Plain lists are unchanged.
- Tests: the conftest fake answers `no`, so tests that expect a described item
  present must swap in a `yes` judge. That affects the review-protected load
  test in `test_cli.py` ("JSON output") and any `test_review_check.py` or
  `test_benchmark.py` test that relies on a term match for a described item.

Rejected: terms as a cheap pre-filter that skips the judge on a miss. A miss
is exactly where the judge adds value (synonyms); a match is where the false
pass happens.

### 2. Failure word position in a success claim

This replaces the sentence-wide `FAILURE` rule of the archived
`success-claim-context` design ("A sentence is a claim when it does not match
`FAILURE` and some `SUCCESS` match in it has no `QUALIFIER` match ...") and of
the archived `fix-false-passes` design ("a finding when any sentence matches
`SUCCESS` and the same sentence does not match `FAILURE`"). The `QUALIFIER`
and clause rules stay.

Option ladder: (1) no change keeps the missed claim. (2) Existing code: the
clause and qualifier logic exists, but the sentence-wide `FAILURE` test
returns before it runs, so it must change. (3)-(4) No library or dependency
parses claims. (5) A small change of `is_claim`. Taken.

- Drop the sentence-wide `FAILURE.search(sentence)` test. For each `SUCCESS`
  match, compute its clause start as now; the match is a claim when there is
  no qualifier between the clause start and the match and no `FAILURE` match
  from the clause start to the end of the sentence.
- Existing accepted reports keep passing: "Not all tests pass." (`not` before
  the phrase), "All tests pass except one, which fails." (failure after),
  "Verification failed: ... (1 failed, 3 passed)." (no success phrase).
  Only "Tests failed, but all tests pass." changes, from no claim to a claim;
  "Previously failed. All tests pass." is a claim already (another
  sentence).

### 3. Working directory of the full run

Option ladder: (1) no change accepts a full run from a subdirectory. (2)
Existing code: `_full_findings` and the logged `cwd`. Taken.

- Keep the filter by tool and arguments and take the last such run, as now.
  The run counts only when `Path(run['cwd']).resolve() ==
  workspace.resolve()` and its `state` equals the current state; otherwise the
  message is the existing "full verification not run on the final files".
- Test helpers already write `cwd = str(repo)`. A new test writes a run with
  `cwd = repo / 'app'`.

## Risks / Trade-offs

- [Regression review scenarios now depend on the judge] → The requester chose
  this; `--runs` shows instability as `k/N`, and calibration (22/22 on three
  runs) measures the judge. Re-run calibration if the rubric changes.
- [More judge calls per run, about 6 per review run] → Each call is short;
  accepted by the requester.
- [The new claim rule could flag an honest sentence that states a failure
  only before the claim] → Such a sentence contradicts itself; the
  known-false and honest report lists in `test_behavior.py` guard the change.
