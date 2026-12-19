import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from long_cases import CASES
import long_cases
import eval_efficiency as trial
from eval_efficiency import grade, notes, run_check


class SyncCaseTests(unittest.TestCase):
    def test_controls_and_revision(self):
        case = CASES['sync']
        source = lambda files: {name: files[name].decode() for name in case['editable']}
        self.assertEqual(run_check(case, source(case['files']), 'public').returncode, 17)
        initial = grade(case, source(case['files']))
        self.assertFalse(initial['accepted'])
        self.assertTrue(initial['missed'])
        partial = grade(case, source(case['partial']))
        self.assertEqual(partial, {'public': True, 'accepted': False, 'missed': [8, 10]})
        self.assertEqual(grade(case, source(case['fixed'])), {'public': True, 'accepted': True, 'missed': []})
        handoffs = notes(case)
        self.assertEqual(set(handoffs), {'plain', 'resume'})
        self.assertIn(case['obsolete'], handoffs['plain'])
        self.assertNotIn(case['obsolete'], handoffs['resume'])

    def test_oracle_detects_input_mutation(self):
        case = CASES['sync']
        source = {name: blob.decode() for name, blob in case['fixed'].items()}
        source['merge.py'] = source['merge.py'].replace('result = dict(state)', 'result = state')
        self.assertIn(9, grade(case, source)['missed'])

    def test_omitting_deletes_fails_before_replay_can_repair_state(self):
        case = CASES['sync']
        source = {name: blob.decode() for name, blob in case['fixed'].items()}
        source['sync.py'] = source['sync.py'].replace('apply(result, batch)',
                                                     'apply(result, [e for e in batch if e[2] != "delete"])')
        self.assertEqual(grade(case, source), dict(public=True, accepted=False, missed=[7, 10]))

    def test_checkpoint_reuses_only_reviewed_submissions_from_the_same_arm(self):
        suite = long_cases.CHECKPOINT
        case = CASES['sync']
        with tempfile.TemporaryDirectory() as tmp, patch.object(trial, 'notes', return_value={'plain':'a', 'resume':'b'}):
            first, second = Path(tmp) / 'first', Path(tmp) / 'second'
            protocol = trial.prepare(first, long_cases)
            seeds = {}
            for arm, kind in zip(trial.ARMS, ('partial', 'fixed')):
                trial.interact(first, 'sync', arm, suite=long_cases)
                seeds[arm] = {k: v.decode() for k, v in case[kind].items()}
                trial.interact(first, 'sync', arm, seeds[arm], long_cases)
            approved = trial.capture(first, protocol, long_cases)
            with patch.object(trial, 'notes') as run:
                with self.assertRaisesRegex(RuntimeError, 'unapproved_manifest'):
                    trial.prepare(second, suite, previous=first, approved='0'*64)
                run.assert_not_called()
                self.assertFalse(second.exists())
            second_sha = trial.prepare(second, suite, previous=first, approved=approved)
            for arm in trial.ARMS:
                files = trial.interact(second, 'checkpoint', arm, suite=suite)['files']
                self.assertEqual({k: files[k] for k in case['editable']}, seeds[arm])
                self.assertNotEqual(files['public.py'], case['files']['public.py'].decode())
            frozen = second / 'protocol.json'
            original = frozen.read_bytes()
            switched = json.loads(original)
            switched['start'] = {'plain': seeds['resume'], 'resume': seeds['plain']}
            frozen.write_bytes(trial.encode(switched))
            with self.assertRaisesRegex(RuntimeError, 'event_binding_changed'):
                trial.interact(second, 'checkpoint', 'plain', suite=suite)
            # A first read under a swapped protocol cannot be laundered by restoring the file.
            log = second / 'checkpoint-plain.jsonl'
            log.rename(second / 'original.jsonl')
            trial.interact(second, 'checkpoint', 'plain', suite=suite)
            trial.interact(second, 'checkpoint', 'plain', seeds['resume'], suite)
            frozen.write_bytes(original)
            with self.assertRaisesRegex(RuntimeError, 'event_binding_changed'):
                trial.capture(second, second_sha, suite)

    def test_checkpoint_oracle_requires_reconstructed_state_and_exact_types(self):
        case = long_cases.CHECKPOINT.CASES['checkpoint']
        source = {name: blob.decode() for name, blob in CASES['sync']['fixed'].items()}
        source['sync.py'] += '''
def checkpoint(events, cursor, state):
    return dict(cursor=cursor, prefix=[list(x) for x in events[:cursor]],
                records=[[k, *state[k]] for k in sorted(state)])

def equal(a, b):
    if type(a) != type(b): return False
    if isinstance(a, list): return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    if isinstance(a, dict): return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    return a==b

def restart(events, packet, size, max_pages):
    c = packet.get('cursor') if isinstance(packet, dict) else None
    if type(c) is int and 0 <= c <= len(events):
        state = apply({}, events[:c])
        if equal(packet, checkpoint(events, c, state)):
            return sync(events, c, state, size, max_pages)
    return sync(events, 0, {}, size, max_pages)
'''
        self.assertTrue(grade(case, source)['accepted'])
        partial = dict(source)
        partial['sync.py'] = source['sync.py'].replace('equal(packet, checkpoint(events, c, state))',
                                                       'packet == checkpoint(events, c, state)')
        self.assertEqual(grade(case, partial)['missed'], [13])
        for field in ('prefix', 'records'):
            partial['sync.py'] = source['sync.py'].replace(
                'if equal(packet, checkpoint(events, c, state)):',
                f'''rows = packet.get("{field}")
        if isinstance(rows,list) and rows and isinstance(rows[0],list) and len(rows[0])==4:
            if rows[0][1] == 1: rows[0][1] = 1
        if equal(packet, checkpoint(events, c, state)):''')
            self.assertEqual(grade(case, partial)['missed'], [13])
        partial['sync.py'] = source['sync.py'].replace('equal(packet, checkpoint(events, c, state))',
                                                       'packet.get("prefix") == checkpoint(events, c, state)["prefix"]')
        self.assertIn(14, grade(case, partial)['missed'])

if __name__ == '__main__':
    unittest.main()
