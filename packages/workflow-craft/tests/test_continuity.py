"""Regression for repeated explicit resume after an obsolete handoff."""
from test_tasks import TaskFixture
from test_workflow import wc


class ContinuityTests(TaskFixture):
    def read(self, *args):
        return wc.run(wc.parser().parse_args(['--project', str(self.root), 'resume', *args]))

    def test_stale_handoff_cannot_be_hidden_by_conditional_resume(self):
        cfg = self.root / '.workflow/config.toml'
        cfg.write_text(cfg.read_text().replace(self.base, 'main'))
        self.git('commit', '-qam', 'set integration branch')
        self.git('checkout', '-qb', 'feature')
        self.prepare()
        self.verify()
        self.draft()
        self.commit_task()
        old_card = self.read('--card', '--if-changed')['card_sha256']
        old_cursor = self.read('--card', '--adaptive')['resume_cursor']
        old_context = self.read('--card', '--delta')['context_sha256']
        self.assertIsNotNone(old_card)
        self.assertIsNotNone(old_cursor)
        self.verify()
        self.commit_task()
        first = self.read('--card', '--if-changed', old_card)
        self.assertEqual(first['last_handoff']['freshness'], 'stale')
        self.assertIn('evidence_changed', first['last_handoff']['stale_reasons'])
        self.assertIn('review_stale_handoff_before_reuse', first['next_actions'])
        self.assertIsNone(first['card_sha256'])
        auto = self.read('--card', '--adaptive', old_cursor)
        self.assertIsNone(auto['resume_cursor'])
        self.assertEqual(auto['last_handoff']['freshness'], 'stale')
        self.assertIn('items', auto['acceptance'][0])
        delta = self.read('--card', '--delta', old_context)
        self.assertIn('items', delta['acceptance'][0])
        self.assertEqual(delta['last_handoff']['freshness'], 'stale')
