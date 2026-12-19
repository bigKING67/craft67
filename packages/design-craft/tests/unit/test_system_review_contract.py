from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

from tests.bash_support import bash_command


REPO_ROOT = Path(__file__).resolve().parents[2]
SKILL_ROOT = REPO_ROOT / "skills/design-craft"
AUDIT_SCRIPT = SKILL_ROOT / "scripts/design_craft_audit.sh"
PASS_SCRIPT = SKILL_ROOT / "scripts/design_craft_pass.sh"


def read(relative_path: str) -> str:
    return (REPO_ROOT / relative_path).read_text(encoding="utf-8")


class SystemReviewContractTests(unittest.TestCase):
    def test_verification_protocol_and_skill_enforce_tool_first_evidence(self) -> None:
        skill = read("skills/design-craft/SKILL.md")
        verification = read("skills/design-craft/references/verification-protocol.md")

        self.assertIn("design_craft_detect.sh", skill)
        self.assertIn("--full-json", skill)
        self.assertIn("--audit-physical-defects", skill)
        self.assertIn("Never fabricate evidence", skill)
        for field in (
            "L0 Static",
            "L1 Contextual",
            "L2 Browser",
            "L3 Resilient",
            "L4 Before/After",
            "<= 88",
        ):
            self.assertIn(field, verification)

    def test_audit_cli_mode_defines_inventories_matrix_ledger_and_signoff(self) -> None:
        audit_script = read("skills/design-craft/scripts/design_craft_audit.sh")

        for required_fragment in (
            "surface/route inventory",
            "semantic component-family",
            "unified finding ledger",
            "component-family x state x theme matrix",
            "before reading a builder summary",
            "acceptable adaptation",
            "resolved, partial, or unresolved",
            "pass, blocked, or incomplete",
        ):
            self.assertIn(required_fragment, audit_script)

    def test_cli_accepts_system_review_mode(self) -> None:
        result = subprocess.run(
            bash_command(
                PASS_SCRIPT,
                "--target",
                str(SKILL_ROOT),
                "--mode",
                "system-review",
                "--skip-route",
                "--skip-detector",
                "--skip-score",
            ),
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("== design-craft system-review ==", result.stdout)
        self.assertIn("surface/route inventory", result.stdout)
        self.assertIn("component-family x state x theme matrix", result.stdout)
        self.assertIn("pass, blocked, or incomplete", result.stdout)

        help_result = subprocess.run(
            bash_command(PASS_SCRIPT, "--help"),
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("system-review", help_result.stdout)

    def test_cli_still_rejects_unknown_mode(self) -> None:
        result = subprocess.run(
            bash_command(AUDIT_SCRIPT, "--mode", "system-review-unknown"),
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 2)
        self.assertIn("Unknown mode: system-review-unknown", result.stderr)

    def test_golden_case_blocks_confirmed_same_family_drift(self) -> None:
        fixture = read("evals/product-ui-taste/system-consistency-toolbar/input.md")
        expected = read(
            "evals/product-ui-taste/system-consistency-toolbar/review.expected.md"
        )

        self.assertIn("project-neutral textual fixture", fixture)
        self.assertIn("selection checkbox is a separate semantic", fixture)
        self.assertIn("compact utility action", fixture)
        self.assertIn("Target-size and default border/background", fixture)
        self.assertIn("F-01", expected)
        self.assertIn("F-02", expected)
        self.assertGreaterEqual(expected.count("P1"), 2)
        self.assertIn("`blocked`", expected)
        self.assertIn("Missing Dark-theme evidence", expected)

    def test_governance_registers_reference_fixture_test_and_smoke(self) -> None:
        required = json.loads(
            read("contracts/validation/required-files.json")
        )["files"]
        for path in (
            "skills/design-craft/references/verification-protocol.md",
            "evals/product-ui-taste/system-consistency-toolbar/input.md",
            "evals/product-ui-taste/system-consistency-toolbar/review.expected.md",
            "tests/unit/test_system_review_contract.py",
        ):
            self.assertIn(path, required)

        makefile = read("Makefile")
        score = read("scripts/design_craft_score.py")
        source_map = read("docs/source-map.md")
        self.assertIn("system-review:", makefile)
        self.assertIn("release-gate-source:", makefile)
        self.assertIn("critique prototype system-review motion", makefile)
        self.assertIn("system_review_smoke", score)
        self.assertIn("system-consistency-toolbar", source_map)


if __name__ == "__main__":
    unittest.main()
