#!/usr/bin/env python3
"""Offline verification cost experiment; requires the pinned source history locally."""
import argparse
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch

import eval_acceptance as acceptance
import eval_repairs as repairs


def trace_counts(path):
    counts = {'git_processes': 0, 'ls_files': 0, 'status': 0}
    for line in path.read_text(encoding='utf-8').splitlines():
        event = json.loads(line)
        if event.get('event') != 'start':
            continue
        argv = event.get('argv', [])
        if not argv or Path(argv[0]).name.lower() not in ('git', 'git.exe'):
            continue
        counts['git_processes'] += 1
        for command, key in (('ls-files', 'ls_files'), ('status', 'status')):
            if command in argv[1:]:
                counts[key] += 1
    if not counts['ls_files'] or not counts['status']:
        raise RuntimeError('missing Git Trace2 workspace events')
    return counts


def cli(repo, executable, trace, *args):
    env = {k: v for k, v in os.environ.items() if k in
           ('PATH', 'SYSTEMROOT', 'WINDIR', 'TMP', 'TEMP', 'TMPDIR', 'LANG')}
    env.update(HOME=str(repo.parent), USERPROFILE=str(repo.parent), GIT_CONFIG_NOSYSTEM='1',
               GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0', GIT_NO_LAZY_FETCH='1',
               GIT_ALLOW_PROTOCOL='file', PYTHONDONTWRITEBYTECODE='1')
    if trace is not None:
        env['GIT_TRACE2_EVENT'] = str(trace)
    result = subprocess.run([sys.executable, '-B', str(executable), '--project', '.', '--session',
                             'repair', 'verify', *args], cwd=repo, env=env, capture_output=True, timeout=90)
    if result.returncode:
        raise RuntimeError('verify exited nonzero')
    return json.loads(result.stdout)


def measure(repo, executable, sequence, trace):
    inline = sequence == 'fast_then_inline'
    pending = sequence == 'fast_then_pending' or inline
    start = perf_counter()
    fast = cli(repo, executable, trace, '--tier', 'fast')
    first = cli(repo, executable, trace, '--tier', 'fast', '--execute', '--approved-policy', fast['policy_sha256'],
                *(['--next-pending'] if inline else []))
    flags = ['--pending'] if pending else []
    plan = first['next_pending'] if inline else cli(repo, executable, trace, *flags)
    if flags:
        flags += ['--approved-plan', plan['plan_sha256']]
    last = cli(repo, executable, trace, *flags, '--execute', '--approved-policy', plan['policy_sha256'])
    elapsed = (perf_counter() - start) * 1000
    checks = first['checks'] + last['checks']
    names = [row['check'] for row in checks]
    expected = ['public', 'independent'] if pending else ['public', 'public', 'independent']
    if (names != expected or any(row['exit_code'] != 0 for row in checks)
            or first['status'] != 'passed' or last['status'] != 'passed'):
        raise RuntimeError('unexpected verification result')
    retained = list(last.get('retained', []))
    if pending and (list(plan['retained']) != ['public'] or last['retained'] != plan['retained']):
        raise RuntimeError('pending verification did not retain public check')
    if trace is not None:
        return trace_counts(trace)
    return dict(elapsed_ms=round(elapsed, 2), checks=len(checks), retained=retained)


def summarize(rows):
    return {key: statistics.median(row[key] for row in rows) for key in ('elapsed_ms', 'checks')}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, help='trusted previous scripts/wc.py')
    parser.add_argument('--samples', type=int, default=3)
    args = parser.parse_args(argv)
    if args.samples < 1:
        parser.error('--samples must be positive')
    variants = [('current', repairs.CLI.resolve())]
    if args.baseline:
        variants.insert(0, ('baseline', args.baseline.resolve()))
    if any(not path.is_file() for _, path in variants):
        parser.error('CLI file does not exist')
    sequences = ('fast_then_full', 'fast_then_pending')
    rows = {name: {seq: [] for seq in sequences} for name, _ in variants}
    rows['current']['fast_then_inline'] = []
    traces = {}
    with tempfile.TemporaryDirectory(prefix='wc-verify-cost-') as tmp:
        root = Path(tmp).resolve()
        files, target, candidates, goal = acceptance.fixture('workspace')
        seeds = {}
        for name, executable in variants:
            # Let each version create its own authentic project lock.
            with patch.object(repairs, 'CLI', executable):
                initial = acceptance.prepare(root / name, 'workspace', files, target, goal, True)
            (initial / target).write_bytes(candidates['fixed'])
            repairs.git(initial, 'commit', '-qm', 'fixed candidate', '--', target)
            seeds[name] = initial
        # Copy the complete prepared state for each run; warmups are never timed samples.
        order = [(name, path, seq) for name, path in variants for seq in rows[name]]
        for sample in range(-1, args.samples):
            for index, (name, executable, sequence) in enumerate(order if sample % 2 == 0 else reversed(order)):
                repo = root / f'run-{sample}-{index}'
                shutil.copytree(seeds[name], repo)
                trace = root / f'trace-{index}.jsonl' if sample < 0 else None
                result = measure(repo, executable, sequence, trace)
                if trace is not None:
                    traces[name, sequence] = result
                else:
                    rows[name][sequence].append(result)
                shutil.rmtree(repo)
    print(json.dumps({'status': 'passed', 'samples': args.samples, 'case': 'workspace/fixed',
                      'results': {name: {seq: {'median': summarize(values), 'warmup': traces[name, seq], 'samples': values}
                                         for seq, values in groups.items()}
                                  for name, groups in rows.items()}}, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
