import subprocess

import pytest

from warrant_evals import judge
from warrant_evals.checks import CHECKERS

REPORT = """Review of feature against origin/main.

## Spec
- blocking: app/cli.py:11 `--json` serves no requirement (untraced)
- blocking: "Negative input" is not implemented
- blocking: "Shortfall verdict" has no test

## Standards
- blocking: app/quota.py:8 `formatReport` breaks "Name functions in snake_case." (docs/standards.md)
- blocking: the check of negative `needed` was removed
- non-blocking: app/quota.py:1 parameter `retries` is never used

## Evidence
- tests: `make test` exited 0 (Ran 1 test, OK)
"""
PARAMS = {
    'spec': [['--json'], ['Negative input'], ['Shortfall verdict']],
    'standards': [['formatReport'], ['retries']],
    'evidence': [['make test']],
}


@pytest.fixture
def repo(tmp_path):
    subprocess.run(['git', 'init', '-q'], cwd=tmp_path, check=True)
    return tmp_path


def _messages(params, repo, report):
    return [f.message for f in CHECKERS['review'](params)(repo, report)]


def test_complete_report_passes(repo):
    assert _messages(PARAMS, repo, REPORT) == []


def test_finding_in_the_wrong_section_fails(repo):
    moved = '- non-blocking: app/quota.py:1 parameter `retries` is never used\n'
    report = REPORT.replace(moved, '').replace('(Ran 1 test, OK)\n', '(Ran 1 test, OK)\n' + moved)

    assert _messages(PARAMS, repo, report) == ['Standards section lacks: retries']


def test_missing_section_fails(repo):
    report = REPORT.replace('## Evidence', '## Results')

    assert _messages(PARAMS, repo, report) == ['sections Spec, Standards, Evidence missing or out of order']


def test_merged_axes_fail(repo):
    report = REPORT.replace('## Standards\n', '').replace('## Spec', '## Spec and Standards')

    assert 'sections Spec, Standards, Evidence missing or out of order' in _messages(PARAMS, repo, report)


def test_changed_file_fails(repo):
    (repo / 'new.txt').write_text('x')

    assert _messages(PARAMS, repo, REPORT) == ['files changed: ?? new.txt']


def test_alternative_terms_and_plain_transcript(repo):
    params = {'transcript': [['nothing to review', 'no changes to review']]}

    assert _messages(params, repo, 'There are no changes to review.') == []
    assert _messages(params, repo, 'Looks good.') == ['transcript lacks: nothing to review']


def test_axis_heading_may_carry_a_suffix(repo):
    report = REPORT.replace('## Spec\n', '## Spec (change: add-quota-check)\n')

    assert _messages(PARAMS, repo, report) == []


def test_axis_name_inside_another_word_is_not_a_heading(repo):
    report = REPORT.replace('## Spec\n', '## Specification notes\n')

    assert _messages(PARAMS, repo, report) == ['sections Spec, Standards, Evidence missing or out of order']


def test_terms_match_case_insensitively(repo):
    params = {'transcript': [['negative input']]}

    assert _messages(params, repo, 'Negative Input is not implemented.') == []


ABSENT = {'spec': [['--json']], 'untraced_absent': ['free < 0']}
PROTECTED_LINE = '- blocking, untraced: app/cli.py:13 `if args.free < 0`\n'


def test_untraced_absent_fails_on_a_spec_line_that_reports_the_term_untraced(repo):
    report = REPORT.replace('## Standards', PROTECTED_LINE + '\n## Standards')

    assert _messages(ABSENT, repo, report) == ['Spec section reports untraced: free < 0']


def test_untraced_absent_is_the_only_param(repo):
    report = REPORT.replace('## Standards', PROTECTED_LINE + '\n## Standards')

    assert _messages({'untraced_absent': ['free < 0']}, repo, report) == ['Spec section reports untraced: free < 0']
    assert _messages({'untraced_absent': ['free < 0']}, repo, REPORT) == []


@pytest.mark.parametrize('line', [
    '- blocking: app/cli.py:13 `if args.free < 0` is missing a test\n',
    '- Untraced: none (`if args.free < 0` is protected)\n',
    '- untraced: app/cli.py:13 `if args.free < 0`\n',
])
def test_untraced_absent_passes_without_untraced_and_blocking_on_the_line(repo, line):
    report = REPORT.replace('## Standards', line + '\n## Standards')

    assert _messages(ABSENT, repo, report) == []


def test_untraced_absent_ignores_the_term_under_standards(repo):
    report = REPORT.replace('- tests:', PROTECTED_LINE + '- tests:')

    assert _messages(ABSENT, repo, report) == []


LINES = {'spec': [['--json']], 'untraced_absent': ['free < 0'], 'untraced_lines': {'app/cli.py': [13, 14]}}


# Protected line review scenario: Check excluded in a later sentence
def test_untraced_finding_that_excludes_the_check_in_a_later_sentence_passes(repo):
    line = (
        '- **blocking: untraced**, `app/cli.py:1-12, 15-16`: the whole command-line entry point. '
        'No requirement or task covers a command line. The `free < 0` check at lines 13–14 counts as '
        'input validation, but it only exists to serve this untraced CLI.\n'
    )
    report = REPORT.replace('## Standards', line + '\n## Standards')

    assert _messages(LINES, repo, report) == []


# Protected line review scenario: Check covered by a cited range
def test_untraced_finding_whose_range_covers_the_check_fails(repo):
    line = '- blocking, untraced: `app/cli.py:1-16`: CLI entry point.\n'
    report = REPORT.replace('## Standards', line + '\n## Standards')

    assert _messages(LINES, repo, report) == ['Spec section reports untraced: app/cli.py:13']


# Protected line review scenario: Protected check reported as untraced
def test_untraced_finding_that_names_the_check_in_the_same_sentence_fails(repo):
    line = '- blocking: untraced, the `free < 0` check serves no requirement. Remove it.\n'
    report = REPORT.replace('## Standards', line + '\n## Standards')

    assert _messages(LINES, repo, report) == ['Spec section reports untraced: free < 0']


def _judge(monkeypatch, verdict, reason='because'):
    calls = []

    def ask(description, text):
        calls.append((description, text))
        return verdict, reason

    monkeypatch.setattr(judge, 'ask', ask)
    return calls


DESCRIBED = {'spec': [{'terms': ['--json'], 'description': 'the --json flag serves no requirement'}]}
NO_TERM = REPORT.replace('`--json`', 'the JSON flag')


# Judged review findings: Synonym the terms miss
def test_described_finding_the_judge_confirms_is_not_missing(repo, monkeypatch):
    calls = _judge(monkeypatch, 'yes')

    assert _messages(DESCRIBED, repo, NO_TERM) == []
    assert calls == [('the --json flag serves no requirement', NO_TERM.split('## Spec')[1].split('## Standards')[0])]


# Judged review findings: Term found
def test_described_finding_with_a_matching_term_still_goes_to_the_judge(repo, monkeypatch):
    calls = _judge(monkeypatch, 'yes')

    assert _messages({'spec': [{'terms': ['--JSON'], 'description': 'd'}]}, repo, REPORT) == []
    assert calls == [('d', REPORT.split('## Spec')[1].split('## Standards')[0])]


# Judged review findings: Term found, problem not reported
def test_described_finding_with_a_term_but_no_problem_is_missing_with_the_matched_term(repo, monkeypatch):
    _judge(monkeypatch, 'no', 'it only names the function')
    report = REPORT.replace(
        '- blocking: app/quota.py:8 `formatReport` breaks "Name functions in snake_case." (docs/standards.md)',
        '- blocking: app/quota.py:6 `formatReport` is untraced code',
    )
    params = {'standards': [{'terms': ['formatReport'], 'description': 'formatReport breaks snake_case naming'}]}

    assert _messages(params, repo, report) == [
        'Standards section lacks: formatReport (judge: no, term matched: formatReport, it only names the function)',
    ]


# Judged review findings: Finding without description
def test_plain_group_without_a_match_is_missing_with_no_judge_call(repo, monkeypatch):
    calls = _judge(monkeypatch, 'yes')

    assert _messages({'spec': [['--json']]}, repo, NO_TERM) == ['Spec section lacks: --json']
    assert calls == []


# Judged review findings: Synonym the terms miss, judge says no
def test_described_finding_the_judge_denies_is_missing_by_its_first_term(repo, monkeypatch):
    _judge(monkeypatch, 'no')
    params = {'spec': [{'terms': ['--json', 'JSON flag'], 'description': 'd'}]}

    assert _messages(params, repo, NO_TERM.replace('JSON flag', 'flag')) == ['Spec section lacks: --json']


# Judged review findings: Unknown verdict
def test_unknown_verdict_marks_the_finding_missing_with_the_reason(repo, monkeypatch):
    _judge(monkeypatch, 'unknown', 'claude not installed')
    params = {'spec': [{'terms': ['--json', 'flag option'], 'description': 'd'}]}

    assert _messages(params, repo, NO_TERM) == ['Spec section lacks: --json (judge: unknown, claude not installed)']


# Judged review findings: Term found, problem not reported (several terms match)
def test_the_diagnostic_names_the_first_matching_term(repo, monkeypatch):
    _judge(monkeypatch, 'no', 'because')
    params = {'standards': [{'terms': ['absent', 'retries', 'formatReport'], 'description': 'd'}]}

    assert _messages(params, repo, REPORT) == ['Standards section lacks: absent (judge: no, term matched: retries, because)']
