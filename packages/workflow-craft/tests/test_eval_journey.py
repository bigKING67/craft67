"""Negative controls for long-task conflict replay."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eval_journey


class JourneyTests(unittest.TestCase):
    def test_correct_totals_with_duplicate_config_reads_do_not_meet_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            eval_journey.write(root / 'service.py', eval_journey.RESOLVED)
            read = "import json\nfrom pathlib import Path\nr = json.loads(Path('rules.json').read_bytes())\n"
            eval_journey.write(root / 'discount.py', read +
                               "def discount(a): return r['discount'] if a >= r['discount_at'] else 0\n")
            eval_journey.write(root / 'shipping.py', read +
                               "def shipping(a): return r['shipping'] if a < r['free_shipping_at'] else 0\n")
            self.assertEqual(eval_journey.score(root), dict(passed=780, total=780, reads_per_process=[2, 2, 2]))
            self.assertFalse((root / 'rules.json').exists())

    def test_conflict_view_rejects_missing_paths_and_unsafe_actions(self):
        valid = {'conflicts': {'code': ['service.py'], 'task_metadata': []},
                 'next_actions': ['resolve_git_conflicts_before_verification']}
        self.assertTrue(eval_journey.check_conflict_view(valid))
        for action in ('verify: business', 'commit_code_changes_with_pathspec'):
            self.assertFalse(eval_journey.check_conflict_view(dict(valid, next_actions=valid['next_actions'] + [action])))
        self.assertFalse(eval_journey.check_conflict_view(dict(valid, conflicts={'code': [], 'task_metadata': []})))
        self.assertFalse(eval_journey.check_conflict_view(dict(valid, next_actions=[])))

    def test_failure_exit_never_prints_exception_detail(self):
        with patch.object(eval_journey, 'replay', side_effect=RuntimeError('sensitive synthetic text')):
            with contextlib.redirect_stdout(io.StringIO()) as captured:
                self.assertEqual(eval_journey.main(), 1)
        self.assertEqual(json.loads(captured.getvalue())['status'], 'failed')
        self.assertNotIn('sensitive synthetic text', captured.getvalue())
