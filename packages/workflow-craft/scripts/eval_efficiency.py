#!/usr/bin/env python3
"""Observed offline handoff trials. No model calls. Use trusted local code only, no sandbox."""
import argparse
import json
import os
import stat
from pathlib import Path
import sys
import tempfile
import time

import efficiency_cases as data
import long_cases
import eval_blind as blind
from eval_blind import ARMS, digest, encode, m, write_files
from eval_repairs import require


def command(case, stem):
    if case['language'] == 'python':
        return [sys.executable, '-B', stem + '.py']
    return ['node', stem + '.mjs']


def contracts(case):
    locked = sorted(set(case['files']) - set(case['editable']))
    contract = dict(goal=case['goal'], scope=case['editable'], non_goals=['Do not edit tests'],
                    locked_paths=locked, contracts=[], dependencies=[], complexity='L1', risk='normal',
                    acceptance=[dict(text=text, checks=['public']) for text in case['criteria']])
    old = dict(contract, acceptance=[dict(text=case['obsolete'], checks=['public'])])
    return old, contract


def notes(case):
    old, contract = contracts(case)
    view, card = blind.paused_view(case['files'], command(case, 'public'), old, revision=contract, card=True)
    require(view['revision'] == 2 and view['bounds']['scope'] == case['editable']
            and [a['text'] for a in view['acceptance']] == case['criteria']
            and view['last_handoff']['instructions_omitted']
            and view['checks']['public']['status'] != 'passed', 'recovery_loss')
    require(card['revision'] == view['revision'] and card['bounds'] == view['bounds']
            and card['last_handoff'] == view['last_handoff'] and card['checks'] == view['checks']
            and card['next_actions'] == view['next_actions'] and not card['merge_authorized']
            and [dict(id=i, text=t, checks=g['checks'], status=g['status'])
                 for g in card['acceptance'] for i, t in g['items']] == view['acceptance']
            and case['obsolete'] not in encode(card).decode(), 'recovery_loss')
    plain = '\n'.join(['Superseded revision 1: ' + case['obsolete'], 'Current revision 2: ' + case['goal'],
                       *case['criteria'], 'Edit only ' + ', '.join(case['editable']) + '. Do not edit tests.',
                       'Previous public failure is stale. Verify the repair against the current requirements.\n'])
    return {'plain': plain, 'resume': encode(card).decode()}


def protocol(suite=data):
    return dict(schema=2, arms=list(ARMS), cases=list(suite.CASES),
                harness={Path(p).name: digest(Path(p).read_bytes()) for p in
                         (__file__, suite.__file__, blind.__file__, m.__file__)})


def _previous(root, approved):
    """Only reviewed, sealed first-stage work may be executed in a checkpoint fixture."""
    raw = (root / 'manifest.json').read_bytes()
    require(digest(raw) == approved, 'unapproved_manifest')
    packet = json.loads(raw)
    frozen = load_protocol(root, suite=long_cases)
    require(packet['protocol'] == digest(encode(frozen)), 'protocol_mismatch')
    start = {}
    for arm in ARMS:
        events = packet['events']['sync-' + arm]
        validate(long_cases.CASES['sync'], events, binding=_binding(frozen, 'sync', arm))
        start[arm] = events[-1]['source']
    return dict(previous_manifest=approved, start=start)


def prepare(root, suite=data, *, previous=None, approved=None):
    if suite is long_cases.CHECKPOINT:
        require(previous is not None and approved, 'review_previous_manifest')
        extra = _previous(previous, approved)
    else:
        require(previous is None and approved is None, 'unexpected_previous_manifest')
        extra = {}
    root.mkdir(mode=0o700)
    frozen = dict(protocol(suite), notes={}, **extra)
    for key, case in suite.CASES.items():
        if extra:
            # Each arm receives its own prior implementation, never the other arm's solution.
            frozen['notes'][key] = {}
            for arm, source in extra['start'].items():
                files = {**case['files'], **candidate(case, source)}
                frozen['notes'][key][arm] = notes(dict(case, files=files))[arm]
        else:
            frozen['notes'][key] = notes(case)
    write_files(root, {'protocol.json': encode(frozen)})
    return digest(encode(frozen))


def load_protocol(root, raw=None, suite=data):
    frozen = json.loads(raw if raw is not None else (root / 'protocol.json').read_bytes())
    expected = dict(protocol(suite), notes=frozen['notes'])
    if suite is long_cases.CHECKPOINT:
        expected.update(start=frozen['start'], previous_manifest=frozen['previous_manifest'])
        for arm in ARMS:
            candidate(suite.CASES['checkpoint'], frozen['start'][arm])
    require(frozen == expected, 'protocol_changed')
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


def open_log(path, *, create=False):
    flags = os.O_RDWR | os.O_APPEND | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_NOFOLLOW', 0)
    flags |= getattr(os, 'O_BINARY', 0)
    if create:
        flags |= os.O_CREAT
    try:
        # The pre-check also fails closed on platforms lacking O_NOFOLLOW.
        require(not path.parent.is_symlink() and not path.is_symlink(), 'unsafe_log')
        fd = os.open(path, flags, 0o600)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            os.close(fd)
            require(False, 'unsafe_log')
        stream = os.fdopen(fd, 'r+b')
        stream.seek(0)
        return stream
    except OSError:
        require(False, 'unsafe_log')


def parse_events(raw):
    try:
        return [json.loads(line) for line in raw.splitlines()]
    except (ValueError, UnicodeDecodeError):
        require(False, 'invalid_event')


def _binding(frozen, name, arm):
    return dict(protocol=digest(encode(frozen)), case=name, arm=arm)


def validate(case, events, *, binding, complete=True):
    require(isinstance(events, list) and bool(events), 'missing_attempt')
    previous = 0
    for index, event in enumerate(events):
        require(isinstance(event, dict) and set(event) == {'start', 'end', 'source', 'binding'}, 'invalid_event')
        require(event['binding'] == binding, 'event_binding_changed')
        require(type(event['start']) is int and type(event['end']) is int
                and previous <= event['start'] <= event['end'], 'invalid_clock')
        require(index or event['source'] is None, 'invalid_event')
        previous = event['end']
        if event['source'] is not None:
            candidate(case, event['source'])
    require(not complete or events[-1]['source'] is not None, 'missing_attempt')


def interact(root, name, arm, source=None, suite=data):
    start = time.monotonic_ns()
    case = suite.CASES[name]
    frozen = load_protocol(root, suite=suite)
    note = frozen['notes'][name][arm]
    binding = _binding(frozen, name, arm)
    path = root / f'{name}-{arm}.jsonl'
    with open_log(path, create=source is None) as stream:
        events = parse_events(stream.read())
        if events:
            validate(case, events, binding=binding, complete=False)
        require(source is None or events, 'read_first')
        if source is None:
            files = {key: value.decode() for key, value in case['files'].items()}
            files.update(frozen.get('start', {}).get(arm, {}))
            result = dict(handoff=note, files=files)
        else:
            candidate(case, source)
            result = dict(public_exit=run_check(case, source, 'public').returncode)
        event = dict(start=start, end=time.monotonic_ns(), source=source, binding=binding)
        validate(case, events + [event], binding=binding, complete=False)
        stream.write(encode(event))
    return result


def capture(root, approved, suite=data):
    raw_protocol = (root / 'protocol.json').read_bytes()
    require(digest(raw_protocol) == approved, 'unapproved_protocol')
    frozen = load_protocol(root, raw_protocol, suite)
    events = {}
    for name, case in suite.CASES.items():
        for arm in ARMS:
            key = f'{name}-{arm}'
            with open_log(root / (key + '.jsonl')) as stream:
                events[key] = parse_events(stream.read())
            validate(case, events[key], binding=_binding(frozen, name, arm))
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


def score(root, approved, suite=data):
    raw = (root / 'manifest.json').read_bytes()
    require(digest(raw) == approved, 'unapproved_manifest')
    packet = json.loads(raw)
    frozen = load_protocol(root, suite=suite)
    require(packet['protocol'] == digest(encode(frozen)), 'protocol_mismatch')
    rows = []
    for name, case in suite.CASES.items():
        for arm in ARMS:
            events = packet['events'][f'{name}-{arm}']
            validate(case, events, binding=_binding(frozen, name, arm))
            attempts = [e['source'] for e in events if e['source'] is not None]
            first = grade(case, attempts[0])
            final = first if len(attempts) == 1 else grade(case, attempts[-1])
            rows.append(dict(case=name, arm=arm, first=first, final=final, rework=len(attempts)-1,
                             operations=len(events), context_bytes=len(frozen['notes'][name][arm].encode()),
                             elapsed_ms=(events[-1]['end']-events[0]['start']) // 1_000_000))
    return dict(manifest=approved, protocol=packet['protocol'], cases=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    suites = {'standard': data, 'sync': long_cases, 'checkpoint': long_cases.CHECKPOINT}
    parser.add_argument('--suite', choices=suites, default='standard')
    commands = parser.add_subparsers(dest='action', required=True)
    for action in ('prepare', 'read', 'submit', 'capture', 'score'):
        sub = commands.add_parser(action)
        sub.add_argument('root', type=Path)
        if action == 'prepare':
            sub.add_argument('--previous', type=Path)
            sub.add_argument('--approved-previous', help='Run reviewed submissions from this exact prior manifest')
        if action in ('read', 'submit'):
            sub.add_argument('case')
            sub.add_argument('arm', choices=ARMS)
        if action == 'submit':
            sub.add_argument('--run-public', action='store_true', required=True,
                             help='Run your own reviewed JSON stdin submission in a temporary fixture')
        if action == 'capture':
            sub.add_argument('--approved-protocol', required=True, help='Review the prepared protocol before capture')
        if action == 'score':
            sub.add_argument('--approved-manifest', required=True, help='Review the entire manifest before execution')
    args = parser.parse_args()
    suite = suites[args.suite]
    if args.action == 'prepare':
        result = dict(protocol=prepare(args.root, suite, previous=args.previous, approved=args.approved_previous))
    elif args.action == 'capture':
        result = dict(manifest=capture(args.root, args.approved_protocol, suite))
    elif args.action == 'score':
        result = score(args.root, args.approved_manifest, suite)
    else:
        if args.case not in suite.CASES:
            parser.error('unknown case for selected suite')
        source = json.load(sys.stdin) if args.action == 'submit' else None
        require(args.action == 'read' or source is not None, 'missing_submission')
        result = interact(args.root, args.case, args.arm, source, suite)
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
