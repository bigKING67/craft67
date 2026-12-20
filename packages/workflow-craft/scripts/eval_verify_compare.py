#!/usr/bin/env python3
"""Alternate two trusted local CLI copies on identical verification workloads. Both CLIs execute code."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median
import subprocess
import tempfile
from unittest.mock import patch

import eval_affected_cost as cost
import eval_repairs as m
from cost_fixture import trial_copy


def trace(root, count, sequence):
    """Instrument only the untimed warm-up. Keep the harness's restricted child environment."""
    destination = root.parent / 'trace.jsonl'
    run = subprocess.run

    def traced(*args, env, **kwargs):
        return run(*args, env=dict(env, GIT_TRACE2_EVENT=str(destination)), **kwargs)

    with patch.object(subprocess, 'run', traced):
        cost.measure(root, count, sequence, False)
    events = (json.loads(line) for line in destination.read_bytes().splitlines())
    commands = Counter(e['name'] for e in events if e.get('event') == 'cmd_name')
    m.require(commands['status'] and commands['ls-files'], 'missing_git_trace')
    return dict(git=sum(commands.values()), commands=dict(commands))


def compare(clis, count, samples):
    results = {}
    with tempfile.TemporaryDirectory(prefix='wc-compare-') as tmp:
        root = Path(tmp).resolve()
        for name, cli in clis.items():
            with patch.object(m, 'CLI', cli):
                cost.seed(root / name, count, False)
                results[name] = {}
                for sequence in ('full', 'affected'):
                    with trial_copy(root / name) as copy:
                        results[name][sequence] = dict(trace=trace(copy, count, sequence), samples=[])
                        cost.audit(copy)
        for index in range(samples):
            for sequence in (('full', 'affected') if index % 2 == 0 else ('affected', 'full')):
                order = list(clis) if index % 2 == 0 else list(reversed(clis))
                for name in order:
                    with patch.object(m, 'CLI', clis[name]), trial_copy(root / name) as copy:
                        row = cost.measure(copy, count, sequence, False)
                    results[name][sequence]['samples'].append(row)
    for groups in results.values():
        for group in groups.values():
            group['median_ms'] = {k: median(r[k] for r in group['samples']) for k in ('first_ms', 'total_ms')}
    return dict(status='passed', checks=count, samples=samples, results=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-cli', type=Path, required=True, help='Trusted baseline scripts/wc.py')
    parser.add_argument('--candidate-cli', type=Path, default=m.CLI, help='Trusted candidate scripts/wc.py')
    parser.add_argument('--samples', type=int, default=6)
    args = parser.parse_args()
    if args.samples < 2 or args.samples % 2:
        parser.error('Use a positive even number of samples to balance execution order')
    clis = dict(baseline=args.baseline_cli.resolve(), candidate=args.candidate_cli.resolve())
    if not all(p.is_file() for p in clis.values()) or clis['baseline'].samefile(clis['candidate']):
        parser.error('Select two distinct local CLI files')
    print(json.dumps(compare(clis, 8, args.samples), sort_keys=True))


if __name__ == '__main__':
    main()
