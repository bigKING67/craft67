#!/usr/bin/env python3
"""Compare real CLI output bytes on the same paused task, including the first response."""
import json
import sys

import eval_blind as blind
import eval_efficiency as trial
import long_cases
from eval_repairs import CLI, cli, execute, git, require


def read(repo, *flags):
    raw = execute(repo, [sys.executable, '-B', str(CLI), '--project', '.', '--session', 'reader',
                         'resume', '--task', 'local:repair', '--card', *flags])
    return json.loads(raw), len(raw)


def adaptive_reads(repo, case):
    """Compare the same four observations, expanding all references against the first full response."""
    ordinary, full = read(repo)
    first, start = read(repo, '--adaptive')
    cursor = first.pop('resume_cursor')
    require(cursor and first == ordinary, 'adaptive_initial_loss')
    texts = {key: text for group in first['acceptance'] for key, text in group['items']}
    notice, repeat = read(repo, '--adaptive', cursor)
    require(notice['status'] == 'card_unchanged' and notice['resume_cursor'] == cursor
            and not notice['merge_authorized'], 'adaptive_false_change')
    for relative, content in case['fixed'].items():
        (repo / relative).write_bytes(content)
    policy = cli(repo, 'reader', 'verify')['policy_sha256']
    cli(repo, 'reader', 'verify', '--execute', '--approved-policy', policy)
    stale, _ = read(repo, '--adaptive', cursor)
    require(stale['resume_cursor'] is None and stale['last_handoff']['instructions_omitted']
            and all('items' in g for g in stale['acceptance']), 'stale_handoff_reused')
    cli(repo, 'reader', 'handoff', '--draft', '--done', 'Public check passed', '--next', 'Review boundary cases')
    reference, verified_full = read(repo)
    update, verified = read(repo, '--adaptive', cursor)
    key = update.pop('resume_cursor')
    require(key and key != cursor and update['acceptance'], 'adaptive_missed_verification')
    for group in update['acceptance']:
        require(group['status'] == 'verified' and group.get('known_ids'), 'adaptive_unverified_reference')
        group['items'] = [[identifier, texts[identifier]] for identifier in group.pop('known_ids')]
    require(update == reference, 'adaptive_delta_loss')
    target = repo / case['editable'][0]
    target.write_bytes(target.read_bytes() + b'\n# stale\n')
    current, stale_full = read(repo)
    changed, stale = read(repo, '--adaptive', key)
    require(changed.pop('resume_cursor') is None and changed == current
            and all('items' in g for g in changed['acceptance']), 'adaptive_stale_loss')
    return dict(ordinary=[full, full, verified_full, stale_full], adaptive=[start, repeat, verified, stale])


def measure(repo, case):
    initial = git(repo, 'status', '--porcelain', '-uall')
    card, full = read(repo)
    first, initial_size = read(repo, '--if-changed')
    key = first.pop('card_sha256')
    require(first == card and key and not card['merge_authorized']
            and card['last_handoff']['freshness'] == 'current'
            and [t for group in card['acceptance'] for _, t in group['items']] == case['criteria'],
            'initial_card_loss')
    repeat, repeated_size = read(repo, '--if-changed', key)
    require(repeat['status'] == 'card_unchanged' and repeat['card_sha256'] == key
            and not repeat['merge_authorized'] and initial == git(repo, 'status', '--porcelain', '-uall'),
            'unexpected_repeat')
    # Both dirty reads must display the complete warning, even for the same dirty path.
    target = repo / case['editable'][0]
    original = target.read_bytes()
    changed_sizes = []
    for suffix in (b'\n', b'\n\n'):
        target.write_bytes(original + suffix)
        current, size = read(repo, '--if-changed', key)
        updated_key = current.pop('card_sha256', None)
        ordinary, ordinary_size = read(repo)
        require(updated_key is None and current == ordinary and current['last_handoff']['instructions_omitted'],
                'missed_change')
        changed_sizes.append((ordinary_size, size))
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
            stale, _ = read(repo, '--adaptive')
            require(stale['resume_cursor'] is None and stale['last_handoff']['instructions_omitted']
                    and 'next_steps' not in stale['last_handoff'], 'stale_initial_loss')
            cli(repo, 'reader', 'task', 'start', '--task', 'local:repair')
            cli(repo, 'reader', 'handoff', '--draft', '--done', 'Reviewed new requirements',
                '--next', 'Repair the current behavior')
            results[name] = measure(repo, case)
            for relative in case['editable']:
                (repo / relative).write_bytes(files[relative])
            results[name]['recovery'] = adaptive_reads(repo, case)
    print(json.dumps(dict(status='passed', unit='stdout_bytes', cases=results), sort_keys=True))


if __name__ == '__main__':
    main()
