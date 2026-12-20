#!/usr/bin/env python3
"""Profile real CLI recovery over committed craft67 files in a disposable repository."""
import argparse
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
from statistics import median
import subprocess
import sys
import tarfile
import tempfile
from time import perf_counter

PACKAGE = Path(__file__).resolve().parents[1]
REPO = PACKAGE.parents[1]
CLI = PACKAGE / 'skills/workflow-craft/scripts/wc.py'
SOURCE = 'snapshot/packages/workflow-craft/skills/workflow-craft/scripts/twc_lib/workspace.py'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def command(argv, cwd, env):
    proc = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=120)
    require(proc.returncode == 0, 'subprocess failed (exit %d)' % proc.returncode)
    return proc.stdout


def snapshot(destination, revision, env):
    """Materialize ordinary files as data. No submodule checkout or project command."""
    def git(*args):
        return command(['git', '--no-replace-objects', '-c', 'core.fsmonitor=false', *args], REPO, env)
    require(revision == 'HEAD' or re.fullmatch('[0-9a-f]{40}', revision), 'expected a complete source commit')
    sha = git('rev-parse', '--verify', revision + '^{commit}').decode().strip()
    raw = git('archive', '--format=tar', sha)
    count = size = 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:') as archive:
        for member in archive:
            if not member.isfile():
                continue
            path = PurePosixPath(member.name)
            require(not path.is_absolute() and not any(x.lower() in ('.git', '..') for x in path.parts)
                    and '\\' not in member.name and ':' not in member.name, 'unsafe archive member')
            target = destination.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(archive.extractfile(member).read())
            count += 1
            size += member.size
    require(count >= 1000, 'expected a repository-scale fixture')
    return dict(revision=sha, ordinary_files=count, bytes=size)


def setup(root, env, extended=False):
    def git(*args):
        return command(['git', *args], root, env).decode().strip()
    def cli(*args):
        return json.loads(command([sys.executable, '-B', str(CLI), '--project', '.', *args], root, env))
    git('init', '-q', '-b', 'main')
    # Large snapshots can trigger detached repacks during commit. A local
    # clone may then copy transient pack files and race temporary cleanup.
    git('config', '--local', 'maintenance.auto', 'false')
    git('config', '--local', 'gc.auto', '0')
    git('config', 'user.name', 'Scale Eval')
    git('config', 'user.email', 'scale@example.invalid')
    git('config', 'core.hooksPath', str(root.parent / 'no-hooks'))
    if extended:
        fixture = root / 'snapshot' / 'scale-fixture'
        fixture.mkdir()
        for i in range(10000):
            (fixture / ('file-%05d.txt' % i)).write_text('fixture %d\n' % i, encoding='utf-8')
    git('add', '-f', '--', 'snapshot')
    git('commit', '-qm', 'repository snapshot')
    if extended:
        for i in range(20):
            path = fixture / ('file-%05d.txt' % i)
            path.write_text('revision %d\n' % i, encoding='utf-8')
            git('commit', '-qm', 'history %d' % i, '--', path.relative_to(root).as_posix())
    cli('init', '--mode', 'personal', '--apply')
    cfg = root / '.workflow/config.toml'
    content = cfg.read_text(encoding='utf-8').replace(git('rev-parse', 'HEAD'), 'main')
    # Parse a real source file as data. Never import or execute the benchmarked snapshot.
    check = [sys.executable, '-I', '-B', '-c', 'import ast,sys; ast.parse(open(sys.argv[1],encoding="utf-8").read())', SOURCE]
    cfg.write_text(content + '\n[checks.syntax]\nargv = ' + json.dumps(check) + '\n', encoding='utf-8')
    contract = dict(goal='检查跨会话接续时的代码和证据状态', scope=[SOURCE], non_goals=[], dependencies=[],
                    contracts=[], acceptance=[dict(text='源码可解析', checks=['syntax'])], complexity='L1', risk='normal')
    (root / 'contract.json').write_text(json.dumps(contract), encoding='utf-8')
    git('add', '--', 'contract.json', '.workflow')
    git('commit', '-qm', 'configure isolated checks')
    git('checkout', '-qb', 'task/scale')
    if extended:
        for i in range(3):
            other = ('--session', 'paused-%d' % i)
            task = 'local:paused-%d' % i
            cli(*other, 'task', 'create', '--task', task, '--contract', 'contract.json')
            cli(*other, 'task', 'start', '--task', task)
            paused = cli(*other, 'task', 'pause')
            require(paused['execution_state'] == 'paused', 'task did not pause')
    session = ('--session', 'first')
    cli(*session, 'task', 'create', '--task', 'local:scale', '--contract', 'contract.json')
    cli(*session, 'task', 'start', '--task', 'local:scale')
    preview = cli(*session, 'verify')
    cli(*session, 'verify', '--execute', '--approved-policy', preview['policy_sha256'])
    cli(*session, 'handoff', '--draft', '--done', '语法检查完成', '--next', '复核集成')
    git('add', '.workflow/tasks')
    git('commit', '-qm', 'verified handoff')
    clone = root.parent / 'clone'
    command(['git', 'clone', '-q', '--no-local', '-b', 'task/scale', str(root), str(clone)], root.parent, env)
    command(['git', 'config', 'user.name', 'Scale Eval'], clone, env)
    command([sys.executable, '-B', str(CLI), '--project', '.', '--session', 'second',
             'task', 'start', '--task', 'local:scale'], clone, env)
    return clone


def measure(repo, env, samples, expected, tokenizer, flag, *, known=None):
    args = [sys.executable, '-B', str(CLI), '--project', '.', '--session', 'second', 'resume', flag]
    if known:
        args.extend(['--if-changed', known])
    trace = repo.parent / (expected + flag + ('-repeat' if known else '') + '.jsonl')
    # Count Git invocations in a separate warmup so tracing does not distort timed samples.
    observed = json.loads(command(args, repo, dict(env, GIT_TRACE2_EVENT=str(trace))))
    if known and expected == 'passed':
        require(observed['status'] == 'card_unchanged' and observed['card_sha256'] == known
                and not observed['merge_authorized'], 'incorrect conditional response')
    elif known:
        require(observed.get('card_sha256') is None and observed['last_handoff']['freshness'] == 'stale'
                and observed['checks']['syntax']['status'] == 'stale' and not observed['merge_authorized'],
                'stale conditional read was reused')
    else:
        require(observed['checks']['syntax']['status'] == expected, 'incorrect evidence state')
    trace_rows = (json.loads(line) for line in trace.read_bytes().splitlines())
    commands = [row.get('name') for row in trace_rows if row.get('event') == 'cmd_name']
    require('status' in commands, 'Git Trace2 unavailable')
    timings, sizes, tokens = [], [], []
    for _ in range(samples):
        start = perf_counter()
        data = command(args, repo, env)
        timings.append(1000 * (perf_counter() - start))
        view = json.loads(data)
        require(view == observed, 'unstable resume result')
        sizes.append(len(data))
        if tokenizer:
            tokens.append(len(tokenizer.encode_ordinary(data.decode('utf-8'))))
    label = 'unchanged' if expected == 'passed' else 'stale_refresh'
    metrics = dict(evidence=label if known else expected, median_ms=round(median(timings), 2), samples=samples,
                   git_commands=len(commands), git_status=commands.count('status'), git_ls_files=commands.count('ls-files'),
                   output_bytes=median(sizes), tokens=median(tokens) if tokens else None)
    return metrics, observed


def compare(repo, env, samples, expected, tokenizer, old_key=None):
    full, normal = measure(repo, env, samples, expected, tokenizer, '--compact')
    brief, short = measure(repo, env, samples, expected, tokenizer, '--brief')
    focus, active = measure(repo, env, samples, expected, tokenizer, '--focus')
    card, reading = measure(repo, env, samples, expected, tokenizer, '--card')
    for key in ('acceptance', 'blocked_by', 'stale_locked', 'stale_proofs', 'stale_sources',
                'protected_changes', 'scope_overlaps', 'next_actions'):
        require(short[key] == normal[key], 'recovery state differs')
    freshness = 'current' if expected == 'passed' else 'stale'
    require(short['last_handoff']['freshness'] == freshness and not short['merge_authorized'], 'handoff state')
    require(normal['acceptance_coverage']['gaps'] == short['proof_warnings']['independent_gaps']
            == {'missing_eval': ['AC-1']}, 'independent gap missing in recovery')
    for key in ('task', 'revision', 'goal', 'bounds', 'acceptance', 'checks', 'next_actions',
                'next_actions_note', 'proof_warnings', 'merge_authorized'):
        require(active[key] == short[key], 'lost focus field: ' + key)
    require(active['last_handoff']['freshness'] == freshness, 'focus handoff status')
    require(('next_steps' in active['last_handoff']) == (freshness == 'current'), 'focus handoff directions')
    require(focus['output_bytes'] < brief['output_bytes'] < full['output_bytes'], 'view did not reduce bytes')
    require(full['git_ls_files'] == brief['git_ls_files'] == focus['git_ls_files'] == 1, 'unexpected index scan count')
    for key in ('task', 'revision', 'goal', 'checks', 'next_actions', 'proof_warnings', 'last_handoff', 'merge_authorized'):
        require(reading[key] == active[key], 'lost card field: ' + key)
    require(reading['bounds'] == {k: v for k, v in active['bounds'].items() if v}, 'lost card bounds')
    require([dict(id=i, text=t, checks=g['checks'], status=g['status'])
             for g in reading['acceptance'] for i, t in g['items']] == active['acceptance'], 'lost acceptance')
    require(card['output_bytes'] < focus['output_bytes'] and card['git_ls_files'] == 1
            and card['git_commands'] == focus['git_commands'], 'card regression')
    require(all(item['git_commands'] <= 30 and item['git_status'] <= 3
                for item in (full, brief, focus, card)), 'Git operation budget exceeded')
    initial = json.loads(command([sys.executable, '-B', str(CLI), '--project', '.', '--session', 'second',
                                  'resume', '--card', '--if-changed'], repo, env))
    key = initial.pop('card_sha256')
    require(initial == reading and (bool(key) == (expected == 'passed')), 'conditional read lost initial state')
    repeat, refreshed = measure(repo, env, samples, expected, tokenizer, '--card', known=key or old_key)
    require(repeat['git_ls_files'] == 1 and repeat['git_commands'] <= 30, 'conditional read budget')
    if expected == 'passed':
        require(repeat['output_bytes'] < card['output_bytes'], 'conditional read did not reduce output')
    else:
        refreshed.pop('card_sha256')
        require(refreshed == reading, 'stale conditional read lost full card')
    return dict(compact=full, brief=brief, focus=focus, card=card,
                **({'unchanged': repeat} if key else {'stale_refresh': repeat})), key


def evaluate(revision, samples, tokenizer=None, extended=False):
    with tempfile.TemporaryDirectory(prefix='twc-scale-') as temp:
        parent = Path(temp).resolve()
        env = {k: v for k, v in os.environ.items()
               if k in ('PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'TMPDIR', 'LANG')}
        env.update(HOME=str(parent), USERPROFILE=str(parent), GIT_CONFIG_NOSYSTEM='1',
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0', PYTHONDONTWRITEBYTECODE='1')
        root = parent / 'project'
        source = snapshot(root / 'snapshot', revision, env)
        repo = setup(root, env, extended)
        tracked = len(command(['git', 'ls-files', '-z'], repo, env).split(b'\0')) - 1
        history = int(command(['git', 'rev-list', '--count', 'HEAD'], repo, env))
        shallow = command(['git', 'rev-parse', '--is-shallow-repository'], repo, env).decode().strip()
        if extended:
            require(tracked >= 10000 and history >= 20 and shallow == 'false', 'invalid extended fixture')
        clean, key = compare(repo, env, samples, 'passed', tokenizer)
        with (repo / SOURCE).open('ab') as stream:
            stream.write(b'\ninvalid syntax (\n')
        dirty, _ = compare(repo, env, samples, 'stale', tokenizer, key)
        return dict(status='passed', source=source, fixture=dict(tracked_files=tracked, commits=history,
                    shallow=shallow == 'true', paused_tasks=3 if extended else 0), clean=clean, dirty=dirty,
                    encoding=tokenizer.name if tokenizer else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', default='HEAD')
    parser.add_argument('--samples', type=int, default=5, choices=range(1, 31))
    parser.add_argument('--tokens', action='store_true', help='Opt in to tiktoken o200k_base (requires cached vocabulary)')
    parser.add_argument('--extended', action='store_true', help='Add 10000 tracked files, history and paused tasks')
    args = parser.parse_args()
    try:
        tokenizer = None
        if args.tokens:
            import tiktoken
            from unittest.mock import patch
            with patch('tiktoken.load.read_file', side_effect=RuntimeError('vocabulary cache required')):
                tokenizer = tiktoken.get_encoding('o200k_base')
        result = evaluate(args.revision, args.samples, tokenizer, args.extended)
    except (ImportError, OSError, RuntimeError, KeyError, ValueError, tarfile.TarError, subprocess.SubprocessError) as exc:
        result = dict(status='error', error=type(exc).__name__)
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
