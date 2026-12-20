#!/usr/bin/env python3
"""Compare real CLI output bytes on the same paused task, including the first response."""
import json
import sys

import eval_blind as blind
import eval_efficiency as trial
import long_cases
from eval_repairs import CLI, execute, git, require


def read(repo, *flags):
    raw = execute(repo, [sys.executable, '-B', str(CLI), '--project', '.', '--session', 'reader',
                         'resume', '--task', 'local:repair', '--card', *flags])
    return json.loads(raw), len(raw)


def measure(repo, case):
    initial = git(repo, 'status', '--porcelain', '-uall')
    card, full = read(repo)
    first, initial_size = read(repo, '--if-changed')
    key = first.pop('card_sha256')
    require(first == card and key and not card['merge_authorized']
            and card['last_handoff']['instructions_omitted']
            and [t for group in card['acceptance'] for _, t in group['items']] == case['criteria'],
            'initial_card_loss')
    repeat, repeated_size = read(repo, '--if-changed', key)
    require(repeat['status'] == 'card_unchanged' and repeat['card_sha256'] == key
            and not repeat['merge_authorized'] and initial == git(repo, 'status', '--porcelain', '-uall'),
            'unexpected_repeat')
    # Hold the visible set of dirty paths constant while changing the bytes twice.
    target = repo / case['editable'][0]
    original = target.read_bytes()
    changed_sizes = []
    for suffix in (b'\n', b'\n\n'):
        target.write_bytes(original + suffix)
        current, size = read(repo, '--if-changed', key)
        updated_key = current.pop('card_sha256', None)
        ordinary, ordinary_size = read(repo)
        require(updated_key and updated_key != key and current == ordinary, 'missed_change')
        changed_sizes.append((ordinary_size, size))
        key = updated_key
    return dict(ordinary=full, first=initial_size, unchanged=repeated_size,
                two_reads=dict(ordinary=2 * full, conditional=initial_size + repeated_size),
                four_reads=dict(ordinary=2 * full + sum(a for a, _ in changed_sizes),
                                conditional=initial_size + repeated_size + sum(b for _, b in changed_sizes)))


def main():
    results = {}
    for name, case in {**trial.data.CASES, **long_cases.CASES, **long_cases.CHECKPOINT.CASES}.items():
        old, contract = trial.contracts(case)
        files = dict(case['files'])
        if name == 'checkpoint':
            files.update(long_cases.CASES['sync']['fixed'])
        with blind.paused_clone(files, trial.command(case, 'public'), old, revision=contract) as repo:
            results[name] = measure(repo, case)
    print(json.dumps(dict(status='passed', unit='stdout_bytes', cases=results), sort_keys=True))


if __name__ == '__main__':
    main()
