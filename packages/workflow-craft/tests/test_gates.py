"""Tests for immutable acceptance pinning (locked_paths), protected_paths, and twc check --gate."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import context, lifecycle, policy


class GateAndLockTests(TaskFixture):
    def cli(self, *args, expected=0):
        proc = subprocess.run(
            [sys.executable, '-B', str(RUNTIME / 'twc.py'), '--project', str(self.root), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, expected, msg=f'stdout={proc.stdout}\nstderr={proc.stderr}')
        return json.loads(proc.stdout)

    def set_protected_paths(self, paths):
        cfg_path = self.root / '.workflow/config.toml'
        text = cfg_path.read_text(encoding='utf-8')
        line = f'protected_paths = {json.dumps(list(paths))}\n'
        text = text.replace('require_fresh_base = true\n', 'require_fresh_base = true\n' + line, 1)
        cfg_path.write_text(text, encoding='utf-8')

    def test_locked_paths_detect_edit_delete_and_injected_directory_file_while_ignoring_gitignored_cache(self):
        acc_dir = self.root / 'tests/acceptance'
        acc_dir.mkdir(parents=True)
        test_file = acc_dir / 'test_login.py'
        test_file.write_text('assert True\n', encoding='utf-8')
        (self.root / '.gitignore').write_text('__pycache__/\n*.pyc\n', encoding='utf-8')
        self.git('add', '.gitignore', 'tests/acceptance/test_login.py')
        self.git('commit', '-qm', 'commit acceptance test before implementation')

        init_res = self.cli(
            'contract', 'init',
            '--output', '.workflow/plans/login.json',
            '--goal', 'Migrate login flow without logging users out',
            '--scope', 'a.txt',
            '--checked-acceptance', 'unit:login stays valid',
            '--locked-path', 'tests/acceptance',
            '--integrator', 'maintainer',
            '--apply',
        )
        self.assertTrue(init_res['applied'])
        self.assertEqual(init_res['contract']['locked_paths'], ['tests/acceptance'])
        self.git('add', '.workflow/plans/login.json')
        self.git('commit', '-qm', 'add contract')

        self.cli('prepare', '--task', 'pr:3', '--contract', '.workflow/plans/login.json', '--offline')
        # Git-ignored bytecode inside locked directory must NOT trigger false-positive drift.
        pycache = acc_dir / '__pycache__'
        pycache.mkdir()
        (pycache / 'test_login.cpython-312.pyc').write_bytes(b'\0compiled')
        resumed = self.resume()
        self.assertEqual(resumed['stale_locked'], [])

        # 1) Direct edit to locked acceptance test is caught by resume, handoff, lifecycle complete, and check --gate.
        test_file.write_text('assert 1 == 1  # weakened\n', encoding='utf-8')
        resumed_after_edit = self.resume()
        self.assertEqual(resumed_after_edit['stale_locked'], ['tests/acceptance/test_login.py'])
        self.assertIn('restore_locked_paths_or_review_contract_update', resumed_after_edit['next_actions'])

        self.verify()
        draft_edited = self.draft()
        self.assertEqual(draft_edited['readiness'], 'not_ready')
        self.assertIn('locked_acceptance_modified', draft_edited['blockers'])

        # 2) Restore test_login.py, but inject an extra non-ignored file (e.g. conftest.py) into locked directory.
        test_file.write_text('assert True\n', encoding='utf-8')
        injected = acc_dir / 'conftest.py'
        injected.write_text('# monkeypatch fixture\n', encoding='utf-8')
        resumed_injected = self.resume()
        self.assertEqual(resumed_injected['stale_locked'], ['tests/acceptance/conftest.py'])

        # 3) Remove injected file: locked directory is clean again.
        injected.unlink()
        self.assertEqual(self.resume()['stale_locked'], [])

        # Lifecycle complete also blocks if locked test is tampered with.
        config, sha = self.configuration()
        lifecycle.transition(self.root, config, sha, 'start', 'pr:3', session='s-lock')
        self.verify(session='s-lock')
        test_file.write_text('# tampered before complete\n', encoding='utf-8')
        blocked = lifecycle.transition(self.root, config, sha, 'complete', session='s-lock')
        self.assertEqual(blocked['status'], 'attention_required')
        self.assertIn('locked_acceptance_modified', blocked['blockers'])

    def test_protected_paths_block_unauthorized_branch_edits_including_renames(self):
        gate_script = self.root / 'scripts/check.sh'
        gate_script.parent.mkdir(parents=True)
        gate_script.write_text('#!/bin/sh\nexit 0\n', encoding='utf-8')
        self.set_protected_paths(['scripts/check.sh', '.workflow/config.toml'])
        self.git('add', 'scripts/check.sh', '.workflow/config.toml')
        self.git('commit', '-qm', 'establish protected gates on main')
        new_base = self.git('rev-parse', 'HEAD')
        cfg_path = self.root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(self.base, new_base), encoding='utf-8')
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'pin base_ref to protected baseline')
        protected_base = self.git('rev-parse', 'HEAD')
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(new_base, protected_base), encoding='utf-8')
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'finalize base_ref')
        final_base = self.git('rev-parse', 'HEAD')
        # Set base_ref to branch name 'main' so config.toml is already clean at main!
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(protected_base, 'main'), encoding='utf-8')
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'use main as base_ref')
        _ = final_base

        self.git('checkout', '-qb', 'feat/auth')
        self.prepare()
        (self.root / 'a.txt').write_text('legitimate feature work\n', encoding='utf-8')
        # Agent tries to rename protected scripts/check.sh out of the way and commit it!
        self.git('mv', 'scripts/check.sh', 'a_backup.sh')
        self.git('add', 'a.txt')
        self.git('commit', '-qm', 'sneaky rename of check.sh')

        resumed = self.resume()
        self.assertIn('scripts/check.sh', resumed['protected_changes'])
        self.assertIn('revert_protected_paths_outside_scope', resumed['next_actions'])

        self.verify()
        draft = self.draft()
        self.assertEqual(draft['readiness'], 'not_ready')
        self.assertIn('protected_path_modified', draft['blockers'])
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'commit handoff')

        gated = self.cli('check', '--gate', expected=1)
        self.assertFalse(gated['gate']['passed'])
        self.assertIn('scripts/check.sh', gated['gate']['protected_changes'])
        self.assertTrue(any('protected paths modified' in p for p in gated['problems']))

    def test_check_gate_enforces_fresh_evidence_scope_handoff_and_passes_clean_delivery(self):
        cfg_path = self.root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(self.base, 'main'), encoding='utf-8')
        self.set_protected_paths(['.workflow/config.toml'])
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'use main base_ref')

        # Misuse without --gate fails closed instead of silently ignoring flags.
        err = self.cli('check', '--require-task', expected=2)
        self.assertIn('require --gate', err['message'])

        self.git('checkout', '-qb', 'feat/clean-delivery')
        # --require-task fails when no task record was touched on the branch.
        no_task = self.cli('check', '--gate', '--require-task', expected=1)
        self.assertTrue(any('--require-task' in p for p in no_task['problems']))

        self.prepare()
        (self.root / 'a.txt').write_text('updated feature\n', encoding='utf-8')
        self.git('add', 'a.txt')
        self.git('commit', '-qm', 'implement feature')
        self.verify()
        draft = self.draft()
        # Local offline PR task has platform_not_current unknown (not a blocker), readiness='unknown'.
        self.assertEqual(draft['blockers'], [])
        self.assertNotEqual(draft['readiness'], 'not_ready')
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'twc: hand off pr-3')

        # Clean branch with fresh evidence, clean handoff, in-scope changes, and untouched protected_paths passes!
        passed = self.cli('check', '--gate', '--require-task', expected=0)
        self.assertEqual(passed['status'], 'ok')
        self.assertTrue(passed['gate']['passed'])
        self.assertEqual(passed['gate']['evaluated_tasks'], ['pr:3'])

        # 1) Committing a post-verify code tweak makes committed evidence & handoff stale -> gate fails!
        (self.root / 'a.txt').write_text('post-verify unverified tweak\n', encoding='utf-8')
        self.git('add', 'a.txt')
        self.git('commit', '-qm', 'tweak after verify')
        stale_gate = self.cli('check', '--gate', expected=1)
        task_problems = stale_gate['tasks'][0]['problems']
        self.assertTrue(any('checks not passed for current code: unit=stale' in p for p in task_problems))
        self.assertTrue(any('handoff is stale' in p for p in task_problems))

        # 2) Re-verifying and re-drafting, but committing an out-of-scope file -> gate fails on scope!
        (self.root / 'unscoped.py').write_text('x = 1\n', encoding='utf-8')
        self.git('add', 'unscoped.py')
        self.git('commit', '-qm', 'out of scope edit')
        self.verify()
        self.draft()
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'refresh handoff with out-of-scope file')
        scope_gate = self.cli('check', '--gate', expected=1)
        self.assertTrue(any('branch changes outside task scope: unscoped.py' in p for p in scope_gate['problems']))

    def test_policy_and_contract_reject_invalid_protected_or_locked_paths(self):
        cfg_path = self.root / '.workflow/config.toml'
        original = cfg_path.read_text(encoding='utf-8')
        for bad in (['../escape'], ['/abs/path'], [''], ['back\\slash']):
            self.set_protected_paths(bad)
            with self.assertRaises(policy.WorkflowError):
                policy.load(self.root)
            cfg_path.write_text(original, encoding='utf-8')

        # Locked path targeting .workflow/tasks or a non-existent file or ignored file is rejected.
        (self.root / '.gitignore').write_text('secret.env\n', encoding='utf-8')
        (self.root / 'secret.env').write_text('KEY=1\n', encoding='utf-8')
        for bad_lock in ('.workflow/tasks', 'does-not-exist.py', 'secret.env', '../outside'):
            bad_contract = dict(self.contract, locked_paths=[bad_lock])
            (self.root / 'bad-contract.json').write_text(json.dumps(bad_contract), encoding='utf-8')
            config, sha = self.configuration()
            with self.assertRaises(policy.WorkflowError):
                context.prepare(self.root, config, sha, 'pr:3', 'bad-contract.json', offline=True)

    def test_failed_verify_emits_redacted_ephemeral_tail_never_persisted_and_triggers_circuit_breaker(self):
        fail_script = (
            'import sys\n'
            'print("AssertionError: expected 200 got 500")\n'
            'print("API_SECRET=super-secret-value-12345")\n'
            'print("Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.secretpayload")\n'
            'print("https://admin:hunter222@db.internal/app")\n'
            'print("env_leak=custom-env-token-987654")\n'
            'sys.exit(1)\n'
        )
        (self.root / 'fail_runner.py').write_text(fail_script, encoding='utf-8')
        self.checks([('unit', 'import runpy; runpy.run_path("fail_runner.py")', 15)])
        self.git('add', '.workflow/config.toml', 'fail_runner.py')
        self.git('commit', '-qm', 'configure failing check')
        self.prepare()

        with patch.dict(os.environ, {'CUSTOM_API_TOKEN': 'custom-env-token-987654'}):
            first = self.verify()
            second = self.verify()
            third = self.verify()

        self.assertEqual(first['status'], 'failed')
        self.assertNotIn('circuit_breaker', first)
        self.assertNotIn('circuit_breaker', second)
        self.assertTrue(third['circuit_breaker']['triggered'])
        self.assertEqual(third['circuit_breaker']['consecutive_failures'], 3)

        tail_info = third['ephemeral_failure_tails']['unit']
        self.assertFalse(tail_info['persisted'])
        tail_text = tail_info['redacted_tail']
        self.assertIn('AssertionError: expected 200 got 500', tail_text)
        for secret in ('super-secret-value-12345', 'eyJhbGciOiJIUzI1NiJ9.secretpayload',
                       'hunter222', 'custom-env-token-987654'):
            self.assertNotIn(secret, tail_text)
        self.assertIn('[REDACTED]', tail_text)

        # Crucially: neither local evidence file nor committed task evidence file may contain ANY output lines!
        local_saved = (self.root / third['evidence']).read_text(encoding='utf-8')
        shared_saved = (self.root / third['task_evidence']).read_text(encoding='utf-8')
        for saved in (local_saved, shared_saved):
            self.assertNotIn('AssertionError: expected 200 got 500', saved)
            self.assertNotIn('super-secret-value-12345', saved)
            self.assertNotIn('ephemeral_failure_tails', saved)

    def test_parallel_scope_overlaps_distinguish_parent_lineage_from_sibling_collisions(self):
        cfg_path = self.root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(self.base, 'main'), encoding='utf-8')
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'use main base_ref')

        for slug, scope in (
            ('parent', ['src']),
            ('web', ['src/web', 'src/shared/auth.py']),
            ('admin', ['src/admin', 'src/shared']),
            ('docs', ['docs']),
        ):
            payload = dict(self.contract, goal=f'Task {slug}', scope=scope)
            (self.root / f'{slug}.json').write_text(json.dumps(payload), encoding='utf-8')
        self.git('add', 'parent.json', 'web.json', 'admin.json', 'docs.json')
        self.git('commit', '-qm', 'contracts for parallel tasks')

        self.cli('--session', 'coord', 'task', 'create', '--task', 'pr:10', '--contract', 'parent.json', '--offline')
        self.cli('--session', 's-web', 'task', 'create', '--task', 'pr:11', '--contract', 'web.json',
                 '--parent', 'pr:10', '--offline')
        created_admin = self.cli('--session', 's-admin', 'task', 'create', '--task', 'pr:12', '--contract', 'admin.json',
                                 '--parent', 'pr:10', '--offline')
        self.cli('--session', 's-docs', 'task', 'create', '--task', 'pr:13', '--contract', 'docs.json',
                 '--parent', 'pr:10', '--offline')

        # Parent pr:10 ('src') must NOT collide with its own children; only siblings pr:11 and pr:12 overlap on src/shared/auth.py!
        self.assertEqual(len(created_admin['scope_overlaps']), 1)
        overlap = created_admin['scope_overlaps'][0]
        self.assertEqual(overlap['tasks'], ['pr:11', 'pr:12'])
        self.assertEqual(overlap['overlapping_paths'], ['src/shared/auth.py'])
        self.assertFalse(overlap['concurrent_in_progress'])

        # Once both sibling tasks enter in_progress concurrently, concurrent_in_progress becomes True!
        self.cli('--session', 's-web', 'task', 'start', '--task', 'pr:11')
        started_admin = self.cli('--session', 's-admin', 'task', 'start', '--task', 'pr:12')
        self.assertTrue(started_admin['scope_overlaps'][0]['concurrent_in_progress'])

        listing = self.cli('task', 'list')
        self.assertEqual(len(listing['scope_overlaps']), 1)
        self.assertTrue(listing['scope_overlaps'][0]['concurrent_in_progress'])

        resumed_admin = self.cli('--session', 's-admin', 'resume')
        self.assertIn('resolve_concurrent_in_progress_scope_overlap', resumed_admin['next_actions'])

        self.git('add', '.workflow/tasks')
        self.git('commit', '-qm', 'commit task tree')
        gated = self.cli('check', '--gate', '--disallow-scope-overlap', expected=1)
        self.assertTrue(any('concurrent in_progress tasks have overlapping scope' in p for p in gated['problems']))

    def test_fresh_cloud_clone_resume_guides_session_adoption_before_verify(self):
        cfg_path = self.root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(self.base, 'main'), encoding='utf-8')
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'use main base_ref')

        self.git('checkout', '-qb', 'feat/cloud-handoff')
        self.cli('--session', 'laptop-1', 'task', 'create', '--task', 'pr:3', '--contract', 'contract.json', '--offline')
        self.cli('--session', 'laptop-1', 'task', 'start', '--task', 'pr:3')
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'start lifecycle task on laptop')

        # Simulate a stateless cloud clone with zero .workflow/local/ state.
        cloud_clone = Path(self.temp.name).resolve() / 'cloud-clone'
        subprocess.check_call(['git', 'clone', '-q', '-b', 'feat/cloud-handoff', str(self.root), str(cloud_clone)])
        subprocess.check_call(['git', '-C', str(cloud_clone), 'config', 'user.name', 'CloudWorker'])
        subprocess.check_call(['git', '-C', str(cloud_clone), 'config', 'user.email', 'cloud@example.invalid'])
        self.assertFalse((cloud_clone / '.workflow/local').exists())

        def cloud_cli(*args, expected=0):
            proc = subprocess.run(
                [sys.executable, '-B', str(RUNTIME / 'twc.py'), '--project', str(cloud_clone), *args],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, expected, msg=f'stdout={proc.stdout}\nstderr={proc.stderr}')
            return json.loads(proc.stdout)

        # 1) Unbound resume on fresh clone immediately surfaces exact task start adoption command first!
        unbound_view = cloud_cli('resume')
        self.assertEqual(unbound_view['resolved_by'], 'branch_changes')
        self.assertEqual(unbound_view['next_actions'][0], 'task start --session <session-id> --task pr:3')

        # 2) Named session before adoption substitutes the actual session ID.
        named_view = cloud_cli('--session', 'cloud-9', 'resume', '--task', 'pr:3')
        self.assertEqual(named_view['next_actions'][0], 'task start --session cloud-9 --task pr:3')

        # 3) Once adopted via task start, the adoption prompt disappears and verify succeeds cleanly.
        cloud_cli('--session', 'cloud-9', 'task', 'start', '--task', 'pr:3')
        adopted_view = cloud_cli('--session', 'cloud-9', 'resume')
        self.assertFalse(any(a.startswith('task start') for a in adopted_view['next_actions']))


if __name__ == '__main__':
    unittest.main()
