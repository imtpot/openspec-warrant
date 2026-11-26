## Why

The benchmark shows that warrant as a whole lists every open point and adds
about half the code lines of plain OpenSpec, at 1.3 to 1.7 times the cost. It
cannot show which part buys that: the artifact rules, the skills or the
sub-agent per task group. 2026 harness studies advise adding a control only
when a measurement justifies it, and report that added agents can lower
success. The benchmark also cannot show whether warrant beats a ready-made
combination of OpenSpec with obra/superpowers, which covers test first,
verification before completion and code review.

## Why code is needed

Arms are set up in `prepare_arm` in `evals/warrant_evals/benchmark.py`; a new
arm needs code that installs a different set of skills and rules. No
configuration of the existing three arms gives a partial warrant or another
skill set.

## What Changes

- Three new benchmark arms, run only when named with `--arm`:
  - `warrant-rules-only`: the shipped `rules` entries in `openspec/config.yaml`
    and the Warrant contract, without the `warrant-*` skills and without the
    `operations` guidance (which names those skills).
  - `warrant-no-subagents`: the full warrant arm without the sub-agent and
    smaller-model apply guidance; the verify-before-check-off entry is kept,
    worded per task group instead of per sub-agent report.
  - `openspec-superpowers`: the OpenSpec skills plus the skills of
    obra/superpowers at tag `v7.0.2`, with the contract as plain text, as in
    the `openspec` arm.
- Without `--arm`, the benchmark still runs `bare`, `openspec` and `warrant`.
- `docs/benchmark.md` describes the new arms and how to run them.

## Out of scope

This change adds arms to the harness; it does not run them or change the kit.

- Running the arms and publishing results (uses model quota, runs manually).
- An arm that is the full warrant arm without only the artifact review
  (`warrant-rules-only` also has no artifact review, together with no skills).
- Other external kits, such as mattpocock/skills.
- Removing any part of warrant based on the results.

## Assumptions

- The three arms are the ones chosen: rules only, no sub-agents, and
  OpenSpec with superpowers. Owner: requester (delegated the choice).
- superpowers is installed with the `skills` CLI from the `skills/` directory
  of the `v7.0.2` tag. Its plugin install also injects `using-superpowers` at
  session start through a hook; the skills install does not, so the arm
  measures superpowers as skills, which is how warrant is installed too.
  Owner: requester.
- New arms run only when named, so a default run costs the same as today.
  Owner: requester.
- Without sub-agents, the verify-before-check-off guidance reads "After each
  task group, run warrant-verify. Check off the group's tasks only when every
  verification command exited with 0." Owner: requester.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `benchmark`: the arm list, the arms run by default, and three ablation arms.

## Impact

- `evals/warrant_evals/benchmark.py`, `evals/warrant_evals/workspace.py`
  (a cached clone of superpowers next to the OpenSpec one).
- `evals/tests/test_benchmark.py`.
- `docs/benchmark.md`.
