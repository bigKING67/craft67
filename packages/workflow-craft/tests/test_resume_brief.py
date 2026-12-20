"""Recovery projections must preserve blockers and never imply authorization."""
import json
import os
import subprocess
import sys
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import card, context, policy, tasks, workspace


class ResumeBriefTests(TaskFixture):
    def test_delta_only_shortens_verified_items_in_known_context(self):
        flags = ('resume', '--card', '--delta')
        self.cli('resume', '--delta', expected=2)
        self.cli(*flags, 'bad', expected=2)
        self.assertEqual(self.cli(*flags), self.cli('resume', '--card'))
        text = 'Check all supported input formats. ' * 10
        self.contract_file('contract.json', acceptance=[dict(text=text, checks=['unit']), 'Manual review'])
        self.prepare()
        first = self.cli(*flags)
        key = first.pop('context_sha256')
        self.assertEqual(first, self.cli('resume', '--card'))
        self.assertEqual(self.cli(*flags, key)['acceptance'], first['acceptance'])
        self.verify()
        before = self.git('status', '--porcelain', '-uall')
        full = self.cli(*flags)
        delta = self.cli(*flags, key)
        self.assertEqual(before, self.git('status', '--porcelain', '-uall'))
        self.assertEqual(delta['acceptance'][0], dict(status='verified', checks=['unit'], known_ids=['AC-1']))
        self.assertEqual(delta['acceptance'][1]['items'], [['AC-2', 'Manual review']])
        self.assertLess(len(json.dumps(delta)), len(json.dumps(full)))
        delta['acceptance'][0] = full['acceptance'][0]
        self.assertEqual(delta, full)
        self.assertEqual(self.cli(*flags, '1' * 64), full)
        self.assertNotIn('known_ids', self.cli('--session', 'peer', *flags, key, '--task', 'pr:3')['acceptance'][0])
        (self.root / 'a.txt').write_text('new code')
        stale = self.cli(*flags, key)
        self.assertEqual(stale['acceptance'][0]['items'], full['acceptance'][0]['items'])
        self.assertEqual(stale['checks']['unit']['status'], 'stale')

    def test_delta_restores_text_on_reversal_and_source_drift(self):
        flags = ('resume', '--card', '--delta')
        self.prepare()
        first = self.cli(*flags)
        for goal in ('New goal', self.contract['goal']):
            self.contract_file('contract.json', goal=goal)
            self.prepare(update_contract=True)
        self.verify()
        current = self.cli(*flags, first['context_sha256'])
        self.assertEqual(current['revision'], 3)
        self.assertNotEqual(current['context_sha256'], first['context_sha256'])
        self.assertEqual(current['acceptance'][0]['items'], first['acceptance'][0]['items'])
        (self.root / 'contract.json').write_text('unreviewed')
        self.verify()
        stale = self.cli(*flags, current['context_sha256'])
        self.assertTrue(stale['stale_sources'])
        self.assertEqual(stale['acceptance'], current['acceptance'])

    def test_unicode_resume_preserves_single_line_and_legacy_pipes(self):
        self.contract_file('contract.json', goal='检查路径 🚀\u2028保留\u0085原文\u2029')
        self.prepare()
        for flag in ('--compact', '--brief', '--focus', '--card'):
            cmd = [sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(self.root), 'resume', flag]
            legacy = subprocess.check_output(cmd, env=dict(os.environ, PYTHONIOENCODING='cp1252'))
            native = subprocess.check_output(cmd, env=dict(os.environ, PYTHONIOENCODING='utf-8'))
            self.assertTrue(legacy.isascii())
            self.assertIn('检查路径 🚀', native.decode('utf-8'))
            self.assertEqual(json.loads(legacy), json.loads(native))
            self.assertEqual(len(native.decode('utf-8').splitlines()), 1)
            self.assertLess(len(native), len(legacy))

    def test_focus_retains_blockers_and_quarantines_obsolete_directions(self):
        self.prepare()
        self.verify()
        self.cli('handoff', '--draft', '--done', 'Tested', '--next', 'Obsolete directions',
                 '--guardrail', 'Keep existing behavior')
        self.commit_task()
        clean = self.cli('resume', '--focus')
        self.assertFalse(clean['code']['dirty'])
        self.assertNotIn('branch_outside_scope', clean)
        self.assertIn('Obsolete directions', clean['last_handoff']['next_steps'])
        self.assertLess(len(json.dumps(clean)), len(json.dumps(self.cli('resume', '--brief'))))
        (self.root / 'contract.json').write_text('changed')
        (self.root / 'unrelated.py').write_text('changed')
        short = self.cli('resume', '--brief')
        focused = self.cli('resume', '--focus')
        self.assertNotIn('Obsolete directions', json.dumps(focused))
        self.assertIn('Obsolete directions', short['last_handoff']['next_steps'])
        self.assertTrue(focused['last_handoff']['instructions_omitted'])
        self.assertEqual(focused['last_handoff']['freshness'], 'stale')
        self.assertTrue(focused['stale_sources'])
        self.assertIn('unrelated.py', focused['code']['outside_scope'])
        self.assertFalse(focused['merge_authorized'])
        for key in ('bounds', 'next_actions', 'next_actions_note', 'stale_sources', 'goal', 'checks',
                    'acceptance', 'revision', 'detail'):
            self.assertEqual(focused[key], short[key])
        for key in ('guardrails_added', 'stale_reasons'):
            self.assertEqual(focused['last_handoff'][key], short['last_handoff'][key])

    def test_card_preserves_active_risks_and_manual_criteria(self):
        self.assertEqual(self.cli('resume', '--card'), self.cli('resume', '--focus'))
        review = 'Review manually ' + '保留原文' * 12
        self.contract_file('contract.json', acceptance=[*self.contract['acceptance'], review],
                           non_goals=['do not deploy'])
        self.prepare()
        self.verify()
        self.cli('handoff', '--draft', '--done', 'Tested', '--next', 'obsolete action',
                 '--guardrail', 'retain safety checks')
        other = '.workflow/tasks/pr-8/evidence/20260831080000123456-' + 'f' * 32 + '.json'
        self.assertEqual(card._code(dict(task_metadata_changes=[other]), 'pr:3')['task_metadata_changes'], [other])
        (self.root / 'contract.json').write_text('changed')
        (self.root / 'outside.py').write_text('changed')
        self.git('add', 'outside.py')
        view = self.cli('resume', '--focus')
        short = self.cli('resume', '--card')
        for key in ('goal', 'detail', 'checks', 'revision', 'proof_warnings', 'stale_sources',
                    'last_handoff', 'merge_authorized', 'execution'):
            self.assertEqual(short[key], view[key])
        self.assertFalse(short['merge_authorized'])
        self.assertNotIn('obsolete action', json.dumps(short))
        self.assertEqual(short['bounds']['non_goals'], ['do not deploy'])
        self.assertEqual(short['code']['changed_evidence_files'], 1)
        self.assertEqual(short['code']['staged_outside_scope'], ['outside.py'])
        self.assertIn('review AC-2', short['next_actions'])
        self.assertEqual(json.dumps(short, ensure_ascii=False).count(review), 1)
        restored = [dict(id=i, text=t, status=g['status'], checks=g['checks'])
                    for g in short['acceptance'] for i, t in g['items']]
        self.assertEqual(restored, view['acceptance'])

    def test_card_never_collapses_irregular_paths_or_negative_flags(self):
        prefix = '.team-workflow/tasks/pr-3/evidence/'
        name = '20260608132208999999-' + 'e' * 32 + '.json'
        others = [prefix + 'nested/' + name, prefix + 'notes.json', prefix.replace('pr-3', 'pr-31') + name,
                  prefix.replace('pr-3', 'pr-4') + name]
        state = dict(task_metadata_changes=[prefix + name, *others], base_is_ancestor=False,
                     fingerprint_complete=False, dirty=True, outside_scope=['other.txt'])
        result = card._code(state, 'pr:3')
        self.assertEqual(result, dict(state, changed_evidence_files=1, task_metadata_changes=others))
        self.assertEqual(len(state['task_metadata_changes']), 5)

    def test_existing_file_cannot_be_reclassified_as_proof(self):
        self.contract_file('contract.json', scope=['feature.py'])
        self.git('checkout', '-qb', 'feature/attachments')
        self.prepare()
        (self.root / 'a.txt').write_text('outside change\n')
        self.git('commit', '-qm', 'edit baseline file', '--', 'a.txt')
        self.verify()
        for flags in (('--proof', './a.txt'), ('--review-notes', 'a.txt')):
            draft = self.cli('handoff', '--draft', '--done', 'Checked feature', '--next', 'Review scope', *flags)
            self.commit_task()
            self.assertEqual(self.cli('resume', '--brief')['branch_outside_scope'], ['a.txt'])
            self.assertIn('branch_scope_review_required', draft['unknowns'])
            gate = self.cli('check', '--gate', '--allow-protected', expected=1)
            self.assertIn('branch changes outside task scope: a.txt', gate['problems'])

    def test_joint_protected_scope_requires_covered_and_verified_owner(self):
        path = self.root / '.workflow/config.toml'
        path.write_text(path.read_text().replace(self.base, 'main').replace(
            'require_fresh_base = true', 'require_fresh_base = true\nprotected_paths = ["b.txt"]'))
        self.git('add', '.workflow/config.toml')
        self.contract_file('peer.json', scope=['b.txt'])
        self.git('checkout', '-qb', 'joint')
        self.prepare()
        config, sha = self.configuration()
        context.prepare(self.root, config, sha, 'pr:4', 'peer.json', offline=True, session='peer')
        (self.root / 'b.txt').write_text('protected edit\n')
        self.git('add', 'b.txt')
        self.git('commit', '-qm', 'protected work')
        self.verify()
        self.assertIn('protected_peer_scope_review_required', self.draft()['unknowns'])
        self.commit_task()
        view = self.cli('resume', '--brief')
        self.assertNotIn('revert_protected_paths_outside_scope', view['next_actions'])
        self.assertIn('review_protected_changes_with_other_tasks', view['next_actions'])
        self.assertFalse(self.cli('check', '--gate', '--allow-protected', expected=1)['gate']['passed'])
        self.verify(session='peer')
        self.cli('--session', 'peer', 'handoff', '--draft', '--done', 'Checked protected work', '--next', 'Review')
        self.commit_task()
        self.assertFalse(self.cli('check', '--gate', expected=1)['gate']['passed'])
        single = self.cli('check', '--gate', '--task', 'pr:3', '--allow-protected', expected=1)
        self.assertIn('protected changes outside selected task scopes: b.txt', single['problems'])
        combined = self.cli('check', '--gate', '--allow-protected')
        self.assertTrue(combined['gate']['passed'])
        self.assertEqual(combined['gate']['evaluated_tasks'], ['pr:3', 'pr:4'])

    def test_committed_scope_survives_clean_checkout_and_handoff(self):
        self.prepare()
        self.git('checkout', '-qb', 'feature/unrelated')
        (self.root / 'unowned.py').write_text('print(1)\n')
        self.git('add', 'unowned.py')
        self.git('commit', '-qm', 'committed unrelated change')
        self.prepare(rebind=True)
        self.verify()
        draft = self.cli('handoff', '--draft', '--done', 'Validated feature', '--next', 'Review scope',
                         '--guardrail', 'Preserve the public CLI')
        self.commit_task()
        self.assertIn('branch_scope_review_required', draft['unknowns'])
        self.assertNotIn('unowned.py', (self.root / draft['handoff']).read_text())
        for flag in ('--brief', '--compact'):
            view = self.cli('resume', '--task', 'pr:3', flag)
            self.assertFalse(view['code']['dirty'])
            self.assertEqual(view['code']['outside_scope'], [])
            self.assertEqual(view['branch_outside_scope'], ['unowned.py'])
            self.assertIn('review_branch_changes_outside_task_scope', view['next_actions'])
            self.assertEqual(view['bounds']['scope'], ['a.txt'])
            self.assertEqual(view['bounds']['non_goals'], ['deployment'])
            self.assertEqual(view['bounds']['sources'], ['contract.json'])
            self.assertEqual(view['last_handoff'].get('guardrails_added'), ['Preserve the public CLI'])
        self.assertEqual(self.cli('resume', '--task', 'pr:3', '--focus')['branch_outside_scope'], ['unowned.py'])
        self.assertIn('branch changes outside task scope: unowned.py',
                      self.cli('check', '--gate', '--task', 'pr:3', expected=1)['problems'])

    def test_bound_proof_and_locked_paths_are_not_unrelated_edits(self):
        self.contract_file('contract.json', locked_paths=['a.txt'], scope=['feature.py'])
        self.prepare()
        (self.root / 'notes.md').write_text('Review complete\n')
        self.git('add', 'notes.md')
        self.git('commit', '-qm', 'review artifact')
        self.verify()
        draft = self.cli('handoff', '--draft', '--done', 'Validated feature', '--next', 'Confirm review',
                         '--proof', 'notes.md')
        self.assertNotIn('branch_scope_review_required', draft['unknowns'])
        view = self.cli('resume', '--brief')
        self.assertEqual(view['branch_outside_scope'], [])
        self.assertEqual(view['bounds']['locked_paths'], ['a.txt'])
        self.assertNotIn('review_branch_changes_outside_task_scope', view['next_actions'])
        replacement = self.draft()
        self.assertIn('branch_scope_review_required', replacement['unknowns'])
        self.assertEqual(self.cli('resume', '--brief')['branch_outside_scope'], ['notes.md'])

    def cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(self.root), *args],
                                capture_output=True, timeout=60)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def compare(self, *args):
        full = self.cli(*args, '--compact')
        short = self.cli(*args, '--brief')
        for name in ('next_actions', 'next_actions_note', 'blocked_by', 'stale_sources', 'stale_locked',
                     'stale_proofs', 'scope_overlaps', 'protected_changes', 'acceptance', 'goal'):
            self.assertEqual(short[name], full[name], name)
        for name, check in full['checks'].items():
            self.assertEqual(short['checks'][name]['status'], check['status'])
            self.assertEqual(short['checks'][name].get('reason'), check.get('reason'))
        self.assertFalse(short['merge_authorized'])
        self.assertNotIn('commits_since_handoff', short)
        self.assertNotIn('handed_off_by', short)
        return short

    def test_one_scan_for_binding_or_branch_and_no_clock_cache(self):
        self.prepare()
        self.verify()
        self.commit_task()
        config, sha = self.configuration()
        runtime = policy.runtime_identity()
        for binding in (context.binding(self.root), None):
            with patch.object(tasks, 'inspect', wraps=workspace.inspect) as inspect:
                view = tasks.resume(self.root, config, sha, runtime, binding)
                self.assertEqual(view['checks']['unit']['status'], 'passed')
                self.assertEqual(inspect.call_count, 1)
        (self.root / 'a.txt').write_text('changed\n')
        self.assertEqual(self.resume()['checks']['unit']['status'], 'stale')

    def test_rename_into_scope_reports_both_staged_and_worktree_source(self):
        (self.root / 'other.txt').write_text('owned by another session\n')
        self.git('add', 'other.txt')
        self.git('commit', '-qm', 'other file')
        self.contract_file('rename.json', scope=['new.txt'])
        config, sha = self.configuration()
        context.prepare(self.root, config, sha, 'pr:3', 'rename.json', offline=True)
        self.git('mv', 'other.txt', 'new.txt')
        view = self.compare('resume')
        self.assertEqual(view['code']['outside_scope'], ['other.txt'])
        self.assertEqual(view['code']['staged_outside_scope'], ['other.txt'])
        self.assertIn('review_staged_files_outside_scope_before_commit', view['next_actions'])

    def test_previous_handoff_detects_replaced_evidence_and_changed_code(self):
        cfg = self.root / '.workflow/config.toml'
        cfg.write_text(cfg.read_text().replace(self.base, 'main'))
        self.git('commit', '-qam', 'set integration branch')
        self.git('checkout', '-qb', 'feature')
        self.prepare()
        self.verify()
        self.draft()
        self.commit_task()
        view = self.compare('resume')
        self.assertEqual(view['last_handoff']['freshness'], 'current')
        self.assertEqual(view['last_handoff']['stale_reasons'], [])
        self.cli('check', '--gate')
        self.verify()
        self.commit_task()
        updated = self.compare('resume')
        self.assertEqual(updated['last_handoff']['freshness'], 'stale')
        self.assertIn('evidence_changed', updated['last_handoff']['stale_reasons'])
        self.assertIn('review_stale_handoff_before_reuse', updated['next_actions'])
        stale = self.cli('check', '--gate', '--allow-protected', expected=1)
        self.assertIn('evidence_changed', str(stale['tasks'][0]['problems']))
        self.draft()
        self.commit_task()
        self.cli('check', '--gate')
        self.assertEqual(self.resume()['last_handoff']['freshness'], 'current')
        (self.root / 'a.txt').write_text('update\n')
        dirty = self.compare('resume')
        self.assertIn('code_or_base_changed', dirty['last_handoff']['stale_reasons'])
        self.assertEqual(dirty['checks']['unit']['status'], 'stale')
        self.assertIn('verify: unit', dirty['next_actions'])

    def test_scope_of_cross_task_rename_preserves_both_owners(self):
        self.prepare()
        note = '.workflow/tasks/pr-3/note.md'
        (self.root / note).write_text('shared proof')
        self.prepare('pr:4', rebind=True)
        self.commit_task()
        target = '.workflow/tasks/pr-4/note.md'
        self.git('mv', note, target)
        view = self.compare('resume')
        self.assertEqual(set(view['code']['task_metadata_changes']), {note, target})
        self.assertIn('review_other_task_metadata_before_commit', view['next_actions'])
        self.assertTrue(any(action.startswith('commit_task_metadata:') for action in view['next_actions']))

    def test_cleanliness_and_repository_drift_do_not_invalidate_matching_code_evidence(self):
        self.prepare()
        (self.root / 'a.txt').write_text('same bytes before and after commit')
        self.verify()
        self.draft()
        self.git('commit', '-qam', 'commit implementation')
        view = self.compare('resume')
        self.assertEqual(view['checks']['unit']['status'], 'passed')
        self.assertIn('workspace_cleanliness_changed', view['last_handoff']['stale_reasons'])
        self.draft()
        self.git('remote', 'set-url', 'origin', 'https://gitea.example.invalid/team/different.git')
        other = self.compare('resume')
        self.assertIn('repository_mismatch', other['last_handoff']['stale_reasons'])
        self.assertEqual(other['last_handoff']['freshness'], 'stale')

    def test_changed_proof_and_other_task_metadata_remain_actionable(self):
        self.prepare()
        note = self.root / '.workflow/tasks/pr-3/note.md'
        note.write_text('reviewed')
        self.verify()
        self.cli('handoff', '--draft', '--done', 'verified code', '--next', 'review changes',
                 '--proof', '.workflow/tasks/pr-3/note.md')
        self.commit_task()
        note.write_text('amended')
        self.commit_task()
        self.assertIn('proof_changed', self.compare('resume')['last_handoff']['stale_reasons'])
        self.prepare('pr:4', rebind=True)
        self.commit_task()
        note.write_text('other task in progress')
        view = self.compare('resume')
        self.assertIn('review_other_task_metadata_before_commit', view['next_actions'])
        self.assertFalse(any(action.startswith('commit_task_metadata') for action in view['next_actions']))

    def test_planning_hint_can_be_executed_and_cannot_steal_a_session(self):
        self.contract_file('waiting.json', dependencies=['pr:99'])
        self.cli('--session', 'current', 'task', 'create', '--task', 'pr:3', '--offline', '--contract', 'waiting.json')
        self.cli('--session', 'other', 'task', 'create', '--task', 'pr:4', '--offline', '--contract', 'contract.json')
        view = self.compare('--session', 'current', 'resume')
        self.assertEqual(view['blocked_by'], [dict(task='pr:99', status='missing')])
        hint = view['next_actions'][0]
        self.assertEqual(hint, 'task start --session current --task pr:3')
        self.cli('--session', 'other', *hint.split(), expected=2)
        self.assertEqual(self.cli(*hint.split())['execution_state'], 'in_progress')
        preview = self.compare('--session', 'current', 'resume', '--task', 'pr:4')
        self.assertIn('<new-session-id>', preview['next_actions'][0])
        self.assertEqual(self.cli('--session', 'current', 'resume', '--brief')['task'], 'pr:3')
