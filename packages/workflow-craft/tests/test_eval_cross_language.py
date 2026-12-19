"""Offline harness contracts, without requiring Node or Git history."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_cross_language as cross


class CrossLanguageTests(unittest.TestCase):
    def test_historical_content_requires_exact_digest(self):
        blob = b'pinned source'
        with patch.object(cross.m, 'execute', return_value=blob) as call:
            self.assertEqual(cross.historical('some/path', 'abc', hashlib.sha256(blob).hexdigest()), blob)
            self.assertIn('--no-replace-objects', call.call_args.args[1])
            with self.assertRaises(RuntimeError):
                cross.historical('some/path', 'abc', '0' * 64)

    def test_score_copies_only_task_sources_and_checks_denominator(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / 'doc_check.py').write_text('source')
            (repo / 'md_structure.py').write_text('support')
            def execute(directory, command):
                self.assertEqual({p.name for p in directory.iterdir()}, {'doc_check.py', 'md_structure.py', 'score.py'})
                self.assertEqual(command[1:3], ['-I', '-B'])
                return b'4 8'
            with patch.object(cross.m, 'execute', side_effect=execute):
                self.assertEqual(cross.score(repo, 'headings'), dict(passed=4, total=8))
            with patch.object(cross.m, 'execute', return_value=b'4 5'):
                with self.assertRaises(RuntimeError):
                    cross.score(repo, 'headings')

    def test_failure_hides_exception_detail(self):
        with patch.object(cross, 'run_case', side_effect=RuntimeError('private content')):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(cross.main(), 1)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload, {'status': 'failed', 'error': 'RuntimeError'})
        self.assertNotIn('private content', out.getvalue())

    def test_os_error_reports_only_stage_case_and_errno(self):
        with patch.object(cross, 'run_case', side_effect=OSError(5, 'private detail', '/private/path')):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(cross.main(), 1)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload, dict(status='failed', error='OSError', stage='run_case', case='clip', errno=5))

    def test_invalid_case_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(KeyError):
                cross.prepare(Path(tmp), 'unknown')
            self.assertEqual(list(Path(tmp).iterdir()), [])


if __name__ == '__main__':
    unittest.main()
