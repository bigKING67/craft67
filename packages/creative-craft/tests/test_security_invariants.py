"""Counterexample regressions and security invariants for Creative Craft."""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import math
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from support import ROOT, cc, installer, write_json

CHECK_PACKAGE_PATH = ROOT / "scripts" / "check_package.py"
CHECK_PACKAGE_SPEC = importlib.util.spec_from_file_location(
    "creative_craft_check_package", CHECK_PACKAGE_PATH
)
assert CHECK_PACKAGE_SPEC and CHECK_PACKAGE_SPEC.loader
check_package = importlib.util.module_from_spec(CHECK_PACKAGE_SPEC)
sys.modules[CHECK_PACKAGE_SPEC.name] = check_package
CHECK_PACKAGE_SPEC.loader.exec_module(check_package)


class JsonAndSchemaInvariantTests(unittest.TestCase):
    def test_load_json_rejects_duplicate_keys_and_nonfinite_constants(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dup = root / "dup.json"
            dup.write_text('{"status": "revoked", "status": "approved"}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                cc.load_json(dup)

            for token in ("NaN", "Infinity", "-Infinity"):
                bad = root / f"{token}.json"
                bad.write_text(f'{{"estimate": {token}}}\n', encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "non-finite JSON constant"):
                    cc.load_json(bad)

    def test_schema_validation_rejects_nonfinite_numbers_and_bool_const_enum(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            schema_path = Path(directory) / "schema.json"
            write_json(
                schema_path,
                {
                    "type": "object",
                    "properties": {
                        "score": {"type": "number", "minimum": 0, "maximum": 100},
                        "exact_one": {"const": 1},
                        "choice": {"enum": [1, 2]},
                    },
                },
            )
            nan_result = cc.validate_against_schema({"score": math.nan}, schema_path)
            self.assertFalse(nan_result.ok)
            inf_result = cc.validate_against_schema({"score": math.inf}, schema_path)
            self.assertFalse(inf_result.ok)

            bool_const = cc.validate_against_schema({"exact_one": True}, schema_path)
            self.assertFalse(bool_const.ok)
            bool_enum = cc.validate_against_schema({"choice": True}, schema_path)
            self.assertFalse(bool_enum.ok)

            valid = cc.validate_against_schema(
                {"score": 50.0, "exact_one": 1, "choice": 2}, schema_path
            )
            self.assertTrue(valid.ok, valid.errors)

    def test_write_atomic_rejects_symlink_destination(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside.txt"
            outside.write_text("keep\n", encoding="utf-8")
            link = root / "target.txt"
            link.symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "must not be a symlink"):
                cc.write_atomic(link, "overwrite\n")
            self.assertEqual("keep\n", outside.read_text(encoding="utf-8"))


class PathAndSymlinkBoundaryTests(unittest.TestCase):
    def test_safe_relative_path_rejects_dot_backslash_nul_and_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "project"
            root.mkdir()
            outside = Path(directory) / "outside.txt"
            outside.write_text("secret\n", encoding="utf-8")
            (root / "link.txt").symlink_to(outside)

            for bad in (".", "./", "./.", "a\\b", "a\\..\\b", "a\x00b", "../escape", "/etc/hosts"):
                resolved, error = cc._safe_relative_path(root, bad)
                self.assertIsNone(resolved, bad)
                self.assertIsNotNone(error, bad)
                self.assertIn("unsafe root-relative", str(error))

            resolved, error = cc._safe_relative_path(root, "link.txt")
            self.assertIsNone(resolved)
            self.assertIn("symlink", str(error))

            ok_path, ok_error = cc._safe_relative_path(root, "assets/clip.json")
            self.assertIsNone(ok_error)
            self.assertEqual(root / "assets/clip.json", ok_path)

    def test_inspect_output_and_start_revision_reject_symlink_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside_live = root / "outside-live.json"
            outside_live.write_text('{"preserve": true}\n', encoding="utf-8")
            outside_dangling = root / "outside-dangling.json"

            # Direct _write_json_artifact symlink check
            live_link = root / "live-link.json"
            live_link.symlink_to(outside_live)
            with self.assertRaisesRegex(ValueError, "must not be a symlink"):
                cc.project_ops._write_json_artifact(live_link, {"x": 1}, True)
            self.assertEqual('{"preserve": true}\n', outside_live.read_text(encoding="utf-8"))
            self.assertEqual([], list(root.glob("live-link.json.bak.*")))

            # Build valid job + receipt + output file for cmd_inspect_output
            job_path = root / "image-job.json"
            shutil.copy2(ROOT / "skills/creative-craft/templates/image-job.json", job_path)
            job_data = cc.load_json(job_path)
            output_media = root / "render.png"
            output_media.write_bytes(b"png-bytes")
            receipt_path = root / "receipt.json"
            receipt = cc.load_json(ROOT / "skills/creative-craft/templates/execution-receipt.json")
            receipt["job_id"] = job_data["job_id"]
            receipt["job_sha256"] = cc.sha256_file(job_path)
            receipt["outcome"] = "succeeded"
            receipt["outputs"] = [
                {
                    "asset_id": "render-1",
                    "path": "render.png",
                    "sha256": cc.sha256_file(output_media),
                    "mime_type": "image/png",
                    "bytes": output_media.stat().st_size,
                }
            ]
            write_json(receipt_path, receipt)

            dangling_link = root / "inspect-out-link.json"
            dangling_link.symlink_to(outside_dangling)
            inspect_args = argparse.Namespace(
                job=str(job_path),
                receipt=str(receipt_path),
                file=str(output_media),
                output=str(dangling_link),
                inspector="auditor",
                force=False,
            )
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                rc = cc.cmd_inspect_output(inspect_args)
            self.assertEqual(1, rc)
            self.assertIn("must not be a symlink", stderr.getvalue())
            self.assertFalse(outside_dangling.exists())

            # Valid inspection artifact -> cmd_start_revision must also reject symlink output
            inspection_path = root / "inspection.json"
            shutil.copy2(
                ROOT / "skills/creative-craft/templates/output-inspection.json",
                inspection_path,
            )
            rev_link = root / "revision-out-link.json"
            rev_link.symlink_to(outside_dangling)
            rev_args = argparse.Namespace(
                inspection=str(inspection_path),
                output=str(rev_link),
                primary_variable="lighting",
                reason="tighten contrast",
                force=False,
            )
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                rc = cc.cmd_start_revision(rev_args)
            self.assertEqual(1, rc)
            self.assertIn("must not be a symlink", stderr.getvalue())
            self.assertFalse(outside_dangling.exists())

    def test_doctor_rejects_markdown_link_escaping_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory)
            outside = parent / "secret.md"
            outside.write_text("# outside\n", encoding="utf-8")
            repo = parent / "repo"
            repo.mkdir()
            self.assertFalse(
                cc.runtime._local_link_within_root(repo, outside.resolve())
            )
            inside = repo / "README.md"
            inside.write_text("# inside\n", encoding="utf-8")
            self.assertTrue(
                cc.runtime._local_link_within_root(repo, inside.resolve())
            )

    def test_installer_rejects_symlink_target_root_and_symlink_destination(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            real_target = root / "real-target"
            real_target.mkdir()
            target_link = root / "target-link"
            target_link.symlink_to(real_target, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "target root must not be a symlink"):
                installer.install(target_link, False)

            dest_link = real_target / "creative-craft"
            dest_link.symlink_to(root / "nonexistent-outside", target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "destination must not be a symlink"):
                installer.install(real_target, False)
            with self.assertRaisesRegex(ValueError, "destination must not be a symlink"):
                installer.install(real_target, True)


class VideoAndPackageInvariantTests(unittest.TestCase):
    def test_video_ledger_rejects_nonfinite_and_negative_amounts(self) -> None:
        data = cc.load_json(ROOT / "skills/creative-craft/templates/video-production.json")
        data["policy"]["budget"] = {"currency": "USD", "cap": 10.0, "mode": "cap"}

        for bad_estimate in (math.nan, math.inf, -5.0, True):
            args = argparse.Namespace(
                action="reserve",
                id="item-1",
                stage="generate",
                description="clip",
                estimate=bad_estimate,
                actual=None,
                provider_job_id=None,
            )
            with self.assertRaisesRegex(cc.video.VideoError, "finite non-negative"):
                cc.video.ledger_action(data, args)

        ok_reserve = argparse.Namespace(
            action="reserve",
            id="item-1",
            stage="generate",
            description="clip",
            estimate=4.0,
            actual=None,
            provider_job_id=None,
        )
        cc.video.ledger_action(data, ok_reserve)
        for bad_actual in (math.nan, -1.0, False):
            args = argparse.Namespace(
                action="settle",
                id="item-1",
                stage=None,
                description=None,
                estimate=None,
                actual=bad_actual,
                provider_job_id=None,
            )
            with self.assertRaisesRegex(cc.video.VideoError, "finite non-negative"):
                cc.video.ledger_action(data, args)

    def test_video_export_gate_enforces_human_review_signoff(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            prod_root = Path(directory) / "prod"
            shutil.copytree(ROOT / "examples/talking-head-broll-cut", prod_root)
            data = cc.video.load_production(prod_root)
            data["policy"]["export_requires_human_review"] = True
            cc.video._stage(data, "inspect")["approval"] = None
            gate = cc.video.Gate()
            cc.video._gate_export(prod_root, data, None, gate)
            self.assertFalse(gate.ok)
            self.assertTrue(
                any("export_requires_human_review" in reason for reason in gate.reasons),
                gate.reasons,
            )

    def test_check_package_rejects_bool_negative_sizes_and_unsafe_paths(self) -> None:
        valid_files = [{"path": p} for p in sorted(check_package.REQUIRED_PACKAGE_FILES)]
        ok_report = {
            "size": 1000,
            "unpackedSize": 4000,
            "files": valid_files,
        }
        self.assertEqual([], check_package.validate_pack_report(ok_report))

        for bad_size in (True, False, -1, check_package.MAX_PACKED_BYTES + 1):
            errs = check_package.validate_pack_report({**ok_report, "size": bad_size})
            self.assertTrue(errs, f"expected error for size={bad_size!r}")

        for bad_unpacked in (True, -10, check_package.MAX_UNPACKED_BYTES + 1):
            errs = check_package.validate_pack_report(
                {**ok_report, "unpackedSize": bad_unpacked}
            )
            self.assertTrue(errs, f"expected error for unpackedSize={bad_unpacked!r}")

        for unsafe in (".", "./.", "../escape", "/abs/path", "a\\b", "a\x00b"):
            errs = check_package.validate_pack_report(
                {**ok_report, "files": [*valid_files, {"path": unsafe}]}
            )
            self.assertTrue(
                any("unsafe package path" in err for err in errs),
                f"expected unsafe path error for {unsafe!r}: {errs}",
            )


if __name__ == "__main__":
    unittest.main()
