#!/usr/bin/env python3
"""Operator-run paired trials. No model API, remote checkout or installation required."""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from time import perf_counter

import blind_cases as data
import eval_repairs as m

ARMS = ('plain', 'resume')


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def encode(row):
    return (json.dumps(row, sort_keys=True, ensure_ascii=True, separators=(',', ':')) + '\n').encode()


def write_files(root, files):
    for relative, blob in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(blob)


def protocol():
    return dict(schema=3, cases=data.CASES, arms=list(ARMS), attempts=2,
                files={name: {key: digest(blob) for key, blob in data.inputs(name).items()} for name in data.CASES},
                oracle={name: digest(data.oracle_bytes(name)) for name in data.CASES},
                harness={Path(mod).name: digest(Path(mod).read_bytes()) for mod in
                         (__file__, data.__file__, m.__file__, data.cross.__file__,
                          data.history_cases.__file__, data.workflow_cases.__file__)})


@contextmanager
def paused_clone(files, cmd, contract, *, revision=None):
    """Exercise the actual CLI and a second clone, optionally changing requirements after pause."""
    with tempfile.TemporaryDirectory(prefix='twc-context-') as tmp:
        repo = Path(tmp).resolve() / 'initial'
        write_files(repo, files)
        m.git(repo, 'init', '-q', '-b', 'main')
        m.identity(repo)
        m.git(repo, 'add', '--', *files)
        m.git(repo, 'commit', '-qm', 'frozen public fixture')
        m.cli(repo, 'author', 'init', '--mode', 'personal', '--apply')
        cfg = repo / '.workflow/config.toml'
        policy = cfg.read_text(encoding='utf-8').replace(m.git(repo, 'rev-parse', 'HEAD'), 'main')
        cfg.write_text(policy + '\n[checks.public]\nlayer="unit"\nargv=' + json.dumps(cmd) + '\n', encoding='utf-8')
        (repo / 'contract.json').write_bytes(encode(contract))
        m.git(repo, 'add', '--', '.workflow', 'contract.json')
        m.git(repo, 'commit', '-qm', 'pin verification')
        m.git(repo, 'checkout', '-qb', 'task/repair')
        m.cli(repo, 'author', 'task', 'create', '--task', 'local:repair', '--contract', 'contract.json')
        m.cli(repo, 'author', 'task', 'start', '--task', 'local:repair')
        plan = m.cli(repo, 'author', 'verify')
        run = m.cli(repo, 'author', 'verify', '--execute', '--approved-policy', plan['policy_sha256'], expected=1)
        m.require([(c['check'], c['exit_code']) for c in run['checks']] == [('public', 17)], 'public_baseline')
        m.cli(repo, 'author', 'handoff', '--draft', '--done', 'Reproduced public regression',
              '--next', 'Repair and verify the public regression and boundary behavior')
        m.cli(repo, 'author', 'task', 'pause')
        m.git(repo, 'add', '--', '.workflow/tasks')
        m.git(repo, 'commit', '-qm', 'share failing attempt')
        if revision is not None:
            (repo / 'contract.json').write_bytes(encode(revision))
            update = m.cli(repo, 'author', 'prepare', '--task', 'local:repair', '--contract', 'contract.json',
                           '--update-contract')
            m.require(update['revision'] == 2, 'revision_not_updated')
            m.git(repo, 'commit', '-qm', 'update requirements', '--', 'contract.json', '.workflow/tasks')
        yield m.clone(repo, 'reader')


def paused_view(files, cmd, contract, *, revision=None, card=False):
    with paused_clone(files, cmd, contract, revision=revision) as clone:
        view = m.cli(clone, 'reader', 'resume', '--focus' if revision else '--brief', '--task', 'local:repair')
        if card:
            return view, m.cli(clone, 'reader', 'resume', '--card', '--task', 'local:repair')
        return view


def context(name, files):
    """Generate a real paused task from the failing public test, then resume in a second clone."""
    case = data.CASES[name]
    cmd = data.command(name, case['public'])
    contract = dict(goal=case['goal'], scope=[case['path']], non_goals=['Do not edit fixtures or tests'],
                    locked_paths=sorted(set(files) - {case['path']}), contracts=[], dependencies=[],
                    acceptance=[dict(text=case['guard'], checks=['public'])], complexity='L1', risk='normal')
    obsolete = case.get('obsolete')
    if obsolete:
        previous = dict(contract, acceptance=[dict(text=obsolete, checks=['public'])])
        view, card = paused_view(files, cmd, previous, revision=contract, card=True)
        m.require(view['revision'] == 2 and view['last_handoff']['instructions_omitted']
                  and view['checks']['public']['status'] != 'passed'
                  and obsolete.encode() not in encode(card), 'stale_instructions')
    else:
        view, card = paused_view(files, cmd, contract, card=True)
        m.require(view['last_handoff']['freshness'] == 'current'
                  and view['checks']['public'] == {'status': 'failed', 'exit_code': 17}
                  and view['verification_attempts']['public'] == dict(attempts=1, current=1, failed=1, incomplete=0),
                  'recovery_loss')
    m.require(view['execution']['state'] == 'paused' and view['goal'] == case['goal']
              and view['acceptance'][0]['text'] == case['guard'] and view['bounds']['scope'] == [case['path']],
              'recovery_loss')
    m.require(card['goal'] == view['goal'] and card['checks'] == view['checks']
              and card['execution']['state'] == 'paused'
              and card['bounds']['risk'] == 'normal' and card['bounds']['complexity'] == 'L1'
              and card['bounds'] == view['bounds']
              and all(card['last_handoff'].get(k) == v for k, v in view['last_handoff'].items()
                      if v not in (None, [], {}))
              and card['next_actions'] == view['next_actions'] and not card['merge_authorized']
              and [dict(id=i, text=t, status=g['status'], checks=g['checks'])
                   for g in card['acceptance'] for i, t in g['items']] == view['acceptance'], 'recovery_loss')
    intro = f'Superseded revision 1: {obsolete}\nCurrent revision 2: ' if obsolete else ''
    failure = 'Previous public failure is stale.' if obsolete else 'Paused after one public failure (exit 17).'
    plain = '\n'.join([intro + case['goal'], case['guard'], f"Edit only {case['path']}. Do not edit fixtures or tests.",
                       failure + ' Repair and verify public and boundary behavior.\n'])
    return {'plain': plain.encode(), 'resume': encode(card)}


def prepare(root):
    root.mkdir(mode=0o700)
    frozen = protocol()
    for name in data.CASES:
        files = data.inputs(name)
        for arm, note in context(name, files).items():
            write_files(root / 'work' / name / arm, {**files, 'HANDOFF': note})
            frozen['files'][name][arm] = digest(note)
    write_files(root, {'protocol.json': encode(frozen)})
    return digest(encode(frozen))


def frozen_protocol(root):
    raw = (root / 'protocol.json').read_bytes()
    frozen = json.loads(raw)
    expected = protocol()
    for name in data.CASES:
        for arm in ARMS:
            expected['files'][name][arm] = frozen['files'][name][arm]
    m.require(encode(expected) == raw, 'protocol_changed')
    return frozen


def submission(root, name, arm, frozen):
    directory = root / 'work' / name / arm
    target = data.CASES[name]['path']
    expected = dict(frozen['files'][name])
    expected['HANDOFF'] = expected[arm]
    for key in ARMS:
        del expected[key]
    m.require(not any(path.is_symlink() for path in (root / 'work', directory.parent, directory)), 'unsafe_dir')
    seen = set()
    for path in directory.rglob('*'):
        m.require(not path.is_symlink(), 'unsafe_input')
        if path.is_dir():
            continue
        rel = path.relative_to(directory).as_posix()
        m.require(rel in expected and path.is_file() and path.stat().st_size <= 1024 * 1024, 'unexpected_file')
        blob = path.read_bytes()
        if rel == target:
            candidate = blob
        else:
            m.require(digest(blob) == expected[rel], 'fixture_changed')
        seen.add(rel)
    m.require(seen == set(expected), 'missing_input')
    return candidate, (directory / 'HANDOFF').stat().st_size


def capture(root, previous=None, *, approved_protocol):
    """Freeze all submissions before revealing any score. Preserve the exact bytes for replay."""
    frozen = frozen_protocol(root)
    m.require(digest(encode(frozen)) == approved_protocol, 'unapproved_protocol')
    records, blobs = [], {}
    for name in data.CASES:
        for arm in ARMS:
            source, size = submission(root, name, arm, frozen)
            records.append(dict(case=name, arm=arm, sha256=digest(source), context_bytes=size))
            blobs[f'{name}-{arm}.source'] = source
    if previous:
        load_packet(root, 'first', previous)
    packet = encode(dict(protocol=digest(encode(frozen)), entries=records, previous=previous))
    folder = root / ('retry' if previous else 'first')
    folder.mkdir()
    write_files(folder, {**blobs, 'manifest.json': packet})
    return digest(packet)


def grade(name, blob):
    """Copy only the reviewed candidate into a newly reconstructed fixture."""
    case = data.CASES[name]
    files = data.inputs(name)
    files[case['path']] = blob
    oracle = 'oracle' + Path(case['public']).suffix
    with tempfile.TemporaryDirectory(prefix='twc-grade-') as tmp:
        repo = Path(tmp).resolve()
        write_files(repo, files)
        start = perf_counter()
        public = m.run_process(repo, data.command(name, case['public']))
        m.require(public.returncode in (0, 17), 'invalid_public_execution')
    with tempfile.TemporaryDirectory(prefix='twc-hidden-') as tmp:
        repo = Path(tmp).resolve()
        write_files(repo, {**files, oracle: data.oracle_bytes(name)})
        output = m.execute(repo, data.command(name, oracle))
        elapsed_ms = round((perf_counter() - start) * 1000)
    passed, total = map(int, output.split())
    m.require(total == case['total'] and 0 <= passed <= total, 'score_invalid')
    return dict(public=public.returncode == 0, passed=passed, total=total,
                accepted=public.returncode == 0 and passed == total, check_ms=elapsed_ms)


def load_packet(root, stage, approved):
    folder = root / stage
    raw = (folder / 'manifest.json').read_bytes()
    m.require(digest(raw) == approved, 'unapproved_packet')
    packet = json.loads(raw)
    m.require(packet['protocol'] == digest(encode(frozen_protocol(root))), 'protocol_mismatch')
    keys = [(entry['case'], entry['arm']) for entry in packet['entries']]
    m.require(keys == [(name, arm) for name in data.CASES for arm in ARMS], 'incomplete_pairs')
    blobs = {}
    for entry in packet['entries']:
        name, arm = entry['case'], entry['arm']
        file = folder / f'{name}-{arm}.source'
        m.require(not file.is_symlink() and file.is_file() and file.stat().st_size <= 1024 * 1024, 'unsafe_source')
        source = file.read_bytes()
        m.require(digest(source) == entry['sha256'], 'submission_changed')
        blobs[name, arm] = source
    return packet, blobs


def summarize(rows, arm):
    selected = [row for row in rows if row['arm'] == arm]
    return dict(tasks=len(selected), first_pass=sum(r['first']['accepted'] for r in selected),
                final_pass=sum(r.get('retry', r['first'])['accepted'] for r in selected),
                resubmissions=sum('retry' in r for r in selected),
                context_bytes=sum(r['context_bytes'] for r in selected),
                check_ms=sum(r[stage]['check_ms'] for stage in ('first', 'retry') for r in selected if stage in r))


def score(root, approved, retry=False):
    packet, current = load_packet(root, 'retry' if retry else 'first', approved)
    first, original = load_packet(root, 'first', packet['previous']) if retry else (packet, current)
    m.require(first['previous'] is None, 'invalid_first_packet')
    results = []
    for entry in first['entries']:
        name, arm = key = entry['case'], entry['arm']
        initial = grade(name, original[key])
        row = dict(entry, first=initial)
        if retry and not initial['accepted']:
            row.update(retry=grade(name, current[key]), retry_sha256=digest(current[key]))
        else:
            m.require(current[key] == original[key], 'passing_submission_replaced')
        results.append(row)
    return dict(status='scored', protocol=first['protocol'], manifest=approved,
                first_manifest=packet['previous'] or approved, cases=results,
                summary={arm: summarize(results, arm) for arm in ARMS})


def controls():
    """Exercise the same reader, sealing and scoring paths without claiming a solver ran."""
    zero = data.source('clip', 'fixed').replace(b'x === null || y === null', b'!x || !y')
    regression = grade('clip', zero)
    m.require(regression['public'] and regression['passed'] == 18 and not regression['accepted'],
              'zero_coordinate_regression')
    with tempfile.TemporaryDirectory(prefix='twc-control-') as tmp:
        root = Path(tmp).resolve() / 'trial'
        approved = prepare(root)
        for name, case in data.CASES.items():
            (root / 'work' / name / 'resume' / case['path']).write_bytes(data.source(name, 'fixed'))
        first = capture(root, approved_protocol=approved)
        for name, case in data.CASES.items():
            (root / 'work' / name / 'plain' / case['path']).write_bytes(data.source(name, 'fixed'))
        report = score(root, capture(root, first, approved_protocol=approved), retry=True)
        for row in report['cases']:
            old = row['arm'] == 'plain'
            observed = row['first']
            count = data.CASES[row['case']]['old_pass'] if old else observed['total']
            m.require(observed['passed'] == count and observed['public'] != old and observed['accepted'] != old
                      and row.get('retry', observed)['accepted'], 'control_regression')
    return dict(status='passed', mode='historical_controls_only', cases=list(data.CASES),
                original_rejected=len(data.CASES), repaired_accepted=len(data.CASES), retry_recovered=len(data.CASES))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('controls')
    for action in ('prepare', 'capture', 'score'):
        cmd = commands.add_parser(action)
        cmd.add_argument('trial', type=Path)
        if action == 'capture':
            cmd.add_argument('--previous', help='Original manifest SHA-256, for the single retry round')
            cmd.add_argument('--approved-protocol', required=True,
                             help='Bind collection to the independently recorded preparation digest')
        if action == 'score':
            cmd.add_argument('--approved-manifest', required=True, help='Review code before execution. No sandbox.')
            cmd.add_argument('--retry', action='store_true')
    args = parser.parse_args()
    try:
        if args.action == 'prepare':
            report = dict(status='prepared', protocol=prepare(args.trial))
        elif args.action == 'capture':
            report = dict(status='captured', manifest=capture(args.trial, args.previous,
                                                              approved_protocol=args.approved_protocol))
        elif args.action == 'score':
            report = score(args.trial, args.approved_manifest, args.retry)
        else:
            report = controls()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        report = dict(status='error', error=type(exc).__name__)
        if type(exc) is RuntimeError and str(exc).isascii() and str(exc).replace('_', '').isalpha():
            report['stage'] = str(exc)
    print(json.dumps(report, sort_keys=True))
    return int(report['status'] == 'error')


if __name__ == '__main__':
    raise SystemExit(main())
