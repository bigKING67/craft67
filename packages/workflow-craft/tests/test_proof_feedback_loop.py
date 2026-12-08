"""Tests for v0.9.0 layered check tiers, hermetic env, proof summaries, and handoff proof packets."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_workflow import RUNTIME
from twc_lib import context, evidence, handoff, lifecycle, policy, records, tasks
from twc_lib.models import WorkflowError


class ProofFeedbackLoopTests(unittest.TestCase):
    def _setup_repo(self, root: Path, checks_toml: str):
        def git(*args):
            return subprocess.check_output(['git', '-C', str(root), *args],
                                           stderr=subprocess.PIPE, text=True).strip()

        git('init', '-q', '-b', 'main')
        git('config', 'user.name', 'Tester')
        git('config', 'user.email', 'tester@example.invalid')
        (root / 'app.py').write_text('x = 1\n', encoding='utf-8')
        (root / 'proof.md').write_text('# Proof\nVerified integration flow.\n', encoding='utf-8')
        git('add', 'app.py', 'proof.md')
        git('commit', '-qm', 'init')
        base = git('rev-parse', 'HEAD')
        policy.init(root, None, None, base, apply=True, mode='personal')
        cfg_path = root / '.workflow/config.toml'
        cfg_path.write_text(cfg_path.read_text(encoding='utf-8') + '\n' + checks_toml, encoding='utf-8')
        contract = dict(
            goal='Add fast feedback loop and proof packet',
            non_goals=['No external sandbox'],
            scope=['app.py'],
            dependencies=[],
            acceptance=[
                dict(id='AC-1', text='Unit tests pass', checks=['unit']),
                dict(id='AC-2', text='Integration passes', checks=['int_api']),
            ],
            contracts=[],
            complexity='L1',
            risk='normal',
        )
        (root / 'contract.json').write_text(json.dumps(contract), encoding='utf-8')
        git('add', '.workflow', 'contract.json')
        git('commit', '-qm', 'setup workflow')
        return git

    def test_layered_tier_selection_controlled_env_and_proof_packet(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            py = json.dumps(sys.executable)
            checks_toml = (
                f'[checks.unit]\n'
                f'argv = [{py}, "-c", "import os, sys; sys.exit(0 if os.environ.get(\'TZ\') == \'UTC\' else 9)"]\n'
                f'cwd = "."\n'
                f'timeout_seconds = 10\n'
                f'layer = "unit"\n'
                f'tier = "fast"\n'
                f'hermetic = true\n'
                f'env = {{ TZ = "UTC", PYTHONDONTWRITEBYTECODE = "1" }}\n\n'
                f'[checks.int_api]\n'
                f'argv = [{py}, "-c", "print(\'integration ok\')"]\n'
                f'cwd = "."\n'
                f'timeout_seconds = 10\n'
                f'layer = "integration"\n'
                f'tier = "full"\n'
                f'hermetic = false\n'
            )
            git = self._setup_repo(root, checks_toml)
            config, sha = policy.load(root)
            lifecycle.create(root, config, sha, 'local:proof-demo', 'contract.json', session='s1')
            lifecycle.transition(root, config, sha, 'start', 'local:proof-demo', 's1')

            # Preview --tier fast selects only fast checks
            plan = evidence.verify(root, config, sha, tier='fast')
            self.assertEqual(list(plan['checks']), ['unit'])
            self.assertEqual(plan['selected_tier'], 'fast')

            # Mixing --check and --tier fails closed
            with self.assertRaisesRegex(WorkflowError, 'not both'):
                evidence.verify(root, config, sha, selected=['unit'], tier='fast')

            # Empty filter fails closed
            with self.assertRaisesRegex(WorkflowError, 'No configured checks match'):
                evidence.verify(root, config, sha, layers=['e2e'])

            # Execute fast tier (proves deterministic env TZ=UTC is passed)
            fast_res = evidence.verify(root, config, sha, execute_commands=True, approved_policy=sha,
                                       session='s1', tier='fast')
            self.assertEqual(fast_res['status'], 'passed')
            self.assertEqual(fast_res['checks'][0]['layer'], 'unit')
            self.assertEqual(fast_res['checks'][0]['tier'], 'fast')
            self.assertIs(fast_res['checks'][0]['hermetic'], True)

            # Resume shows unit_only_warning=True before integration runs
            view_fast = tasks.resume(root, config, sha, policy.runtime_identity(),
                                     context.binding(root, 's1'), session='s1')
            self.assertTrue(view_fast['proof_summary']['unit_only_warning'])
            self.assertEqual(view_fast['proof_summary']['passed_layers'], ['unit'])
            self.assertEqual(view_fast['proof_summary']['non_hermetic_checks'], ['int_api'])
            self.assertEqual(view_fast['proof_summary']['fast_checks'], ['unit'])

            # Execute integration layer via --layer integration
            int_res = evidence.verify(root, config, sha, execute_commands=True, approved_policy=sha,
                                      session='s1', layers=['integration'])
            self.assertEqual(int_res['status'], 'passed')

            # Resume now clears unit_only_warning
            view_full = tasks.resume(root, config, sha, policy.runtime_identity(),
                                     context.binding(root, 's1'), session='s1')
            self.assertFalse(view_full['proof_summary']['unit_only_warning'])
            self.assertEqual(view_full['proof_summary']['passed_layers'], ['unit', 'integration'])
            self.assertEqual(view_full['proof_summary']['incomplete_layers'], [])
            self.assertIsNotNone(view_full['proof_summary']['total_duration_seconds'])

            # Commit evidence before drafting handoff
            git('add', '--', '.workflow/tasks')
            git('commit', '-qm', 'record layered evidence')

            # Draft Proof Packet handoff with --guardrail and --proof
            draft = handoff.draft(
                root, config, sha,
                done=['Implemented layered verification'],
                next_steps=['Review proof packet'],
                session='s1',
                guardrails=['unit check pins TZ=UTC'],
                proof_files=['proof.md'],
            )
            self.assertEqual(draft['guardrails_added'], ['unit check pins TZ=UTC'])
            self.assertEqual(len(draft['proof_artifacts']), 1)
            self.assertEqual(draft['proof_artifacts'][0]['path'], 'proof.md')
            self.assertFalse(draft['proof_summary']['unit_only_warning'])

            md_text = (root / draft['markdown']).read_text(encoding='utf-8')
            self.assertIn('## Proof Summary', md_text)
            self.assertIn('## Guardrails Added', md_text)
            self.assertIn('## Proof Artifacts', md_text)
            self.assertIn('Non-hermetic checks', md_text)

            # Deterministic check command validates committed handoff & evidence records cleanly
            checked = tasks.check(root, config)
            self.assertEqual(checked['status'], 'ok')

    def test_policy_rejects_secret_env_and_invalid_layer_tier_and_proof_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            py = json.dumps(sys.executable)
            base_cfg = f'[checks.unit]\nargv = [{py}, "-c", "print(1)"]\ncwd = "."\ntimeout_seconds = 5\n'
            self._setup_repo(root, base_cfg)
            cfg_path = root / '.workflow/config.toml'
            orig = cfg_path.read_text(encoding='utf-8')

            # Secret env name rejected
            cfg_path.write_text(orig + 'env = { API_TOKEN = "leak" }\n', encoding='utf-8')
            with self.assertRaisesRegex(WorkflowError, 'credentials or secret-named'):
                policy.load(root)

            # Invalid layer rejected
            cfg_path.write_text(orig + 'layer = "vibes"\n', encoding='utf-8')
            with self.assertRaisesRegex(WorkflowError, 'Check layer'):
                policy.load(root)

            # Invalid tier rejected
            cfg_path.write_text(orig + 'tier = "turbo"\n', encoding='utf-8')
            with self.assertRaisesRegex(WorkflowError, 'fast or full'):
                policy.load(root)

            # Non-bool hermetic rejected
            cfg_path.write_text(orig + 'hermetic = "yes"\n', encoding='utf-8')
            with self.assertRaisesRegex(WorkflowError, 'boolean'):
                policy.load(root)

            # Restore valid config and test handoff guardrail placeholder & ignored proof rejection
            cfg_path.write_text(orig, encoding='utf-8')
            config, sha = policy.load(root)
            lifecycle.create(root, config, sha, 'local:neg', 'contract.json', session='s2')
            lifecycle.transition(root, config, sha, 'start', 'local:neg', 's2')

            with self.assertRaisesRegex(WorkflowError, 'placeholder'):
                handoff.draft(root, config, sha, done=['Real work'], next_steps=['Next'],
                              session='s2', guardrails=['TBD'])

            ignored = root / '.workflow/local/secret-proof.md'
            ignored.parent.mkdir(parents=True, exist_ok=True)
            ignored.write_text('secret\n', encoding='utf-8')
            with self.assertRaisesRegex(WorkflowError, 'Git-ignored'):
                handoff.draft(root, config, sha, done=['Real work'], next_steps=['Next'],
                              session='s2', proof_files=['.workflow/local/secret-proof.md'])

    def test_cli_verify_tier_and_handoff_flags(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            py = json.dumps(sys.executable)
            checks_toml = (
                f'[checks.unit]\nargv = [{py}, "-c", "print(1)"]\ncwd = "."\n'
                f'timeout_seconds = 10\nlayer = "unit"\ntier = "fast"\n'
            )
            self._setup_repo(root, checks_toml)
            twc = [sys.executable, str(RUNTIME / 'twc.py'), '--project', str(root)]
            res = subprocess.run(twc + ['verify', '--tier', 'fast'], capture_output=True, text=True, check=True)
            data = json.loads(res.stdout)
            self.assertEqual(list(data['checks']), ['unit'])
            self.assertEqual(data['selected_tier'], 'fast')
            res_layer = subprocess.run(twc + ['verify', '--layer', 'unit'], capture_output=True, text=True, check=True)
            data_layer = json.loads(res_layer.stdout)
            self.assertEqual(list(data_layer['checks']), ['unit'])
            self.assertEqual(data_layer['selected_layers'], ['unit'])


if __name__ == '__main__':
    unittest.main()
