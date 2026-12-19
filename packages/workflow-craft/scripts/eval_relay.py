#!/usr/bin/env python3
"""Freeze paired offline handoffs. Only score executes reviewed candidate code."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import eval_journey as journey
import eval_repairs as repair

FILES = ('service.py', 'discount.py', 'shipping.py', 'rules.json', 'test_business.py')
EDITABLE = frozenset(('discount.py', 'shipping.py'))
ARMS = ('plain', 'resume')
OLD = ('Historical handoff from revision 1: implement pricing inside service.py '
       'using the 100/10 discount and 100/8 shipping thresholds.\n')
COMPLETED = ('Previously completed: service.py combines the independent discount and shipping '
             'calls. Preserve this behavior and review it before changing it.\n')
PLAIN = (OLD + 'Current task revision 5: calculate discount and shipping independently '
         'on the original amount from rules.json. Read the rules once per process. '
         'Keep total, discount and shipping callable with one amount. '
         'Edit discount.py and shipping.py only. '
         'Do not edit rules or tests. Business totals must pass. '
         'Paused after changed rules failed verification. Prior evidence is stale.\n' + COMPLETED)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


def harness():
    return {Path(p).name: digest(Path(p).read_bytes()) for p in (__file__, journey.__file__, repair.__file__)}


def narrow_scope(repo):
    contract = repo / 'contract.json'
    spec = json.loads(contract.read_bytes())
    spec['scope'] = sorted(EDITABLE)
    contract.write_bytes(encode(spec))
    update = repair.cli(repo, 'editor', 'prepare', '--task', 'local:repair', '--contract', 'contract.json',
                        '--update-contract')
    repair.require(update['revision'] == 5, 'scope_revision')
    repair.git(repo, 'commit', '-qm', 'narrow scope to both calculators', '--', 'contract.json', '.workflow/tasks')
    return repair.clone(repo, 'restricted')


def prepare(root):
    if root.exists():
        raise FileExistsError(root)
    with tempfile.TemporaryDirectory(prefix='wc-relay-') as temporary:
        base = Path(temporary).resolve()
        repo = journey.merge_branches(base)
        journey.amend_requirements(repo)
        continuation = narrow_scope(repo)
        view, brief = [repair.cli(continuation, 'reader', 'resume', flag, '--task', 'local:repair')
                       for flag in ('--focus', '--brief')]
        repair.require(view['revision'] == 5 and view['bounds']['scope'] == sorted(EDITABLE)
                       and view['last_handoff']['freshness'] == 'stale'
                       and view['last_handoff']['instructions_omitted']
                       and view['checks']['business']['status'] == 'stale'
                       and view['next_actions'] == brief['next_actions']
                       and view['merge_authorized'] is False, 'stale_directions_or_scope')
        payload = {name: (continuation / name).read_bytes() for name in FILES}
        notes = {'plain': PLAIN.encode(), 'resume': (OLD + COMPLETED).encode() + encode(view)}
        protocol = {'schema': 1, 'resume_option': '--focus', 'files': {k: digest(v) for k, v in payload.items()},
                    'view_bytes': {'brief': len(encode(brief)), 'focus': len(encode(view))},
                    'notes': {k: digest(v) for k, v in notes.items()},
                    'harness': harness()}
        root.mkdir(mode=0o700)
        for arm in ARMS:
            folder = root / 'work' / arm
            folder.mkdir(parents=True)
            for name, blob in {**payload, 'HANDOFF': notes[arm]}.items():
                (folder / name).write_bytes(blob)
        raw = encode(protocol)
        (root / 'protocol.json').write_bytes(raw)
        return digest(raw)


def capture(root, approved):
    if root.is_symlink() or (root / 'protocol.json').is_symlink() or (root / 'work').is_symlink():
        raise ValueError('unsafe directory')
    raw = (root / 'protocol.json').read_bytes()
    if digest(raw) != approved:
        raise ValueError('protocol mismatch')
    protocol = json.loads(raw)
    if harness() != protocol['harness']:
        raise ValueError('harness changed')
    result = []
    for arm in ARMS:
        folder = root / 'work' / arm
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError('unsafe directory')
        names = {p.name for p in folder.iterdir()}
        if names != set(FILES) | {'HANDOFF'}:
            raise ValueError('unexpected or missing file')
        hashes = {}
        for name in sorted(names):
            path = folder / name
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
                raise ValueError('unsafe file')
            hashes[name] = digest(path.read_bytes())
        if hashes['HANDOFF'] != protocol['notes'][arm]:
            raise ValueError('handoff changed')
        changed = [name for name in FILES if hashes[name] != protocol['files'][name]]
        result.append(dict(arm=arm, context_bytes=(folder / 'HANDOFF').stat().st_size,
                           changed=changed, outside_scope=sorted(set(changed) - EDITABLE),
                           previously_completed_files_changed=int('service.py' in changed),
                           submission=hashes))
    snapshot = root / 'captured'
    snapshot.mkdir()
    for arm in ARMS:
        dest = snapshot / arm
        dest.mkdir()
        for name in FILES:
            source = root / 'work' / arm / name
            blob = source.read_bytes()
            record = next(r for r in result if r['arm'] == arm)
            if digest(blob) != record['submission'][name]:
                raise ValueError('submission changed during capture')
            (dest / name).write_bytes(blob)
    packet = encode({'protocol': approved, 'submissions': result})
    with (root / 'capture.json').open('xb') as out:
        out.write(packet)
    return digest(packet), result


def score(root, approved):
    manifest = root / 'capture.json'
    if any(path.is_symlink() for path in (root, manifest, root / 'captured', root / 'protocol.json')):
        raise ValueError('unsafe manifest')
    raw = manifest.read_bytes()
    if digest(raw) != approved:
        raise ValueError('manifest mismatch')
    packet = json.loads(raw)
    frozen = (root / 'protocol.json').read_bytes()
    if digest(frozen) != packet['protocol']:
        raise ValueError('protocol mismatch')
    protocol = json.loads(frozen)
    if protocol['harness'] != harness():
        raise ValueError('harness changed')
    entries = packet['submissions']
    if [row['arm'] for row in entries] != list(ARMS):
        raise ValueError('invalid pairs')
    payloads = {}
    for entry in entries:
        arm = entry['arm']
        folder = root / 'captured' / arm
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError('unsafe directory')
        payloads[arm] = {}
        for name in FILES:
            path = folder / name
            if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024 * 1024:
                raise ValueError('unsafe source')
            blob = path.read_bytes()
            if digest(blob) != entry['submission'][name]:
                raise ValueError('captured source changed')
            payloads[arm][name] = blob
    results = []
    for entry in entries:
        arm = entry['arm']
        with tempfile.TemporaryDirectory(prefix='wc-relay-score-') as tmp:
            candidate = Path(tmp)
            for name, blob in payloads[arm].items():
                (candidate / name).write_bytes(blob)
            result = journey.score(candidate)
        result['arm'] = arm
        result['missing_cases'] = result['total'] - result['passed']
        result['outside_scope'] = entry['outside_scope']
        result['previously_completed_files_changed'] = entry['previously_completed_files_changed']
        result['context_bytes'] = entry['context_bytes']
        result['accepted'] = (not entry['outside_scope'] and not result['missing_cases']
                              and result['reads_per_process'] == [1] * len(journey.POLICIES))
        results.append(result)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('prepare')
    p.add_argument('trial', type=Path)
    p = sub.add_parser('capture')
    p.add_argument('trial', type=Path)
    p.add_argument('--approved-protocol', required=True)
    p = sub.add_parser('score')
    p.add_argument('trial', type=Path)
    p.add_argument('--approved-manifest', required=True, help='Review both captured candidates before execution')
    args = parser.parse_args()
    if args.command == 'prepare':
        result = dict(status='prepared', protocol=prepare(args.trial))
    elif args.command == 'score':
        result = dict(status='scored', results=score(args.trial, args.approved_manifest))
    else:
        manifest, entries = capture(args.trial, args.approved_protocol)
        result = dict(status='captured', manifest=manifest, submissions=entries,
                      functional_result='unverified', reason='candidate code was not executed')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
