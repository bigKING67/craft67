"""Unit and contract tests for generative UI implementation benchmarks."""

from __future__ import annotations

import unittest

from tools.design_craft.evaluation.generative import evaluate_suite
from tools.design_craft.repo import REPO_ROOT


class GenerativeEvalTests(unittest.TestCase):
    def test_generative_benchmark_suite_passes_red_green_and_live_browser_evidence(self) -> None:
        report = evaluate_suite(REPO_ROOT, require_browser_evidence=True)
        self.assertTrue(report["ok"], report["errors"])
        self.assertEqual(report["case_count"], 3)
        for case in report["cases"]:
            self.assertGreater(case["baseline_high_medium"], 0, case["case_id"])
            self.assertEqual(case["reference_high_medium"], 0, case["case_id"])
            self.assertEqual(
                case["browser_viewports_verified"],
                ["desktop", "mobile"],
                case["case_id"],
            )


if __name__ == "__main__":
    unittest.main()
