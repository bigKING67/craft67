from __future__ import annotations

import argparse
import hashlib
import importlib.util
import math
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
SKILL_SCRIPTS_DIR = ROOT / "skills" / "3d-craft" / "scripts"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


three_d = _load_module("three_d_craft_sec", SKILL_SCRIPTS_DIR / "3d_craft.py")
package_skill = _load_module("three_d_package_sec", SCRIPTS_DIR / "package_skill.py")
validate_source = _load_module("three_d_validate_sec", SCRIPTS_DIR / "validate_source.py")


class ThreeDCraftSecurityInvariantsTests(unittest.TestCase):
    def test_route_rejects_invalid_target_evidence_pairs(self) -> None:
        with self.assertRaisesRegex(ValueError, "blender routes"):
            three_d.build_route(
                argparse.Namespace(
                    target="blender",
                    intent="build",
                    profile="prop",
                    quality_tier="draft",
                    authoring_mode="procedural",
                    evidence_level="runtime",
                )
            )
        with self.assertRaisesRegex(ValueError, "web3d routes"):
            three_d.build_route(
                argparse.Namespace(
                    target="web3d",
                    intent="validate",
                    profile="prop",
                    quality_tier="draft",
                    authoring_mode="procedural",
                    evidence_level="rendered",
                )
            )

    def test_init_run_rejects_symlink_and_nonempty_dir(self) -> None:
        with tempfile.TemporaryDirectory(prefix="3dc-init-") as raw:
            base = Path(raw).resolve()
            broken = base / "broken-run"
            broken.symlink_to(base / "never-create-me")
            args = argparse.Namespace(
                project_key="demo-prop",
                run_id="run-12345678",
                run_dir=str(broken),
                target="blender",
                intent="build",
                profile="prop",
                quality_tier="draft",
                authoring_mode="procedural",
                evidence_level="static",
            )
            with self.assertRaisesRegex(ValueError, "symlink"):
                three_d.init_run(args)
            self.assertFalse((base / "never-create-me").exists())

            nonempty = base / "nonempty"
            nonempty.mkdir()
            (nonempty / "stale.txt").write_text("stale", encoding="utf-8")
            args.run_dir = str(nonempty)
            with self.assertRaisesRegex(ValueError, "absent or empty"):
                three_d.init_run(args)

    def test_load_json_verified_file_and_is_number_invariants(self) -> None:
        self.assertFalse(three_d.is_number(True))
        self.assertFalse(three_d.is_number(math.nan))
        self.assertFalse(three_d.is_number(math.inf))
        self.assertTrue(three_d.is_number(1.5))

        with tempfile.TemporaryDirectory(prefix="3dc-json-") as raw:
            base = Path(raw).resolve()
            dup = base / "dup.json"
            dup.write_text('{"a": 1, "a": 2}', encoding="utf-8")
            self.assertIsNone(three_d.load_json(dup))

            inside = base / "inside"
            inside.mkdir()
            one_byte = inside / "x.bin"
            one_byte.write_bytes(b"a")
            digest = hashlib.sha256(b"a").hexdigest()

            self.assertTrue(
                three_d.verified_file_entry(
                    {"path": str(one_byte), "sha256": digest, "bytes": 1},
                    root=inside,
                    require_bytes=True,
                )
            )
            # bool True == 1 in Python must NEVER pass require_bytes.
            self.assertFalse(
                three_d.verified_file_entry(
                    {"path": str(one_byte), "sha256": digest, "bytes": True},
                    root=inside,
                    require_bytes=True,
                )
            )
            # Hash mismatch must fail.
            self.assertFalse(
                three_d.verified_file_entry(
                    {"path": str(one_byte), "sha256": "0" * 64, "bytes": 1},
                    root=inside,
                    require_bytes=True,
                )
            )
            # File outside allowed root must fail.
            outside = base / "outside.bin"
            outside.write_bytes(b"a")
            self.assertFalse(
                three_d.verified_file_entry(
                    {"path": str(outside), "sha256": digest, "bytes": 1},
                    root=inside,
                    require_bytes=True,
                )
            )

    def test_package_skill_and_validate_source_and_gltf_validate_guards(self) -> None:
        with tempfile.TemporaryDirectory(prefix="3dc-pkg-") as raw:
            base = Path(raw).resolve()
            sym_zip = base / "out.zip"
            sym_zip.symlink_to(base / "target.zip")
            with self.assertRaisesRegex(ValueError, "symlink"):
                package_skill.build(sym_zip)

            with self.assertRaisesRegex(ValueError, "outside the source repository"):
                package_skill.build(ROOT / "bad-out.zip")

            # validate_skill must reject symlinks and tampered vendored glTF validator bytes.
            skill_copy = base / "skill-copy"
            shutil.copytree(ROOT / "skills" / "3d-craft", skill_copy)
            errors_clean: list[str] = []
            validate_source.validate_skill(skill_copy, errors_clean)
            self.assertEqual(errors_clean, [])

            (skill_copy / "bad-link.md").symlink_to(skill_copy / "SKILL.md")
            errors_sym: list[str] = []
            validate_source.validate_skill(skill_copy, errors_sym)
            self.assertTrue(any("symlinks" in err for err in errors_sym))
            (skill_copy / "bad-link.md").unlink()

            vendor_license = skill_copy / "vendor" / "gltf-validator" / "LICENSE"
            vendor_license.write_bytes(vendor_license.read_bytes() + b"tampered")
            errors_vendor: list[str] = []
            validate_source.validate_skill(skill_copy, errors_vendor)
            self.assertTrue(any("differs from the audited bytes" in err for err in errors_vendor))

            # gltf_validate.mjs must reject broken symlink at --output.
            dummy_glb = base / "dummy.glb"
            dummy_glb.write_bytes(b"glTF")
            broken_report = base / "broken-report.json"
            broken_report.symlink_to(base / "never-written.json")
            res = subprocess.run(
                [
                    "node",
                    str(SKILL_SCRIPTS_DIR / "gltf_validate.mjs"),
                    str(dummy_glb),
                    "--output",
                    str(broken_report),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("already exists", res.stderr)
            self.assertFalse((base / "never-written.json").exists())


if __name__ == "__main__":
    unittest.main()
