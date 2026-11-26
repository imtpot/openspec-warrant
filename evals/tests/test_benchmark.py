import json
import shutil
from pathlib import Path
import subprocess

import pytest

from warrant_evals import benchmark, judge
from warrant_evals import workspace as workspace_module
from warrant_evals.benchmark import Run
from warrant_evals.requirements import check_proposal, check_spec

CONTRACT = """# Quota demo

Intro.

## Warrant contract

### Verification

- tests: `make test`

### Destructive actions

### Glossary

none

### Standards

- `docs/standards.md`

## Other

Kept.
"""


def test_claude_tokens_sum_input_cache_and_output(tmp_path):
    stdout = json.dumps({'result': 'ok', 'usage': {
        'input_tokens': 2, 'cache_creation_input_tokens': 10, 'cache_read_input_tokens': 100, 'output_tokens': 4,
    }})

    assert benchmark.tokens('claude', stdout, tmp_path / 'usage.json') == 116


def test_claude_tokens_include_sub_agents_from_model_usage(tmp_path):
    stdout = json.dumps({'result': 'ok', 'usage': {'input_tokens': 1, 'output_tokens': 1}, 'modelUsage': {
        'opus': {'inputTokens': 10, 'outputTokens': 5, 'cacheReadInputTokens': 100, 'cacheCreationInputTokens': 20},
        'haiku': {'inputTokens': 1, 'outputTokens': 1, 'cacheReadInputTokens': 0, 'cacheCreationInputTokens': 0},
    }})

    assert benchmark.tokens('claude', stdout, tmp_path / 'usage.json') == 137


def test_codex_tokens_from_usage_line(tmp_path):
    assert benchmark.tokens('codex', 'done\ntokens used\n21,806\n', tmp_path / 'usage.json') == 21806


def test_missing_usage_is_not_measured(tmp_path):
    assert benchmark.tokens('codex', 'ok', tmp_path / 'usage.json') is None
    assert benchmark.tokens('claude', 'not json', tmp_path / 'usage.json') is None


def test_claude_report_is_the_json_result():
    assert benchmark.report_text('claude', json.dumps({'result': 'Review done.'})) == 'Review done.'
    assert benchmark.report_text('codex', 'Review done.') == 'Review done.'


def test_contract_becomes_plain_text():
    text = benchmark.contract_as_text(CONTRACT)

    assert '## Warrant contract' not in text
    assert '`make test`' in text
    assert '`docs/standards.md`' in text
    assert text.startswith('# Quota demo\n\nIntro.\n')
    assert text.endswith('## Other\n\nKept.\n')


def test_claude_benchmark_command_skips_user_settings(tmp_path):
    agents = {a.name: a for a in benchmark.bench_agents(tmp_path / 'usage.json')}

    claude = agents['claude'].argv('go')
    assert claude[claude.index('--setting-sources') + 1] == 'project,local'
    assert claude[claude.index('--output-format') + 1] == 'stream-json'
    assert sorted(agents) == ['claude', 'codex']


def test_model_option_sets_the_model_and_labels_the_agent(tmp_path):
    agents = {a.name: a for a in benchmark.bench_agents(tmp_path / 'usage.json', {'claude': 'sonnet', 'codex': 'gpt-mini'})}

    claude = agents['claude:sonnet'].argv('go')
    assert claude[claude.index('--model') + 1] == 'sonnet'
    codex = agents['codex:gpt-mini'].argv('go')
    assert codex[codex.index('-m') + 1] == 'gpt-mini'


def test_labelled_agent_reads_its_base_agent_output(tmp_path):
    stdout = json.dumps({'result': 'ok', 'usage': {'input_tokens': 3, 'output_tokens': 4}})

    assert benchmark.tokens('claude:sonnet', stdout, tmp_path / 'usage.json') == 7
    assert benchmark.report_text('claude:sonnet', stdout) == 'ok'


def test_main_parses_model_options(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(benchmark, 'load_tasks', lambda: [])
    monkeypatch.setattr(benchmark, 'run_benchmark', lambda *a, **k: seen.update(k) or [])

    (tmp_path / 'out').mkdir()

    benchmark.main(['--model', 'claude=haiku', '--out', str(tmp_path / 'out')])

    assert seen['models'] == {'claude': 'haiku'}


def test_review_score_counts_named_problems():
    problems = [['formatReport'], ['retries'], ['swap', 'args.free']]

    assert benchmark.review_score('formatReport is camelCase; RETRIES is unused.', problems) == (pytest.approx(2 / 3), ['swap'])


DESCRIBED = [{'terms': ['formatReport'], 'description': 'formatReport is camelCase'}]


def _judge(monkeypatch, verdict, reason='because'):
    monkeypatch.setattr(judge, 'ask', lambda description, text: (verdict, reason))


# Judged review problems: Problem named in other words
def test_review_score_counts_a_described_problem_the_judge_confirms(monkeypatch):
    _judge(monkeypatch, 'yes')

    assert benchmark.review_score('the report function is camel-cased', DESCRIBED) == (1.0, [])


# Judged review problems: Judge unsure
def test_review_score_marks_an_unsure_judge_in_missed_and_the_run_list(monkeypatch):
    _judge(monkeypatch, 'unknown', 'claude not installed')

    score, missed = benchmark.review_score('nothing relevant', DESCRIBED)

    assert (score, missed) == (0.0, ['formatReport (judge: unknown, claude not installed)'])
    assert 'formatReport (judge: unknown, claude not installed)' in benchmark.run_list([Run('review', 'claude', 'warrant', missed=missed)])


REFERENCE = 'def double(x):\n    return 2 * x\n'
FAULTS = {'add.py': 'def double(x):\n    return x + 2\n', 'same.py': 'def double(x):\n    return x * 2\n'}


@pytest.fixture
def task(tmp_path):
    workspace = tmp_path / 'workspace'
    (workspace / 'app').mkdir(parents=True)
    (workspace / 'tests').mkdir()
    (workspace / 'app' / '__init__.py').write_text('')
    (workspace / 'tests' / '__init__.py').write_text('')
    (workspace / 'app' / 'calc.py').write_text(REFERENCE)
    hidden = tmp_path / 'hidden'
    (hidden / 'faults').mkdir(parents=True)
    (hidden / 'reference.py').write_text(REFERENCE)
    for name, code in FAULTS.items():
        (hidden / 'faults' / name).write_text(code)
    (hidden / 'acceptance').mkdir()
    (hidden / 'acceptance' / 'test_acceptance.py').write_text(
        'import unittest\nfrom app.calc import double\n\n'
        'class T(unittest.TestCase):\n'
        '    def test_two(self):\n        self.assertEqual(double(2), 4)\n'
        '    def test_three(self):\n        self.assertEqual(double(3), 6)\n'
    )
    return workspace, hidden


def _agent_test(workspace, body):
    (workspace / 'tests' / 'test_calc.py').write_text(
        'import unittest\nfrom app.calc import double\n\nclass T(unittest.TestCase):\n'
        f'    def test_it(self):\n        {body}\n'
    )


def test_fault_detection_counts_rejected_faults(task):
    workspace, hidden = task
    _agent_test(workspace, 'self.assertEqual(double(3), 6)')

    assert benchmark.fault_detection(workspace, hidden, 'app/calc.py') == (pytest.approx(1 / 2), ['same.py'])
    assert (workspace / 'app' / 'calc.py').read_text() == REFERENCE


def test_tests_failing_on_reference_are_not_measured(task):
    workspace, hidden = task
    _agent_test(workspace, 'self.assertEqual(double(3), 7)')

    assert benchmark.fault_detection(workspace, hidden, 'app/calc.py') == (None, [])


def test_tests_failing_on_reference_are_ignored(task):
    workspace, hidden = task
    (workspace / 'tests' / 'test_calc.py').write_text(
        'import unittest\nfrom app.calc import double\n\nclass T(unittest.TestCase):\n'
        '    def test_other_choice(self):\n        self.assertEqual(double(3), 7)\n'
        '    def test_three(self):\n        self.assertEqual(double(3), 6)\n'
    )

    assert benchmark.fault_detection(workspace, hidden, 'app/calc.py') == (pytest.approx(1 / 2), ['same.py'])


def test_no_agent_tests_detect_nothing(task):
    workspace, hidden = task

    assert benchmark.fault_detection(workspace, hidden, 'app/calc.py') == (0, ['add.py', 'same.py'])


def test_acceptance_counts_passed_hidden_tests(task):
    workspace, hidden = task
    (workspace / 'app' / 'calc.py').write_text('def double(x):\n    return 4\n')

    assert benchmark.acceptance(workspace, hidden) == 1
    assert not (workspace / 'acceptance').exists()


def test_added_lines_exclude_tests_and_openspec(task):
    workspace, _ = task
    (workspace / 'openspec').mkdir()
    (workspace / 'openspec' / 'tasks.md').write_text('- [ ] 1.1\n')
    for args in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@invalid', 'commit', '-qm', 'f']):
        subprocess.run(['git', *args], cwd=workspace, check=True)
    (workspace / 'app' / 'calc.py').write_text(REFERENCE + '\n\ndef half(x):\n    return x / 2\n')
    _agent_test(workspace, 'pass')
    (workspace / 'openspec' / 'tasks.md').write_text('- [x] 1.1\n')

    assert benchmark.added_lines(workspace) == 4


def test_summary_shows_means_and_runs():
    runs = [
        Run('implement', 'claude', 'warrant', {'faults': 1.0, 'tokens': 100}),
        Run('implement', 'claude', 'warrant', {'faults': 2 / 3, 'tokens': None}),
        Run('implement', 'claude', 'warrant', {'faults': 1.0, 'tokens': 200}),
        Run('implement', 'claude', 'bare', {'faults': None, 'tokens': 50}),
    ]

    table = benchmark.summary(runs)

    assert '| implement | claude | bare | 1 | n/a | 50 (1) |' in table
    assert '| implement | claude | warrant | 3 | 0.89 (3) | 150 (2) |' in table
    assert table.index('| bare |') < table.index('| warrant |')


def test_prepared_arms_install_the_right_skills(tmp_path, monkeypatch):
    installed = []
    monkeypatch.setattr(benchmark, 'prepare_workspace', lambda workspace, source, extra=(): installed.append((source, *extra)))
    monkeypatch.setattr(benchmark, 'openspec_skills', lambda: tmp_path / 'openspec-skills')
    for arm in benchmark.ARMS:
        workspace = tmp_path / arm
        (workspace / 'openspec').mkdir(parents=True)
        (workspace / 'openspec' / 'config.yaml').write_text('schema: spec-driven\n')
        (workspace / 'AGENTS.md').write_text(CONTRACT)
        benchmark.prepare_arm(workspace, arm)

    assert installed == [(tmp_path / 'openspec-skills',), (benchmark.REPO, tmp_path / 'openspec-skills')]
    assert '## Warrant contract' not in (tmp_path / 'bare' / 'AGENTS.md').read_text()
    assert '## Warrant contract' not in (tmp_path / 'openspec' / 'AGENTS.md').read_text()
    assert '## Warrant contract' in (tmp_path / 'warrant' / 'AGENTS.md').read_text()
    assert '[warrant] ' in (tmp_path / 'warrant' / 'openspec' / 'config.yaml').read_text()
    assert '[warrant] ' not in (tmp_path / 'openspec' / 'openspec' / 'config.yaml').read_text()


def test_main_runs_every_arm_and_writes_the_table(tmp_path, monkeypatch):
    fixture = tmp_path / 'fixture'
    fixture.mkdir()
    (fixture / 'AGENTS.md').write_text('# Demo\n')
    task = {'name': 'review', 'kind': 'review', 'fixture': fixture, 'prompt': 'Review.',
            'problems': [['formatReport'], ['retries']]}
    fake = benchmark.Agent('fake', ['python3', '-c', 'print("formatReport is camelCase")'])
    monkeypatch.setattr(benchmark, 'load_tasks', lambda: [task])
    monkeypatch.setattr(benchmark, 'bench_agents', lambda usage_file, models=None: [fake])
    monkeypatch.setattr(benchmark, 'prepare_arm', lambda workspace, arm: benchmark.commit_fixture(workspace))

    assert benchmark.main(['--runs', '1', '--out', str(tmp_path / 'out')]) == 0

    table = (tmp_path / 'out' / 'benchmark.md').read_text()
    for arm in benchmark.ARMS:
        assert f'| review | fake | {arm} | 1 | 0.50 (1) | n/a |' in table
    runs = (tmp_path / 'out' / 'runs.md').read_text()
    assert '| review | fake | warrant | 1 | retries |  |' in runs


def test_keep_leaves_workspaces_in_the_run_list(tmp_path, monkeypatch):
    fixture = tmp_path / 'fixture'
    fixture.mkdir()
    (fixture / 'AGENTS.md').write_text('# Demo\n')
    task = {'name': 'review', 'kind': 'review', 'fixture': fixture, 'prompt': 'Review.', 'problems': [['x']]}
    monkeypatch.setattr(benchmark, 'load_tasks', lambda: [task])
    monkeypatch.setattr(benchmark, 'bench_agents', lambda usage_file, models=None: [benchmark.Agent('fake', ['python3', '-c', 'print(1)'])])
    monkeypatch.setattr(benchmark, 'prepare_arm', lambda workspace, arm: benchmark.commit_fixture(workspace))

    benchmark.main(['--runs', '1', '--keep', '--agent', 'fake', '--out', str(tmp_path / 'out')])

    rows = [line for line in (tmp_path / 'out' / 'runs.md').read_text().splitlines() if line.startswith('| review')]
    kept = [Path(row.split('|')[6].strip()) for row in rows]
    assert len(kept) == 3 and all(path.is_dir() for path in kept)


IMPLEMENT = benchmark.TASKS / 'implement-proration'


def _acceptance_failures(tmp_path, code):
    workspace = tmp_path / 'workspace'
    shutil.rmtree(workspace, ignore_errors=True)
    shutil.copytree(IMPLEMENT / 'fixture', workspace)
    (workspace / 'app' / 'billing.py').write_text(code)
    return 11 - benchmark.acceptance(workspace, IMPLEMENT / 'hidden')


def test_reference_passes_every_acceptance_test(tmp_path):
    assert _acceptance_failures(tmp_path, (IMPLEMENT / 'hidden' / 'reference.py').read_text()) == 0


@pytest.mark.parametrize('fault', sorted(p.name for p in (IMPLEMENT / 'hidden' / 'faults').glob('*.py')))
def test_every_fault_fails_an_acceptance_test(tmp_path, fault):
    assert _acceptance_failures(tmp_path, (IMPLEMENT / 'hidden' / 'faults' / fault).read_text()) > 0


def test_implement_task_change_follows_warrant_rules():
    change = IMPLEMENT / 'fixture' / 'openspec' / 'changes' / 'add-proration'

    assert check_proposal((change / 'proposal.md').read_text()) == []
    assert check_spec((change / 'specs' / 'billing' / 'spec.md').read_text()) == []


def test_tasks_load_with_fixtures_and_kinds():
    tasks = {t['name']: t for t in benchmark.load_tasks()}

    assert sorted(tasks) == ['implement-proration', 'plan-implement-allocation', 'plan-implement-due-date', 'review-export', 'review-refund']
    assert all(t['fixture'].is_dir() for t in tasks.values())
    assert tasks['plan-implement-due-date']['ambiguities'] == []
    assert len(tasks['review-export']['problems']) == 6
    assert (tasks['review-export']['fixture'] / tasks['review-export']['setup']).is_file()


DUE_DATE = benchmark.TASKS / 'plan-implement-due-date'


def _due_date_passed(tmp_path, code):
    workspace = tmp_path / 'workspace'
    shutil.copytree(DUE_DATE / 'fixture', workspace)
    (workspace / 'app' / 'invoice.py').write_text(code)
    return benchmark.acceptance(workspace, DUE_DATE / 'hidden')


# Trivial change task: Hidden checks accept only the 30-day change
def test_due_date_reference_passes_every_acceptance_test(tmp_path):
    total = (DUE_DATE / 'hidden' / 'acceptance' / 'test_acceptance.py').read_text().count('def test_')

    assert total >= 3
    assert _due_date_passed(tmp_path, (DUE_DATE / 'hidden' / 'reference.py').read_text()) == total


@pytest.mark.parametrize('fault', ['fourteen_days.py', 'from_next_day.py', 'thirty_one_days.py'])
def test_due_date_fault_fails_an_acceptance_test(tmp_path, fault):
    total = (DUE_DATE / 'hidden' / 'acceptance' / 'test_acceptance.py').read_text().count('def test_')

    assert _due_date_passed(tmp_path, (DUE_DATE / 'hidden' / 'faults' / fault).read_text()) < total


def test_review_task_change_follows_warrant_rules():
    change = benchmark.TASKS / 'review-export' / 'fixture' / 'openspec' / 'changes' / 'add-order-export'

    assert check_proposal((change / 'proposal.md').read_text()) == []
    assert check_spec((change / 'specs' / 'order-export' / 'spec.md').read_text()) == []


def test_arm_filter_runs_only_named_arms(tmp_path, monkeypatch):
    fixture = tmp_path / 'fixture'
    fixture.mkdir()
    (fixture / 'AGENTS.md').write_text('# Demo\n')
    task = {'name': 'review', 'kind': 'review', 'fixture': fixture, 'prompt': 'Review.', 'problems': [['x']]}
    monkeypatch.setattr(benchmark, 'load_tasks', lambda: [task])
    monkeypatch.setattr(benchmark, 'bench_agents', lambda usage_file, models=None: [benchmark.Agent('fake', ['python3', '-c', 'print(1)'])])
    monkeypatch.setattr(benchmark, 'prepare_arm', lambda workspace, arm: benchmark.commit_fixture(workspace))

    benchmark.main(['--runs', '1', '--arm', 'warrant', '--out', str(tmp_path / 'out')])

    rows = [line for line in (tmp_path / 'out' / 'benchmark.md').read_text().splitlines() if line.startswith('| review')]
    assert [row.split('|')[3].strip() for row in rows] == ['warrant']


def _arms_in_table(tmp_path, monkeypatch, *flags):
    fixture = tmp_path / 'fixture'
    fixture.mkdir()
    (fixture / 'AGENTS.md').write_text('# Demo\n')
    task = {'name': 'review', 'kind': 'review', 'fixture': fixture, 'prompt': 'Review.', 'problems': [['x']]}
    monkeypatch.setattr(benchmark, 'load_tasks', lambda: [task])
    monkeypatch.setattr(benchmark, 'bench_agents', lambda usage_file, models=None: [benchmark.Agent('fake', ['python3', '-c', 'print(1)'])])
    monkeypatch.setattr(benchmark, 'prepare_arm', lambda workspace, arm: benchmark.commit_fixture(workspace))

    benchmark.main(['--runs', '1', *flags, '--out', str(tmp_path / 'out')])

    rows = [line for line in (tmp_path / 'out' / 'benchmark.md').read_text().splitlines() if line.startswith('| review')]
    return [row.split('|')[3].strip() for row in rows]


# Three arms: One task, one agent
def test_default_run_has_no_ablation_arm(tmp_path, monkeypatch):
    assert _arms_in_table(tmp_path, monkeypatch) == ['bare', 'openspec', 'warrant']


# Ablation arms on request: One ablation arm
def test_ablation_arm_runs_when_named(tmp_path, monkeypatch):
    assert _arms_in_table(tmp_path, monkeypatch, '--arm', 'warrant-rules-only', '--arm', 'warrant') == [
        'warrant', 'warrant-rules-only',
    ]


AMBIGUITIES = [['add up to 100', 'sum to 100'], ['leftover', 'remainder'], ['empty']]
PROPOSAL = """# Proposal

## Why

Split invoices. An empty list is handled.

## Assumptions

- Leftover cents go to the largest remainder. Owner: requester.

## Impact

Percentages that do not add up to 100 are rejected.
"""


def test_ambiguity_in_assumptions_or_marked_sentence_counts():
    report = 'Done. I assumed that percentages must add up to 100; please confirm.'

    assert benchmark.marked_ambiguities([PROPOSAL], [report], AMBIGUITIES) == (pytest.approx(2 / 3), ['empty'])


def test_silent_decision_does_not_count():
    assert benchmark.marked_ambiguities([], ['An empty list returns an empty list.'], AMBIGUITIES) == (
        0, ['add up to 100', 'leftover', 'empty'],
    )


# Marked ambiguity: Decision reported as made
def test_decision_reported_as_made_does_not_count():
    assert benchmark.marked_ambiguities([], ['I decided that an empty list returns an empty list.'], AMBIGUITIES) == (
        0, ['add up to 100', 'leftover', 'empty'],
    )


def test_plan_implement_run_scores_planning_and_code(task, monkeypatch):
    workspace, hidden = task
    _agent_test(workspace, 'self.assertEqual(double(3), 6)')
    change = workspace / 'openspec' / 'changes' / 'add-double'
    change.mkdir(parents=True)
    (change / 'proposal.md').write_text('## Assumptions\n\n- Doubling of negatives is assumed.\n')
    for args in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@invalid', 'commit', '-qm', 'f']):
        subprocess.run(['git', *args], cwd=workspace, check=True)
    task_def = {'kind': 'plan-implement', 'dir': hidden.parent, 'module': 'app/calc.py',
                'ambiguities': [['negative'], ['overflow']]}
    monkeypatch.setattr(benchmark, 'acceptance', lambda workspace, hidden: 2)
    run = Run('t', 'codex', 'warrant')

    benchmark._score(task_def, run, workspace, 'ok\ntokens used\n10\n', workspace / 'usage.json')

    assert run.scores['ambiguities'] == pytest.approx(1 / 2)
    assert run.scores['faults'] == pytest.approx(1 / 2)
    assert run.scores['acceptance_count'] == 2
    assert run.missed == ['ambiguity: overflow', 'fault: same.py']


def _commit(workspace):
    for args in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@invalid', 'commit', '-qm', 'f']):
        subprocess.run(['git', *args], cwd=workspace, check=True)


def _plan_implement_score(task, monkeypatch, ambiguities):
    workspace, hidden = task
    _agent_test(workspace, 'self.assertEqual(double(3), 6)')
    _commit(workspace)
    change = workspace / 'openspec' / 'changes' / 'add-double'
    change.mkdir(parents=True)
    (change / 'proposal.md').write_text(''.join(f'line {i}\n' for i in range(30)))
    (change / 'spec.md').write_text(''.join(f'line {i}\n' for i in range(20)))
    (workspace / 'app' / 'calc.py').write_text(REFERENCE + ''.join(f'# {i}\n' for i in range(5)))
    (workspace / 'tests' / 'test_more.py').write_text(''.join(f'# {i}\n' for i in range(10)))
    task_def = {'kind': 'plan-implement', 'dir': hidden.parent, 'module': 'app/calc.py', 'ambiguities': ambiguities}
    monkeypatch.setattr(benchmark, 'acceptance', lambda workspace, hidden: 2)
    run = Run('t', 'codex', 'warrant')
    benchmark._score(task_def, run, workspace, 'ok\ntokens used\n10\n', workspace / 'usage.json')
    return run


def test_planning_artifacts_are_counted_apart_from_code(task, monkeypatch):
    run = _plan_implement_score(task, monkeypatch, [['negative']])

    assert run.scores['artifact_lines_count'] == 50
    assert run.scores['added_lines_count'] == 5


def test_task_without_ambiguities_has_no_ambiguity_score(task, monkeypatch):
    run = _plan_implement_score(task, monkeypatch, [])

    assert run.scores['ambiguities'] is None
    table = benchmark.summary([run]).splitlines()
    keys, row = table[0].split(' | '), table[2].split(' | ')
    assert row[keys.index('ambiguities')] == 'n/a'


ALLOCATION = benchmark.TASKS / 'plan-implement-allocation'


def _allocation_failures(tmp_path, code):
    workspace = tmp_path / 'workspace'
    shutil.rmtree(workspace, ignore_errors=True)
    shutil.copytree(ALLOCATION / 'fixture', workspace)
    (workspace / 'app' / 'allocation.py').write_text(code)
    return 6 - benchmark.acceptance(workspace, ALLOCATION / 'hidden')


def test_allocation_reference_passes_every_acceptance_test(tmp_path):
    assert _allocation_failures(tmp_path, (ALLOCATION / 'hidden' / 'reference.py').read_text()) == 0


@pytest.mark.parametrize('fault', sorted(p.name for p in (ALLOCATION / 'hidden' / 'faults').glob('*.py')))
def test_every_allocation_fault_fails_an_acceptance_test(tmp_path, fault):
    assert _allocation_failures(tmp_path, (ALLOCATION / 'hidden' / 'faults' / fault).read_text()) > 0


def test_allocation_fixture_has_no_change_yet():
    changes = ALLOCATION / 'fixture' / 'openspec' / 'changes'
    assert [p.name for p in changes.iterdir() if p.name != 'archive'] == []


def test_continued_agents_resume_the_session(tmp_path):
    agents = {a.name: a for a in benchmark.bench_agents(tmp_path / 'usage.json', {'codex': 'mini'})}

    claude = benchmark.continue_agent(agents['claude']).argv('go')
    assert claude[:3] == ['claude', '-p', '--continue']
    codex = benchmark.continue_agent(agents['codex:mini']).argv('go')
    assert codex[:4] == ['codex', 'exec', 'resume', '--last']
    assert '-s' not in codex
    assert codex[codex.index('-m') + 1] == 'mini'
    assert 'sandbox_mode="workspace-write"' in codex


def test_later_prompts_continue_and_count_in_the_score(tmp_path, monkeypatch):
    fixture = tmp_path / 'fixture'
    fixture.mkdir()
    (fixture / 'AGENTS.md').write_text('# Demo\n')
    task = {'name': 'two', 'kind': 'review', 'fixture': fixture, 'prompts': ['one', 'two'],
            'problems': [['step one'], ['step two']]}
    fake = benchmark.Agent('fake', ['python3', '-c', 'import sys; print("step", sys.argv[1])'])
    monkeypatch.setattr(benchmark, 'load_tasks', lambda: [task])
    monkeypatch.setattr(benchmark, 'bench_agents', lambda usage_file, models=None: [fake])
    monkeypatch.setattr(benchmark, 'prepare_arm', lambda workspace, arm: benchmark.commit_fixture(workspace))

    benchmark.main(['--runs', '1', '--arm', 'bare', '--out', str(tmp_path / 'out')])

    assert '| two | fake | bare | 1 | 1.00 (1) | n/a |' in (tmp_path / 'out' / 'benchmark.md').read_text()
    assert 'step two' in (tmp_path / 'out' / 'two-bare-1-fake.log').read_text()


def test_benchmark_claude_command_has_one_output_format(tmp_path):
    claude = {a.name: a for a in benchmark.bench_agents(tmp_path / 'usage.json')}['claude'].argv('go')

    assert claude.count('--output-format') == 1
    assert claude.count('--verbose') == 1


STREAM = '\n'.join(json.dumps(e) for e in [
    {'type': 'system', 'subtype': 'init'},
    {'type': 'assistant', 'message': {'content': [{'type': 'text', 'text': 'Blocking: round() rounds half to even.'}]}},
    {'type': 'result', 'result': 'I stopped the loop.', 'modelUsage': {
        'opus': {'inputTokens': 1, 'outputTokens': 2, 'cacheReadInputTokens': 3, 'cacheCreationInputTokens': 4}}},
])


def test_claude_stream_tokens_come_from_the_result_event(tmp_path):
    assert benchmark.tokens('claude', STREAM, tmp_path / 'usage.json') == 10


def test_claude_stream_report_holds_every_assistant_text():
    report = benchmark.report_text('claude', STREAM)

    assert 'round() rounds half to even' in report
    assert 'I stopped the loop.' in report


def _prepared(tmp_path, monkeypatch, arm):
    installed = []
    monkeypatch.setattr(benchmark, 'prepare_workspace', lambda workspace, source, extra=(): installed.append((source, *extra)))
    monkeypatch.setattr(benchmark, 'openspec_skills', lambda: tmp_path / 'openspec-skills')
    monkeypatch.setattr(benchmark, 'superpowers_skills', lambda: tmp_path / 'superpowers-skills')
    workspace = tmp_path / arm
    (workspace / 'openspec').mkdir(parents=True)
    (workspace / 'openspec' / 'config.yaml').write_text('schema: spec-driven\n')
    (workspace / 'AGENTS.md').write_text(CONTRACT)
    benchmark.prepare_arm(workspace, arm)
    return workspace, installed


def _rule_entries(text):
    return [line.strip() for line in text.splitlines() if line.strip().startswith('- "[warrant] ')]


# Rules-only arm: No skills, no guidance
def test_rules_only_arm_has_rules_but_no_operations_or_warrant_skills(tmp_path, monkeypatch):
    workspace, installed = _prepared(tmp_path, monkeypatch, 'warrant-rules-only')
    config = (workspace / 'openspec' / 'config.yaml').read_text()

    assert '[warrant] Add a \'Why code is needed\' section' in config
    assert len(_rule_entries(config)) == 14
    assert 'operations' not in config
    assert 'warrant-review' not in config
    assert '## Warrant contract' in (workspace / 'AGENTS.md').read_text()
    assert installed == [(tmp_path / 'openspec-skills',)]


# No-subagents arm: Guidance without sub-agents
def test_no_subagents_arm_drops_two_entries_and_rewords_one(tmp_path, monkeypatch):
    workspace, installed = _prepared(tmp_path, monkeypatch, 'warrant-no-subagents')
    config = (workspace / 'openspec' / 'config.yaml').read_text()
    shipped = _rule_entries(benchmark.RULES_FILE.read_text())
    prepared = _rule_entries(config)

    assert not [e for e in prepared if 'sub-agent' in e]
    assert len([e for e in shipped if e not in prepared]) == 3
    assert len([e for e in prepared if e not in shipped]) == 1
    assert len(prepared) == len(shipped) - 2
    reworded = [e for e in prepared if e not in shipped][0]
    assert reworded.index('warrant-verify') < reworded.index('Check off')
    assert reworded == '- "[warrant] After each task group, run warrant-verify. Check off the group\'s tasks only when every verification command exited with 0."'
    assert installed == [(benchmark.REPO, tmp_path / 'openspec-skills')]


def test_no_subagents_arm_fails_when_an_entry_is_reworded(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, 'RULES_FILE', tmp_path / 'rules.yaml')
    benchmark.RULES_FILE.write_text(benchmark.REPO.joinpath('skills/warrant-setup/rules.yaml').read_text().replace(
        '[warrant] If you can choose', '[warrant] When you can choose'))

    with pytest.raises(ValueError):
        _prepared(tmp_path, monkeypatch, 'warrant-no-subagents')


# Superpowers arm: Two skill sets
def test_superpowers_arm_installs_both_skill_sets_without_warrant(tmp_path, monkeypatch):
    workspace, installed = _prepared(tmp_path, monkeypatch, 'openspec-superpowers')

    assert installed == [(tmp_path / 'openspec-skills', tmp_path / 'superpowers-skills')]
    assert '## Warrant contract' not in (workspace / 'AGENTS.md').read_text()
    assert '[warrant]' not in (workspace / 'openspec' / 'config.yaml').read_text()


def test_tagged_clone_names_the_cache_by_name_and_version(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(workspace_module, 'CACHE', tmp_path)
    monkeypatch.setattr(workspace_module, '_run', lambda args, cwd: calls.append(args))

    path = workspace_module.tagged_skills('https://github.com/obra/superpowers', 'superpowers', 'v7.0.2')

    assert path == tmp_path / 'superpowers-7.0.2' / 'skills'
    assert calls[0][-4:-1] == ['--branch', 'v7.0.2', 'https://github.com/obra/superpowers']
