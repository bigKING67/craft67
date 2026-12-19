from __future__ import annotations

import json
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


def read(relative_path: str) -> str:
    return (REPO_ROOT / relative_path).read_text(encoding="utf-8")


def read_compact(relative_path: str) -> str:
    return " ".join(read(relative_path).split())


class DataVisualizationContractTests(unittest.TestCase):
    def test_chart_diagnostic_intent_and_encoding_integrity(self) -> None:
        visual = read_compact("skills/design-craft/references/visual-and-surfaces.md")

        for fragment in (
            "Every chart must answer one named diagnostic question",
            "zero baseline for bar charts",
            "label units and comparison windows",
            "without relying on color alone",
            "Zero-baseline math",
            "overflow-x: auto",
        ):
            self.assertIn(fragment, visual)

    def test_browser_validation_checks_physical_and_state_bounds(self) -> None:
        verification = read_compact(
            "skills/design-craft/references/verification-protocol.md"
        )

        for fragment in (
            "--audit-physical-defects",
            "scrollWidth <= clientWidth",
            "L0 Static",
            "never claim runtime",
            "CLS <= 0.1",
        ):
            self.assertIn(fragment, verification)

    def test_restricted_reference_has_fixed_provenance_without_payload(self) -> None:
        source_map = read_compact("docs/source-map.md")

        for fragment in (
            "https://github.com/larashero3-dotcom/lieflat-charts",
            "475c9b67ead1f3d63bda73a94b9bf339e9d5c0b6",
            "PolyForm Noncommercial License 1.0.0",
            "not an upstream submodule, code dependency",
            "No source, templates, catalogs, tokens, media, or runtime",
        ):
            self.assertIn(fragment, source_map)

    def test_governance_registers_contract_test(self) -> None:
        required = json.loads(
            read("contracts/validation/required-files.json")
        )["files"]

        self.assertIn("tests/unit/test_data_visualization_contract.py", required)
        self.assertIn("docs/source-map.md", required)


if __name__ == "__main__":
    unittest.main()
