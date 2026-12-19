import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location('eval_verify_cost', SCRIPTS / 'eval_verify_cost.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class VerifyCostTests(unittest.TestCase):
    def test_trace_counts_only_git_start_events(self):
        events = [{'event': 'start', 'argv': ['git', 'ls-files', '--stage']},
                  {'event': 'start', 'argv': ['git.exe', 'status', '--porcelain']},
                  {'event': 'exit', 'argv': ['git', 'status']},
                  {'event': 'start', 'argv': ['python', 'status']}]
        with tempfile.TemporaryDirectory() as tmp:
            trace = Path(tmp) / 'trace'
            trace.write_text('\n'.join(map(json.dumps, events)), encoding='utf-8')
            self.assertEqual(module.trace_counts(trace), {'git_processes': 2, 'ls_files': 1, 'status': 1})
            trace.write_text(json.dumps(events[0]), encoding='utf-8')
            with self.assertRaisesRegex(RuntimeError, 'Trace2'):
                module.trace_counts(trace)

    def test_summary_uses_median(self):
        rows = [dict(elapsed_ms=n, checks=2) for n in (1, 9, 3)]
        self.assertEqual(module.summarize(rows)['elapsed_ms'], 3)


if __name__ == '__main__':
    unittest.main()
