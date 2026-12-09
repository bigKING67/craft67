#!/usr/bin/env python3
"""Deterministic seeded property tests for root infrastructure scripts and fixed counterexamples."""

from __future__ import annotations

import ast
import importlib.util
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import guardrails  # noqa: E402
import proof_report  # noqa: E402
import prove_invariants  # noqa: E402
import versions  # noqa: E402


def _load_script(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class RootBugPropertyTests(unittest.TestCase):
    def test_guardrails_forbid_imports_catches_from_pkg_import_submod(self):
        rng = random.Random(20261209)
        for _ in range(50):
            pkg = f"pkg_{rng.randint(0, 9)}"
            sub = f"sub_{rng.randint(0, 9)}"
            src = f"from {pkg} import {sub}\n"
            parsed = {"a.py": (ast.parse(src), src.splitlines())}
            rules = [{"name": "no-sub", "files": ["*.py"], "forbidImports": [f"{pkg}.{sub}"]}]
            errors = guardrails.check_import_boundaries(parsed, rules)
            self.assertEqual(len(errors), 1, f"missed forbidden from-import: {src}")

    def test_guardrails_js_imports_resist_regex_templates_whitespace_and_bare_builtins(self):
        rng = random.Random(20261210)
        for _ in range(60):
            target = f"forbidden-{rng.randint(0, 99)}"
            variants = [
                f'const re = /[/*]/;\nimport x from "{target}";\n',
                f'const s = `${{await import("{target}")}}`;\n',
                f'import{{a,b}}from"{target}";\n',
                f'import"{target}";\n',
                f'import("{target}", {{ with: {{ type: "json" }} }});\n',
            ]
            for code in variants:
                specs = [spec for _ln, spec in guardrails._iter_js_imports(code)]
                self.assertIn(target, specs, f"missed JS import in:\n{code}")
                self.assertEqual(guardrails._strip_js_non_code(code).count("\n"), code.count("\n"))

        decoy = 'const msg = "require(\'evil\')"; // import x from "nope"\n/* import "nope2" */\n'
        self.assertEqual(guardrails._iter_js_imports(decoy), [])

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            js_imports = {"a.mjs": [(1, "fs"), (2, "node:path")]}
            errs = guardrails.check_js_import_boundaries(
                root, js_imports, [{"name": "no-node", "files": ["*.mjs"], "allowNodeBuiltins": False}]
            )
            self.assertEqual(len(errs), 2, errs)

    def test_guardrails_complexity_finds_nested_defs_and_preserves_property_max(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            branches = "\n".join(f"        if x == {i}: return {i}" for i in range(22))
            src = (
                "if True:\n"
                "    def hidden(x):\n"
                f"{branches}\n"
                "        return 0\n\n"
                "class Box:\n"
                "    @property\n"
                "    def prop(self):\n"
                + "\n".join(f"        if self == {i}: return {i}" for i in range(21))
                + "\n        return 0\n"
                "    @prop.setter\n"
                "    def prop(self, v):\n"
                "        self._v = v\n"
            )
            (root / "m.py").write_text(src, encoding="utf-8")
            measured = guardrails._measure_complexities(root, ["m.py"])
            self.assertIn(("m.py", "hidden"), measured)
            self.assertGreater(measured[("m.py", "hidden")], 20)
            self.assertGreater(measured[("m.py", "Box.prop")], 20)

    def test_guardrails_recursive_skill_reference_orphan_detection(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "skills/demo/references/sub").mkdir(parents=True)
            (root / "skills/demo/SKILL.md").write_text("# Demo\nSee `references/sub/used.md`.\n", encoding="utf-8")
            (root / "skills/demo/references/sub/used.md").write_text("ok\n", encoding="utf-8")
            (root / "skills/demo/references/sub/orphan.md").write_text("orphan\n", encoding="utf-8")
            errs = guardrails._check_orphaned_skill_references(root, "skills/demo")
            self.assertEqual(errs, ["skills/demo/references/sub/orphan.md: orphaned Skill reference"])

    def test_proof_report_semver_tag_ordering_properties(self):
        rng = random.Random(20261211)
        for _ in range(100):
            maj, minor, patch = rng.randint(0, 9), rng.randint(0, 9), rng.randint(0, 9)
            release = f"pkg/v{maj}.{minor}.{patch}"
            pre = f"pkg/v{maj}.{minor}.{patch}-alpha.{rng.randint(1, 9)}"
            self.assertEqual(proof_report._latest_package_tag({release, pre}, "pkg"), release)
            higher_build = f"pkg/v{maj}.{minor}.{patch + 1}+build.{rng.randint(1, 99)}"
            self.assertEqual(proof_report._latest_package_tag({release, higher_build}, "pkg"), higher_build)

    def test_verify_layout_rejects_bool_schema_and_case_insensitive_pyc(self):
        layout = _load_script("verify_layout_prop", "verify-layout.py")
        rng = random.Random(20261212)
        for ext in (".pyc", ".PYC", ".PyO", ".pyo"):
            path = f"packages/demo/mod_{rng.randint(0, 99)}{ext}"
            self.assertTrue(layout._tracked_hygiene_errors([path]), path)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "catalog.json").write_text(json.dumps({"schema_version": True, "packages": []}), encoding="utf-8")
            with self.assertRaises(ValueError):
                layout.inspect_layout(root)

    def test_versions_detects_skill_version_mirror_drift_and_malformed_json(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pkg_dir = root / "packages/demo"
            (pkg_dir / "skills/demo").mkdir(parents=True)
            (pkg_dir / "VERSION").write_text("1.2.3\n", encoding="utf-8")
            (pkg_dir / "skills/demo/VERSION").write_text("1.2.2\n", encoding="utf-8")
            entry = {"name": "demo", "path": "packages/demo", "version_source": {"path": "VERSION", "format": "text"}}
            _, errs = versions.inspect_package(root, entry)
            self.assertTrue(any("skills/demo/VERSION" in e for e in errs), errs)

            (pkg_dir / "package.json").write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                versions.inspect_package(root, entry)

    def test_check_fails_closed_when_guardrails_contract_missing(self):
        check_mod = _load_script("check_mod_prop", "check.py")
        with tempfile.TemporaryDirectory() as td:
            orig_root = check_mod.ROOT
            try:
                check_mod.ROOT = Path(td)
                rc = check_mod._run_guardrails([], {})
                self.assertNotEqual(rc, 0)
            finally:
                check_mod.ROOT = orig_root

    def test_formal_invariant_proof_suite_passes_all_10(self):
        report = prove_invariants.run_all()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["proved"], 10)
        self.assertEqual(report["total"], 10)
        self.assertGreater(report["total_cases"], 50000)

    def test_guardrails_pruned_walk_is_fast_and_clean(self):
        completed = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts/guardrails.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)


if __name__ == "__main__":
    unittest.main()
