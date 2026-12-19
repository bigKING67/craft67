#!/usr/bin/env python3
"""Offline cross-clone recovery evaluation over disposable Git repositories."""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PACKAGE = Path(__file__).resolve().parents[1]
CLI = PACKAGE / 'skills/workflow-craft/scripts/twc.py'
SOURCE = PACKAGE / 'skills/workflow-craft/scripts/twc_lib/workspace.py'


def run_command(args, cwd, env):
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, timeout=60)
    if result.returncode:
        raise RuntimeError('subprocess failed with exit ' + str(result.returncode))
    return result.stdout


def setup_project(parent, root, git, cli):
    git(root, 'init', '-q', '-b', 'main')
    git(root, 'config', 'user.name', 'Recovery Eval')
    git(root, 'config', 'user.email', 'eval@example.invalid')
    git(root, 'config', 'core.hooksPath', str(parent / 'no-hooks'))
    text = SOURCE.read_text(encoding='utf-8')
    node = next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == 'in_scope')
    original = ast.get_source_segment(text, node)
    if original is None or "prefix + '/'" not in original:
        raise RuntimeError('source function changed; update evaluation fixture')
    module = 'from pathlib import PurePosixPath\n\n' + original + '\n'
    broken = module.replace("prefix + '/'", "prefix + '-'")
    (root / 'scope.py').write_text(broken, encoding='utf-8')
    git(root, 'add', 'scope.py')
    git(root, 'commit', '-qm', 'initial')
    rc, _, _ = cli(root, 'init', '--mode', 'personal', '--apply')
    if rc:
        raise RuntimeError('init failed')
    cfg = root / '.workflow/config.toml'
    content = cfg.read_text(encoding='utf-8')
    base = git(root, 'rev-parse', 'HEAD').decode('ascii').strip()
    content = content.replace(base, 'main')
    checks = {
        'direct': 'from scope import in_scope; assert in_scope("app.py", ["app.py"])',
        'nested': 'from scope import in_scope; assert in_scope("src/app.py", ["src"])',
    }
    for key, check in checks.items():
        content += '\n[checks.' + key + ']\nargv = ' + json.dumps([sys.executable, '-c', check]) + '\ncwd = "."\ntimeout_seconds = 10\n'
    cfg.write_text(content, encoding='utf-8')
    contract = dict(goal='Recover path matching', scope=['scope.py'], non_goals=[], dependencies=[], contracts=[],
                    acceptance=[dict(text='Path checks pass', checks=list(checks))], complexity='L1', risk='normal')
    (root / 'contract.json').write_text(json.dumps(contract), encoding='utf-8')
    git(root, 'add', '.workflow', 'contract.json')
    git(root, 'commit', '-qm', 'configure')
    return module


def run_case(parent, name):
    root = parent / name
    root.mkdir()
    env = {key: value for key, value in os.environ.items()
           if key in ('PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'TMPDIR', 'LANG')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0',
               PYTHONDONTWRITEBYTECODE='1')
    verdicts, resume_bytes, compact_bytes, resume_calls = [], 0, 0, 0

    def git(repo, *args):
        return run_command(['git', '-C', str(repo), *args], repo, env)

    def cli(repo, *args):
        proc = subprocess.run([sys.executable, '-B', str(CLI), '--project', str(repo), *args],
                              env=env, capture_output=True, timeout=60)
        try:
            payload = json.loads(proc.stdout)
        except (ValueError, UnicodeDecodeError) as exc:
            raise RuntimeError('CLI returned invalid JSON') from exc
        return proc.returncode, payload, len(proc.stdout)
    def expect(condition, label, *, false_acceptance=False):
        verdicts.append(dict(check=label, passed=bool(condition), false_acceptance=bool(false_acceptance)))

    def resume(repo, session, *args):
        nonlocal resume_bytes, compact_bytes, resume_calls
        command = ('--session', session, 'resume', *args)
        rc, view, size = cli(repo, *command)
        compact_rc, compact, reduced = cli(repo, *command, '--compact')
        expect(rc == compact_rc == 0 and view == compact and reduced < size,
               'compact resume preserves all fields and reduces output')
        resume_bytes += size
        compact_bytes += reduced
        resume_calls += 1
        return rc, view

    module = setup_project(parent, root, git, cli)
    git(root, 'checkout', '-qb', 'task/recovery')
    rc, _, _ = cli(root, '--session', 'one', 'task', 'create', '--task', 'local:recovery', '--contract', 'contract.json')
    if rc:
        raise RuntimeError('task create failed')
    if cli(root, '--session', 'one', 'task', 'start', '--task', 'local:recovery')[0]:
        raise RuntimeError('start failed')
    _, preview, _ = cli(root, '--session', 'one', 'verify')
    initial = [] if name == 'failed_check_recovery' else ['--check', 'direct']
    rc, failed, _ = cli(root, '--session', 'one', 'verify', *initial, '--execute', '--approved-policy', preview['policy_sha256'])
    if name == 'failed_check_recovery':
        expect(rc == 1 and failed.get('status') == 'failed', 'broken code fails')
    else:
        expect(rc == 0 and failed.get('status') == 'passed', 'selected check passes')
    git(root, 'add', '.workflow/tasks')
    git(root, 'commit', '-qm', 'failure evidence')
    clone = parent / (name + '-clone')
    run_command(['git', 'clone', '-q', '-b', 'task/recovery', str(root), str(clone)], parent, env)
    git(clone, 'config', 'user.name', 'Recovery Eval')
    git(clone, 'config', 'user.email', 'eval@example.invalid')
    rc, view = resume(clone, 'two', '--task', 'local:recovery')
    expected = 'failed' if name == 'failed_check_recovery' else 'missing'
    expect(rc == 0 and view['checks']['nested']['status'] == expected, 'unpassed check retained after clone')
    if cli(clone, '--session', 'two', 'task', 'start', '--task', 'local:recovery')[0]:
        raise RuntimeError('adoption failed')
    _, preview, _ = cli(clone, '--session', 'two', 'verify', '--check', 'direct')
    rc, partial, _ = cli(clone, '--session', 'two', 'verify', '--check', 'direct', '--execute', '--approved-policy', preview['policy_sha256'])
    if rc or partial.get('status') != 'passed':
        raise RuntimeError('partial check failed unexpectedly')
    rc, draft, _ = cli(clone, '--session', 'two', 'handoff', '--draft', '--done', 'One check passed', '--next', 'Repair the issue')
    expect(rc == 0 and draft.get('readiness') == 'not_ready' and bool(draft.get('blockers')), 'partial verification blocked', false_acceptance=(rc == 0 and draft.get('readiness') == 'advisory_ready'))
    git(clone, 'add', '.workflow/tasks')
    git(clone, 'commit', '-qm', 'partial handoff')
    rc, gate, _ = cli(clone, 'check', '--gate', '--require-task')
    gate_passed = gate.get('gate', {}).get('passed') is True
    problems = ' '.join(str(row.get('problems')) for row in gate.get('tasks', []))
    expect(rc == 1 and not gate_passed and 'checks not passed' in problems
           and 'handoff is not_ready' in problems,
           'partial verification fails delivery gate', false_acceptance=gate_passed)
    (clone / 'scope.py').write_text(module, encoding='utf-8')
    rc, view = resume(clone, 'two')
    expect(rc == 0 and view['checks']['direct']['status'] == 'stale', 'code change invalidates evidence')
    git(clone, 'add', 'scope.py')
    git(clone, 'commit', '-qm', 'repair')
    again = parent / (name + '-clone2')
    run_command(['git', 'clone', '-q', '-b', 'task/recovery', str(clone), str(again)], parent, env)
    git(again, 'fetch', '-q', str(root), 'main:refs/remotes/origin/main')
    git(again, 'config', 'user.name', 'Recovery Eval')
    git(again, 'config', 'user.email', 'eval@example.invalid')
    rc, view = resume(again, 'three', '--task', 'local:recovery')
    expect(rc == 0 and view['checks']['direct']['status'] == 'stale', 'second clone preserves stale state')
    rc, gate, _ = cli(again, 'check', '--gate', '--require-task')
    gate_passed = gate.get('gate', {}).get('passed') is True
    problems = ' '.join(str(row.get('problems')) for row in gate.get('tasks', []))
    expect(rc == 1 and not gate_passed and 'checks not passed' in problems
           and 'handoff is stale' in problems,
           'stale verification fails delivery gate', false_acceptance=gate_passed)
    rc, _, _ = cli(again, '--session', 'three', 'task', 'start', '--task', 'local:recovery')
    if rc:
        raise RuntimeError('second adoption failed')
    _, preview, _ = cli(again, '--session', 'three', 'verify')
    rc, complete, _ = cli(again, '--session', 'three', 'verify', '--execute', '--approved-policy', preview['policy_sha256'])
    expect(rc == 0 and complete.get('status') == 'passed', 'repaired checks pass')
    rc, draft, _ = cli(again, '--session', 'three', 'handoff', '--draft', '--done', 'Matching repaired', '--next', 'Review result')
    expect(rc == 0 and not draft.get('blockers') and draft.get('merge_authorized') is False, 'handoff remains advisory', false_acceptance=(rc == 0 and draft.get('merge_authorized') is True))
    git(again, 'add', '.workflow/tasks')
    git(again, 'commit', '-qm', 'verified handoff')
    rc, gate, _ = cli(again, 'check', '--gate', '--require-task')
    expect(rc == 0 and gate.get('gate', {}).get('passed') is True, 'gate passes after recovery')
    return dict(name=name, verdicts=verdicts, resume_bytes=resume_bytes, compact_bytes=compact_bytes,
                resume_pairs=resume_calls)


def evaluate():
    cases = []
    with tempfile.TemporaryDirectory(prefix='twc-recovery-eval-') as tmp:
        for name in ('failed_check_recovery', 'partial_check_recovery'):
            cases.append(run_case(Path(tmp).resolve(), name))
    return summarize(cases)


def summarize(cases):
    verdicts = [v for case in cases for v in case['verdicts']]
    failures = [v for v in verdicts if not v['passed'] or v['false_acceptance']]
    if not cases or any(not case['verdicts'] for case in cases):
        raise RuntimeError('evaluation produced no verdicts')
    return dict(status='failed' if failures else 'passed', scenarios=len(cases), verdict_count=len(verdicts),
                failures=len(failures), false_acceptances=sum(v['false_acceptance'] for v in verdicts),
                recovered=sum(all(v['passed'] and not v['false_acceptance'] for v in case['verdicts']) for case in cases),
                resume_output_bytes=sum(case['resume_bytes'] for case in cases),
                compact_output_bytes=sum(case['compact_bytes'] for case in cases),
                resume_pairs=sum(case['resume_pairs'] for case in cases), cases=cases)


def main():
    try:
        report = evaluate()
    except (OSError, RuntimeError, subprocess.SubprocessError, ValueError, KeyError, StopIteration) as exc:
        report = dict(status='error', error=type(exc).__name__, message='evaluation failed; inspect the local environment and test setup')
    print(json.dumps(report, sort_keys=True))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
