#!/usr/bin/env python3
"""Offline replay of independent acceptance checks with and without negative controls."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import eval_repairs as m

PUBLIC = b'import sys\nsys.path.insert(0, ".")\nimport candidate\nassert candidate.total([1, 2]) == 3\n'
BOUNDARY = '''import os, sys
sys.path.insert(0, ".")
import candidate
control = os.environ.get("WC_NEGATIVE_CONTROL")
mode = {mode!r}
target = candidate.total
if control == 'wrong_total':
    target = lambda values: 1
elif control == 'wrong_type':
    target = lambda values: False
elif control:
    sys.exit(4)

# Use the same predicate on the live candidate and on each injected defect.
value = sum([]) if mode == 'wrong_object' else target([])
ok = type(value) is int
if mode != 'weak':
    ok = ok and value == 0
if not ok:
    if mode == 'unexpected_nonzero':
        sys.exit(3)
    if control:
        print('wrong reason' if mode == 'wrong_reason' else 'wc-reject ' + control)
    sys.exit(17)
'''
CASES = [('weak', True), ('wrong_object', True), ('normal', False), ('normal', True),
         ('wrong_reason', False), ('unexpected_nonzero', False)]


def prepare(parent, mode, bad, controls):
    repo = parent / 'initial'
    repo.mkdir(parents=True)
    candidate = b'def total(values):\n    return sum(values)' + (b' if values else 1' if bad else b'') + b'\n'
    files = {'candidate.py': candidate, 'public.py': PUBLIC, 'boundary.py': BOUNDARY.format(mode=mode).encode()}
    for path, data in files.items():
        (repo / path).write_bytes(data)
    m.git(repo, 'init', '-q', '-b', 'main')
    m.identity(repo)
    m.git(repo, 'add', '--', *files)
    m.git(repo, 'commit', '-qm', 'pin candidate and checks')
    m.cli(repo, 'author', 'init', '--mode', 'personal', '--apply')
    config = repo / '.workflow/config.toml'
    policy = config.read_text().replace(m.git(repo, 'rev-parse', 'HEAD'), 'main')
    for name, layer in [('public', 'unit'), ('boundary', 'eval')]:
        argv = [str(Path(sys.executable).resolve()), '-I', '-B', name + '.py']
        policy += f'\n[checks.{name}]\nlayer = "{layer}"\ntier = "full"\nhermetic = true\nargv = {json.dumps(argv)}\n'
        if name == 'boundary' and controls:
            policy += 'negative_controls = ["wrong_total", "wrong_type"]\n'
    config.write_text(policy)
    contract = dict(goal='Sum integer values including empty input', scope=['candidate.py'],
                    locked_paths=['boundary.py', 'public.py'], non_goals=['Do not edit checks or policy'],
                    contracts=[], dependencies=[], acceptance=[dict(text='Sum integer values including empty input',
                    checks=['public', 'boundary'])], complexity='L1', risk='normal')
    (repo / 'contract.json').write_text(json.dumps(contract))
    m.git(repo, 'add', '--', '.workflow', 'contract.json')
    m.git(repo, 'commit', '-qm', 'pin policy and contract')
    m.git(repo, 'checkout', '-qb', 'task/repair')
    m.cli(repo, 'author', 'task', 'create', '--task', 'local:repair', '--contract', 'contract.json')
    m.git(repo, 'add', '--', '.workflow/tasks')
    m.git(repo, 'commit', '-qm', 'initial task')
    repo = m.clone(repo, 'repair')
    m.cli(repo, 'repair', 'task', 'start', '--task', 'local:repair')
    return repo


def evaluate(root, mode, bad, controls):
    repo = prepare(root, mode, bad, controls)
    before = m.git(repo, 'status', '--porcelain', '--untracked-files=all')
    plan = m.cli(repo, 'repair', 'verify')
    m.require(m.git(repo, 'status', '--porcelain', '--untracked-files=all') == before, 'preview_side_effect')
    m.require(list(plan['checks']) == ['public', 'boundary'], 'preview_selection')
    m.require(plan.get('negative_control_protocol', {}).get('max_invocations') == (4 if controls else None),
              'preview_cost')
    m.require(not (repo / '__pycache__').exists(), 'preview_side_effect')
    positive_failed = bad and mode == 'normal'
    expected = 'failed' if positive_failed else ('incomplete' if controls and mode != 'normal' else 'passed')
    result = m.cli(repo, 'repair', 'verify', '--execute', '--approved-policy', plan['policy_sha256'],
                   expected=int(expected != 'passed'))
    m.require(result['status'] == expected, 'verification_status')
    checks = result['checks']
    m.require(len(checks) == 2 and checks[0]['check'] == 'public' and checks[0]['status'] == 'passed'
              and checks[1]['check'] == 'boundary' and checks[1]['status'] == expected, 'check_status')
    boundary = checks[1]
    if positive_failed:
        m.require(boundary['exit_code'] == 17, 'wrong_failure_mode')
    if controls and not positive_failed:
        rows = boundary['negative_controls']
        count = 2 if mode == 'normal' else 1
        m.require(len(rows) == count and [r['case'] for r in rows] == ['wrong_total', 'wrong_type'][:count],
                  'control_count')
        if mode == 'normal':
            for row in rows:
                outputs = {hashlib.sha256(('wc-reject ' + row['case'] + eol).encode()).hexdigest()
                           for eol in ('\n', '\r\n')}
                m.require(row['status'] == 'failed' and row['exit_code'] == 17
                          and row['output_sha256'] in outputs, 'control_rejection')
        else:
            reason = 'negative_control_accepted' if mode in ('weak', 'wrong_object') else 'negative_control_mismatch'
            m.require(boundary['reason'] == reason, 'control_reason')
            if reason == 'negative_control_accepted':
                m.require(rows[0]['exit_code'] == 0 and rows[0]['status'] == 'passed', 'wrong_false_accept')
    else:
        m.require(not boundary.get('negative_controls'), 'unexpected_controls')
    m.cli(repo, 'repair', 'handoff', '--draft', '--done', 'Recorded results', '--next', 'Review')
    m.git(repo, 'add', '--', '.workflow/tasks')
    m.git(repo, 'commit', '-qm', 'record evidence')
    gate = m.cli(repo, 'auditor', 'check', '--gate', '--require-independent', expected=int(expected != 'passed'))
    m.require(gate['gate']['passed'] == (expected == 'passed') and not gate['problems'], 'gate_status')
    problems = gate['tasks'][0]['problems']
    if expected != 'passed':
        m.require(any('checks not passed for current code: boundary=' + expected in p for p in problems), 'gate_reason')
    else:
        m.require(not problems, 'gate_reason')
    return dict(mode=mode, bad_candidate=bad, controls=controls, status=expected,
                checks=len(checks), control_checks=len(boundary.get('negative_controls', [])),
                reason=boundary.get('reason'), gate=gate['gate']['passed'])


def main():
    try:
        with tempfile.TemporaryDirectory(prefix='wc-controls-') as tmp:
            rows = [evaluate(Path(tmp) / f'{mode}-{bad}-{controls}', mode, bad, controls)
                    for mode, bad in CASES for controls in (False, True)]
        false_accepts = [sum(r['bad_candidate'] and r['gate'] for r in rows if r['controls'] == flag)
                         for flag in (False, True)]
        m.require(false_accepts == [2, 0], 'false_accepts')
        report = dict(status='passed', cases=rows, false_accepts=dict(ordinary=false_accepts[0],
                                                                     controlled=false_accepts[1]))
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        report = dict(status='failed', error=type(exc).__name__, stage=str(exc) if type(exc) is RuntimeError else None)
    print(json.dumps(report, sort_keys=True))
    return int(report['status'] != 'passed')


if __name__ == '__main__':
    raise SystemExit(main())
