"""Randomized property tests derived from historical workflow-craft bug classes.

Covers:
- c0f7d4e: deeply nested JSON artifacts fail closed as WorkflowError without echoing payload.
- 2c3412c: deeply nested / malformed Claude statusline JSON never crashes with RecursionError.
- 5604e56: tasks.write() produces identical UTF-8 LF bytes even on CRLF-default runtimes.
- Path/task-identifier boundary safety under adversarial randomized inputs.
"""
import io
import json
from pathlib import Path
import random
import string
import sys
import tempfile
import unittest
from unittest.mock import patch

RUNTIME = Path(__file__).resolve().parents[1] / 'skills/workflow-craft/scripts'
if str(RUNTIME) not in sys.path:
    sys.path.insert(0, str(RUNTIME))

from twc_lib import models, tasks  # noqa: E402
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
                # On Python 3.11-3.13 json.loads raises RecursionError (converted to WorkflowError);
                # on Python 3.14+ json.loads parses iteratively without RecursionError.
                # In all cases, unhandled RecursionError is forbidden and errors never echo payload.
                try:
                    parsed = models.read_json(artifact)
                except models.WorkflowError as exc:
                    self.assertNotIn(canary, str(exc))
                else:
                    self.assertIsInstance(parsed, (list, dict))

            # Directly verify the RecursionError -> WorkflowError boundary across all Python versions.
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

            # Malformed randomized JSON artifacts must always fail closed without echoing content.
            for idx in range(25):
                canary = f'MALFORMED_CANARY_{idx}_{_random_token(rng, 10)}'
                bad = root / f'malformed-{idx}.json'
                bad.write_text('{"k": "' + canary + '"', encoding='utf-8')
                with self.assertRaises(models.WorkflowError) as ctx:
                    models.read_json(bad)
                self.assertNotIn(canary, str(ctx.exception))

            # Positive control: shallow nested JSON round-trips cleanly.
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
                    f'issue:{idx + 1}',  # platform ref without coordination config
                    f'local:{"a" * 66}',
                ])
                with self.assertRaises(models.WorkflowError):
                    models.task_ref(config, bad_ref)


if __name__ == '__main__':
    unittest.main()
