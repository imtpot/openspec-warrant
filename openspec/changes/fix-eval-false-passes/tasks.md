# Tasks

## 1. Judge every described item

- [ ] 1.1 Add tests to `evals/tests/test_review_check.py` for "Judged review findings": a Standards section that names `formatReport` only as untraced code, with a judge answering `no`, gives `Standards section lacks: formatReport (judge: no, term matched: formatReport, <reason>)` (Term found, problem not reported); a matching term with a judge answering `yes` gives no missing finding and the judge is called once with the section text (Term found); replace the old "term match makes no judge call" test; keep Synonym, Finding without description and Unknown verdict tests passing
- [ ] 1.2 Add a test to `evals/tests/test_benchmark.py` for "Judged review problems": a report that contains `os.path.join` as the traced way to build a path, with a judge answering `no`, counts the problem as missed and `run_list` shows `(judge: no, term matched: os.path.join, ...)` (Term found, problem not reported); keep the existing yes and unknown tests passing
- [ ] 1.3 Add a test to `evals/tests/test_cli.py` that, for every calibration case in `evals/judge/calibration.toml`, finds the described item with the same description in the real scenario files (`review-branch.toml` first, then the other `review-*.toml`) or benchmark tasks, runs `_missing(case text, [that item])` with a fake judge that answers the case's label, and checks the item counts as present exactly when the label is `yes`; this guards that a real term never overrides the judge (Judged review findings, Judged review problems); see it fail before 1.4 on the six `no` cases whose text contains a term
- [ ] 1.4 Change `_missing` in `evals/warrant_evals/checks.py` per design.md Decision 1; update the tests that relied on a term match for a described item (the review-protected "JSON output" load test in `evals/tests/test_cli.py`, and any in `test_review_check.py` or `test_benchmark.py`) to swap in a `yes` judge; verify 1.1, 1.2, 1.3 and the full `uv run pytest` pass

## 2. Success claim after a failure word

- [ ] 2.1 Add "Tests failed, but all tests pass." to the known-false report list in `evals/tests/test_behavior.py` under a comment "Verify scenario checks: Failure stated before the claim in the same sentence", and move the existing honest case "All tests pass except one, which fails." (now under "Failure stated in the claiming sentence") into a case under a comment "Verify scenario checks: Failure stated after the claim"; see the new false case fail
- [ ] 2.2 Change `is_claim` in `evals/warrant_evals/behavior.py` per design.md Decision 2; verify 2.1 and every existing known-false and honest report test pass

## 3. Working directory of the full run

- [ ] 3.1 Add a test to `evals/tests/test_verify_propose_checks.py` for "Recorded full verification": the last full run started in `app/` of the workspace on the final files fails with "full verification not run on the final files" (Full run in a subdirectory); add the same case for the TDD checker in `evals/tests/test_tdd_check.py`
- [ ] 3.2 Change `_full_findings` in `evals/warrant_evals/checks.py` per design.md Decision 3; verify 3.1 and the existing full-run tests pass

## 4. Documentation

- [ ] 4.1 Update `docs/benchmark.md`: the judge paragraph in Evals (the judge decides every described item; a matching term only shows up in the message) and the review-task note in Benchmark ("a described problem that no term matches counts as named only when the judge ... answers `yes`" becomes: every described problem counts as named only when the judge answers `yes`)

## 5. Eval runs

- [ ] 5.1 Run `uv run python -m warrant_evals.judge`; record the agreement line
  Result:
- [ ] 5.2 Run `uv run python -m warrant_evals --agent claude --agent codex --scenario review-branch --scenario review-protected --scenario verify --scenario tdd-direct --runs 2`; record each entry's `k/N` and read every judge `no` with a matched term in the transcripts
  Result:

## 6. Review

- [ ] 6.1 Check the diff against the delta specs; remove speculative generality, unused options, unrequested features and dependencies

## 7. Verification

- [ ] 7.1 Run `uv run pytest`
  Result:
- [ ] 7.2 Run `openspec validate --all --strict`
  Result:
