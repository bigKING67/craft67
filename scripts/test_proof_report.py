from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import proof_report  # noqa: E402


class ProofReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = proof_report.build_proof_report(proof_report.ROOT)

    def test_build_proof_report_covers_all_catalog_packages_and_layers(self) -> None:
        report = self.report
        self.assertEqual(report["schema"], proof_report.SCHEMA)
        self.assertTrue(report["ok"], report)
        summary = report["summary"]
        self.assertEqual(summary["packages"], 13)
        self.assertEqual(summary["skills"], 21)
        self.assertTrue(summary["layout_ok"])
        self.assertTrue(summary["version_parity_ok"])
        self.assertTrue(summary["l2_ok"])
        self.assertEqual(summary["l2_guardrail_scopes"], 14)
        self.assertGreaterEqual(summary["l2_scanned_files"], 1100)
        self.assertEqual(summary["l3_mutation_packages"], 13)
        self.assertGreaterEqual(summary["l3_mutants_configured"], 254)
        self.assertEqual(
            summary["l3_mutants_configured"],
            sum(row["l3_mutation"]["mutant_count"] for row in report["packages"]),
        )
        self.assertTrue(summary["l3_all_baseline_gated"])
        self.assertEqual(summary["l4_dst_packages"], 13)

        by_name = {row["name"]: row for row in report["packages"]}
        for pkg, min_mutants in (
            ("workflow-craft", 55),
            ("review-craft", 22),
            ("reverse-craft", 18),
            ("money-craft", 22),
            ("browser67", 25),
            ("whoami", 40),
            ("design-craft", 19),
            ("commerce-growth-os", 18),
            ("3d-craft", 14),
            ("agent-context-craft", 12),
            ("drama-craft", 12),
            ("write-craft", 12),
            ("creative-craft", 18),
        ):
            with self.subTest(package=pkg):
                l3 = by_name[pkg]["l3_mutation"]
                self.assertTrue(l3["configured"])
                self.assertGreaterEqual(l3["mutant_count"], min_mutants)
                self.assertTrue(l3["baseline_gated"])
                self.assertTrue(l3["wired_in_checks"])

        for pkg in (
            "workflow-craft",
            "review-craft",
            "reverse-craft",
            "money-craft",
            "browser67",
            "whoami",
            "design-craft",
            "commerce-growth-os",
            "3d-craft",
            "agent-context-craft",
            "drama-craft",
            "write-craft",
            "creative-craft",
        ):
            with self.subTest(dst_package=pkg):
                self.assertTrue(by_name[pkg]["l4_dst"]["configured"])
                self.assertTrue(by_name[pkg]["l4_dst"]["files"])

    def test_render_markdown_and_output_append(self) -> None:
        markdown = proof_report.render_markdown(self.report)
        self.assertIn("## craft67 Review Proof Matrix (PASS)", markdown)
        self.assertIn("`review-craft`", markdown)
        self.assertIn("22 mutants (wired)", markdown)
        self.assertIn("Scope boundary", markdown)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "summary.md"
            out_path.write_text("# Header\n", encoding="utf-8")
            with patch.object(proof_report, "build_proof_report", return_value=self.report):
                rc = proof_report.main([
                    "--format", "markdown",
                    "--output", str(out_path),
                    "--append",
                    "--check",
                ])
            self.assertEqual(rc, 0)
            written = out_path.read_text(encoding="utf-8")
            self.assertTrue(written.startswith("# Header\n## craft67 Review Proof Matrix (PASS)"))

    def test_tag_cell_handles_shallow_untagged_and_tagged(self) -> None:
        self.assertEqual(
            proof_report._tag_cell({"expected_tag": "a/v1.0.0", "tag_present": True, "latest_tag": "a/v1.0.0"}),
            "`a/v1.0.0`",
        )
        self.assertEqual(
            proof_report._tag_cell({"expected_tag": "a/v1.0.0", "tag_present": None, "latest_tag": None}),
            "uninspected (shallow)",
        )
        self.assertEqual(
            proof_report._tag_cell({"expected_tag": "a/v1.1.0", "tag_present": False, "latest_tag": "a/v1.0.0"}),
            "untagged (latest `a/v1.0.0`)",
        )

    def test_cli_json_output_is_valid_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "proof.json"
            with patch.object(proof_report, "build_proof_report", return_value=self.report):
                rc = proof_report.main(["--format", "json", "--output", str(out_path), "--check"])
            self.assertEqual(rc, 0)
            payload = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(payload["schema"], proof_report.SCHEMA)
            self.assertTrue(payload["ok"])


if __name__ == "__main__":
    unittest.main()
