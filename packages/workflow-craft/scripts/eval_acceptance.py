#!/usr/bin/env python3
"""Compare acceptance policies and fast-to-full sequences on the same pinned offline repairs."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from time import perf_counter

from acceptance_cases import candidates, checkpoint_candidates
import eval_cross_language as cross
import eval_repairs as m

# Freeze the expected score as well as the exit code. A crash is not a caught regression.
MISSED = {'cursor_and_types': [2, 7, 13], 'ties_and_deletion': [4, 5, 8, 10],
          'cursor_and_ties': [2, 4, 5, 7], 'fixed': []}
SCORES = {
    'checkpoint': {label: 14 - len(missed) for label, missed in MISSED.items()},
    'clip': {'null_only': 11, 'ascii_blank_only': 17, 'fixed': 20},
    'headings': {'ignore_tables': 6, 'hide_thin_sections': 6, 'fixed': 8},
    'models': {'star_only': 6, 'omit_question': 9, 'fixed': 10},
    'workspace': {'ascii_only': 9, 'case_insensitive': 9, 'fixed': 10},
}


def fixture(name):
    if name == 'checkpoint':
        case, variants = checkpoint_candidates()
        files = dict(case['files'])
        prefix = b'import sys\nsys.path.insert(0, ".")\n'
        files['public.py'] = prefix + files['public.py']
        files['independent.py'] = prefix + case['oracle']
        m.require(set(variants) == set(MISSED) and len(case['criteria']) == 14, 'candidate_set_changed')
        return files, case['editable'], variants, case['goal']
    if name in cross.CASES:
        case = cross.CASES[name]
        target = case['target']
        files = {target: cross.historical(case['path'], case['old'], case['old_sha'])}
        fixed = cross.historical(case['path'], case['fixed'], case['fixed_sha'])
        if name == 'clip':
            files['public.mjs'] = cross.JS_PUBLIC.encode()
            files['independent.mjs'] = (cross.JS_SCORE + '\nif (passed !== cases.length) process.exitCode = 17;\n').encode()
        else:
            files['md_structure.py'] = cross.historical(cross.SUPPORT[0], case['old'], cross.SUPPORT[1])
            files['public.py'] = cross.PY_PUBLIC.encode()
            files['independent.py'] = (cross.PY_SCORE + '\nif not all(scores): raise SystemExit(17)\n').encode()
    else:
        case = m.CASES[name]
        target = f'twc_lib/{name}.py'
        files = {f'twc_lib/{key}.py': m.historical(key, m.BASE, sha) for key, sha in m.FILES.items()}
        fixed = m.historical(name, case['revision'], case['sha'])
        files['public.py'] = ('import sys\nsys.path.insert(0, ".")\n' + case['test']).encode()
        oracle = (m.PACKAGE / 'scripts/repair_checks.py').read_text(encoding='utf-8')
        files['independent.py'] = (oracle + '\nif not all(scores): raise SystemExit(17)\n').encode()
    variants = dict(candidates(name, fixed), fixed=fixed)
    m.require(set(variants) == set(SCORES[name]) and len({*variants.values(), files[target]}) == 4,
              'candidate_set_changed')
    return files, target, variants, case['goal']


def prepare(parent, name, files, target, goal, independent):
    repo = parent / 'initial'
    for path, data in files.items():
        (repo / path).parent.mkdir(exist_ok=True, parents=True)
        (repo / path).write_bytes(data)
    m.git(repo, 'init', '-q', '-b', 'main')
    m.identity(repo)
    m.git(repo, 'add', '--', *files)
    m.git(repo, 'commit', '-qm', 'pin historical source and both suites')
    m.cli(repo, 'author', 'init', '--mode', 'personal', '--apply')
    config = repo / '.workflow/config.toml'
    policy = config.read_text(encoding='utf-8').replace(m.git(repo, 'rev-parse', 'HEAD'), 'main')
    ext = '.mjs' if name == 'clip' else '.py'
    checks = ['public', 'independent'] if independent else ['public']
    for check in checks:
        cmd = [cross.runtime(name)]
        if name != 'clip':
            cmd.extend(['-I', '-B'])
        cmd.append(check + ext)
        if check == 'independent' and name in m.CASES:
            cmd.append(name)
        layer, tier = ('eval', 'full') if check == 'independent' else ('unit', 'fast')
        policy += f'\n[checks.{check}]\nlayer = "{layer}"\ntier = "{tier}"\nhermetic = true\nargv = {json.dumps(cmd)}\n'
    config.write_text(policy, encoding='utf-8')
    scope = target if isinstance(target, list) else [target]
    contract = dict(goal=goal, scope=scope, locked_paths=sorted(set(files) - set(scope)),
                    non_goals=['Do not edit tests, dependencies or policy'], contracts=[], dependencies=[],
                    acceptance=[dict(text=goal, checks=checks)], complexity='L1', risk='normal')
    (repo / 'contract.json').write_text(json.dumps(contract), encoding='utf-8')
    m.git(repo, 'add', '--', '.workflow', 'contract.json')
    m.git(repo, 'commit', '-qm', 'pin policy and task contract')
    m.git(repo, 'checkout', '-qb', 'task/repair')
    m.cli(repo, 'author', 'task', 'create', '--task', 'local:repair', '--contract', 'contract.json')
    m.git(repo, 'add', '--', '.workflow/tasks')
    m.git(repo, 'commit', '-qm', 'initial task')
    repo = m.clone(repo, 'repair')
    m.cli(repo, 'repair', 'task', 'start', '--task', 'local:repair')
    return repo


def validate_checks(checks, independent, score, total, *, missed=None):
    expected = [('public', 0)]
    if independent:
        expected.append(('independent', 0 if score == total else 17))
    m.require([(row['check'], row['exit_code']) for row in checks] == expected, 'wrong_failure_mode')
    if independent:
        expected_output = (f'{score} {total}' if missed is None
                           else json.dumps(dict(passed=score, total=total, missed=missed)))
        outputs = {hashlib.sha256((expected_output + eol).encode()).hexdigest() for eol in ('\n', '\r\n')}
        m.require(checks[1]['output_sha256'] in outputs, 'score_mismatch')


def run_sequence(repo, sequence, reject):
    """Compare actual executions after fast feedback. Never copy retained checks into a new run."""
    runs = []
    inline = sequence == 'fast_then_inline'
    if sequence in ('fast_then_full', 'fast_then_pending') or inline:
        fast = m.cli(repo, 'repair', 'verify', '--tier', 'fast')
        m.require(list(fast['checks']) == ['public'], 'fast_selection')
        runs.append(m.cli(repo, 'repair', 'verify', '--tier', 'fast', '--execute',
                          '--approved-policy', fast['policy_sha256'], *(['--next-pending'] if inline else [])))
        m.require([(c['check'], c['exit_code']) for c in runs[0]['checks']] == [('public', 0)], 'fast_failure')
    pending = sequence == 'fast_then_pending' or inline
    flags = ['--pending'] if pending else []
    plan = runs[0]['next_pending'] if inline else m.cli(repo, 'repair', 'verify', *flags)
    if pending:
        m.require(list(plan['checks']) == ['independent'] and list(plan['retained']) == ['public'],
                  'pending_selection')
        flags += ['--approved-plan', plan['plan_sha256']]
    runs.append(m.cli(repo, 'repair', 'verify', *flags, '--execute', '--approved-policy', plan['policy_sha256'],
                      expected=int(reject)))
    if pending:
        m.require(runs[-1]['retained'] == plan['retained']
                  and [c['check'] for c in runs[-1]['checks']] == ['independent'], 'pending_selection')
    return runs


def evaluate(repo, name, target, label, data, independent, sequence='single'):
    score, total = SCORES[name][label], SCORES[name]['fixed']
    reject = independent and label != 'fixed'
    files = data if isinstance(target, list) else {target: data}
    m.require(set(files) == (set(target) if isinstance(target, list) else {target}), 'candidate_set_changed')
    for path, blob in files.items():
        (repo / path).write_bytes(blob)
    m.git(repo, 'commit', '-qm', label, '--', *files)
    start = perf_counter()
    runs = run_sequence(repo, sequence, reject)
    verify_ms = round(1000 * (perf_counter() - start))
    checks = [c for run in runs for c in run['checks']]
    validate_checks(checks[1:] if sequence == 'fast_then_full' else checks, independent, score, total,
                    missed=MISSED[label] if name == 'checkpoint' else None)
    m.require(runs[-1]['status'] == ('failed' if reject else 'passed'), 'wrong_verification_status')
    m.cli(repo, 'repair', 'handoff', '--draft', '--done', 'Recorded results', '--next', 'Review the candidate')
    m.git(repo, 'add', '--', '.workflow/tasks')
    m.git(repo, 'commit', '-qm', 'record candidate evidence')
    flag = '--require-independent' if independent else '--require-task'
    gate = m.cli(repo, 'auditor', 'check', '--gate', flag, expected=int(reject))
    row, = gate['tasks']
    m.require(gate['gate']['passed'] == (not reject) and not gate['problems'], 'incorrect_gate')
    if reject:
        m.require('checks not passed for current code: independent=failed' in row['problems']
                  and row['acceptance_coverage']['gaps'] == {'evidence_not_current': ['AC-1']}, 'unrelated_rejection')
    elif not independent:
        strict = m.cli(repo, 'auditor', 'check', '--gate', '--require-independent', expected=1)
        m.require(strict['tasks'][0]['problems'] == ['independent acceptance missing_eval: AC-1'], 'weak_policy')
    return dict(candidate=label, accepted=gate['gate']['passed'], checks=len(checks),
                verify_ms=verify_ms, evidence_bytes=sum((repo / r['task_evidence']).stat().st_size for r in runs),
                check_ms=round(sum(c['duration_seconds'] for c in checks) * 1000))


SEQUENCES = ('public_only', 'paired', 'fast_then_full', 'fast_then_pending', 'fast_then_inline')


def run_case(root, name):
    files, target, variants, goal = fixture(name)
    results = {}
    for policy in SEQUENCES:
        paired = policy != 'public_only'
        repo = prepare(root / policy, name, files, target, goal, paired)
        results[policy] = [evaluate(repo, name, target, label, data, paired, policy) for label, data in variants.items()]
        if paired:
            m.finish(repo, 'repair')
            final = m.cli(repo.parent / 'audit', 'auditor', 'check', '--gate', '--require-independent')
            m.require(final['gate']['passed'] and final['gate']['evaluated_tasks'] == ['local:repair'], 'audit_gate')
    if name == 'checkpoint':
        results['verified_misses'] = MISSED
    return dict(name=name, verified_scores=SCORES[name], **results)


def summarize(cases, policy):
    rows = [row for case in cases for row in case[policy]]
    return dict(candidates=len(rows), checks=sum(row['checks'] for row in rows),
                verify_ms=sum(row['verify_ms'] for row in rows),
                evidence_bytes=sum(row['evidence_bytes'] for row in rows),
                check_ms=sum(row['check_ms'] for row in rows),
                false_accepts=sum(row['accepted'] for row in rows if row['candidate'] != 'fixed'),
                correct_accepts=sum(row['accepted'] for row in rows if row['candidate'] == 'fixed'))


def main():
    try:
        with tempfile.TemporaryDirectory(prefix='twc-acceptance-') as tmp:
            cases = [run_case(Path(tmp).resolve() / name, name) for name in SCORES]
        summary = {key: summarize(cases, key) for key in SEQUENCES}
        m.require(len(cases) == 5 and summary['public_only']['false_accepts'] == 11
                  and all(summary[k]['false_accepts'] == 0 for k in SEQUENCES[1:])
                  and summary['fast_then_full']['checks'] == 48 and summary['fast_then_pending']['checks'] == 32
                  and summary['fast_then_inline']['checks'] == 32
                  and all(row['correct_accepts'] == 5 for row in summary.values()), 'acceptance_regression')
        report = dict(status='passed', mode='fixed_candidate_replay', summary=summary, cases=cases)
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        report = dict(status='failed', error=type(exc).__name__)
        if type(exc) is RuntimeError and str(exc) in {
                'wrong_failure_mode', 'score_mismatch', 'incorrect_gate', 'unrelated_rejection', 'weak_policy',
                'candidate_set_changed', 'source_mismatch', 'node_missing', 'unexpected_exit', 'audit_gate',
                'wrong_verification_status', 'acceptance_regression', 'pending_selection', 'fast_selection', 'fast_failure'}:
            report['stage'] = str(exc)
    print(json.dumps(report, sort_keys=True))
    return int(report['status'] != 'passed')


if __name__ == '__main__':
    raise SystemExit(main())
