#!/usr/bin/env python3
"""Observed offline handoff trials. No model calls. Use trusted local code only, no sandbox."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import time

import efficiency_cases as data
import eval_blind as blind
from eval_blind import ARMS, digest, encode, m, write_files
from eval_repairs import require


def command(case, stem):
    if case['language'] == 'python':
        return [sys.executable, '-B', stem + '.py']
    return ['node', stem + '.mjs']


def notes(case):
    locked = sorted(set(case['files']) - set(case['editable']))
    contract = dict(goal=case['goal'], scope=case['editable'], non_goals=['Do not edit tests'],
                    locked_paths=locked, contracts=[], dependencies=[], complexity='L1', risk='normal',
                    acceptance=[dict(text=text, checks=['public']) for text in case['criteria']])
    old = dict(contract, acceptance=[dict(text=case['obsolete'], checks=['public'])])
    view = blind.paused_view(case['files'], command(case, 'public'), old, revision=contract)
    require(view['revision'] == 2 and view['bounds']['scope'] == case['editable']
            and [a['text'] for a in view['acceptance']] == case['criteria']
            and view['last_handoff']['instructions_omitted']
            and view['checks']['public']['status'] != 'passed', 'recovery_loss')
    plain = '\n'.join(['Superseded revision 1: ' + case['obsolete'], 'Current revision 2: ' + case['goal'],
                       *case['criteria'], 'Edit only ' + ', '.join(case['editable']) + '. Do not edit tests.',
                       'Previous public failure is stale. Verify the repair against the current requirements.\n'])
    return {'plain': plain, 'resume': encode(view).decode()}


def protocol():
    return dict(schema=1, arms=list(ARMS), cases=list(data.CASES),
                harness={Path(p).name: digest(Path(p).read_bytes()) for p in
                         (__file__, data.__file__, blind.__file__, m.__file__)})


def prepare(root):
    root.mkdir(mode=0o700)
    frozen = dict(protocol(), notes={key: notes(case) for key, case in data.CASES.items()})
    write_files(root, {'protocol.json': encode(frozen)})
    return digest(encode(frozen))


def load_protocol(root):
    frozen = json.loads((root / 'protocol.json').read_bytes())
    require(frozen == dict(protocol(), notes=frozen['notes']), 'protocol_changed')
    return frozen


def candidate(case, source):
    require(isinstance(source, dict) and set(source) == set(case['editable']), 'scope_changed')
    require(all(isinstance(s, str) and len(s.encode()) <= 65536 for s in source.values()), 'invalid_source')
    return {name: s.encode() for name, s in source.items()}


def run_check(case, source, stem):
    files = {**case['files'], **candidate(case, source)}
    cmd = command(case, stem)
    if stem == 'oracle':
        files[cmd[-1]] = case['oracle']
    with tempfile.TemporaryDirectory(prefix='wc-exercise-') as tmp:
        repo = Path(tmp).resolve()
        write_files(repo, files)
        return m.run_process(repo, cmd)


def interact(root, name, arm, source=None):
    start = time.monotonic_ns()
    case = data.CASES[name]
    note = load_protocol(root)['notes'][name][arm]
    path = root / f'{name}-{arm}.jsonl'
    if source is None:
        result = dict(handoff=note, files={key: value.decode() for key, value in case['files'].items()})
    else:
        require(path.is_file(), 'read_first')
        result = dict(public_exit=run_check(case, source, 'public').returncode)
    with path.open('ab') as stream:
        stream.write(encode(dict(start=start, end=time.monotonic_ns(), source=source)))
    return result


def validate(case, events):
    require(events and events[0]['source'] is None and events[-1]['source'] is not None, 'missing_attempt')
    previous = 0
    for event in events:
        require(previous <= event['start'] <= event['end'], 'invalid_clock')
        previous = event['end']
        if event['source'] is not None:
            candidate(case, event['source'])


def capture(root):
    frozen = load_protocol(root)
    events = {}
    for name, case in data.CASES.items():
        for arm in ARMS:
            key = f'{name}-{arm}'
            path = root / (key + '.jsonl')
            require(not path.is_symlink() and path.is_file(), 'unsafe_log')
            events[key] = [json.loads(line) for line in path.read_bytes().splitlines()]
            validate(case, events[key])
    raw = encode(dict(protocol=digest(encode(frozen)), events=events))
    write_files(root, {'manifest.json': raw})
    return digest(raw)


def grade(case, source):
    public = run_check(case, source, 'public')
    oracle = run_check(case, source, 'oracle')
    if oracle.returncode not in (0, 17):
        return dict(accepted=False, public=public.returncode == 0, missed=None, error='oracle_failed')
    result = json.loads(oracle.stdout)
    missed = result['missed']
    count = len(case['criteria'])
    require(missed == sorted(set(missed)) and all(type(i) is int and 1 <= i <= count for i in missed)
            and result['total'] == count and result['passed'] == count - len(missed)
            and oracle.returncode == (17 if missed else 0), 'invalid_oracle')
    return dict(public=public.returncode == 0, accepted=public.returncode == 0 and not missed, missed=missed)


def score(root, approved):
    raw = (root / 'manifest.json').read_bytes()
    require(digest(raw) == approved, 'unapproved_manifest')
    packet = json.loads(raw)
    frozen = load_protocol(root)
    require(packet['protocol'] == digest(encode(frozen)), 'protocol_mismatch')
    rows = []
    for name, case in data.CASES.items():
        for arm in ARMS:
            events = packet['events'][f'{name}-{arm}']
            validate(case, events)
            attempts = [e['source'] for e in events if e['source'] is not None]
            first = grade(case, attempts[0])
            final = first if len(attempts) == 1 else grade(case, attempts[-1])
            rows.append(dict(case=name, arm=arm, first=first, final=final, rework=len(attempts)-1,
                             operations=len(events), context_bytes=len(frozen['notes'][name][arm].encode()),
                             elapsed_ms=(events[-1]['end']-events[0]['start']) // 1_000_000))
    return dict(manifest=approved, protocol=packet['protocol'], cases=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    for action in ('prepare', 'read', 'submit', 'capture', 'score'):
        sub = commands.add_parser(action)
        sub.add_argument('root', type=Path)
        if action in ('read', 'submit'):
            sub.add_argument('case', choices=data.CASES)
            sub.add_argument('arm', choices=ARMS)
        if action == 'submit':
            sub.add_argument('--run-public', action='store_true', required=True,
                             help='Run your own reviewed JSON stdin submission in a temporary fixture')
        if action == 'score':
            sub.add_argument('--approved-manifest', required=True, help='Review the entire manifest before execution')
    args = parser.parse_args()
    if args.action == 'prepare':
        result = dict(protocol=prepare(args.root))
    elif args.action == 'capture':
        result = dict(manifest=capture(args.root))
    elif args.action == 'score':
        result = score(args.root, args.approved_manifest)
    else:
        source = json.load(sys.stdin) if args.action == 'submit' else None
        require(args.action == 'read' or source is not None, 'missing_submission')
        result = interact(args.root, args.case, args.arm, source)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
