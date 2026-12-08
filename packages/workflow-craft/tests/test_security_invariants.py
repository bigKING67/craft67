"""Direct invariant and mutation-sensitivity tests for workflow-craft security boundaries."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_workflow import RUNTIME  # noqa: F401 (adds skills/workflow-craft/scripts to sys.path)
from twc_lib import lifecycle, models, policy, records
from twc_lib.models import WorkflowError

PACKAGE_SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(PACKAGE_SCRIPTS))
import mutation_check  # noqa: E402


class SecurityInvariantTests(unittest.TestCase):
    def test_policy_rejects_non_human_serialized_or_non_fresh_base(self) -> None:
        base_cfg = dict(
            schema_version=2,
            development_mode='personal',
            project_id='a' * 32,
            workflow_owner='workflow-craft',
            integration=dict(mode='human-serialized', require_fresh_base=True, base_ref='main'),
            permissions=dict(auto_commit=False, auto_push=False, auto_publish_handoff=False, auto_merge=False),
            checks={},
        )
        policy.validate_config(base_cfg)

        stale_base = dict(base_cfg, integration=dict(mode='human-serialized', require_fresh_base=False, base_ref='main'))
        with self.assertRaisesRegex(WorkflowError, 'require_fresh_base=true'):
            policy.validate_config(stale_base)

        other_mode = dict(base_cfg, integration=dict(mode='merge-queue', require_fresh_base=True, base_ref='main'))
        with self.assertRaisesRegex(WorkflowError, 'human-serialized'):
            policy.validate_config(other_mode)

    def test_relative_path_rejects_absolute_in_repo_dotdot_and_backslash(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            (root / 'sub').mkdir()
            (root / 'a.txt').write_text('ok\n', encoding='utf-8')
            self.assertEqual(models.relative_path(root, 'a.txt', must_exist=True), root / 'a.txt')

            # Even when pointing inside the repo, absolute paths, '..' segments, and '\\' must fail closed.
            for bad in (str(root / 'a.txt'), 'sub/../a.txt', r'sub\a.txt'):
                with self.subTest(bad=bad):
                    with self.assertRaisesRegex(WorkflowError, 'repository-relative path'):
                        models.relative_path(root, bad)

    def test_records_rejects_passed_status_with_nonzero_exit_code(self) -> None:
        ref = dict(provider='local', project_id='a' * 32, type='local', slug='forged-exit')
        forged = dict(
            schema_version=2,
            kind='VerificationRecord',
            run_id='b' * 32,
            created_at='2026-01-01T00:00:00+00:00',
            task_ref=ref,
            contract_sha256='1' * 64,
            policy_sha256='2' * 64,
            toolchain=dict(version='0.9.1', protocol_version=3, runtime_tree_sha256='3' * 64),
            actor=None,
            provenance='local_execution_unattested',
            status='passed',
            drift=[],
            code=dict(head='4' * 40, base='5' * 40, base_ref='main', dirty=False,
                      fingerprint_complete=True, tree_sha256='6' * 64),
            checks=[dict(
                check='unit', cwd='.', command_sha256='7' * 64,
                status='passed', exit_code=1, reason=None,
                started_at='2026-01-01T00:00:00+00:00', ended_at='2026-01-01T00:00:01+00:00',
            )],
        )
        with self.assertRaisesRegex(WorkflowError, 'passed check.exit_code'):
            records.validate(forged, ref, 'VerificationRecord', portable=True)

    def test_complete_requires_all_configured_checks_even_when_unmapped_to_acceptance(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()

            def git(*args):
                return subprocess.check_output(['git', '-C', str(root), *args],
                                               stderr=subprocess.PIPE, text=True).strip()

            git('init', '-q', '-b', 'main')
            git('config', 'user.name', 'Tester')
            git('config', 'user.email', 'tester@example.invalid')
            (root / 'app.py').write_text('x = 1\n', encoding='utf-8')
            (root / 'review.md').write_text('Reviewed manually.\n', encoding='utf-8')
            git('add', 'app.py', 'review.md')
            git('commit', '-qm', 'init')
            base = git('rev-parse', 'HEAD')
            policy.init(root, None, None, base, apply=True, mode='personal')
            cfg = root / '.workflow/config.toml'
            py = json.dumps(sys.executable)
            cfg.write_text(
                cfg.read_text(encoding='utf-8')
                + f'\n[checks.global_lint]\nargv = [{py}, "-c", "print(1)"]\ncwd = "."\ntimeout_seconds = 10\n',
                encoding='utf-8',
            )
            # Contract has ONLY a manual AC; global_lint is NOT mapped to any AC yet must still block complete.
            contract = dict(
                goal='Manual AC with unmapped global check', non_goals=['none'], scope=['app.py'],
                dependencies=[], acceptance=[dict(id='AC-1', text='manual check', checks=[])],
                contracts=[], complexity='L1', risk='normal',
            )
            (root / 'contract.json').write_text(json.dumps(contract), encoding='utf-8')
            git('add', '.workflow', 'contract.json')
            git('commit', '-qm', 'setup')

            config, sha = policy.load(root)
            lifecycle.create(root, config, sha, 'local:unmapped-gate', 'contract.json', session='s1')
            lifecycle.transition(root, config, sha, 'start', 'local:unmapped-gate', 's1')
            res = lifecycle.transition(root, config, sha, 'complete', None, 's1',
                                       reviewed=['AC-1'], review_evidence=['review.md'])
            self.assertEqual(res['status'], 'attention_required')
            self.assertIn('required_checks_not_currently_passed', res['blockers'])

    def test_mutation_runner_fails_closed_on_missing_or_ambiguous_target(self) -> None:
        with self.assertRaisesRegex(ValueError, 'found 0'):
            mutation_check.apply_single_mutation('x = 1\n', 'missing', 'y = 2')
        with self.assertRaisesRegex(ValueError, 'found 2'):
            mutation_check.apply_single_mutation('x = 1\nx = 1\n', 'x = 1', 'y = 2')


if __name__ == '__main__':
    unittest.main()
