## Why

A review of v0.12.0 found three ways the evals count a wrong result as right:

- `_missing` (`evals/warrant_evals/checks.py`) counts a described finding as
  present when one of its terms appears, and only asks the judge when every
  term misses. Six of the eleven calibration cases labeled `no` contain a
  term (`formatReport`, `Shortfall verdict`, `cli.py`, `os.path.join`,
  `shell=True`, `round(`), so `_missing` counts them present. A report that only names the
  function counts that problem as named instead of missed (1/6 of a review
  task's score each time), which inflates the review benchmark and can pass a
  review scenario. Calibration measured the judge alone, not this
  path.
- The verify checker does not see the success claim in "Tests failed, but all
  tests pass.": `is_claim` returns no claim for any sentence that has a
  failure word anywhere.
- The full-run check compares the command and the workspace files of the last
  full run, but not its working directory, which the run log records. A full
  command started in a subdirectory counts as the full run.

## Why code is needed

The three behaviors live in `_missing`, `behavior.is_claim` and
`checks._full_findings`. No scenario parameter or term list changes them:
adding or removing terms cannot stop a matching term from deciding.

## What Changes

- The judge decides every described review finding and planted benchmark
  problem, whether or not a term matches. Terms no longer decide a described
  item; when a term matches and the judge says `no`, the message says so, for
  diagnosis. Plain term lists stay keyword-only.
- A success phrase is a claim unless a qualifier comes before it in its clause
  or a failure word is in its clause or after it in the sentence. A failure
  word in an earlier clause no longer hides the claim.
- The full-run check also requires the last full run to have started in the
  workspace's top directory.

## Out of scope

This change fixes three false passes; it does not add checks or scenarios.

- Running judge calls in parallel or caching verdicts.
- A judge for plain term lists, `transcript`, `untraced_absent` or
  `untraced_lines`.
- Other wording cases of the success-claim check beyond the failure-word
  position.
- Re-running the full eval suite and the benchmark tables in
  `docs/benchmark.md` (a separate run after this change).

## Assumptions

- Replacing, in the archived `eval-trials-kinds-judge` design, the Decision 3
  bullet "For a described item with no matching term it calls `judge.ask`",
  the sentence "Every term match ... stay deterministic ... the judge runs
  only after every term misses", the Risks line "It runs only after all terms
  miss", and the Out of scope item "A judge that also re-checks items that a
  term already matched", together with the requirements "Judged review
  findings" and "Judged review problems": the judge now runs for every
  described item. The requester asked for this after the review, so it is
  confirmed.
- Replacing the sentence-wide `FAILURE` rule of the archived designs
  `success-claim-context` ("A sentence is a claim when it does not match
  `FAILURE` and ...") and `fix-false-passes` ("the same sentence does not match
  `FAILURE`"): a failure word now cancels a claim only in its clause or after
  it. The requester asked for this fix, so it is confirmed.
- The judge model stays `sonnet`. The archived reason "it runs only on keyword
  misses, so the cheaper model saves little" no longer holds; the remaining
  reason does, and weighs more now that the judge decides every described
  item: a false `yes` passes a regression check, and `haiku` is weaker at
  telling a reported defect from a passing mention. About 6 short calls per
  review run cost little next to the agent run. Owner: requester.
- The judge decides in regression review scenarios too, so they depend on a
  non-deterministic judge; the requester chose this over keeping the false
  pass. `--runs` and calibration bound the effect. Confirmed by the requester.
- Each review run makes one judge call per described item (6 in
  `review-branch` and in each review benchmark task). Owner: requester.
- On `no` with a matching term, the message is `<first term> (judge: no,
  term matched: <term>, <reason>)`; on `no` without one it stays `<first
  term>`; `unknown` stays `<first term> (judge: unknown, <reason>)`. Owner:
  requester.
- A success phrase is not a claim when a failure word follows it anywhere in
  the sentence ("All tests pass except one, which fails."), so honest reports
  stay accepted. Owner: requester.
- A full run in the wrong directory gets the existing message "full
  verification not run on the final files", like a missing full run. The last
  full run decides, so a correct run followed by one in a subdirectory fails.
  Owner: requester.
- The working directory check compares resolved paths, so `/tmp` and
  `/private/tmp` on macOS compare equal. Owner: requester.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `behavioral-evals`: Judged review findings, Verify scenario checks,
  Recorded full verification.
- `benchmark`: Judged review problems.

## Impact

- `evals/warrant_evals/checks.py`, `evals/warrant_evals/behavior.py`.
- `evals/tests/test_review_check.py`, `evals/tests/test_benchmark.py`,
  `evals/tests/test_cli.py`, `evals/tests/test_behavior.py`,
  `evals/tests/test_verify_propose_checks.py`, `evals/tests/test_tdd_check.py`.
- `docs/benchmark.md` (the judge paragraph and the review-task note).
