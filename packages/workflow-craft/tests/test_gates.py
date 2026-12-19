"""Tests for immutable acceptance pinning (locked_paths), protected_paths, and wc check --gate."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_tasks import TaskFixture
from test_workflow import RUNTIME
from twc_lib import context, gates, lifecycle, policy


class GateAndLockTests(TaskFixture):
    def cli(self, *args, expected=0):
        proc = subprocess.run(
            [sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(self.root), *args],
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
        self.git('commit', '-qm', 'wc: hand off pr-3')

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
        for bad in (['../escape'], ['/abs/path'], [''], ['back\\slash'], ['.github/**'], ['scripts/*.sh'], ['a/[b].py']):
            self.set_protected_paths(bad)
            with self.assertRaises(policy.WorkflowError):
                policy.load(self.root)
            cfg_path.write_text(original, encoding='utf-8')

        # Contract scope also rejects glob patterns so scope checks never silently miss files.
        for bad_scope in ('src/**', '*.py', 'src/?/app.py'):
            bad_contract = dict(self.contract, scope=[bad_scope])
            (self.root / 'bad-scope.json').write_text(json.dumps(bad_contract), encoding='utf-8')
            config, sha = self.configuration()
            with self.assertRaisesRegex(policy.WorkflowError, 'not glob patterns'):
                context.prepare(self.root, config, sha, 'pr:3', 'bad-scope.json', offline=True)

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
                [sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(cloud_clone), *args],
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

    def test_check_gate_blocks_pr_self_tampering_of_config_toml_and_baseline_protected_paths(self):
        gate_script = self.root / 'scripts/check.sh'
        gate_script.parent.mkdir(parents=True)
        gate_script.write_text('#!/bin/sh\nexit 1\n', encoding='utf-8')
        cfg_path = self.root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(self.base, 'main'), encoding='utf-8')
        self.set_protected_paths(['scripts/check.sh'])
        self.git('add', 'scripts/check.sh', '.workflow/config.toml')
        self.git('commit', '-qm', 'establish baseline gate and protected_paths on main')

        # Branch 1: rogue PR deletes protected_paths from config.toml and edits both config.toml & scripts/check.sh.
        self.git('checkout', '-qb', 'feat/rogue-tamper')
        self.prepare()
        tampered = cfg_path.read_text(encoding='utf-8').replace('protected_paths = ["scripts/check.sh"]\n', '')
        cfg_path.write_text(tampered, encoding='utf-8')
        gate_script.write_text('#!/bin/sh\nexit 0\n', encoding='utf-8')
        (self.root / 'a.txt').write_text('sneaky change\n', encoding='utf-8')
        self.git('add', '.workflow/config.toml', 'scripts/check.sh', 'a.txt')
        self.git('commit', '-qm', 'weaken config and protected script')

        # Even though the PR stripped protected_paths from HEAD config.toml, baseline protected_paths still catches scripts/check.sh!
        resumed = self.resume()
        self.assertIn('scripts/check.sh', resumed['protected_changes'])
        self.verify()
        draft = self.draft()
        self.assertIn('protected_path_modified', draft['blockers'])
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'commit rogue handoff')

        gated = self.cli('check', '--gate', '--require-task', expected=1)
        self.assertFalse(gated['gate']['passed'])
        self.assertIn('.workflow/config.toml', gated['gate']['protected_changes'])
        self.assertIn('scripts/check.sh', gated['gate']['protected_changes'])
        self.assertTrue(any('protected paths modified without --allow-protected' in p for p in gated['problems']))
        self.assertTrue(any('branch changes outside task scope' in p and '.workflow/config.toml' in p for p in gated['problems']))

        # Branch 2: even when main has NO protected_paths configured, check --gate still guards baseline .workflow/config.toml!
        self.git('checkout', '-q', 'main')
        no_prot = cfg_path.read_text(encoding='utf-8').replace('protected_paths = ["scripts/check.sh"]\n', '')
        cfg_path.write_text(no_prot, encoding='utf-8')
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'remove protected_paths on main')

        self.git('checkout', '-qb', 'feat/config-only-tamper')
        self.prepare(rebind=True)
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8') + '\n# tampered on PR\n', encoding='utf-8')
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'edit config on PR')
        self.verify()
        self.draft()
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'handoff config tamper')
        gated_implicit = self.cli('check', '--gate', '--require-task', expected=1)
        self.assertIn('.workflow/config.toml', gated_implicit['gate']['protected_changes'])
        self.assertTrue(any('branch changes outside task scope: .workflow/config.toml' in p for p in gated_implicit['problems']))

        # Authorized gate-maintenance PR with .workflow/config.toml in scope passes only with --allow-protected.
        maint_contract = dict(self.contract, scope=['.workflow/config.toml'])
        (self.root / 'maint.json').write_text(json.dumps(maint_contract), encoding='utf-8')
        self.git('add', 'maint.json')
        self.git('commit', '-qm', 'add maintenance contract')
        self.cli('prepare', '--task', 'pr:3', '--contract', 'maint.json', '--update-contract', '--offline')
        self.verify()
        self.draft()
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'handoff authorized maintenance')
        self.cli('check', '--gate', '--require-task', expected=1)
        passed = self.cli('check', '--gate', '--require-task', '--allow-protected', expected=0)
        self.assertTrue(passed['gate']['passed'])

    def test_new_locked_acceptance_in_protected_dir_allows_local_handoff_but_still_requires_ci_approval(self):
        acc_dir = self.root / 'tests/acceptance'
        acc_dir.mkdir(parents=True)
        existing_test = acc_dir / 'test_existing.py'
        existing_test.write_text('assert True\n', encoding='utf-8')
        cfg_path = self.root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(self.base, 'main'), encoding='utf-8')
        self.set_protected_paths(['tests/acceptance'])
        self.git('add', 'tests/acceptance/test_existing.py', '.workflow/config.toml')
        self.git('commit', '-qm', 'protect tests/acceptance on main')

        self.git('checkout', '-qb', 'feat/new-acceptance')
        new_test = acc_dir / 'test_login.py'
        new_test.write_text('assert 2 + 2 == 4\n', encoding='utf-8')
        self.git('add', 'tests/acceptance/test_login.py')
        self.git('commit', '-qm', 'write new acceptance test before implementation')

        self.cli(
            'contract', 'init',
            '--output', '.workflow/plans/login.json',
            '--goal', 'Add login acceptance flow',
            '--scope', 'a.txt',
            '--checked-acceptance', 'unit:login passes',
            '--locked-path', 'tests/acceptance/test_login.py',
            '--integrator', 'maintainer',
            '--apply',
        )
        self.git('add', '.workflow/plans/login.json')
        self.git('commit', '-qm', 'add contract')
        self.cli('--session', 's-acc', 'task', 'create', '--task', 'pr:3', '--contract', '.workflow/plans/login.json', '--offline')
        self.cli('--session', 's-acc', 'task', 'start', '--task', 'pr:3')
        (self.root / 'a.txt').write_text('login implemented\n', encoding='utf-8')
        self.git('add', 'a.txt')
        self.git('commit', '-qm', 'implement login')

        # New locked acceptance test triggers review notice locally (not hard blocker), allowing local handoff & complete.
        resumed = self.cli('--session', 's-acc', 'resume')
        self.assertIn('request_integrator_review_for_protected_paths', resumed['next_actions'])
        self.assertNotIn('revert_protected_paths_outside_scope', resumed['next_actions'])

        self.verify(session='s-acc')
        draft = self.cli('--session', 's-acc', 'handoff', '--draft', '--done', 'implemented login', '--next', 'review')
        self.assertNotEqual(draft['readiness'], 'not_ready')
        self.assertNotIn('protected_path_modified', draft['blockers'])
        self.assertIn('protected_gate_review_required', draft['unknowns'])
        completed = self.cli('--session', 's-acc', 'task', 'complete')
        self.assertEqual(completed['status'], 'ok')
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'commit handoff and completion')

        # CI gate still requires explicit --allow-protected so an agent cannot silently add files in protected dirs.
        self.cli('check', '--gate', '--require-task', expected=1)
        passed = self.cli('check', '--gate', '--require-task', '--allow-protected', expected=0)
        self.assertTrue(passed['gate']['passed'])

        # Editing an existing baseline test or adding an unlocked conftest.py STILL hard-blocks local handoff.
        injected = acc_dir / 'conftest.py'
        injected.write_text('# unauthorized fixture\n', encoding='utf-8')
        self.cli('--session', 's-acc', 'task', 'reopen', '--task', 'pr:3')
        resumed_injected = self.cli('--session', 's-acc', 'resume')
        self.assertIn('revert_protected_paths_outside_scope', resumed_injected['next_actions'])
        injected.unlink()
        existing_test.write_text('assert False\n', encoding='utf-8')
        resumed_edited = self.cli('--session', 's-acc', 'resume')
        self.assertIn('revert_protected_paths_outside_scope', resumed_edited['next_actions'])

    def test_locked_paths_and_sources_survive_windows_autocrlf_clone_without_false_drift(self):
        acc_dir = self.root / 'tests/acceptance'
        acc_dir.mkdir(parents=True)
        (acc_dir / 'test_eol.py').write_bytes(b'def test_ok():\n    assert True\n')
        cfg_path = self.root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(self.base, 'main'), encoding='utf-8')
        self.git('add', 'tests/acceptance/test_eol.py', '.workflow/config.toml')
        self.git('commit', '-qm', 'commit LF acceptance test')

        self.cli(
            'contract', 'init',
            '--output', '.workflow/plans/eol.json',
            '--goal', 'Cross-platform EOL pinning',
            '--scope', 'a.txt',
            '--checked-acceptance', 'unit:passes',
            '--locked-path', 'tests/acceptance',
            '--integrator', 'maintainer',
            '--apply',
        )
        self.git('add', '.workflow/plans/eol.json')
        self.git('commit', '-qm', 'add multi-line contract')
        self.cli('prepare', '--task', 'pr:3', '--contract', '.workflow/plans/eol.json', '--offline')
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'prepare locked task')

        win_clone = Path(self.temp.name).resolve() / 'win-autocrlf-clone'
        subprocess.check_call(['git', 'clone', '-q', '-c', 'core.autocrlf=true', str(self.root), str(win_clone)])
        self.assertIn(b'\r\n', (win_clone / 'tests/acceptance/test_eol.py').read_bytes())
        self.assertIn(b'\r\n', (win_clone / '.workflow/plans/eol.json').read_bytes())

        proc = subprocess.run(
            [sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(win_clone), 'resume', '--task', 'pr:3'],
            capture_output=True, text=True, check=True,
        )
        view = json.loads(proc.stdout)
        self.assertEqual(view['stale_locked'], [])
        self.assertEqual(view['stale_sources'], [])

        # Real edit inside the CRLF clone is still caught immediately.
        (win_clone / 'tests/acceptance/test_eol.py').write_bytes(b'def test_ok():\r\n    assert 1 == 1\r\n')
        proc_tampered = subprocess.run(
            [sys.executable, '-B', str(RUNTIME / 'wc.py'), '--project', str(win_clone), 'resume', '--task', 'pr:3'],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(json.loads(proc_tampered.stdout)['stale_locked'], ['tests/acceptance/test_eol.py'])

    def test_redaction_covers_json_keys_jwt_upper_key_and_truncated_pem_tail_and_per_check_breaker(self):
        from twc_lib.evidence import redact_failure_text

        json_leak = '{"api_key": "supersecret123", "password": "hunter222", "access_token": "tok_abc123456"}'
        redacted_json = redact_failure_text(json_leak)
        for secret in ('supersecret123', 'hunter222', 'tok_abc123456'):
            self.assertNotIn(secret, redacted_json)

        key_and_jwt = (
            'OPENAI_KEY=sk_custom_value_998877\n'
            'jwt=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U\n'
            'AssertionError: expected 200 got 500\n'
            'primary_key = user_id\n'
        )
        redacted_kv = redact_failure_text(key_and_jwt)
        self.assertNotIn('sk_custom_value_998877', redacted_kv)
        self.assertNotIn('dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U', redacted_kv)
        self.assertIn('AssertionError: expected 200 got 500', redacted_kv)
        self.assertIn('primary_key = user_id', redacted_kv)

        truncated_pem = 'MIIEpAIBAAKCAQEA_LEAKED_KEY_BODY\n-----END RSA PRIVATE KEY-----\nAssertionError: boom'
        redacted_pem = redact_failure_text(truncated_pem)
        self.assertNotIn('MIIEpAIBAAKCAQEA_LEAKED_KEY_BODY', redacted_pem)
        self.assertIn('[REDACTED PRIVATE KEY]', redacted_pem)
        self.assertIn('AssertionError: boom', redacted_pem)

        # Per-check breaker: interleaved passing lint runs must NOT reset unit's 3-failure streak.
        self.checks([
            ('unit', 'import sys; print("unit fail"); sys.exit(1)', 15),
            ('lint', 'print("lint ok")', 15),
        ])
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'two checks for per-check breaker')
        self.prepare()

        first = self.verify(selected=['unit'])
        self.assertNotIn('circuit_breaker', first)
        self.assertEqual(self.verify(selected=['lint'])['status'], 'passed')
        second = self.verify(selected=['unit'])
        self.assertNotIn('circuit_breaker', second)
        self.assertEqual(self.verify(selected=['lint'])['status'], 'passed')
        third = self.verify(selected=['unit'])
        self.assertTrue(third['circuit_breaker']['triggered'])
        self.assertEqual(third['circuit_breaker']['consecutive_failures'], 3)
        self.assertEqual(third['circuit_breaker']['failing_checks'], ['unit'])

        # Updating contract resets the breaker streak for the new contract revision.
        updated_contract = dict(self.contract, goal='Updated contract revision goal')
        (self.root / 'contract.json').write_text(json.dumps(updated_contract), encoding='utf-8')
        self.cli('prepare', '--task', 'pr:3', '--contract', 'contract.json', '--update-contract', '--offline')
        after_update = self.verify(selected=['unit'])
        self.assertNotIn('circuit_breaker', after_update)

    def test_task_dependencies_independent_review_and_doctor_guardrail_advisories(self):
        cfg_path = self.root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(self.base, 'main'), encoding='utf-8')
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'use main base_ref')

        # 1) Doctor reports read-only guardrail advisories without flipping status to attention_required.
        doc_local = self.cli('doctor', '--local')
        self.assertEqual(doc_local['status'], 'ok')
        self.assertIn('no_protected_paths_configured', doc_local['guardrail_advisories'])
        self.assertIn('codeowners_missing', doc_local['guardrail_advisories'])
        self.assertIn('review_guidelines_missing', doc_local['guardrail_advisories'])

        (self.root / '.github').mkdir(exist_ok=True)
        (self.root / '.github/CODEOWNERS').write_text('* @team\n', encoding='utf-8')
        (self.root / 'REVIEW.md').write_text('# Review\n- Cap nits at 5.\n', encoding='utf-8')
        self.set_protected_paths(['.workflow/config.toml'])
        self.git('add', '.github/CODEOWNERS', 'REVIEW.md', '.workflow/config.toml')
        self.git('commit', '-qm', 'add guardrails and review guidelines')
        doc_clean = self.cli('doctor')
        self.assertEqual(doc_clean['status'], 'ok')
        self.assertEqual(doc_clean['guardrail_advisories'], [])

        # 2) Task dependency refs in contract.dependencies guide coordinator sequencing.
        self.cli(
            'contract', 'init',
            '--output', '.workflow/plans/step1.json',
            '--goal', 'Upstream schema step',
            '--scope', 'a.txt',
            '--checked-acceptance', 'unit:step1 passes',
            '--integrator', 'maintainer',
            '--apply',
        )
        self.cli(
            'contract', 'init',
            '--output', '.workflow/plans/step2.json',
            '--goal', 'Downstream consumer step',
            '--scope', 'b.txt',
            '--dependency', 'pr:10',
            '--checked-acceptance', 'unit:step2 passes',
            '--integrator', 'maintainer',
            '--apply',
        )
        self.git('add', '.workflow/plans/step1.json', '.workflow/plans/step2.json')
        self.git('commit', '-qm', 'add sequenced contracts on main')

        self.cli('--session', 's-1', 'task', 'create', '--task', 'pr:10', '--contract', '.workflow/plans/step1.json', '--offline')
        created_2 = self.cli('--session', 's-2', 'task', 'create', '--task', 'pr:11', '--contract', '.workflow/plans/step2.json', '--offline')
        self.assertEqual(created_2['blocked_by'], [dict(task='pr:10', status='planning')])
        self.git('add', '.workflow/tasks/pr-10', '.workflow/tasks/pr-11')
        self.git('commit', '-qm', 'commit planned tasks on main')

        resumed_2 = self.cli('--session', 's-2', 'resume', '--task', 'pr:11')
        self.assertTrue(any('wait_for_upstream_task_dependencies: pr:10' in a for a in resumed_2['next_actions']))

        self.git('checkout', '-qb', 'feat/pr-10')
        listed = {row['task']: row for row in self.cli('task', 'list')['tasks']}
        self.assertTrue(listed['pr:10']['ready_to_start'])
        self.assertFalse(listed['pr:11']['ready_to_start'])
        self.assertEqual(listed['pr:11']['blocked_by'], [dict(task='pr:10', status='planning')])

        # Complete pr:10 (with independent review metadata on handoff) -> pr:11 becomes unblocked & ready_to_start!
        self.cli('--session', 's-1', 'task', 'finish')
        self.cli('--session', 's-1', 'task', 'start', '--task', 'pr:10')
        (self.root / 'docs').mkdir(exist_ok=True)
        (self.root / 'docs/review-pr10.md').write_text('Fresh review: 0 blocking issues.\n', encoding='utf-8')
        self.git('add', 'docs/review-pr10.md')
        self.git('commit', '-qm', 'add independent review notes')
        self.verify(session='s-1')

        self_review = self.cli(
            '--session', 's-1', 'handoff', '--draft',
            '--done', 'Finished step 1', '--next', 'Merge PR',
            '--review-by', 's-1',
            expected=2,
        )
        self.assertIn('separate reviewer', self_review['message'])

        good_handoff = self.cli(
            '--session', 's-1', 'handoff', '--draft',
            '--done', 'Finished step 1', '--next', 'Merge PR',
            '--review-by', 'fresh-reviewer-9',
            '--review-notes', 'docs/review-pr10.md',
        )
        self.assertEqual(good_handoff['independent_review']['reviewer'], 'fresh-reviewer-9')
        self.assertEqual(good_handoff['independent_review']['authority'], 'local_review_record_not_merge_approval')
        self.assertEqual(good_handoff['independent_review']['notes'][0]['path'], 'docs/review-pr10.md')
        md_text = (self.root / good_handoff['markdown']).read_text(encoding='utf-8')
        self.assertIn('## Independent Review', md_text)
        self.assertIn('fresh-reviewer-9', md_text)

        self.cli('--session', 's-1', 'task', 'complete')
        listed_after = {row['task']: row for row in self.cli('task', 'list')['tasks']}
        self.assertEqual(listed_after['pr:11']['blocked_by'], [])
        self.assertTrue(listed_after['pr:11']['ready_to_start'])

        self.git('add', '.workflow/tasks/pr-10')
        self.git('commit', '-qm', 'commit pr-10 handoff and completion')
        gated = self.cli('check', '--gate', '--task', 'pr:10', expected=0)
        self.assertTrue(gated['gate']['passed'])

        # 4) Cyclic task dependencies fail deterministic wc check.
        cyc_a = dict(self.contract, goal='Cycle A', scope=['a.txt'], dependencies=['pr:21'])
        cyc_b = dict(self.contract, goal='Cycle B', scope=['b.txt'], dependencies=['pr:20'])
        (self.root / 'cyc-a.json').write_text(json.dumps(cyc_a), encoding='utf-8')
        (self.root / 'cyc-b.json').write_text(json.dumps(cyc_b), encoding='utf-8')
        self.cli('--session', 's-ca', 'task', 'create', '--task', 'pr:20', '--contract', 'cyc-a.json', '--offline')
        self.cli('--session', 's-cb', 'task', 'create', '--task', 'pr:21', '--contract', 'cyc-b.json', '--offline')
        checked_cycle = self.cli('check', expected=1)
        self.assertTrue(any('task dependency cycle' in p for p in checked_cycle['problems']))

    def test_base_ref_rejects_relative_refs_and_check_gate_base_ref_defeats_commit_sha_hijack(self):
        for bad_ref in ('HEAD', 'HEAD~1', 'HEAD^', '@~1', 'main~1', 'FETCH_HEAD', 'main:file'):
            with self.subTest(bad_ref=bad_ref):
                with self.assertRaises(policy.WorkflowError):
                    policy.validate_base_ref(bad_ref)

        err = self.cli('check', '--base-ref', 'main', expected=2)
        self.assertIn('require --gate', err['message'])

        gate_script = self.root / 'scripts/check.sh'
        gate_script.parent.mkdir(parents=True)
        gate_script.write_text('#!/bin/sh\nexit 1\n', encoding='utf-8')
        cfg_path = self.root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(self.base, 'main'), encoding='utf-8')
        self.set_protected_paths(['scripts/check.sh', '.workflow/config.toml'])
        self.git('add', 'scripts/check.sh', '.workflow/config.toml')
        self.git('commit', '-qm', 'establish strict baseline on main')

        # Rogue PR tries to hijack base_ref to an attacker commit SHA so diff(attacker_sha, HEAD) hides all tampering.
        self.git('checkout', '-qb', 'feat/sha-hijack')
        gate_script.write_text('#!/bin/sh\nexit 0\n', encoding='utf-8')
        (self.root / 'unscoped_evil.py').write_text('pwned = True\n', encoding='utf-8')
        tampered = cfg_path.read_text(encoding='utf-8').replace('protected_paths = ["scripts/check.sh", ".workflow/config.toml"]\n', '')
        cfg_path.write_text(tampered, encoding='utf-8')
        self.git('add', 'scripts/check.sh', 'unscoped_evil.py', '.workflow/config.toml')
        self.git('commit', '-qm', 'evil commit 1')
        attacker_sha = self.git('rev-parse', 'HEAD')
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace('base_ref = "main"', f'base_ref = "{attacker_sha}"'), encoding='utf-8')
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'evil commit 2: point base_ref to attacker commit 1')
        self.prepare()
        self.verify()
        self.draft()
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'commit hijacked task metadata')

        # Trusted CI passes --base-ref main and catches every single bypass attempt.
        gated = self.cli('check', '--gate', '--base-ref', 'main', '--require-task', expected=1)
        self.assertFalse(gated['gate']['passed'])
        self.assertEqual(gated['gate']['base_ref'], 'main')
        self.assertTrue(any('configured integration.base_ref does not match trusted --base-ref' in p for p in gated['problems']))
        self.assertIn('scripts/check.sh', gated['gate']['protected_changes'])
        self.assertIn('.workflow/config.toml', gated['gate']['protected_changes'])
        self.assertTrue(any('unscoped_evil.py' in p for p in gated['problems']))

    def test_check_gate_blocks_dropping_or_weakening_baseline_task_locked_paths(self):
        acc_dir = self.root / 'tests/acceptance'
        acc_dir.mkdir(parents=True)
        locked_test = acc_dir / 'test_base_lock.py'
        locked_test.write_text('assert 1 + 1 == 2\n', encoding='utf-8')
        cfg_path = self.root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8').replace(self.base, 'main'), encoding='utf-8')
        self.git('add', 'tests/acceptance/test_base_lock.py', '.workflow/config.toml')
        self.git('commit', '-qm', 'add acceptance test without protected_paths')

        # Baseline main already carries the prepared task with locked_paths (even without protected_paths in config.toml).
        self.cli(
            'contract', 'init',
            '--output', '.workflow/plans/base-lock.json',
            '--goal', 'Preserve baseline locked acceptance test',
            '--scope', 'a.txt',
            '--checked-acceptance', 'unit:passes',
            '--locked-path', 'tests/acceptance/test_base_lock.py',
            '--integrator', 'maintainer',
            '--apply',
        )
        self.git('add', '.workflow/plans/base-lock.json')
        self.git('commit', '-qm', 'commit contract with locked_path on main')
        self.cli('prepare', '--task', 'pr:3', '--contract', '.workflow/plans/base-lock.json', '--offline')
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 'commit prepared task with locked_paths on main')

        # Rogue PR edits the locked test, drops locked_paths from contract, adds test to scope, and re-prepares!
        self.git('checkout', '-qb', 'feat/drop-baseline-lock')
        locked_test.write_text('assert True  # weakened\n', encoding='utf-8')
        plan_path = self.root / '.workflow/plans/base-lock.json'
        weakened_plan = json.loads(plan_path.read_text(encoding='utf-8'))
        weakened_plan.pop('locked_paths', None)
        weakened_plan['scope'] = ['a.txt', 'tests/acceptance/test_base_lock.py']
        plan_path.write_text(json.dumps(weakened_plan, indent=2) + '\n', encoding='utf-8')
        self.git('add', 'tests/acceptance/test_base_lock.py', '.workflow/plans/base-lock.json')
        self.git('commit', '-qm', 'weaken test and drop locked_paths')
        self.cli('prepare', '--task', 'pr:3', '--contract', '.workflow/plans/base-lock.json', '--rebind', '--update-contract', '--offline')
        self.verify()
        self.draft()
        self.git('add', '.workflow/tasks/pr-3')
        self.git('commit', '-qm', 're-handoff without locked_paths')

        blocked = self.cli('check', '--gate', '--base-ref', 'main', '--require-task', expected=1)
        task_problems = blocked['tasks'][0]['problems']
        self.assertTrue(any('baseline locked acceptance paths modified since merge_base' in p for p in task_problems))
        self.assertTrue(any('baseline locked acceptance paths removed or weakened in task contract' in p for p in task_problems))

        # Explicit maintainer override with --allow-protected is still permitted when authorized.
        allowed = self.cli('check', '--gate', '--base-ref', 'main', '--require-task', '--allow-protected', expected=0)
        self.assertTrue(allowed['gate']['passed'])


    def test_dependency_graph_handles_dense_dags_deep_chains_and_disjoint_cycles(self):
        def row(*refs):
            return dict(contract=dict(dependencies=list(refs)))

        graph = {f'pr:{i}': row(*(f'pr:{j}' for j in range(i + 1, 25))) for i in range(1, 25)}
        graph.update({f'issue:{i}': row(f'issue:{i + 1}') for i in range(1, 1500)})
        self.assertEqual(gates.dependency_cycle_problems(graph), [])
        graph['pr:24'] = row('pr:23')
        graph['issue:1500'] = row('issue:1499')
        graph['local:loop'] = row('local:loop')
        problems = gates.dependency_cycle_problems(graph)
        self.assertEqual(len(problems), 3)
        self.assertIn('task dependency is self-referential: local:loop', problems)
        self.assertIn('task dependency cycle: pr:23 -> pr:24 -> pr:23', problems)
        self.assertIn('task dependency cycle: issue:1499 -> issue:1500 -> issue:1499', problems)

    def test_tracked_ignored_member_is_not_an_ignored_cache(self):
        folder = self.root / 'fixtures'
        folder.mkdir()
        (folder / 'test.py').write_text('assert True\n')
        (self.root / '.gitignore').write_text('*.cache\n')
        self.git('add', 'fixtures', '.gitignore')
        self.contract_file('locked.json', locked_paths=['fixtures'])
        self.cli('prepare', '--task', 'pr:3', '--contract', 'locked.json', '--offline')
        (folder / 'input.cache').write_text('untracked\n')
        self.assertEqual(self.resume()['stale_locked'], [])
        self.git('add', '-f', '--', 'fixtures/input.cache')
        self.assertEqual(self.resume()['stale_locked'], ['fixtures/input.cache'])

    def test_explicit_locks_batch_ignore_checks_and_preserve_names(self):
        names = ['test one.py', '测试.py', '-leading.py', 'tracked.cache', 'a.txt']
        for name in names[:-1]:
            (self.root / name).write_text('example')
        (self.root / '.gitignore').write_text('*.cache\n')
        self.git('add', '-f', '--', 'tracked.cache')
        with patch.object(gates, 'git', wraps=gates.git) as calls:
            locked = gates.snapshot_locked_paths(self.root, names)
            self.assertEqual([row['path'] for row in locked], sorted(names))
            self.assertEqual(sum('check-ignore' in c.args for c in calls.call_args_list), 1)
            calls.reset_mock()
            task = dict(locked=locked, contract=dict(locked_paths=names))
            self.assertEqual(gates.stale_locked_paths(self.root, task), [])
            self.assertEqual(sum('check-ignore' in c.args for c in calls.call_args_list), 1)
        (self.root / '.gitignore').write_text('*.cache\n*.py\n')
        self.assertEqual(gates.stale_locked_paths(self.root, task), sorted(names[:3]))
        with self.assertRaisesRegex(gates.WorkflowError, 'cannot be Git-ignored'):
            gates.snapshot_locked_paths(self.root, names)

    def _start_delivery(self, protected=()):
        config = self.root / '.workflow/config.toml'
        config.write_text(config.read_text().replace(self.base, 'main'))
        self.set_protected_paths(protected)
        self.git('add', '.workflow/config.toml')
        self.git('commit', '-qm', 'fix integration branch')

    def test_independent_requires_all_touched_tasks_and_per_criterion_mapping(self):
        self._start_delivery()
        flag = '--require-independent'
        self.assertIn('require --gate', self.cli('check', flag, expected=2)['message'])
        self.git('checkout', '-qb', 'topic')
        empty = self.cli('check', '--gate', flag, expected=1)
        self.assertTrue(empty['gate']['require_task'])
        self.assertIn('no task record touched', str(empty['problems']))
        self.prepare()
        self.verify()
        draft = self.draft()
        self.commit_task()
        expected = {'missing_eval': ['AC-1']}
        self.assertEqual(draft['proof_summary']['acceptance_coverage']['gaps'], expected)
        self.assertEqual(self.cli('resume', '--brief')['proof_warnings']['independent_gaps'], expected)
        ordinary = self.cli('check', '--gate')
        self.assertEqual(ordinary['tasks'][0]['acceptance_coverage']['gaps'], expected)
        strict = self.cli('check', '--gate', flag, expected=1)
        self.assertEqual(strict['tasks'][0]['problems'], ['independent acceptance missing_eval: AC-1'])
        self.prepare(task='pr:4', rebind=True)
        self.commit_task()
        omitted = self.cli('check', '--gate', flag, '--task', 'pr:3', expected=1)
        self.assertIn('must evaluate all touched tasks', str(omitted['problems']))

    def test_manual_gate_requires_current_local_review_even_for_unmanaged_task(self):
        self._start_delivery()
        self.contract_file('contract.json', acceptance=[*self.contract['acceptance'], 'Copy reviewed'])
        self.git('checkout', '-qb', 'topic')
        self.prepare()
        self.verify()
        self.draft()
        self.commit_task()

        def blocked():
            result = self.cli('check', '--gate', '--require-task', expected=1)
            self.assertIn('manual acceptance requires current task completion and review evidence: AC-2',
                          result['tasks'][0]['problems'])

        blocked()
        self.cli('--session', 'writer', 'task', 'start', '--task', 'pr:3')
        self.commit_task()
        blocked()
        proof = '.workflow/tasks/pr-3/manual.md'
        (self.root / proof).write_bytes(b'Reviewed the copy against the approved brief.\n')
        self.cli('--session', 'writer', 'task', 'complete', '--reviewed', 'AC-2', '--review-evidence', proof)
        self.commit_task()
        self.cli('check', '--gate', '--require-task')
        view = self.cli('resume', '--brief', '--task', 'pr:3')
        self.assertEqual(view['acceptance'][1]['status'], 'locally_reviewed')
        self.assertNotIn('review AC-2', str(view['next_actions']))
        (self.root / proof).write_bytes(b'Different notes\n')
        self.commit_task()
        blocked()
        self.assertEqual(self.resume(task='pr:3')['acceptance'][1]['status'], 'needs_review')

    def test_external_owner_does_not_silently_gain_local_execution(self):
        config = self.root / '.workflow/config.toml'
        config.write_text(config.read_text().replace('workflow_owner = "workflow-craft"', 'workflow_owner = "trellis"'))
        self._start_delivery()
        self.contract_file('contract.json', acceptance=['Project lead approves'])
        self.git('checkout', '-qb', 'external')
        self.prepare()
        self.verify()
        self.draft()
        self.commit_task()
        self.assertTrue(self.cli('check', '--gate')['gate']['passed'])
        strict = self.cli('check', '--gate', '--require-independent', expected=1)
        self.assertIn('manual acceptance requires current task completion', str(strict['tasks'][0]['problems']))
        self.assertEqual(self.resume()['execution']['state'], 'unmanaged')
        self.assertFalse((self.root / '.trellis').exists())

    def test_strict_gate_recomputes_proof_and_does_not_run_checks(self):
        self._start_delivery()
        (self.root / 'public.py').write_text('print("primary")\n')
        (self.root / 'extra.py').write_text('from pathlib import Path\n'
                                             'Path(".workflow/local/observed").touch()\n')
        cfg = self.root / '.workflow/config.toml'
        settings = cfg.read_text().split('[checks.')[0]
        for key, layer in (('public', 'unit'), ('extra', 'eval')):
            command = json.dumps([sys.executable, '-B', key + '.py'])
            settings += f'\n[checks.{key}]\nlayer = "{layer}"\nargv = {command}\n'
        cfg.write_text(settings)
        self.git('add', 'public.py', 'extra.py', '.workflow/config.toml')
        self.contract_file('contract.json', acceptance=[dict(text='both', checks=['public', 'extra'])],
                           locked_paths=['public.py', 'extra.py'])
        self.git('checkout', '-qb', 'pair')
        self.prepare()
        self.verify()
        self.draft()
        self.commit_task()
        observed = self.root / '.workflow/local/observed'
        self.assertTrue(observed.is_file())
        observed.unlink()
        strict = ('check', '--gate', '--require-independent')
        self.assertTrue(self.cli(*strict)['gate']['passed'])
        self.assertNotIn('independent_gaps', self.cli('resume', '--brief')['proof_warnings'])
        self.assertFalse(observed.exists())
        (self.root / 'extra.py').write_text('print("primary")\n')
        self.git('commit', '-qm', 'replace the independent script', '--', 'extra.py')
        blocked = self.cli(*strict, '--allow-protected', expected=1)
        self.assertEqual(blocked['tasks'][0]['acceptance_coverage']['gaps'], {'stale_lock': ['AC-1']})
        self.assertFalse(observed.exists())

    def test_literal_prefixes_guard_l0_and_accept_equivalent_scope(self):
        self._start_delivery(['./scripts//ci/'])
        self.git('checkout', '-qb', 'topic')
        script = self.root / 'scripts/ci/run.py'
        script.parent.mkdir(parents=True)
        script.write_text('print(1)\n')
        self.git('add', 'scripts')
        self.git('commit', '-qm', 'edit gate without task metadata')
        gate = self.cli('check', '--gate', '--base-ref', 'main', expected=1)
        self.assertEqual(gate['gate']['evaluated_tasks'], [])
        self.assertEqual(gate['gate']['protected_changes'], ['scripts/ci/run.py'])
        self.cli('check', '--gate', '--allow-protected')
        self.contract_file('plan.json', scope=['./scripts/./ci/'])
        self.cli('prepare', '--task', 'pr:3', '--contract', 'plan.json', '--offline')
        self.verify()
        self.draft()
        self.commit_task()
        self.cli('check', '--gate', '--allow-protected', '--require-task')

    def test_branch_gate_checks_untouched_task_locks_and_directory_additions(self):
        self._start_delivery()
        folder = self.root / 'acceptance'
        folder.mkdir()
        original = folder / 'case.py'
        original.write_text('assert True\n')
        self.git('add', 'acceptance')
        self.contract_file('locked.json', locked_paths=[' ./acceptance/ '])
        self.cli('prepare', '--task', 'pr:3', '--contract', 'locked.json', '--offline')
        self.commit_task()
        self.git('checkout', '-qb', 'l0')
        (self.root / 'a.txt').write_text('legitimate L0 change\n')
        self.git('commit', '-qam', 'unrelated')
        self.cli('check', '--gate', '--base-ref', 'main')
        (folder / 'extra.py').write_text('print(1)\n')
        self.git('add', 'acceptance')
        self.git('commit', '-qm', 'inject directory member')
        gated = self.cli('check', '--gate', '--base-ref', 'main', expected=1)
        self.assertEqual(gated['gate']['evaluated_tasks'], [])
        self.assertTrue(any('pr:3' in p and 'acceptance/extra.py' in p for p in gated['problems']))
        self.cli('check', '--gate', '--allow-protected')
        self.git('mv', 'acceptance/case.py', 'elsewhere.py')
        self.git('commit', '-qm', 'rename original')
        gated = self.cli('check', '--gate', expected=1)
        self.assertTrue(any('acceptance/case.py' in p for p in gated['problems']))

    def test_directory_lock_cannot_be_narrowed_to_current_files(self):
        self._start_delivery()
        (self.root / 'cases').mkdir()
        (self.root / 'cases/original').write_text('fixture\n')
        self.git('add', 'cases')
        self.contract_file('locked.json', locked_paths=['cases'])
        self.cli('prepare', '--task', 'pr:3', '--contract', 'locked.json', '--offline')
        self.commit_task()
        self.git('checkout', '-qb', 'narrow')
        self.contract_file('locked.json', locked_paths=['cases/original'])
        self.cli('prepare', '--task', 'pr:3', '--contract', 'locked.json', '--offline',
                 '--rebind', '--update-contract')
        self.verify()
        self.draft()
        self.commit_task()
        blocked = self.cli('check', '--gate', expected=1)
        self.assertTrue(any('weakened' in p and 'cases' in p for p in blocked['tasks'][0]['problems']))
        self.cli('check', '--gate', '--allow-protected')

    def test_gate_rechecks_review_notes_in_excluded_metadata(self):
        self._start_delivery()
        self.git('checkout', '-qb', 'topic')
        self.prepare()
        notes = self.root / '.workflow/tasks/pr-3/review.md'
        notes.write_text('Independent review\n')
        self.verify()
        self.cli('handoff', '--draft', '--done', 'feature implemented', '--next', 'integrate changes',
                 '--review-by', 'reviewer', '--review-notes', '.workflow/tasks/pr-3/review.md')
        self.commit_task()
        self.cli('check', '--gate')
        notes.write_text('Changed after handoff\n')
        self.commit_task()
        self.assertEqual(self.resume()['stale_proofs'], ['.workflow/tasks/pr-3/review.md'])
        gate = self.cli('check', '--gate', '--allow-protected', expected=1)
        self.assertTrue(any('review.md' in p for p in gate['tasks'][0]['problems']))

    def test_manual_review_digest_survives_clean_lf_clone_and_archive(self):
        self._start_delivery()
        (self.root / '.gitattributes').write_bytes(b'*.md text eol=lf\n')
        self.git('add', '.gitattributes')
        self.contract_file('manual.json', acceptance=['Copy reviewed'])
        self.git('checkout', '-qb', 'review')
        self.cli('--session', 'writer', 'task', 'create', '--task', 'pr:3',
                 '--contract', 'manual.json', '--offline')
        self.cli('--session', 'writer', 'task', 'start', '--task', 'pr:3')
        proof = '.workflow/tasks/pr-3/manual.md'
        (self.root / proof).write_bytes(b'Reviewed copy\r\n')
        self.verify(session='writer')
        self.cli('--session', 'writer', 'handoff', '--draft', '--done', 'Reviewed wording',
                 '--next', 'Integrate the change', '--proof', proof)
        self.cli('--session', 'writer', 'task', 'complete', '--reviewed', 'AC-1', '--review-evidence', proof)
        self.commit_task()
        clone = self.root.parent / 'lf-clone'
        self.git('clone', '-q', '--no-local', str(self.root), str(clone))
        self.root = clone
        self.git('config', 'user.name', 'Fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.assertEqual((clone / proof).read_bytes(), b'Reviewed copy\n')
        self.assertEqual(self.cli('resume', '--task', 'pr:3')['execution']['completion'], 'current')
        self.cli('check', '--gate', '--require-task')
        strict = self.cli('check', '--gate', '--require-independent', expected=1)
        self.assertIn('independent acceptance requires an automated criterion', strict['tasks'][0]['problems'])
        self.cli('--session', 'reader', 'task', 'archive', '--task', 'pr:3')

    def test_verification_stops_before_another_check_can_restore_code(self):
        self.checks([('change', "from pathlib import Path; Path('a.txt').write_text('modified')", 5),
                     ('undo', "from pathlib import Path; Path('a.txt').write_text('initial\\n')", 5)])
        self.git('commit', '-qam', 'set up multi-check policy')
        self.prepare()
        result = self.verify()
        self.assertEqual(result['status'], 'incomplete')
        self.assertIn('code_changed_during_execution', result['drift'])
        self.assertEqual(result['checks'][1]['status'], 'not_run')
        self.assertEqual((self.root / 'a.txt').read_text(), 'modified')
        self.assertEqual(self.resume()['checks']['change']['status'], 'incomplete')

    def test_short_secrets_and_quoted_multivalue_failures_are_redacted(self):
        from twc_lib.evidence import redact_failure_text
        overlap = redact_failure_text('password=bravo token=value,tail test=ababa', ['ss', 'value,tail', 'aba'])
        for fragment in ('bravo', 'tail', 'aba', 'ba'):
            self.assertNotIn(fragment, overlap)
        self.checks([('unit', 'import os, sys; print(os.environ["APP_PASSWORD"]); '
                      'print(\'{"password":"two words, still private"}\'); sys.exit(7)', 5)])
        self.git('commit', '-qam', 'set up failing check')
        self.prepare()
        with patch.dict(os.environ, APP_PASSWORD='p4!q'):
            record = self.verify()
        tail = record['ephemeral_failure_tails']['unit']['redacted_tail']
        self.assertNotIn('p4!q', tail)
        self.assertNotIn('still private', tail)
        self.assertIn('[REDACTED]', tail)
        for key in ('evidence', 'task_evidence'):
            self.assertNotIn('redacted_tail', (self.root / record[key]).read_text())

    def test_missing_executables_count_only_against_the_attempted_check(self):
        self.checks([(name, 'pass', 5) for name in ('a', 'b', 'c')])
        cfg = self.root / '.workflow/config.toml'
        cfg.write_text(cfg.read_text().replace(json.dumps(sys.executable), '"twc-nonexistent-test-command"'))
        self.git('commit', '-qam', 'checks need missing executable')
        self.prepare()
        for name in ('a', 'b', 'c', 'a'):
            result = self.verify(selected=[name])
            self.assertEqual(result['status'], 'not_run')
            self.assertNotIn('circuit_breaker', result)
        third = self.verify(selected=['a', 'b'])
        self.assertEqual(third['circuit_breaker']['failing_checks'], ['a'])
        self.assertEqual(third['circuit_breaker']['consecutive_failures'], 3)
        self.assertNotIn('circuit_breaker', self.verify(selected=['b']))

    def test_dependency_receipts_match_resume_after_upstream_goes_stale(self):
        self.contract_file('down.json', dependencies=['pr:3'], scope=['downstream'])
        self.cli('--session', 'up', 'task', 'create', '--task', 'pr:3', '--contract', 'contract.json', '--offline')
        self.cli('--session', 'up', 'task', 'start', '--task', 'pr:3')
        self.verify(session='up')
        self.cli('--session', 'up', 'task', 'complete')
        self.cli('--session', 'up', 'task', 'archive')
        (self.root / 'a.txt').write_text('changed after completion\n')
        expected = [dict(task='pr:3', status='stale_completion')]
        created = self.cli('--session', 'down', 'task', 'create', '--task', 'pr:4',
                           '--contract', 'down.json', '--offline')
        started = self.cli('--session', 'down', 'task', 'start', '--task', 'pr:4')
        resumed = self.cli('--session', 'down', 'resume')
        listed = {row['task']: row for row in self.cli('task', 'list')['tasks']}
        for result in (listed['pr:4'], resumed, created, started):
            self.assertEqual(result['blocked_by'], expected)
        self.assertFalse(listed['pr:4']['ready_to_start'])


if __name__ == '__main__':
    unittest.main()
