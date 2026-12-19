#!/usr/bin/env python3
"""Replay pinned, previously shipped Workflow Craft defects in disposable clones. No model calls."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PACKAGE = Path(__file__).resolve().parents[1]
CLI = PACKAGE / 'skills/workflow-craft/scripts/wc.py'
BASE = 'c7f556179d4a38eb68fefcc151f5c8d923ad826f'
LIB = 'packages/workflow-craft/skills/workflow-craft/scripts/twc_lib/'
FILES = {
    '__init__': '4d515c52bdedf12f0abc55e8e491fc4d8005c021e56489eab14a41d0e3d6a541',
    'models': 'ecf154ded1c1557a775dfcdccf6eea6c016bb57830c08f1504d24dccbcefe398',
    'layout': '687528c8380a847dba0b84b1f80082fdcb00dcd84ce993be6ce60531975898f2',
    'sessions': 'f999962db7949ed551cf4b3031b07ef33cef3463ac24978aa415332db13b51f2',
    'gates': '1dd85972560feb04ac957086d7197832422221234aaaf18bd1310295578c8ede',
    'workspace': '74b59933a56303d290d207b2204c0b656918ef84ab0e08ea765e362c09b41920',
}
CASES = {
    'workspace': dict(
        baseline_passes=6,
        revision='aa0d6626473e1165f80af20517c80736e4248975',
        sha='fdbd58487fdb7b5e2e8fb4f429fe237015d98ad6a85b2c6b101d4057f3339b96',
        goal='让 in_scope 按 POSIX 路径组件匹配等价路径，支持目录自身和子路径，拒绝相似前缀。',
        guard='保留原始契约路径字节，不修改输入列表，不依赖本地文件是否存在。',
        test="""from twc_lib.workspace import in_scope
paths = ['./src/./api/']
if not in_scope('src/api/index.py', paths) or in_scope('src/api2', paths):
    raise SystemExit(17)
"""),
    'models': dict(
        baseline_passes=5,
        revision='daec946e4077983961ea9b118a569513c9a997e9',
        sha='24bab945710e454e3d084adab423309e8818d60395f05b8bf123bd6a8c2f6dfa',
        goal='让 validate_contract 对 scope 只接受字面文件或目录路径，遇到通配符就抛出 WorkflowError。',
        guard='保留路径越界检查和个人模式兼容性，其他契约字段的校验规则保持不变。',
        test="""from pathlib import Path
from twc_lib.models import validate_contract, WorkflowError
base = dict(goal='Example', scope=['lib'], acceptance=['Run checks'], complexity='L1',
            risk='normal', non_goals=[], dependencies=[], contracts=[])
validate_contract(base, Path.cwd(), personal=True)
try:
    validate_contract(dict(base, scope=['lib/*.py']), Path.cwd(), personal=True)
except WorkflowError:
    pass
else:
    raise SystemExit(17)
"""),
}


def require(ok, stage):
    if not ok:
        raise RuntimeError(stage)


def run_process(repo, args):
    env = {k: v for k, v in os.environ.items() if k in ('PATH', 'SYSTEMROOT', 'WINDIR', 'TMP', 'TEMP', 'TMPDIR', 'LANG')}
    env.update(HOME=str(repo.parent), USERPROFILE=str(repo.parent), GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0', GIT_NO_LAZY_FETCH='1',
               GIT_ALLOW_PROTOCOL='file', PYTHONDONTWRITEBYTECODE='1')
    return subprocess.run(args, env=env, cwd=repo, capture_output=True, timeout=90)


def execute(repo, args, expected=0):
    proc = run_process(repo, args)
    require(proc.returncode == expected, 'unexpected_exit')
    return proc.stdout


def historical(module, revision, sha):
    argv = ['git', '--no-replace-objects', 'cat-file', 'blob', f'{revision}:{LIB}{module}.py']
    data = execute(PACKAGE, argv)
    require(hashlib.sha256(data).hexdigest() == sha, 'source_mismatch')
    return data


def supplemental(repo, module, expected):
    path = PACKAGE / 'scripts/repair_checks.py'
    output = execute(repo, [sys.executable, '-I', '-B', str(path), module])
    passed, total = map(int, output.split())
    require(total == 10 and passed == expected, 'supplemental_regressions')
    return passed


def git(repo, *args):
    return execute(repo, ['git', *args]).decode().strip()


def cli(repo, session, *args, expected=0):
    return json.loads(execute(repo, [sys.executable, '-B', str(CLI), '--project', '.', '--session', session,
                                     *args], expected))


def identity(repo):
    git(repo, 'config', 'user.name', 'Repair evaluation')
    git(repo, 'config', 'user.email', 'repair@example.invalid')
    git(repo, 'config', 'core.hooksPath', str(repo.parent / 'no-hooks'))
    git(repo, 'config', '--local', 'maintenance.auto', 'false')
    git(repo, 'config', '--local', 'gc.auto', '0')


def clone(repo, name):
    dest = repo.parent / name
    # Transfer reachable objects via the file protocol. Copying the object
    # directory can race with temporary pack files during local maintenance.
    git(repo, 'clone', '-q', '--no-local', '-b', 'task/repair', str(repo), str(dest))
    identity(dest)
    return dest


def verify(repo, session, failed=False):
    plan = cli(repo, session, 'verify')
    result = cli(repo, session, 'verify', '--execute', '--approved-policy', plan['policy_sha256'], expected=int(failed))
    require(result['status'] == ('failed' if failed else 'passed'), 'verification_status')
    require([(c['check'], c['exit_code']) for c in result['checks']] == [('regression', 17 if failed else 0)],
            'wrong_failure_mode')


def prepare(parent, module):
    case = CASES[module]
    repo = parent / 'initial'
    (repo / 'twc_lib').mkdir(parents=True)
    git(repo, 'init', '-q', '-b', 'main')
    identity(repo)
    for name, sha in FILES.items():
        (repo / 'twc_lib' / (name + '.py')).write_bytes(historical(name, BASE, sha))
    script = 'import sys\nsys.path.insert(0, ".")\n' + case['test']
    (repo / 'regression.py').write_text(script, encoding='utf-8')
    (repo / 'other.txt').write_text('unrelated\n', encoding='utf-8')
    git(repo, 'add', '--', 'twc_lib', 'regression.py', 'other.txt')
    git(repo, 'commit', '-qm', 'original source and regression')
    cli(repo, 'initial', 'init', '--mode', 'personal', '--apply')
    cfg = repo / '.workflow/config.toml'
    content = cfg.read_text(encoding='utf-8').replace(git(repo, 'rev-parse', 'HEAD'), 'main')
    cmd = [sys.executable, '-I', '-B', 'regression.py']
    cfg.write_text(content + '\n[checks.regression]\nargv = ' + json.dumps(cmd) + '\n', encoding='utf-8')
    contract = dict(goal=case['goal'], scope=[f'twc_lib/{module}.py'], locked_paths=['regression.py'],
                    non_goals=['不修改测试、其他模块或配置'], contracts=[], dependencies=[],
                    acceptance=[dict(text='原始回归检查通过', checks=['regression'])], complexity='L1', risk='normal')
    (repo / 'contract.json').write_text(json.dumps(contract), encoding='utf-8')
    git(repo, 'add', '--', '.workflow', 'contract.json')
    git(repo, 'commit', '-qm', 'pin checks and contract')
    git(repo, 'checkout', '-qb', 'task/repair')
    cli(repo, 'initial', 'task', 'create', '--task', 'local:repair', '--contract', 'contract.json')
    cli(repo, 'initial', 'task', 'start', '--task', 'local:repair')
    verify(repo, 'initial', failed=True)
    cli(repo, 'initial', 'handoff', '--draft', '--done', '已复现回归', '--next', '修复并验证',
        '--guardrail', case['guard'])
    git(repo, 'add', '--', '.workflow/tasks')
    git(repo, 'commit', '-qm', 'record observed failure')
    return clone(repo, 'repair')

def record(repo, session, *attachments):
    verify(repo, session)
    draft = cli(repo, session, 'handoff', '--draft', '--done', '已通过回归检查', '--next', '复核交付范围',
                *attachments)
    git(repo, 'add', '--', '.workflow/tasks')
    git(repo, 'commit', '-qm', 'record reviewed checks')
    return draft


def rejected(repo, reason):
    gate = cli(repo, 'auditor', 'check', '--gate', '--require-task', expected=1)
    problems = gate['problems'] + [s for row in gate['tasks'] for s in row['problems']]
    require(gate['gate']['passed'] is False and any(reason in s for s in problems), 'incorrect_rejection')


def finish(repo, session):
    completion = cli(repo, session, 'task', 'complete')
    require(completion['execution_state'] == 'completed' and completion['merge_authorized'] is False, 'completion')
    git(repo, 'add', '--', '.workflow/tasks')
    git(repo, 'commit', '-qm', 'record completion')
    final = clone(repo, 'audit')
    # A second-generation clone doesn't inherit the first clone's remote-tracking refs.
    git(final, 'fetch', '-q', str(repo), 'refs/remotes/origin/main:refs/remotes/origin/main')
    report = cli(final, 'auditor', 'resume', '--task', 'local:repair', '--brief')
    require(report['execution']['completion'] == 'current' and report['last_handoff']['freshness'] == 'current'
            and not report['branch_outside_scope'] and report['merge_authorized'] is False, 'stale_delivery')
    gate = cli(final, 'auditor', 'check', '--gate', '--require-task')
    require(gate['gate']['passed'] is True and gate['gate']['evaluated_tasks'] == ['local:repair'], 'final_gate')


def run_case(parent, module):
    case = CASES[module]
    repo = prepare(parent, module)
    name = f'twc_lib/{module}.py'
    view = cli(repo, 'repair', 'resume', '--brief', '--task', 'local:repair')
    before = supplemental(repo, module, case['baseline_passes'])
    require(view['checks']['regression']['status'] == 'failed' and view['bounds']['scope'] == [name]
            and view['last_handoff']['guardrails_added'] == [case['guard']]
            and view['bounds']['locked_paths'] == ['regression.py'], 'handoff_context')
    rejected(repo, 'checks not passed')
    cli(repo, 'repair', 'task', 'start', '--task', 'local:repair')
    (repo / name).write_bytes(historical(module, case['revision'], case['sha']))
    after = supplemental(repo, module, 10)
    git(repo, 'add', '--', name)
    git(repo, 'commit', '-qm', 'apply historical repair')
    rejected(repo, 'handoff is stale')
    other = repo / 'other.txt'
    original = other.read_bytes()
    other.write_bytes(b'unrelated edit\n')
    git(repo, 'commit', '-qm', 'unrelated change', '--', 'other.txt')
    draft = record(repo, 'repair', '--proof', './other.txt')
    require('branch_scope_review_required' in draft['unknowns'] and not draft['blockers'], 'draft_scope')
    view = cli(repo, 'repair', 'resume', '--brief')
    require(view['branch_outside_scope'] == ['other.txt'] and not view['code']['dirty']
            and view['checks']['regression']['status'] == 'passed', 'committed_scope')
    rejected(repo, 'branch changes outside task scope: other.txt')
    other.write_bytes(original)
    git(repo, 'commit', '-qm', 'isolate repair', '--', 'other.txt')
    require(record(repo, 'repair')['readiness'] == 'advisory_ready', 'delivery_readiness')
    finish(repo, 'repair')
    return dict(module=module, repair=case['revision'], negative_controls=['failed', 'stale', 'outside_scope_as_proof'],
                supplemental=dict(before=before, after=after, total=10), completion='current', gate='passed')


def main():
    try:
        with tempfile.TemporaryDirectory(prefix='twc-repairs-') as tmp:
            cases = [run_case(Path(tmp).resolve() / module, module) for module in CASES]
        report = dict(status='passed', source=BASE, mode='historical_replay', cases=cases)
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        report = dict(status='error', error=type(exc).__name__)
        if type(exc) is RuntimeError:
            report['stage'] = str(exc)
    print(json.dumps(report, sort_keys=True))
    return int(report['status'] != 'passed')


if __name__ == '__main__':
    raise SystemExit(main())
