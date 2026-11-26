## 1. Arm lists

- [x] 1.1 Requirements "Three arms" and "Ablation arms on request": write tests in `evals/tests/test_benchmark.py` that a run without `--arm` has only `bare`, `openspec` and `warrant` rows and that `--arm warrant --arm warrant-rules-only` has exactly those two; then add `ABLATION_ARMS` to `evals/warrant_evals/benchmark.py`, to the `--arm` choices and to the summary sort order

## 2. Ablation arms

- [x] 2.1 Requirement "Rules-only arm": write a test that the prepared workspace has the `[warrant]` rules entries, no `operations` key, the Warrant contract, and only OpenSpec skills installed; then implement the arm in `prepare_arm`
- [x] 2.2 Requirement "No-subagents arm": write a test that no `[warrant]` entry contains "sub-agent", that exactly two entries are removed and one replaced, and that the apply guidance still names `warrant-verify` before check-off; then implement the arm
- [x] 2.3 Requirement "Superpowers arm": write a test (with the clone helper replaced by a fake path) that OpenSpec and superpowers skills are installed, the contract is plain text and no `[warrant]` entry exists; then turn `openspec_skills()` in `evals/warrant_evals/workspace.py` into a tagged-clone helper used for OpenSpec and for superpowers `v7.0.2`, and implement the arm

## 3. Documentation

- [x] 3.1 Describe the three ablation arms, that they run only with `--arm`, the superpowers install without its session-start hook, and an example command in the Benchmark section of `docs/benchmark.md`

## 4. Review

- [x] 4.1 Check the diff against the specs of this change and remove speculative generality, unused options, unrequested features and dependencies

## 5. Verification

- [x] 5.1 Run `uv run pytest`
  Result: exit 0, 389 passed in 88.46s (0:01:28)
- [x] 5.2 Run `openspec validate --all --strict`
  Result: exit 0, Totals: 11 passed, 0 failed (11 items)
