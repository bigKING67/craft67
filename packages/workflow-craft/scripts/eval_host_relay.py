#!/usr/bin/env python3
"""Exercise installed host entry selection using local throwaway repositories."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PACKAGE = Path(__file__).resolve().parents[1]


def run(args, env, *, allowed=(0,)):
    proc = subprocess.run(args, env=env, capture_output=True, timeout=90)
    if proc.returncode not in allowed:
        raise RuntimeError('subprocess returned unexpected exit status')
    return proc


def json_command(args, env, *, allowed=(0,)):
    proc = run(args, env, allowed=allowed)
    try:
        return proc.returncode, json.loads(proc.stdout)
    except (ValueError, UnicodeDecodeError) as exc:
        raise RuntimeError('subprocess returned invalid JSON') from exc


def prepare_install(root, env):
    artifacts = root / 'artifacts'
    _, build = json_command([sys.executable, '-B', str(PACKAGE / 'scripts/build.py'),
                             '--output-dir', str(artifacts)], env)
    entries = {}
    for host in ('codex', 'claude', 'pi'):
        target = root / ('.claude' if host == 'claude' else '.agents') / 'skills/workflow-craft'
        install = [sys.executable, '-B', str(PACKAGE / 'scripts/install.py'), '--artifact', build['artifact'],
                   '--global', '--host', host]
        _, preview = json_command(install, env)
        if Path(preview['target']) != target or preview['status'] != 'dry_run':
            raise RuntimeError('host target outside disposable home')
        if host != 'pi':
            json_command(install + ['--apply'], env)
        elif preview['action'] != 'already_installed':
            raise RuntimeError('Pi did not discover the shared entry')
        entries[host] = target / 'scripts/twc.py'
    return entries


def setup_project(root, global_cli, env):
    project = root / 'project'
    project.mkdir()
    def git(*args):
        return run(['git', '-C', str(project), *args], env).stdout.decode().strip()
    def cli(binary, *args):
        return json_command([sys.executable, '-B', str(binary), '--project', str(project), *args], env)
    git('init', '-q', '-b', 'main')
    git('config', 'user.name', 'Host Relay')
    git('config', 'user.email', 'host@example.invalid')
    git('config', 'core.hooksPath', str(root / 'no-hooks'))
    (project / 'app.txt').write_text('initial\n', encoding='utf-8')
    git('add', 'app.txt')
    git('commit', '-qm', 'baseline')
    _, pin = cli(global_cli, 'entry', '--host', 'codex', '--apply')
    if pin.get('action') != 'use_project_runtime' or not pin.get('applied'):
        raise RuntimeError('project pin failed')
    local_cli = Path(pin['cli'])
    _, initialized = cli(local_cli, 'init', '--mode', 'personal', '--apply')
    if not initialized.get('applied'):
        raise RuntimeError('init failed')
    config = project / '.workflow/config.toml'
    data = config.read_text(encoding='utf-8').replace(git('rev-parse', 'HEAD'), 'main')
    check = 'from pathlib import Path; assert Path("app.txt").read_text().strip() == "ready"'
    data += '\n[checks.unit]\nargv = ' + json.dumps([sys.executable, '-c', check]) + '\n'
    config.write_text(data, encoding='utf-8')
    contract = dict(goal='Verify relay', scope=['app.txt'], non_goals=[], dependencies=[], contracts=[],
                    acceptance=[dict(text='Content ready', checks=['unit'])], complexity='L1', risk='normal')
    (project / 'contract.json').write_text(json.dumps(contract), encoding='utf-8')
    git('add', '.agents/skills/workflow-craft', '.workflow', 'contract.json')
    git('commit', '-qm', 'project setup')
    git('checkout', '-qb', 'task/relay')
    cli(local_cli, '--session', 'codex', 'task', 'create', '--task', 'local:relay',
        '--contract', 'contract.json')
    cli(local_cli, '--session', 'codex', 'task', 'start', '--task', 'local:relay')
    (project / 'app.txt').write_text('ready\n', encoding='utf-8')
    git('add', 'app.txt')
    git('commit', '-qm', 'implement')
    _, preview = cli(local_cli, '--session', 'codex', 'verify')
    _, result = cli(local_cli, '--session', 'codex', 'verify', '--execute',
                    '--approved-policy', preview['policy_sha256'])
    if result.get('status') != 'passed':
        raise RuntimeError('initial verification failed')
    cli(local_cli, '--session', 'codex', 'handoff', '--draft',
        '--done', 'Verified implementation', '--next', 'Review before integration')
    git('add', '.workflow/tasks')
    git('commit', '-qm', 'record evidence')
    return project


def check_host(project, clone, global_cli, host, env):
    run(['git', 'clone', '-q', '-b', 'task/relay', str(project), str(clone)], env)
    run(['git', '-C', str(clone), 'config', 'user.name', 'Host Relay'], env)
    run(['git', '-C', str(clone), 'config', 'user.email', 'host@example.invalid'], env)
    prefix = [sys.executable, '-B', str(global_cli), '--project', str(clone)]
    _, selected = json_command(prefix + ['entry', '--host', host], env)
    project_cli = clone / '.agents/skills/workflow-craft/scripts/twc.py'
    if selected.get('action') != 'use_project_runtime' or Path(selected['cli']) != project_cli:
        raise RuntimeError('host did not select project pin')
    local = [sys.executable, '-B', str(project_cli), '--project', str(clone)]
    _, before = json_command(local + ['--session', host, 'resume', '--task', 'local:relay'], env)
    start = ['task', 'start', '--session', host, '--task', 'local:relay']
    if before['next_actions'][0] != ' '.join(start):
        raise RuntimeError('unexpected adoption hint')
    fresh = before['checks']['unit']['status'] == 'passed' and before['last_handoff']['freshness'] == 'current'
    _, started = json_command(local + start, env)
    selected_start = started['session'] == host and started['execution_state'] == 'in_progress'
    (clone / 'app.txt').write_text('changed\n', encoding='utf-8')
    _, after = json_command(local + ['--session', host, 'resume', '--brief'], env)
    stale = after['checks']['unit']['status'] == 'stale' and after['last_handoff']['freshness'] == 'stale'
    _, draft = json_command(local + ['--session', host, 'handoff', '--draft', '--done', 'Inspected change',
                                    '--next', 'Review before integration'], env)
    blocked = draft['readiness'] == 'not_ready' and bool(draft['blockers'])
    skill = clone / '.agents/skills/workflow-craft/SKILL.md'
    skill.write_text('drifted project runtime\n', encoding='utf-8')
    rc, refusal = json_command(prefix + ['entry', '--host', host], env, allowed=(2,))
    drift_refused = rc == 2 and refusal.get('error') == 'workflow_error'
    return dict(host=host, selected_pin=True, explicit_adoption=selected_start,
                fresh_evidence=fresh, stale_evidence=stale, stale_handoff_blocked=blocked,
                tampered_pin_refused=drift_refused)


def summarize(results):
    if len(results) != 2 or {row.get('host') for row in results} != {'claude', 'pi'}:
        raise RuntimeError('missing or duplicate host results')
    names = ('selected_pin', 'explicit_adoption', 'fresh_evidence', 'stale_evidence',
             'stale_handoff_blocked', 'tampered_pin_refused')
    count = sum(row.get(name) is True for row in results for name in names)
    total = len(results) * len(names)
    return dict(status='passed' if count == total else 'failed', hosts=len(results),
                verdicts=total, passed=count, failed=total-count, results=results)


def evaluate():
    with tempfile.TemporaryDirectory(prefix='twc-host-relay-') as temporary:
        root = Path(temporary).resolve()
        env = {k: v for k, v in os.environ.items()
               if k in ('PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'TMPDIR', 'LANG')}
        env.update(HOME=str(root), USERPROFILE=str(root), GIT_CONFIG_NOSYSTEM='1',
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0', PYTHONDONTWRITEBYTECODE='1')
        entries = prepare_install(root, env)
        project = setup_project(root, entries['codex'], env)
        results = [check_host(project, root / (host + '-clone'), entries[host], host, env)
                   for host in ('claude', 'pi')]
        return summarize(results)


def main():
    try:
        report = evaluate()
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        report = dict(status='error', error=type(exc).__name__)
    print(json.dumps(report, sort_keys=True))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
