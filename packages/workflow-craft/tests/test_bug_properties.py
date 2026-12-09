"""Randomized property tests derived from historical workflow-craft bug classes.

Covers:
- c0f7d4e: deeply nested JSON artifacts fail closed as WorkflowError without echoing payload.
- 2c3412c: deeply nested / malformed Claude statusline JSON never crashes with RecursionError.
- 5604e56: tasks.write() produces identical UTF-8 LF bytes even on CRLF-default runtimes.
- Path/task-identifier boundary safety under adversarial randomized inputs.
- P0-5: providers/http.py (_require_change_refs, _sha), workspace.safe_remote, actors (label, attributed),
  plus regression properties for bool-as-int, DEL TOML escaping, SemVer 2.0.0, parent-symlink tasks,
  and install case-insensitive global guard + SemVer downgrade prevention.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import random
import string
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

PACKAGE = Path(__file__).resolve().parents[1]
RUNTIME = PACKAGE / 'skills/workflow-craft/scripts'
SCRIPTS = PACKAGE / 'scripts'
for _p in (str(RUNTIME), str(SCRIPTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import install as installer  # noqa: E402
import packaging  # noqa: E402
from twc_lib import actors, lifecycle, models, modes, policy, tasks, workspace  # noqa: E402
from twc_lib.providers.http import ProviderError, ReadOnlyAPI  # noqa: E402
import workflow_status  # noqa: E402


def _random_token(rng, length=10):
    alphabet = string.ascii_letters + string.digits
    return ''.join(rng.choice(alphabet) for _ in range(length))


def _nested_json(depth, kind, canary):
    if kind == 'array':
        return '[' * depth + json.dumps(canary) + ']' * depth
    if kind == 'object':
        return '{"k":' * depth + json.dumps(canary) + '}' * depth
    half = depth // 2
    return '[{"k":' * half + json.dumps(canary) + '}]' * half


def _make_minimal_config(schema_version=2):
    cfg = {
        'schema_version': schema_version,
        'workflow_owner': 'workflow-craft',
        'integration': {'mode': 'human-serialized', 'require_fresh_base': True, 'base_ref': 'main'},
        'permissions': {
            'auto_commit': False,
            'auto_push': False,
            'auto_publish_handoff': False,
            'auto_merge': False,
        },
        'checks': {},
    }
    if schema_version == 2:
        cfg['development_mode'] = 'personal'
        cfg['project_id'] = 'a' * 32
    else:
        cfg['coordination'] = {
            'provider': 'github',
            'instance_alias': 'gh',
            'base_url': 'https://api.github.com',
            'repository': 'org/repo',
            'assignment': 'human-confirmed',
        }
    return cfg


class HistoricalBugPropertyTests(unittest.TestCase):
    def test_property_deep_json_artifacts_fail_closed_without_echoing_payload(self):
        rng = random.Random(20261102)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for idx in range(36):
                depth = rng.randint(1200, 2200)
                kind = ('array', 'object', 'mixed')[idx % 3]
                canary = f'PRIVATE_CANARY_{idx}_{_random_token(rng, 12)}'
                artifact = root / f'deep-{idx}.json'
                artifact.write_text(_nested_json(depth, kind, canary), encoding='utf-8')
                try:
                    parsed = models.read_json(artifact)
                except models.WorkflowError as exc:
                    self.assertNotIn(canary, str(exc))
                else:
                    self.assertIsInstance(parsed, (list, dict))

            probe = root / 'recursion-probe.json'
            probe.write_text('{"secret": "NEVER_ECHO_THIS"}', encoding='utf-8')
            with patch.object(
                models.json,
                'loads',
                side_effect=RecursionError('NEVER_ECHO_THIS'),
            ):
                with self.assertRaises(models.WorkflowError) as ctx:
                    models.read_json(probe)
                self.assertNotIn('NEVER_ECHO_THIS', str(ctx.exception))

            for idx in range(25):
                canary = f'MALFORMED_CANARY_{idx}_{_random_token(rng, 10)}'
                bad = root / f'malformed-{idx}.json'
                bad.write_text('{"k": "' + canary + '"', encoding='utf-8')
                with self.assertRaises(models.WorkflowError) as ctx:
                    models.read_json(bad)
                self.assertNotIn(canary, str(ctx.exception))

            for depth in (1, 10, 40):
                shallow = root / f'shallow-{depth}.json'
                shallow.write_text(_nested_json(depth, 'array', 'ok'), encoding='utf-8')
                parsed = models.read_json(shallow)
                self.assertIsInstance(parsed, list)

    def test_property_claude_statusline_handles_adversarial_and_deep_stdin(self):
        rng = random.Random(20261031)
        cases = []
        for idx in range(24):
            depth = rng.randint(1200, 2200)
            kind = ('array', 'object', 'mixed')[idx % 3]
            canary = f'STATUS_SECRET_{idx}_{_random_token(rng, 10)}'
            cases.append((canary, _nested_json(depth, kind, canary).encode('utf-8')))
        for raw in (b'', b'{', b'null', b'123', b'"str"', b'[]', b'\xff\xfe', b' ' * (64 * 1024 + 5)):
            cases.append(('__none__', raw))

        for canary, payload in cases:
            fake_stdin = io.TextIOWrapper(io.BytesIO(payload), encoding='utf-8')
            fake_stdout = io.TextIOWrapper(io.BytesIO(), encoding='utf-8')
            with (
                patch.object(sys, 'argv', ['workflow_status.py', '--claude']),
                patch.object(sys, 'stdin', fake_stdin),
                patch.object(sys, 'stdout', fake_stdout),
            ):
                rc = workflow_status.main()
            fake_stdout.flush()
            rendered = fake_stdout.buffer.getvalue().decode('utf-8').strip()
            self.assertEqual(rc, 0)
            self.assertEqual(rendered, 'Workflow: 不可用')
            if canary != '__none__':
                self.assertNotIn(canary, rendered)

    def test_property_tasks_write_preserves_lf_on_crlf_default_runtimes(self):
        rng = random.Random(2026103120)
        native_open = io.open
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for idx in range(50):
                lines = [
                    f'line-{idx}-{row}-{_random_token(rng, 6)}-六七'
                    for row in range(rng.randint(1, 6))
                ]
                record = {
                    'id': idx,
                    'title': lines[0],
                    'items': lines,
                    'nested': {'note': '\n'.join(lines)},
                }
                markdown = '\n'.join(f'- {item}' for item in lines) + '\n'

                outputs = {}
                for default_newline in ('\n', '\r\n'):
                    def platform_open(
                        file, mode='r', buffering=-1, encoding=None,
                        errors=None, newline=None, closefd=True, opener=None,
                        _default=default_newline,
                    ):
                        if 'b' not in mode and any(flag in mode for flag in 'wax'):
                            if newline is None:
                                newline = _default
                        return native_open(
                            file, mode, buffering, encoding, errors,
                            newline, closefd, opener,
                        )

                    with patch('io.open', platform_open):
                        json_path = root / f'rec-{idx}.json'
                        md_path = root / f'rec-{idx}.md'
                        tasks.write(json_path, record)
                        tasks.write(md_path, markdown, text=True)
                        json_bytes = json_path.read_bytes()
                        md_bytes = md_path.read_bytes()
                        self.assertNotIn(b'\r\n', json_bytes)
                        self.assertNotIn(b'\r\n', md_bytes)
                        outputs[default_newline] = (json_bytes, md_bytes)

                self.assertEqual(outputs['\n'], outputs['\r\n'])

    def test_property_relative_path_and_task_ref_reject_traversal_and_invalid_ids(self):
        rng = random.Random(20261208)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            for idx in range(60):
                seg = _random_token(rng, 6)
                bad_paths = (
                    f'../{seg}',
                    f'{seg}/../../escape',
                    f'/{seg}/abs.json',
                    f'{seg}\\windows\\path.json',
                )
                for candidate in bad_paths:
                    with self.assertRaises(models.WorkflowError):
                        models.relative_path(root, candidate)

            config = {'project_id': 'a' * 32}
            for idx in range(40):
                bad_ref = rng.choice([
                    f'local:../{idx}',
                    f'local:UPPER_{idx}',
                    f'local:-lead-{idx}',
                    'issue:0',
                    'pr:-1',
                    f'issue:{idx + 1}',
                    f'local:{"a" * 66}',
                ])
                with self.assertRaises(models.WorkflowError):
                    models.task_ref(config, bad_ref)

    def test_property_http_sha_and_require_change_refs(self):
        """P0-5: ReadOnlyAPI._sha and _require_change_refs reject hostile values without echoing."""
        rng = random.Random(2026120905)
        hex_chars = '0123456789abcdef'
        for idx in range(80):
            good_sha = ''.join(rng.choice(hex_chars) for _ in range(40 if idx % 2 == 0 else 64))
            self.assertEqual(ReadOnlyAPI._sha(good_sha), good_sha)

            canary = f'BADSHA_{idx}_{_random_token(rng, 6)}'
            bad_char = rng.choice(['/', '\\', '?', '#', '%', '\x00', '\r', '\n', '\x1f'])
            bad_sha = f'{canary}{bad_char}tail'
            with self.assertRaises(ProviderError) as ctx:
                ReadOnlyAPI._sha(bad_sha)
            self.assertEqual(ctx.exception.code, 'invalid_response')
            self.assertNotIn(canary, str(ctx.exception))

        for non_str in ('', None, 123, True, ['abc']):
            with self.assertRaises(ProviderError):
                ReadOnlyAPI._sha(non_str)  # type: ignore[arg-type]

        # Valid change refs
        for valid in (
            {},
            {'head': None, 'base': None},
            {'head': {'sha': 'a' * 40}, 'base': {'sha': 'b' * 40}},
            {'head': {'ref': 'feat'}, 'base': {'sha': None}},
        ):
            ReadOnlyAPI._require_change_refs(valid)

        # Invalid change refs
        for bad in (
            {'head': 'not-a-dict'},
            {'base': ['list']},
            {'head': {'sha': ''}},
            {'base': {'sha': 123}},
            {'head': {'sha': True}},
        ):
            with self.assertRaises(ProviderError) as ctx:
                ReadOnlyAPI._require_change_refs(bad)
            self.assertEqual(ctx.exception.code, 'invalid_response')

    def test_property_workspace_safe_remote_redaction_and_idempotency(self):
        """P0-5: workspace.safe_remote strips credentials/queries/fragments and is idempotent."""
        rng = random.Random(2026120906)
        for idx in range(100):
            user = f'u_{_random_token(rng, 6)}'
            secret = f's_{_random_token(rng, 10)}'
            qtok = f'q_{_random_token(rng, 8)}'
            frag = f'f_{_random_token(rng, 8)}'
            host = f'git-{idx}.example.test'
            repo = f'org-{idx}/proj-{idx}.git'
            if idx % 3 == 0:
                raw = f'https://{user}:{secret}@{host}/{repo}?token={qtok}#{frag}'
                expected = f'https://{host}/{repo}'
            elif idx % 3 == 1:
                port = 2200 + (idx % 40)
                raw = f'ssh://{user}:{secret}@{host}:{port}/{repo}?k={qtok}#{frag}'
                expected = f'ssh://{host}:{port}/{repo}'
            else:
                raw = f'{user}@{host}:{repo}?token={qtok}#{frag}'
                expected = f'{host}:{repo}'
            cleaned = workspace.safe_remote(raw)
            self.assertEqual(cleaned, expected)
            for leaked in (user, secret, qtok, frag):
                self.assertNotIn(leaked, cleaned)
            self.assertEqual(workspace.safe_remote(cleaned), cleaned)

        self.assertEqual(workspace.safe_remote('https://user:pass@host:notaport/r.git'), '<invalid remote>')

    def test_property_actors_label_markdown_escaping_and_attributed_rejection(self):
        """P0-5: actors.label escapes Markdown metacharacters and actors.attributed fails closed."""
        rng = random.Random(2026120907)
        md_specials = r'\`*_{}[]<>()!|#'
        for idx in range(60):
            picked = ''.join(rng.choice(md_specials) for _ in range(rng.randint(2, 6)))
            raw_name = f'dev{idx}{picked}end'
            actor = {
                'member': {'status': 'available', 'name': raw_name},
                'platform': {'provider': None, 'status': 'not_configured', 'instance': None, 'data': None},
            }
            rendered = actors.label(actor)
            self.assertIn('(self-reported name; platform identity unverified)', rendered)
            # Every Markdown special char from raw_name must be backslash-escaped in the prefix.
            prefix = rendered.split(' (self-reported name', 1)[0]
            pos = 0
            while pos < len(prefix):
                if prefix[pos] == '\\':
                    self.assertLess(pos + 1, len(prefix))
                    pos += 2
                    continue
                self.assertNotIn(prefix[pos], md_specials, f'unescaped {prefix[pos]!r} in {prefix!r}')
                pos += 1

            # Control chars in member name must be rejected.
            ctrl_ch = rng.choice(['\x00', '\n', '\x7f'])
            bad_ctrl = {
                'member': {'status': 'available', 'name': f'bad{ctrl_ch}name'},
                'platform': {'provider': None, 'status': 'not_configured', 'instance': None, 'data': None},
            }
            self.assertEqual(actors.label(bad_ctrl), 'unknown (platform identity unverified)')

        # Valid attributed actors vs rejected variants
        valid_gh = {
            'platform': {
                'provider': 'github',
                'status': 'observed',
                'instance': 'https://api.github.com',
                'data': {'id': 42, 'login': 'octocat', 'full_name': 'Octo Cat'},
            }
        }
        self.assertTrue(actors.attributed(valid_gh, instance='https://api.github.com', provider='github'))
        self.assertFalse(actors.attributed(valid_gh, instance='https://other.example', provider='github'))
        self.assertFalse(actors.attributed(valid_gh, provider='gitea'))

        for bad_actor in (
            None,
            'not-a-dict',
            {},
            {'platform': {'provider': 'github', 'status': 'not_requested', 'data': {'id': 1, 'login': 'a'}}},
            {'platform': {'provider': 'github', 'status': 'observed', 'data': {'id': True, 'login': 'a'}}},
            {'platform': {'provider': 'github', 'status': 'observed', 'data': {'id': 0, 'login': 'a'}}},
            {'platform': {'provider': 'gitea', 'status': 'observed', 'data': {'id': -1, 'login': 'a'}}},
            {'platform': {'provider': 'cnb', 'status': 'observed', 'data': {'id': 123, 'login': 'a'}}},
            {'platform': {'provider': 'github', 'status': 'observed', 'data': {'id': 1, 'login': '../bad'}}},
            {'platform': {'provider': 'unknown', 'status': 'observed', 'data': {'id': 1, 'login': 'a'}}},
        ):
            self.assertFalse(actors.attributed(bad_actor), f'unexpectedly attributed: {bad_actor!r}')

    def test_regression_bool_as_int_rejected_across_policy_lifecycle_packaging_install(self):
        # 1. policy.validate_config rejects schema_version=True (True == 1 in Python)
        bad_cfg = _make_minimal_config(schema_version=1)
        bad_cfg['schema_version'] = True
        with self.assertRaises(models.WorkflowError):
            policy.validate_config(bad_cfg)

        # 2. lifecycle.validate rejects schema_version=True
        bad_exec = {
            'schema_version': True,
            'state': 'planning',
            'parent': None,
            'history': [{'state': 'planning', 'at': '2026-01-01T00:00:00+00:00', 'actor': {}, 'action': 'create'}],
            'completion': None,
        }
        with self.assertRaises(models.WorkflowError):
            lifecycle.validate(bad_exec)

        # 3 & 4. packaging.load_manifest and install._matches_prior_installation reject bool size
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for bad_size in (True, False):
                manifest_path = root / f'manifest-{bad_size}.json'
                manifest = {
                    'schema': packaging.ARCHIVE_SCHEMA,
                    'artifact': 'workflow-craft-0.1.0.zip',
                    'artifact_sha256': 'a' * 64,
                    'archive_prefix': packaging.SKILL_NAME,
                    'version': '0.1.0',
                    'files': [{'path': 'SKILL.md', 'sha256': 'b' * 64, 'size': bad_size}],
                }
                manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
                with self.assertRaises(packaging.PackagingError):
                    packaging.load_manifest(manifest_path)

                target = root / f'target-{bad_size}'
                target.mkdir()
                (target / 'SKILL.md').write_bytes(b'x' if bad_size else b'')
                marker = {
                    'files': [
                        {
                            'path': 'SKILL.md',
                            'sha256': hashlib.sha256(b'x' if bad_size else b'').hexdigest(),
                            'size': bad_size,
                        }
                    ]
                }
                self.assertFalse(installer._matches_prior_installation(target, marker))

    def test_property_modes_config_text_escapes_del_and_roundtrips_toml(self):
        rng = random.Random(2026120908)
        for idx in range(30):
            tok = _random_token(rng, 5)
            cfg = _make_minimal_config(schema_version=2)
            cfg['checks'] = {
                f'check-{idx}': {
                    'argv': ['echo', f'before\x7fafter-{tok}', '\x7f'],
                    'cwd': '.',
                    'timeout_seconds': 30,
                }
            }
            rendered = modes.config_text(cfg)
            self.assertNotIn('\x7f', rendered)
            parsed = tomllib.loads(rendered)
            self.assertEqual(parsed, cfg)

    def test_property_semver_strict_validation_and_comparison(self):
        for bad in (
            '1.0.0-01',
            '1.0.0-alpha.01',
            '01.0.0',
            '1.00.0',
            '1.0.00',
            '1.0.0-',
            '1.0.0+',
            '1.0',
            'v1.0.0',
            '1.0.0\n',
        ):
            self.assertIsNone(packaging.SEMVER.fullmatch(bad), f'invalid SemVer accepted: {bad!r}')
            with self.assertRaises(packaging.PackagingError):
                packaging.parse_semver(bad)

        ordered = [
            '0.1.0-alpha',
            '0.1.0-alpha.1',
            '0.1.0-alpha.beta',
            '0.1.0-beta',
            '0.1.0-beta.2',
            '0.1.0-beta.11',
            '0.1.0-rc.1',
            '0.1.0',
            '0.1.1',
            '0.2.0',
            '1.0.0-0',
            '1.0.0-01a',
            '1.0.0',
            '2.0.0',
        ]
        for i, left in enumerate(ordered):
            self.assertIsNotNone(packaging.SEMVER.fullmatch(left))
            self.assertEqual(packaging.compare_semver(left, left), 0)
            for j in range(i + 1, len(ordered)):
                right = ordered[j]
                self.assertEqual(packaging.compare_semver(left, right), -1, f'{left} < {right}')
                self.assertEqual(packaging.compare_semver(right, left), 1, f'{right} > {left}')

        self.assertEqual(packaging.compare_semver('1.0.0+build.001', '1.0.0+build.002'), 0)

    @unittest.skipIf(os.name == 'nt', 'symlinks require elevated privileges on Windows')
    def test_tasks_load_evidence_handoff_reject_parent_directory_symlinks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            outside = root / 'outside'
            outside.mkdir()
            (outside / 'task.json').write_text('{}\n', encoding='utf-8')
            (outside / 'handoff.json').write_text('{}\n', encoding='utf-8')
            (outside / 'evidence').mkdir()
            (outside / 'evidence' / 'e.json').write_text('{}\n', encoding='utf-8')

            ref = models.task_ref({'project_id': 'a' * 32}, 'local:demo')
            repo = root / 'repo'
            (repo / '.workflow').mkdir(parents=True)

            # Case 1: .workflow/tasks is a symlink
            (repo / '.workflow' / 'tasks').symlink_to(outside, target_is_directory=True)
            for fn in (tasks.load, tasks.evidence, tasks.latest_handoff):
                with self.assertRaisesRegex(models.WorkflowError, 'symlink'):
                    fn(repo, ref)
            (repo / '.workflow' / 'tasks').unlink()

            # Case 2: .workflow/tasks/local-demo is a symlink
            (repo / '.workflow' / 'tasks').mkdir()
            (repo / '.workflow' / 'tasks' / 'local-demo').symlink_to(outside, target_is_directory=True)
            for fn in (tasks.load, tasks.evidence, tasks.latest_handoff):
                with self.assertRaisesRegex(models.WorkflowError, 'symlink'):
                    fn(repo, ref)

    def test_install_case_insensitive_global_guard_and_downgrade_prevention(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            fake_home = root / 'home'
            fake_home.mkdir()

            # Case-insensitive global target guard (even when tested on Linux via mocked OS check)
            with (
                patch.object(installer.Path, 'home', return_value=fake_home),
                patch.object(installer, '_is_case_insensitive_os', return_value=True),
            ):
                for variant in (
                    '.agents/skills/WORKFLOW-CRAFT',
                    '.AGENTS/SKILLS/WorkFlow-Craft',
                    '.claude/skills/TEAM-WORKFLOW-CRAFT',
                    '.codex/skills/Workflow-Craft',
                ):
                    args = argparse.Namespace(target=fake_home / variant, project=None, host=None)
                    with self.subTest(variant=variant), self.assertRaises(packaging.PackagingError):
                        installer.resolve_target(args)

            # Downgrade prevention under --allow-upgrade
            source = root / 'src'
            runtime = source / 'skills' / 'workflow-craft'
            (runtime / 'scripts').mkdir(parents=True)
            (runtime / 'SKILL.md').write_text('---\nname: workflow-craft\ndescription: x\n---\n', encoding='utf-8')
            (runtime / 'scripts' / 'twc.py').write_text('print("ok")\n', encoding='utf-8')
            (source / 'LICENSE').write_text('MIT\n', encoding='utf-8')

            (source / 'VERSION').write_text('0.2.0\n', encoding='utf-8')
            v2_zip, v2_man, _ = packaging.create_artifact(source, root / 'out-v2')
            (source / 'VERSION').write_text('0.1.0\n', encoding='utf-8')
            v1_zip, v1_man, _ = packaging.create_artifact(source, root / 'out-v1')
            (source / 'VERSION').write_text('0.2.0-rc.1\n', encoding='utf-8')
            rc_zip, rc_man, _ = packaging.create_artifact(source, root / 'out-rc')
            (source / 'VERSION').write_text('0.3.0\n', encoding='utf-8')
            v3_zip, v3_man, _ = packaging.create_artifact(source, root / 'out-v3')

            target = root / 'installed'
            manifest2, files2, sha2 = packaging.read_artifact(v2_zip, v2_man)
            marker2 = packaging.install_marker(manifest2, sha2)
            installer.apply_install(target, files2, marker2, 'install', None)

            for down_zip, down_man in ((v1_zip, v1_man), (rc_zip, rc_man)):
                down_m, down_f, down_sha = packaging.read_artifact(down_zip, down_man)
                down_marker = packaging.install_marker(down_m, down_sha)
                with self.assertRaisesRegex(packaging.PackagingError, 'downgrade'):
                    installer.plan_install(target, down_f, down_marker, down_m['version'], allow_upgrade=True)

            # True upgrade 0.2.0 -> 0.3.0 is allowed
            up_m, up_f, up_sha = packaging.read_artifact(v3_zip, v3_man)
            up_marker = packaging.install_marker(up_m, up_sha)
            self.assertEqual(
                installer.plan_install(target, up_f, up_marker, up_m['version'], allow_upgrade=True),
                'upgrade',
            )


if __name__ == '__main__':
    unittest.main()
