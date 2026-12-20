#!/usr/bin/env python3
"""Measure full and affected verification in isolated, reproducible local projects."""
import argparse
import json
import shutil
import statistics
import sys
import tempfile
from pathlib import Path
from time import perf_counter

import eval_repairs as m


def seed(root, count, delayed_failure):
    root.mkdir(parents=True)
    (root / 'changed.py').write_text('value = 0\n')
    for i in range(1, count):
        (root / f'unit{i}.py').write_text('value = 0\n')
    m.git(root, 'init', '-q', '-b', 'main')
    m.identity(root)
    m.git(root, 'add', '--', '.')
    m.git(root, 'commit', '-qm', 'baseline')
    m.cli(root, 'repair', 'init', '--mode', 'personal', '--apply')
    config = root / '.workflow/config.toml'
    policy = config.read_text().replace(m.git(root, 'rev-parse', 'HEAD'), 'main')
    for i in range(count):
        target = 'changed.py' if i == 0 else f'unit{i}.py'
        # Only the last check in the negative control has an undeclared input.
        source = Path(target).stem
        expression = f'from {source} import value; raise SystemExit(17 if value == 1 else 0)'
        if delayed_failure and i == count - 1:
            expression = f'import {source}, changed; raise SystemExit(17 if {source}.value or changed.value == 2 else 0)'
        argv = [sys.executable, '-B', '-c', expression]
        policy += f'\n[checks.c{i}]\nhermetic = true\ninput_paths = {json.dumps([target])}\nargv = {json.dumps(argv)}\n'
    config.write_text(policy)
    contract = dict(goal='Verify all checks', scope=['changed.py'], locked_paths=[], non_goals=[],
                    contracts=[], dependencies=[], complexity='L1', risk='normal',
                    acceptance=[dict(text='All checks pass', checks=[f'c{i}' for i in range(count)])])
    (root / 'contract.json').write_text(json.dumps(contract))
    m.git(root, 'add', '--', '.workflow', 'contract.json')
    m.git(root, 'commit', '-qm', 'policy')
    m.git(root, 'checkout', '-qb', 'task/repair')
    m.cli(root, 'repair', 'task', 'create', '--task', 'local:repair', '--contract', 'contract.json')
    m.cli(root, 'repair', 'task', 'start', '--task', 'local:repair')
    (root / 'changed.py').write_text(f'value = {2 if delayed_failure else 0}\n# changed\n')
    m.git(root, 'add', '--', 'changed.py')
    m.git(root, 'commit', '-qm', 'candidate')


def measure(repo, count, sequence, delayed_failure):
    start = perf_counter()
    flags = ['--affected'] if sequence == 'affected' else []
    plan = m.cli(repo, 'repair', 'verify', *flags)
    approval = ['--approved-policy', plan['policy_sha256']]
    if flags:
        approval += ['--approved-plan', plan['plan_sha256'], '--next-pending']
    result = m.cli(repo, 'repair', 'verify', *flags, '--execute', *approval,
                   expected=int(delayed_failure and not flags))
    first_ms = (perf_counter() - start) * 1000
    runs = [result]
    if flags:
        m.require(result['status'] == 'passed' and [c['check'] for c in result['checks']] == ['c0']
                  and result['deferred'] == [f'c{i}' for i in range(1, count)], 'wrong_selection')
        pending = result['next_pending']
        m.require(list(pending['checks']) == result['deferred'] and list(pending['retained']) == ['c0'], 'wrong_pending')
        runs.append(m.cli(repo, 'repair', 'verify', '--pending', '--execute',
                          '--approved-policy', pending['policy_sha256'], '--approved-plan', pending['plan_sha256'],
                          expected=int(delayed_failure)))
    total_ms = (perf_counter() - start) * 1000
    checks = [check for run in runs for check in run['checks']]
    expected = [(f'c{i}', 17 if delayed_failure and i == count - 1 else 0) for i in range(count)]
    m.require([(c['check'], c['exit_code']) for c in checks] == expected, 'unexpected_checks')
    m.require(runs[-1]['status'] == ('failed' if delayed_failure else 'passed'), 'wrong_result')
    return dict(first_ms=round(first_ms, 2), total_ms=round(total_ms, 2),
                first_checks=len(runs[0]['checks']), total_checks=len(checks),
                final=runs[-1]['status'])


def audit(repo, problem=None):
    m.cli(repo, 'repair', 'handoff', '--draft', '--done', 'Recorded checks', '--next', 'Review evidence')
    m.git(repo, 'add', '--', '.workflow/tasks')
    m.git(repo, 'commit', '-qm', 'record checks')
    gate = m.cli(repo, 'auditor', 'check', '--gate', '--require-task', expected=int(problem is not None))
    m.require(gate['gate']['passed'] == (problem is None) and not gate['problems']
              and gate['gate']['evaluated_tasks'] == ['local:repair'], 'incorrect_gate')
    if problem:
        m.require(any(problem in p for p in gate['tasks'][0]['problems']), 'wrong_rejection')


def gate_control(repo, count):
    plan = m.cli(repo, 'repair', 'verify', '--affected')
    first = m.cli(repo, 'repair', 'verify', '--affected', '--execute',
                  '--approved-policy', plan['policy_sha256'], '--approved-plan', plan['plan_sha256'])
    m.require(first['status'] == 'passed' and len(first['deferred']) == count - 1, 'wrong_selection')
    audit(repo, f'c{count-1}=missing')
    pending = m.cli(repo, 'repair', 'verify', '--pending')
    last = m.cli(repo, 'repair', 'verify', '--pending', '--execute',
                 '--approved-policy', pending['policy_sha256'], '--approved-plan', pending['plan_sha256'],
                 expected=1)
    m.require(last['status'] == 'failed' and last['checks'][-1]['check'] == f'c{count-1}'
              and last['checks'][-1]['exit_code'] == 17, 'failure_missing')
    audit(repo, f'c{count-1}=failed')


def direct_failure_control(repo):
    (repo / 'changed.py').write_text('value = 1\n')
    m.git(repo, 'add', '--', 'changed.py')
    m.git(repo, 'commit', '-qm', 'incomplete repair')
    plan = m.cli(repo, 'repair', 'verify', '--affected')
    result = m.cli(repo, 'repair', 'verify', '--affected', '--execute',
                   '--approved-policy', plan['policy_sha256'], '--approved-plan', plan['plan_sha256'],
                   '--next-pending', expected=1)
    m.require(result['status'] == 'failed' and result['checks'][0]['check'] == 'c0'
              and result['checks'][0]['exit_code'] == 17 and 'next_pending' not in result, 'direct_failure_missing')


def experiment(samples, scales=(4, 8)):
    results = {}
    with tempfile.TemporaryDirectory(prefix='wc-affected-cost-') as tmp:
        root = Path(tmp).resolve()
        for count in scales:
            for failure in (False, True):
                src = root / f'seed-{count}-{failure}'
                seed(src, count, failure)
                control = root / f'control-{count}'
                shutil.copytree(src, control)
                if failure:
                    gate_control(control, count)
                else:
                    direct_failure_control(control)
                shutil.rmtree(control)
                groups = {'full': [], 'affected': []}
                for sample in range(samples):
                    for sequence in (('full', 'affected') if sample % 2 == 0 else ('affected', 'full')):
                        dest = root / f'run-{count}-{failure}-{sample}-{sequence}'
                        shutil.copytree(src, dest)
                        groups[sequence].append(measure(dest, count, sequence, failure))
                        if sample == 0 and not failure:
                            audit(dest)
                        shutil.rmtree(dest)
                results[f'{count}-' + ('hidden_failure' if failure else 'fixed')] = {
                    name: dict(samples=rows, median={key: statistics.median(r[key] for r in rows)
                                                     for key in ('first_ms', 'total_ms', 'first_checks', 'total_checks')})
                    for name, rows in groups.items()}
    return dict(status='passed', samples=samples, cases=results,
                caveat='The hidden-failure case intentionally omits a real input dependency; only full completion establishes the result.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--samples', type=int, default=3)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error('--samples must be positive')
    print(json.dumps(experiment(args.samples), sort_keys=True))


if __name__ == '__main__':
    main()
