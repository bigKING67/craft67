from __future__ import annotations

import json
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


def read(relative_path: str) -> str:
    return (REPO_ROOT / relative_path).read_text(encoding="utf-8")


class ComponentPrimitiveContractTests(unittest.TestCase):
    def test_primitive_selection_preserves_project_authority(self) -> None:
        contract = read(
            "skills/design-craft/references/design-system-and-css.md"
        )

        self.assertIn("keep | adopt | migrate | defer", contract)
        self.assertIn("package.json", contract)
        self.assertIn("healthy existing UI primitives", contract)
        self.assertIn("never install a large dependency for simple native behavior", contract)

    def test_existing_radix_case_repairs_the_system_before_migration(self) -> None:
        fixture = read(
            "evals/product-ui-taste/component-primitive-selection/input.md"
        )
        expected = read(
            "evals/product-ui-taste/component-primitive-selection/decision.expected.md"
        )

        self.assertIn("existing Radix project", fixture)
        self.assertIn("`decision`: `keep`", expected)
        self.assertIn("shared compact-action component", expected)
        self.assertIn("no primitive-level blocker is confirmed", expected)

    def test_new_project_allows_evidence_backed_base_ui_adoption(self) -> None:
        fixture = read(
            "evals/product-ui-taste/component-primitive-selection/input.md"
        )
        expected = read(
            "evals/product-ui-taste/component-primitive-selection/decision.expected.md"
        )

        self.assertIn("new project without authority", fixture)
        self.assertIn("`decision`: `defer`", expected)
        self.assertIn("Base UI is an allowed `adopt` result", expected)
        self.assertIn("it is not the predetermined answer", expected)

    def test_existing_base_ui_case_uses_real_project_contract(self) -> None:
        fixture = read(
            "evals/product-ui-taste/component-primitive-selection/input.md"
        )
        expected = read(
            "evals/product-ui-taste/component-primitive-selection/decision.expected.md"
        )

        self.assertIn("existing Base UI project", fixture)
        self.assertIn("installed Base UI version's real origin/positioning", expected)
        self.assertIn("focus, dismissal, keyboard, Reduced Motion", expected)
        self.assertIn("copied demo CSS", expected)

    def test_governance_registers_reference_fixture_test_and_route(self) -> None:
        required = json.loads(
            read("contracts/validation/required-files.json")
        )["files"]
        for path in (
            "skills/design-craft/references/design-system-and-css.md",
            "evals/product-ui-taste/component-primitive-selection/input.md",
            "evals/product-ui-taste/component-primitive-selection/decision.expected.md",
            "tests/unit/test_component_primitive_contract.py",
        ):
            self.assertIn(path, required)

        skill = read("skills/design-craft/SKILL.md")
        matrix = read("docs/emilkowalski-absorption.md")
        self.assertIn("design-system-and-css.md", skill)
        self.assertIn("Base UI primitive-specific application", matrix)


if __name__ == "__main__":
    unittest.main()
