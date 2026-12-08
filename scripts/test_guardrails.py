#!/usr/bin/env python3
"""Unit and negative-fixture tests for craft67 L2 static guardrails."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import guardrails  # noqa: E402


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class GuardrailsTests(unittest.TestCase):
    def test_import_boundaries_catch_forbidden_non_stdlib_and_relative_escape(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write(repo / "pkg/leaf.py", "import requests\nfrom .other import x\nprint(requests, x)\n")
            _write(repo / "pkg/other.py", "x = 1\n")
            contract = {
                "schema": "craft67.static-guardrails.v1",
                "scopes": [
                    {
                        "name": "demo",
                        "path": ".",
                        "pythonRoots": ["pkg"],
                        "importBoundaries": [
                            {
                                "name": "leaf-only",
                                "files": ["pkg/leaf.py"],
                                "stdlibOnly": True,
                                "allowRelativeModules": [],
                            }
                        ],
                    }
                ],
            }
            report = guardrails.evaluate_contract(repo, contract)
            self.assertFalse(report["ok"])
            errs = report["scopes"][0]["importBoundaryErrors"]
            self.assertTrue(any("non-stdlib import 'requests'" in e for e in errs))
            self.assertTrue(any("relative import '.other' outside boundary" in e for e in errs))

    def test_dead_code_catches_unused_import_private_def_unreachable_orphan_and_skill_ref(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write(
                repo / "rt/main.py",
                "import os\nimport json\n\n"
                "def _dead_helper():\n    return 1\n\n"
                "def run():\n    return json.dumps({'ok': True})\n    x = 2\n",
            )
            _write(repo / "rt/orphan.py", "def never_used():\n    return 0\n")
            _write(repo / "skill/SKILL.md", "# Demo\nSee [kept](references/kept.md).\n")
            _write(repo / "skill/references/kept.md", "Kept.\n")
            _write(repo / "skill/references/orphan.md", "Unreferenced.\n")
            contract = {
                "schema": "craft67.static-guardrails.v1",
                "scopes": [
                    {
                        "name": "demo",
                        "path": ".",
                        "pythonRoots": ["rt"],
                        "runtimeRoots": ["rt"],
                        "entrypoints": ["rt/main.py"],
                        "skillRoot": "skill",
                        "deadCode": {
                            "unusedImports": True,
                            "unusedPrivateDefs": True,
                            "unreachableStatements": True,
                            "orphanedModules": True,
                            "orphanedSkillReferences": True,
                        },
                    }
                ],
            }
            report = guardrails.evaluate_contract(repo, contract)
            self.assertFalse(report["ok"])
            errs = report["scopes"][0]["deadCodeErrors"]
            self.assertTrue(any("unused import 'os'" in e for e in errs))
            self.assertTrue(any("unused private definition '_dead_helper'" in e for e in errs))
            self.assertTrue(any("unreachable statement" in e for e in errs))
            self.assertTrue(any("rt/orphan.py: orphaned runtime module" in e for e in errs))
            self.assertTrue(any("skill/references/orphan.md: orphaned Skill reference" in e for e in errs))

    def test_complexity_enforces_default_ceiling_and_ratchet_down_debt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write(
                repo / "src/mod.py",
                "def simple(x):\n    return x + 1\n\n"
                "def branchy(a, b, c, d):\n"
                "    if a:\n        return 1\n"
                "    if b:\n        return 2\n"
                "    if c:\n        return 3\n"
                "    if d:\n        return 4\n"
                "    return 0\n",
            )
            contract = {
                "schema": "craft67.static-guardrails.v1",
                "scopes": [
                    {
                        "name": "demo",
                        "path": ".",
                        "pythonRoots": ["src"],
                        "complexity": {
                            "roots": ["src"],
                            "defaultMaximum": 3,
                            "ceilings": [],
                            "debtExceptions": [
                                {
                                    "path": "src/mod.py",
                                    "function": "branchy",
                                    "observed": 8,
                                    "reason": "Stale higher debt must be tightened.",
                                }
                            ],
                        },
                    }
                ],
            }
            report = guardrails.evaluate_contract(repo, contract)
            self.assertFalse(report["ok"])
            errs = report["scopes"][0]["complexityErrors"]
            self.assertTrue(any("improved to 5 (< 8)" in e for e in errs))

            # Exact observed debt passes
            contract["scopes"][0]["complexity"]["debtExceptions"][0]["observed"] = 5
            ok_report = guardrails.evaluate_contract(repo, contract)
            self.assertTrue(ok_report["ok"])

    def test_noqa_and_string_type_annotations_avoid_false_positives(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write(
                repo / "src/typed.py",
                "from __future__ import annotations\n"
                "import sys  # noqa: F401\n"
                "from pathlib import Path\n\n"
                "def helper(p: 'Path') -> str:\n    return str(p)\n",
            )
            contract = {
                "schema": "craft67.static-guardrails.v1",
                "scopes": [
                    {
                        "name": "demo",
                        "path": ".",
                        "pythonRoots": ["src"],
                        "deadCode": {"unusedImports": True, "unusedPrivateDefs": True},
                    }
                ],
            }
            report = guardrails.evaluate_contract(repo, contract)
            self.assertTrue(report["ok"], json.dumps(report, indent=2))

    def test_dunder_all_reexports_and_backtick_multi_skill_refs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write(
                repo / "src/facade.py",
                "from json import dumps, loads\n"
                "import os\n"
                "__all__ = ['dumps']\n"
                "def call(x):\n    return loads(x)\n",
            )
            _write(repo / "skills/a/SKILL.md", "Read `references/guide.md`.\n")
            _write(repo / "skills/a/references/guide.md", "Guide.\n")
            _write(repo / "skills/b/SKILL.md", "See [used](references/used.md).\n")
            _write(repo / "skills/b/references/used.md", "Used.\n")
            _write(repo / "skills/b/references/stale.md", "Stale.\n")
            contract = {
                "schema": "craft67.static-guardrails.v1",
                "scopes": [
                    {
                        "name": "demo",
                        "path": ".",
                        "pythonRoots": ["src"],
                        "skillRoots": ["skills/a", "skills/b"],
                        "deadCode": {
                            "unusedImports": True,
                            "orphanedSkillReferences": True,
                        },
                    }
                ],
            }
            report = guardrails.evaluate_contract(repo, contract)
            self.assertFalse(report["ok"])
            errs = report["scopes"][0]["deadCodeErrors"]
            self.assertTrue(any("unused import 'os'" in e for e in errs))
            self.assertFalse(any("dumps" in e for e in errs))
            self.assertFalse(any("guide.md" in e for e in errs))
            self.assertTrue(any("skills/b/references/stale.md: orphaned Skill reference" in e for e in errs))

    def test_js_ts_boundaries_extension_isolation_and_orphaned_modules(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _write(
                repo / "src/entry.ts",
                'import { helper } from "./helper.js";\n'
                'import badPkg from "undeclared-pkg";\n'
                'import { leak } from "../scripts/dev.js";\n'
                'const jxa = `ObjC.import("AppKit")`;\n'
                "console.log(helper, badPkg, leak, jxa);\n",
            )
            _write(repo / "src/helper.ts", "export const helper = 1;\n")
            _write(repo / "src/orphan.ts", "export const dead = 2;\n")
            _write(repo / "scripts/dev.ts", "export const leak = 3;\n")
            _write(repo / "extension/bg.js", 'import fs from "node:fs";\nconsole.log(fs);\n')
            contract = {
                "schema": "craft67.static-guardrails.v1",
                "scopes": [
                    {
                        "name": "js-demo",
                        "path": ".",
                        "jsRoots": ["src", "scripts", "extension"],
                        "jsRuntimeRoots": ["src"],
                        "jsEntrypoints": ["src/entry.ts"],
                        "jsImportBoundaries": [
                            {
                                "name": "src-only-declared",
                                "files": ["src/**/*.ts"],
                                "allowNodeBuiltins": True,
                                "allowExternalPackages": [],
                                "forbidRelativePrefixes": ["scripts/"],
                            },
                            {
                                "name": "ext-no-node",
                                "files": ["extension/**/*.js"],
                                "allowNodeBuiltins": False,
                                "allowExternalPackages": [],
                            },
                        ],
                        "deadCode": {"orphanedModules": True},
                    }
                ],
            }
            report = guardrails.evaluate_contract(repo, contract)
            self.assertFalse(report["ok"])
            imp_errs = report["scopes"][0]["importBoundaryErrors"]
            dead_errs = report["scopes"][0]["deadCodeErrors"]
            self.assertTrue(any("external package 'undeclared-pkg'" in e for e in imp_errs))
            self.assertTrue(any("forbidden relative import '../scripts/dev.js'" in e for e in imp_errs))
            self.assertTrue(any("node builtin 'node:fs'" in e for e in imp_errs))
            self.assertFalse(any("AppKit" in e for e in imp_errs))
            self.assertTrue(any("src/orphan.ts: orphaned JS/TS runtime module" in e for e in dead_errs))
            self.assertFalse(any("src/helper.ts" in e for e in dead_errs))

    def test_every_catalog_package_has_guardrails_scope(self) -> None:
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        contract = json.loads(guardrails.DEFAULT_CONTRACT.read_text(encoding="utf-8"))
        catalog_names = {row["name"] for row in catalog["packages"]}
        scope_names = {row["name"] for row in contract["scopes"]}
        self.assertEqual(sorted(catalog_names - scope_names), [])

    def test_live_repository_guardrails_contract_passes(self) -> None:
        contract = json.loads(guardrails.DEFAULT_CONTRACT.read_text(encoding="utf-8"))
        report = guardrails.evaluate_contract(ROOT, contract)
        self.assertTrue(report["ok"], json.dumps(report, indent=2))


if __name__ == "__main__":
    unittest.main()
