"""A conditional read is useful only while the caller still holds the exact card."""
import json
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import wc
from twc_lib import card, handoff, records, tasks, workspace
from twc_lib.models import WorkflowError


class CardSnapshotTests(TaskFixture):
    def read(self, *args, session=None):
        argv = ['--project', str(self.root)]
        if session:
            argv.extend(['--session', session])
        return wc.run(wc.parser().parse_args(argv + ['resume', *args]))

    def watch(self, *key, **kwargs):
        return self.read('--card', '--if-changed', *key, **kwargs)

    def test_unchanged_is_read_only_and_never_a_pass(self):
        self.assertEqual(self.watch(), self.read('--card'))
        with self.assertRaisesRegex(WorkflowError, 'requires --card'):
            self.read('--if-changed')
        with self.assertRaisesRegex(WorkflowError, 'card_sha256'):
            self.watch('bad')
        self.contract_file('contract.json', risk='critical', complexity='L2',
                           acceptance=['Manually confirm the limits', *self.contract['acceptance']])
        self.prepare()
        before = self.git('status', '--porcelain', '-uall')
        first = self.watch()
        key = first.pop('card_sha256')
        self.assertRegex(key, '^[a-f0-9]{64}$')
        self.assertEqual(first, self.read('--card'))
        self.assertIn('review AC-1', first['next_actions'])
        with patch.object(tasks, 'inspect', wraps=workspace.inspect) as scan:
            notice = self.watch(key)
            scan.assert_called_once()
        self.assertEqual(notice, dict(status='card_unchanged', task='pr:3', revision=1, card_sha256=key,
                                      merge_authorized=False, reload='resume --card --task pr:3'))
        self.assertEqual(self.git('status', '--porcelain', '-uall'), before)
        self.assertLess(len(json.dumps(notice)), len(json.dumps(first)))
        for flags in [(), ('--brief',), ('--compact',), ('--focus',), ('--card',), ('--card', '--delta')]:
            bounds = self.read(*flags)['bounds']
            self.assertEqual((bounds['complexity'], bounds['risk']), ('L2', 'critical'))
        delta = self.read('--card', '--delta')['context_sha256']
        self.assertEqual(self.watch(delta)['card_sha256'], key)
        peer = self.watch(key, '--task', 'pr:3', session='other')
        self.assertNotEqual(peer['card_sha256'], key)
        self.assertEqual(peer['acceptance'], first['acceptance'])

    def test_hidden_edits_and_new_observations_restore_the_card(self):
        self.prepare()
        path = self.root / 'a.txt'
        path.write_text('first')
        first = self.watch()
        path.write_text('other')
        second = self.watch(first['card_sha256'])
        self.assertEqual(first['code'], second['code'])
        self.assertNotEqual(first['card_sha256'], second['card_sha256'])
        self.verify()
        new = self.watch(second['card_sha256'])
        self.assertEqual(new['acceptance'][0]['status'], 'verified')
        self.assertFalse(new['merge_authorized'])
        self.git('add', 'a.txt')
        staged = self.watch(new['card_sha256'])
        self.assertEqual(staged['status'], 'ok')
        self.git('commit', '-qm', 'candidate')
        committed = self.watch(staged['card_sha256'])
        self.git('commit', '--allow-empty', '-qm', 'advance only HEAD')
        advanced = self.watch(committed['card_sha256'])
        self.assertEqual(advanced['status'], 'ok')
        self.assertEqual(advanced['checks'], committed['checks'])
        self.assertNotEqual(advanced['card_sha256'], committed['card_sha256'])

    def test_two_different_staged_versions_under_the_same_working_file(self):
        self.prepare()
        self.commit_task()
        path = self.root / 'a.txt'
        snapshots = []
        for staged in ('one', 'two'):
            path.write_text(staged)
            self.git('add', 'a.txt')
            path.write_text('same')
            self.assertIn('MM a.txt', self.git('status', '--porcelain'))
            snapshots.append(self.watch())
        key = snapshots[0].pop('card_sha256')
        current = snapshots[1].pop('card_sha256')
        self.assertEqual(snapshots[0], snapshots[1])
        self.assertNotEqual(key, current)
        self.assertEqual(self.watch(key)['status'], 'ok')
        self.assertEqual(self.watch(current)['status'], 'card_unchanged')

    def test_stale_inputs_cannot_hide_manual_review_or_verified_text(self):
        self.prepare()
        self.verify()
        (self.root / 'review.md').write_text('reviewed')
        self.git('add', 'review.md')
        self.git('commit', '-qm', 'include review')
        config, sha = self.configuration()
        handoff.draft(self.root, config, sha, None, ['Reviewed'], [], ['Follow up'], False, proof_files=['review.md'])
        first = self.watch()
        delta = self.read('--card', '--delta')['context_sha256']
        (self.root / 'review.md').write_text('changed review')
        self.verify()
        current = self.watch(first['card_sha256'])
        self.assertTrue(current['stale_proofs'])
        # Proof drift must independently block reuse even without a handoff warning.
        self.assertTrue(card.drifted({'stale_proofs': current['stale_proofs']}))
        self.assertIsNone(current['card_sha256'])
        self.assertEqual(current['acceptance'][0]['status'], 'verified')
        self.assertEqual(self.read('--card', '--delta', delta)['acceptance'], current['acceptance'])
        (self.root / 'contract.json').write_text('unreviewed')
        self.assertTrue(self.watch(first['card_sha256'])['stale_sources'])

    def test_snapshot_binds_evidence_and_refuses_incomplete_inputs(self):
        code = dict(fingerprint_complete=True, tree_sha256='a' * 64, staged=[], task_metadata_changes=[])
        args = ({'revision': 1}, code, 'policy', 'runtime', {'done': ['A']})
        def token(view=None, rows=()):
            return tasks._card_snapshot(view or {}, *args, rows)
        key = token()
        self.assertNotEqual(token(rows=[('file', {'run_id': '1'})]), key)
        self.assertNotEqual(token({'blocked_by': ['pr:8']}), key)
        args[-1]['done'] = ['B']
        self.assertNotEqual(token(), key)
        for kind in ('stale_sources', 'stale_proofs', 'binding_drift', 'stale_locked'):
            self.assertIsNone(token({kind: ['changed']}))
        code['fingerprint_complete'] = False
        self.assertIsNone(token())
        blocked = dict(status='blocked', reason='task_revision_rollback', merge_authorized=False)
        self.assertEqual(card.render(blocked, if_changed=key), blocked)

    def test_legacy_missing_levels_stay_unknown_invalid_values_are_rejected(self):
        task = tasks.load(self.root, self.prepare()['task_ref'])
        for field in ('risk', 'complexity'):
            task['contract'].pop(field)
            records.validate(task, task['task_ref'], 'TaskRecord')
            self.assertNotIn(field, tasks._bounds(task))
            task['contract'][field] = ['critical']
            with self.assertRaisesRegex(WorkflowError, 'contract.' + field):
                records.validate(task, task['task_ref'], 'TaskRecord')
            task['contract'].pop(field)
