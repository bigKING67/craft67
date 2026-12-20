"""One opaque cursor, with full text as the safe default."""
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import wc
from twc_lib import card, tasks, workspace
from twc_lib.models import WorkflowError


class AdaptiveCardTests(TaskFixture):
    def read(self, *args, session=''):
        argv = ['--project', str(self.root)]
        if session:
            argv.extend(['--session', session])
        return wc.run(wc.parser().parse_args(argv + ['resume', *args]))

    def auto(self, *args, **kwargs):
        return self.read('--card', '--adaptive', *args, **kwargs)

    def test_feedback_changes_only_elide_verified_text_and_keep_manual_reviews(self):
        self.contract_file('contract.json', acceptance=[*self.contract['acceptance'], 'Check visual output'])
        self.prepare()
        first = self.auto()
        key = first.pop('resume_cursor')
        self.assertRegex(key, r'^v1\.[a-f0-9]{64}\.[a-f0-9]{64}$')
        self.assertEqual(first, self.read('--card'))
        before = self.git('status', '--porcelain', '-uall')
        with patch.object(tasks, 'inspect', wraps=workspace.inspect) as scan:
            notice = self.auto(key)
            scan.assert_called_once()
        self.assertEqual(notice, dict(status='card_unchanged', task='pr:3', revision=1, resume_cursor=key,
                                     reload='resume --card --task pr:3', merge_authorized=False))
        self.assertEqual(before, self.git('status', '--porcelain', '-uall'))
        self.verify()
        update = self.auto(key)
        self.assertEqual(update['status'], 'ok')
        self.assertNotEqual(update['resume_cursor'], key)
        verified, manual = update['acceptance']
        self.assertEqual(verified['known_ids'], ['AC-1'])
        self.assertNotIn('items', verified)
        self.assertEqual(manual['items'], [['AC-2', 'Check visual output']])
        self.assertIn('review AC-2', update['next_actions'])
        self.assertFalse(update['merge_authorized'])
        self.assertEqual(self.auto(update['resume_cursor'])['status'], 'card_unchanged')
        (self.root / 'a.txt').write_text('changed')
        changed = self.auto(update['resume_cursor'])
        self.assertEqual(changed['checks']['unit']['status'], 'stale')
        self.assertEqual(changed['acceptance'], self.read('--card')['acceptance'])

    def test_invalid_cursor_and_different_context_cannot_drop_text(self):
        with self.assertRaisesRegex(WorkflowError, 'requires --card'):
            self.read('--adaptive')
        for key in ['bad', 'f' * 64, 'v1.' + 'a' * 64 + '.' + 'b' * 65]:
            with self.assertRaisesRegex(WorkflowError, 'resume_cursor'):
                self.auto(key)
        self.assertEqual(self.auto(), self.read('--card'))
        self.prepare()
        self.verify()
        first = self.auto()
        cursor = first['resume_cursor']
        foreign = 'v1.' + '0' * 64 + '.' + cursor.split('.')[-1]
        self.assertEqual(self.auto(foreign), first)
        other = self.auto(cursor, '--task', 'pr:3', session='peer')
        self.assertNotEqual(other['resume_cursor'], cursor)
        self.assertEqual(other['acceptance'], first['acceptance'])
        (self.root / 'contract.json').write_text('unreviewed')
        stale = self.auto(cursor)
        self.assertIsNone(stale['resume_cursor'])
        self.assertTrue(stale['stale_sources'])
        self.assertEqual(stale['acceptance'][0]['items'], first['acceptance'][0]['items'])
        self.assertEqual(stale['acceptance'][0]['status'], 'pending')
        self.assertEqual(stale['acceptance'], self.read('--card')['acceptance'])

    def test_elevated_unknown_and_incomplete_inputs_force_full_card(self):
        self.prepare()
        view = self.resume()
        compact = tasks._focus(tasks._brief(view))
        compact.update(context_sha256='1' * 64, card_sha256='2' * 64,
                       development_mode={'current': 'team'})
        key = card.adaptive(compact, '', self.root)['resume_cursor']
        self.assertIsNotNone(key)
        other = card.adaptive(compact, key, self.root.parent)
        self.assertNotEqual(other['resume_cursor'], key)
        for overrides in [dict(bounds={'scope': ['a.txt'], 'risk': risk})
                          for risk in ('critical', 'elevated', None)] + [
                              dict(card_sha256=None), dict(stale_proofs=['changed']), dict(stale_locked=['changed']),
                              dict(binding_drift={'current_revision': 2})]:
            row = dict(compact, **overrides)
            got = card.adaptive(row, key, self.root)
            self.assertIsNone(got['resume_cursor'])
            self.assertEqual(got['status'], 'ok')
            self.assertIn('items', got['acceptance'][0])
        blocked = dict(status='blocked', reason='task_revision_rollback', merge_authorized=False)
        self.assertEqual(card.adaptive(blocked, key, self.root), blocked)
