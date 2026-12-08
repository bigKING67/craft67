"""Zero-dependency Seeded Deterministic Simulation Testing (DST) for workflow-craft.

Runs seeded, reproducible adversarial interleavings directly against real twc_lib code
(eliminating code-to-model abstraction drift):
  1. Causal evidence DAG & clock-skew simulation + independent differential oracle.
  2. Real-Git multi-session parent/child lifecycle, drift, and authority simulation.
"""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from test_workflow import RUNTIME  # noqa: F401 (adds skills/workflow-craft/scripts to sys.path)
from twc_lib import context, evidence, handoff, lifecycle, policy, records, tasks
from twc_lib.models import WorkflowError, canonical, digest


def _iso_utc(rng: random.Random) -> str:
    # Intentionally span 10 years forward/backward so wall clocks are adversarial.
    base = datetime(2025, 1, 1, tzinfo=timezone.utc)
    delta = timedelta(seconds=rng.randint(-150_000_000, 150_000_000))
    return (base + delta).isoformat()


def _fake_actor(name: str) -> dict:
    return dict(
        observed_at='2026-01-01T00:00:00+00:00',
        platform=dict(provider=None, instance=None, status='not_configured', observed_at=None, data=None),
        git=dict(status='available', source='git', trust='local_observation_not_identity_attestation',
                 author=dict(name=name, email=f'{name}@example.invalid'),
                 committer=dict(name=name, email=f'{name}@example.invalid')),
        member=dict(status='available', name=name),
        trust='local_observation_not_identity_attestation',
    )


def _reference_check_states(config: dict, ref: dict, task: dict, rows: list, code: dict,
                            policy_hash: str, runtime: dict) -> dict:
    """Independent mathematical DAG-head oracle for differential testing against tasks.check_states."""
    checks_cfg = config['checks']
    expected_code = (code['base'], code['tree_sha256'], code['fingerprint_complete'])
    out = {name: 'missing' for name in checks_cfg}

    # Track stale evidence from mismatched contexts.
    for _path, row in rows:
        row_code = row.get('code') or {}
        same_ctx = (
            row.get('task_ref') == ref
            and row.get('contract_sha256') == task['contract_sha256']
            and row.get('policy_sha256') == policy_hash
            and row.get('toolchain') == runtime
            and (row_code.get('base'), row_code.get('tree_sha256'), row_code.get('fingerprint_complete'))
            == expected_code
        )
        if not same_ctx:
            for item in row['checks']:
                name = item['check']
                if name in out and out[name] == 'missing' and item['status'] != 'not_run':
                    out[name] = 'stale'

    # Collect per-check DAG nodes in current context, excluding cascade-skipped entries.
    per_check = {name: {} for name in checks_cfg}
    for _path, row in rows:
        row_code = row.get('code') or {}
        same_ctx = (
            row.get('task_ref') == ref
            and row.get('contract_sha256') == task['contract_sha256']
            and row.get('policy_sha256') == policy_hash
            and row.get('toolchain') == runtime
            and (row_code.get('base'), row_code.get('tree_sha256'), row_code.get('fingerprint_complete'))
            == expected_code
        )
        if not same_ctx:
            continue
        row_sha = digest(canonical(row))
        for item in row['checks']:
            name = item['check']
            if name not in per_check:
                continue
            if (item['status'] == 'not_run' and item['started_at'] is None
                    and item.get('reason') == 'earlier_check_did_not_complete'):
                continue
            per_check[name][row_sha] = (row, item)

    for name, nodes in per_check.items():
        superseded = {sha for _row, item in nodes.values() for sha in item.get('supersedes', [])}
        heads = [val for sha, val in nodes.items() if sha not in superseded]
        if not heads:
            continue
        expected_cmd = records.command_hash(checks_cfg[name]['argv'], checks_cfg[name].get('cwd', '.'))
        head_statuses = set()
        for row, item in heads:
            cmd = item.get('command_sha256') or records.command_hash(item['argv'], item['cwd'])
            passed = cmd == expected_cmd and item['status'] == 'passed' and item['exit_code'] == 0
            if row.get('drift'):
                head_statuses.add('incomplete')
            elif passed:
                head_statuses.add('passed')
            elif item['status'] in ('failed', 'not_run'):
                head_statuses.add(item['status'])
            else:
                head_statuses.add('incomplete')
        if len(head_statuses) > 1:
            out[name] = 'incomplete:conflict'
        else:
            out[name] = next(iter(head_statuses))
    return out


class CausalEvidenceDSTTests(unittest.TestCase):
    def _make_config(self) -> dict:
        return dict(
            schema_version=2,
            development_mode='personal',
            project_id='a' * 32,
            workflow_owner='workflow-craft',
            integration=dict(mode='human-serialized', require_fresh_base=True, base_ref='main'),
            permissions=dict(auto_commit=False, auto_push=False, auto_publish_handoff=False, auto_merge=False),
            checks=dict(
                lint=dict(argv=['python3', '-c', 'print("lint")'], cwd='.', timeout_seconds=10,
                          layer='static', tier='fast', hermetic=True),
                unit=dict(argv=['python3', '-c', 'print("unit")'], cwd='.', timeout_seconds=10,
                          layer='unit', tier='fast', hermetic=True),
                api=dict(argv=['python3', '-c', 'print("api")'], cwd='.', timeout_seconds=30,
                         layer='integration', tier='full', hermetic=False),
            ),
        )

    def _make_record(self, rng: random.Random, ref: dict, contract_sha: str, policy_hash: str,
                     runtime: dict, code: dict, checks_payload: list, drift: list) -> dict:
        statuses = {c['status'] for c in checks_payload}
        overall = ('incomplete' if drift or 'incomplete' in statuses else 'failed' if 'failed' in statuses
                   else 'not_run' if 'not_run' in statuses else 'passed')
        rec = dict(
            schema_version=2,
            kind='VerificationRecord',
            run_id=f'{rng.getrandbits(128):032x}',
            created_at=_iso_utc(rng),
            task_ref=ref,
            contract_sha256=contract_sha,
            policy_sha256=policy_hash,
            toolchain=runtime,
            actor=_fake_actor(rng.choice(['alice', 'bob'])),
            provenance='local_execution_unattested',
            status=overall,
            drift=list(drift),
            code=dict(code),
            checks=checks_payload,
        )
        records.validate(rec, ref, 'VerificationRecord', portable=True)
        return rec

    def _run_seed(self, seed: int, steps: int = 40) -> None:
        rng = random.Random(seed)
        config = self._make_config()
        ref = dict(provider='local', project_id='a' * 32, type='local', slug='dst-sim')
        runtime = dict(version='0.9.1', protocol_version=3, runtime_tree_sha256='1' * 64)
        contract_sha = '2' * 64
        policy_hash = '3' * 64
        code = dict(head='4' * 40, base='5' * 40, base_ref='main', branch='feat/dst',
                    dirty=False, fingerprint_complete=True, tree_sha256='6' * 64, base_is_ancestor=True)
        task = dict(
            contract_sha256=contract_sha,
            acceptance=[
                dict(id='AC-1', text='fast static + unit', checks=['lint', 'unit']),
                dict(id='AC-2', text='integration passes', checks=['api']),
                dict(id='AC-3', text='manual ux check', checks=[]),
            ],
        )

        # Two clones with partially lagging views of committed evidence rows.
        all_rows: list[tuple[str, dict]] = []
        clone_seen: dict[str, int] = {'clone_a': 0, 'clone_b': 0}
        trace: list[str] = []

        for step in range(steps):
            action = rng.choices(
                ['run_subset', 'run_all_stop_on_fail', 'recover_all', 'mutate_code', 'mutate_policy'],
                weights=[45, 25, 15, 10, 5],
            )[0]

            if action == 'mutate_code':
                code = dict(code, tree_sha256=f'{rng.getrandbits(256):064x}')
                trace.append(f'step={step} mutate_code')
            elif action == 'mutate_policy':
                policy_hash = f'{rng.getrandbits(256):064x}'
                trace.append(f'step={step} mutate_policy')
            else:
                clone = rng.choice(['clone_a', 'clone_b'])
                if action == 'recover_all' or rng.random() < 0.65:
                    clone_seen[clone] = len(all_rows)
                visible_rows = all_rows[:clone_seen[clone]]
                prior = tasks.check_observations(config, ref, task, visible_rows, code, policy_hash, runtime)

                if action == 'recover_all':
                    selected = ['lint', 'unit', 'api']
                    drift = []
                    outcomes = {name: 'passed' for name in selected}
                elif action == 'run_all_stop_on_fail':
                    selected = ['lint', 'unit', 'api']
                    drift = ['code_changed_during_execution'] if rng.random() < 0.2 else []
                    outcomes = {}
                    failed_yet = False
                    for name in selected:
                        if failed_yet:
                            outcomes[name] = 'cascade_not_run'
                        else:
                            st = rng.choice(['passed', 'failed', 'incomplete'])
                            outcomes[name] = st
                            if st != 'passed':
                                failed_yet = True
                else:
                    k = rng.randint(1, 3)
                    selected = rng.sample(['lint', 'unit', 'api'], k=k)
                    drift = ['code_changed_during_execution'] if rng.random() < 0.15 else []
                    outcomes = {name: rng.choice(['passed', 'failed', 'incomplete', 'not_run']) for name in selected}

                checks_payload = []
                for name in selected:
                    cfg = config['checks'][name]
                    st = outcomes[name]
                    cmd_sha = records.command_hash(cfg['argv'], cfg['cwd'])
                    t0 = _iso_utc(rng)
                    t1 = _iso_utc(rng)
                    if st == 'cascade_not_run':
                        checks_payload.append(dict(
                            check=name, cwd=cfg['cwd'], status='not_run', exit_code=None,
                            reason='earlier_check_did_not_complete', started_at=None, ended_at=None,
                            duration_seconds=None, output_sha256=None, output_bytes=None,
                            supersedes=[], layer=cfg['layer'], tier=cfg['tier'], hermetic=cfg['hermetic'],
                            command_sha256=cmd_sha,
                        ))
                    else:
                        exit_code = 0 if st == 'passed' else 7 if st == 'failed' else None
                        checks_payload.append(dict(
                            check=name, cwd=cfg['cwd'], status=st, exit_code=exit_code,
                            reason=None if st in ('passed', 'failed') else 'timeout',
                            started_at=None if st == 'not_run' else t0,
                            ended_at=None if st == 'not_run' else t1,
                            duration_seconds=round(rng.uniform(0.01, 2.5), 3),
                            output_sha256='9' * 64, output_bytes=42,
                            supersedes=sorted(prior.get(name, {})),
                            layer=cfg['layer'], tier=cfg['tier'], hermetic=cfg['hermetic'],
                            command_sha256=cmd_sha,
                        ))

                rec = self._make_record(rng, ref, contract_sha, policy_hash, runtime, code, checks_payload, drift)
                ev_path = f'.workflow/tasks/local-dst-sim/evidence/{step:04d}-{rec["run_id"]}.json'
                all_rows.append((ev_path, rec))
                clone_seen[clone] = len(all_rows)
                trace.append(f'step={step} {clone} {action} selected={selected} drift={bool(drift)}')

            # Assert differential oracle parity & safety invariants after EVERY step.
            actual = tasks.check_states(config, ref, task, all_rows, code, policy_hash, runtime)
            oracle = _reference_check_states(config, ref, task, all_rows, code, policy_hash, runtime)
            for name, expected_status in oracle.items():
                got_status = actual[name]['status']
                if expected_status == 'incomplete:conflict':
                    self.assertEqual(got_status, 'incomplete', f'seed={seed} trace={trace[-5:]}')
                    self.assertEqual(actual[name].get('reason'), 'evidence_order_unresolved',
                                     f'seed={seed} trace={trace[-5:]}')
                else:
                    self.assertEqual(got_status, expected_status,
                                     f'seed={seed} check={name} got={actual[name]} expected={expected_status} trace={trace[-5:]}')

            # Acceptance closure invariants.
            criteria = {row['id']: row for row in tasks.acceptance_states(task, actual)}
            self.assertEqual(criteria['AC-3']['status'], 'needs_review')
            if criteria['AC-1']['status'] == 'verified':
                self.assertEqual((actual['lint']['status'], actual['unit']['status']), ('passed', 'passed'))
            if criteria['AC-2']['status'] == 'verified':
                self.assertEqual(actual['api']['status'], 'passed')

            # Proof-summary unit_only_warning invariant.
            summary = tasks.proof_summary(config, actual)
            passed_checks = {n for n, st in actual.items() if st['status'] == 'passed'}
            expected_unit_only = bool(passed_checks) and passed_checks.issubset({'lint', 'unit'})
            self.assertEqual(summary['unit_only_warning'], expected_unit_only,
                             f'seed={seed} passed={passed_checks} summary={summary}')
            self.assertEqual(summary['non_hermetic_checks'], ['api'])

        # Final clock-skew & order permutation invariance check.
        shuffled = list(all_rows)
        rng.shuffle(shuffled)
        base_states = {k: (v['status'], v.get('reason'))
                       for k, v in tasks.check_states(config, ref, task, all_rows, code, policy_hash, runtime).items()}
        perm_states = {k: (v['status'], v.get('reason'))
                       for k, v in tasks.check_states(config, ref, task, shuffled, code, policy_hash, runtime).items()}
        self.assertEqual(base_states, perm_states, f'seed={seed}: evidence ordering depended on list order')

    def test_seeded_causal_evidence_dst_100_seeds(self) -> None:
        for seed in range(100):
            with self.subTest(seed=seed):
                self._run_seed(seed=seed, steps=40)


class RealGitLifecycleDSTTests(unittest.TestCase):
    def _setup_repo(self, root: Path):
        def git(*args):
            return subprocess.check_output(['git', '-C', str(root), *args],
                                           stderr=subprocess.PIPE, text=True).strip()

        git('init', '-q', '-b', 'main')
        git('config', 'user.name', 'DSTBot')
        git('config', 'user.email', 'dst@example.invalid')
        (root / 'app.py').write_text('VAL = 1\n', encoding='utf-8')
        (root / 'review.md').write_text('# Review\nChecked manual AC.\n', encoding='utf-8')
        git('add', 'app.py', 'review.md')
        git('commit', '-qm', 'init')
        base = git('rev-parse', 'HEAD')
        policy.init(root, None, None, base, apply=True, mode='personal')
        py = json.dumps(sys.executable)
        checks_toml = (
            f'\n[checks.fast_unit]\n'
            f'argv = [{py}, "-c", "import pathlib, sys; sys.exit(1 if \'FAIL\' in pathlib.Path(\'app.py\').read_text() else 0)"]\n'
            f'cwd = "."\ntimeout_seconds = 10\nlayer = "unit"\ntier = "fast"\nhermetic = true\n'
            f'\n[checks.int_check]\n'
            f'argv = [{py}, "-c", "import pathlib, sys; sys.exit(1 if \'FAIL\' in pathlib.Path(\'app.py\').read_text() else 0)"]\n'
            f'cwd = "."\ntimeout_seconds = 10\nlayer = "integration"\ntier = "full"\nhermetic = false\n'
        )
        cfg = root / '.workflow/config.toml'
        cfg.write_text(cfg.read_text(encoding='utf-8') + checks_toml, encoding='utf-8')
        parent_contract = dict(
            goal='Parent DST task', non_goals=['none'], scope=['app.py'], dependencies=[],
            acceptance=[dict(id='AC-1', text='fast + int pass', checks=['fast_unit', 'int_check']),
                        dict(id='AC-2', text='manual review', checks=[])],
            contracts=[], complexity='L1', risk='normal',
        )
        child_contract = dict(
            goal='Child DST task', non_goals=['none'], scope=['app.py'], dependencies=[],
            acceptance=[dict(id='AC-1', text='fast passes', checks=['fast_unit'])],
            contracts=[], complexity='L1', risk='normal',
        )
        (root / 'parent.json').write_text(json.dumps(parent_contract), encoding='utf-8')
        (root / 'child.json').write_text(json.dumps(child_contract), encoding='utf-8')
        git('add', '.workflow', 'parent.json', 'child.json')
        git('commit', '-qm', 'setup dst workflow')
        return git

    def _assert_invariants(self, root: Path, config: dict, history_prefixes: dict, seed: int, trace: list) -> None:
        lint = tasks.check(root, config)
        self.assertEqual(lint['status'], 'ok', f'seed={seed} lint={lint} trace={trace[-6:]}')
        for label in ('local:parent', 'local:child'):
            ref = dict(provider='local', project_id=config['project_id'], type='local', slug=label.split(':')[1])
            row = tasks.load(root, ref)
            if not row or not row.get('execution'):
                continue
            hist = row['execution']['history']
            prev = history_prefixes.get(label, [])
            self.assertGreaterEqual(len(hist), len(prev), f'seed={seed} history shrank for {label}')
            self.assertEqual(hist[:len(prev)], prev, f'seed={seed} history mutated for {label}')
            history_prefixes[label] = list(hist)

    def _run_git_seed(self, seed: int, steps: int = 24) -> None:
        rng = random.Random(seed)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            git = self._setup_repo(root)
            config, sha = policy.load(root)
            lifecycle.create(root, config, sha, 'local:parent', 'parent.json', session='s1')
            lifecycle.create(root, config, sha, 'local:child', 'child.json', parent='local:parent', session='s2')
            history_prefixes: dict[str, list] = {}
            trace: list[str] = []
            app_counter = 1

            actions = [
                'start_parent', 'start_child', 'pause_s1', 'pause_s2', 'finish_s1', 'finish_s2',
                'verify_fast_s1', 'verify_full_s1', 'verify_full_s2',
                'complete_child_s2', 'complete_parent_s1', 'archive_child_s2', 'archive_parent_s1',
                'reopen_child_s2', 'reopen_parent_s1',
                'mutate_code_ok', 'mutate_code_fail', 'commit_code', 'handoff_s1',
                'hijack_s2_on_parent',
            ]

            for step in range(steps):
                config, sha = policy.load(root)
                act = rng.choice(actions)
                trace.append(f'{step}:{act}')
                try:
                    if act == 'start_parent':
                        res = lifecycle.transition(root, config, sha, 'start', 'local:parent', 's1')
                        self.assertFalse(res['merge_authorized'])
                    elif act == 'start_child':
                        res = lifecycle.transition(root, config, sha, 'start', 'local:child', 's2')
                        self.assertFalse(res['merge_authorized'])
                    elif act == 'pause_s1':
                        lifecycle.transition(root, config, sha, 'pause', None, 's1')
                    elif act == 'pause_s2':
                        lifecycle.transition(root, config, sha, 'pause', None, 's2')
                    elif act == 'finish_s1':
                        lifecycle.transition(root, config, sha, 'finish', None, 's1')
                    elif act == 'finish_s2':
                        lifecycle.transition(root, config, sha, 'finish', None, 's2')
                    elif act == 'verify_fast_s1':
                        evidence.verify(root, config, sha, execute_commands=True, approved_policy=sha,
                                        session='s1', tier='fast')
                    elif act == 'verify_full_s1':
                        evidence.verify(root, config, sha, execute_commands=True, approved_policy=sha,
                                        session='s1', tier='full')
                    elif act == 'verify_full_s2':
                        evidence.verify(root, config, sha, execute_commands=True, approved_policy=sha,
                                        session='s2', tier='full')
                    elif act == 'complete_child_s2':
                        res = lifecycle.transition(root, config, sha, 'complete', None, 's2')
                        self.assertFalse(res['merge_authorized'])
                        if res['status'] == 'ok':
                            # Must never complete while app.py contains FAIL.
                            self.assertNotIn('FAIL', (root / 'app.py').read_text(encoding='utf-8'))
                    elif act == 'complete_parent_s1':
                        res = lifecycle.transition(root, config, sha, 'complete', None, 's1',
                                                   reviewed=['AC-2'], review_evidence=['review.md'])
                        self.assertFalse(res['merge_authorized'])
                        if res['status'] == 'ok':
                            self.assertNotIn('FAIL', (root / 'app.py').read_text(encoding='utf-8'))
                            child_view = tasks.resume(root, config, sha, policy.runtime_identity(),
                                                      context.binding(root, 's2'), 'local:child', 's2')
                            self.assertEqual(child_view['execution']['completion'], 'current',
                                             f'seed={seed} parent completed without current child! trace={trace}')
                    elif act == 'archive_child_s2':
                        res = lifecycle.transition(root, config, sha, 'archive', 'local:child', 's2')
                        self.assertFalse(res['merge_authorized'])
                    elif act == 'archive_parent_s1':
                        res = lifecycle.transition(root, config, sha, 'archive', 'local:parent', 's1')
                        self.assertFalse(res['merge_authorized'])
                    elif act == 'reopen_child_s2':
                        lifecycle.transition(root, config, sha, 'reopen', 'local:child', 's2')
                    elif act == 'reopen_parent_s1':
                        lifecycle.transition(root, config, sha, 'reopen', 'local:parent', 's1')
                    elif act == 'mutate_code_ok':
                        app_counter += 1
                        (root / 'app.py').write_text(f'VAL = {app_counter}\n', encoding='utf-8')
                        # Immediately after code mutation, any completed task MUST report stale completion.
                        listing = lifecycle.listing(root, config, sha)['tasks']
                        for item in listing:
                            if item['execution']['state'] in ('completed', 'archived'):
                                self.assertEqual(item['execution']['completion'], 'stale',
                                                 f'seed={seed} stale invalidation missed! trace={trace}')
                    elif act == 'mutate_code_fail':
                        app_counter += 1
                        (root / 'app.py').write_text(f'FAIL = {app_counter}\n', encoding='utf-8')
                    elif act == 'commit_code':
                        if git('status', '--porcelain', '--', 'app.py'):
                            git('add', '--', 'app.py')
                            git('commit', '-qm', f'update app {app_counter}', '--', 'app.py')
                    elif act == 'handoff_s1':
                        draft = handoff.draft(root, config, sha, done=['DST step progress'],
                                              next_steps=['Continue DST'], session='s1',
                                              guardrails=['fast_unit checks app.py'])
                        self.assertFalse(draft['merge_authorized'])
                        self.assertFalse(draft['published'])
                    elif act == 'hijack_s2_on_parent':
                        # Session s2 must never complete or pause parent while bound to child or unbound.
                        b2 = context.binding(root, 's2')
                        if not b2 or b2['task_ref']['slug'] != 'parent':
                            with self.assertRaises(WorkflowError):
                                lifecycle.transition(root, config, sha, 'pause', 'local:parent', 's2')
                except WorkflowError:
                    pass

                self._assert_invariants(root, config, history_prefixes, seed, trace)

    def test_seeded_real_git_lifecycle_dst(self) -> None:
        for seed in (7, 19, 42):
            with self.subTest(seed=seed):
                self._run_git_seed(seed=seed, steps=20)


if __name__ == '__main__':
    unittest.main()
