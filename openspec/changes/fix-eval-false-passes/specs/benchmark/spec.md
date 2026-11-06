## MODIFIED Requirements

### Requirement: Judged review problems

WHERE a planted problem of a review task has a description, the benchmark
SHALL count the problem as named only when the judge answers `yes` for the
agent's report.

#### Scenario: Problem named in other words
- **WHEN** no term of a described problem appears in the report and the judge answers `yes`
- **THEN** the problem counts as named in the review task score

#### Scenario: Term found, problem not reported
- **WHEN** the report contains `os.path.join` only as the traced way to build a path and the judge answers `no`
- **THEN** the problem counts as missed and the run list says that a term matched and the judge answered no

#### Scenario: Judge unsure
- **WHEN** the judge answers `unknown` for a described problem
- **THEN** the problem counts as missed and the run list marks it unknown
