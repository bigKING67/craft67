"""Read-only navigation from current preservation failures to their pinned sources."""
import json
import unittest
from unittest.mock import patch

import test_preservation as fixtures
from test_tasks import TaskFixture
from twc_lib import card, context, policy, regression, tasks


class ResumeTests(TaskFixture):
    configure = fixtures.ComparisonTests.configure

    def test_first_failure_points_to_measured_source_once(self):
        self.configure()
        self.source.write_text('broken\n')
        self.assertEqual(self.verify()['status'], 'incomplete')
        expected = dict(commit=self.base, files=[dict(path='a.txt', historical_lines=[1, 1], current_lines=[1, 1])])
        for flags in ({}, dict(brief=True), dict(focus=True), dict(focus=True, track_card=True)):
            with self.subTest(flags=flags), patch.object(regression, 'capture', wraps=regression.capture) as capture:
                view = tasks.resume(self.root, *self.configuration(), policy.runtime_identity(),
                                    context.binding(self.root), **flags)
                if flags.get('track_card'):
                    view = card.render(dict(view, development_mode=dict(current='team')))
                self.assertEqual(capture.call_count, 1)
                self.assertEqual(view.get('compare_with_history'), expected)
                self.assertNotIn('broken', json.dumps(view['compare_with_history']))
                self.assertEqual(view['checks']['keep']['reason'], 'preservation_changed')

    def test_suppress_after_drift_repair_or_changed_inputs(self):
        self.configure()
        self.source.write_text('broken\n')
        self.verify()
        self.assertIn('compare_with_history', self.resume())
        with patch.object(tasks, 'binding_changed', return_value=True):
            self.assertNotIn('compare_with_history', self.resume())
        with patch.object(tasks, 'stale_sources', return_value=['unavailable']):
            self.assertNotIn('compare_with_history', self.resume())
        self.source.write_text('fixed\n')
        self.assertNotIn('compare_with_history', self.resume())
        self.assertEqual(self.verify()['status'], 'passed')
        self.assertNotIn('compare_with_history', self.resume())


class SourceTests(unittest.TestCase):
    def describe(self, old, current, *, paths=None, scope=('src',), commit='a'*40):
        from twc_lib import source_review
        snapshots = regression.Snapshots(current, old, dict(commit=commit))
        return source_review.describe(snapshots, paths or sorted(old), scope)

    def test_only_changed_declared_files_in_scope_without_source(self):
        old = {s: b'old-private' for s in ('src/a', 'src/unchanged', 'src/helper', 'src-other/b')}
        current = dict.fromkeys(old, b'private-new')
        current['src/unchanged'] = old['src/unchanged']
        result = self.describe(old, current, paths=['src/a', 'src/unchanged', 'src-other/b'])
        self.assertEqual([f['path'] for f in result.hint['files']], ['src/a'])
        self.assertNotIn('private', json.dumps(result.hint))
        self.assertIsNone(self.describe(old, old))
        self.assertIsNone(self.describe(old, current, scope=()))

    def test_inclusive_ranges_cover_separated_edits_and_empty_sides(self):
        def lines(a, b):
            row, = self.describe({'src/a': a}, {'src/a': b}).hint['files']
            return row.get('historical_lines'), row.get('current_lines')
        before = b'1\n2\n3\n4\n5\n6\n7\n8\n9\n'
        after = before.replace(b'4\n', b'A\nB\n').replace(b'6\n', b'C\n')
        self.assertEqual(lines(before, after), ([2, 8], [2, 9]))
        self.assertEqual(lines(before, before+b'10\n'), ([8, 9], [8, 10]))
        self.assertEqual(lines(b'0\n'+before, before), ([1, 3], [1, 2]))
        self.assertEqual(lines(b'', b'first'), (None, [1, 1]))
        self.assertEqual(lines(b'last', b''), ([1, 1], None))
        self.assertEqual(lines(b'last', b'last\n'), ([1, 1], [1, 1]))

    def test_limit_files_and_omit_unsafe_names_and_nontext_ranges(self):
        old = {'src/a': b'\0', 'src/b': b'x' * 131073, 'src/c': b'\xff', 'src/d': b'x',
               'src/\u202e': b'x', 'src/'+'a'*257: b'x'}
        result = self.describe(old, dict.fromkeys(old, b'test'))
        self.assertEqual(result.hint['files'], [dict(path='src/'+key) for key in 'abc'])
        self.assertEqual(result.hint.get('more_files'), 1)

    def test_one_live_head_per_check_and_one_shared_source(self):
        from twc_lib import source_review
        left = self.describe({'src/a': b'a'}, {'src/a': b'b'})
        right = self.describe({'src/a': b'a'}, {'src/a': b'b'}, commit='b'*40)
        state = dict(reason='preservation_changed')
        states = dict(a=state, b=state)
        heads = {'a': {'one': ()}, 'b': {'two': ()}}
        changes = dict(a=left, b=left)
        self.assertEqual(source_review.common(states, heads, changes), left.hint)
        self.assertIsNone(source_review.common(states, heads, dict(a=left, b=right)))
        self.assertIsNone(source_review.common(states, heads, dict(a=left)))
        self.assertIsNone(source_review.common(states, dict(heads, b={'x': (), 'y': ()}), changes))
        self.assertIsNone(source_review.common({'a': dict(reason='command_changed')}, heads, changes))

    def test_disagreement_beyond_visible_paths_suppresses_the_entire_hint(self):
        from twc_lib import source_review

        def changed(names):
            files = {'src/'+key: b'a' for key in names}
            return self.describe(files, dict.fromkeys(files, b'b'))
        states = {k: dict(reason='preservation_changed') for k in 'ab'}
        heads = {k: {'one': ()} for k in 'ab'}
        hints = dict(a=changed('abcd'), b=changed('abce'))
        self.assertIsNone(source_review.common(states, heads, hints))
        hints['b'] = changed('dcba')
        result = source_review.common(states, heads, hints)
        self.assertEqual(result.get('more_files'), 1)
        self.assertEqual([row['path'] for row in result['files']], ['src/a', 'src/b', 'src/c'])

    def test_unresolved_sibling_with_no_actionable_head_prevents_global_guidance(self):
        from twc_lib import source_review
        states = dict(a=dict(reason='preservation_changed'), b=dict(reason='evidence_order_unresolved'))
        changes = dict(a=self.describe({'src/a': b'a'}, {'src/a': b'b'}))
        self.assertIsNone(source_review.common(states, {'a': {'one': ()}}, changes))
