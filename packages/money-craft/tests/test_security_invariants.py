from __future__ import annotations

import os
import random
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "skills" / "money-craft" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import financial_reconciliation  # noqa: E402
import financial_rigor  # noqa: E402
import fuyao_client  # noqa: E402
import research_run  # noqa: E402
import runtime_paths  # noqa: E402
from cli_common import MoneyCraftError  # noqa: E402


class SecurityInvariantTests(unittest.TestCase):
    def test_validate_fuyao_key_rejects_header_injection_and_control_chars(self) -> None:
        self.assertEqual(fuyao_client.validate_fuyao_key("valid-key-123"), "valid-key-123")
        for bad_key in (
            "abc\r\nX-Injected: 1",
            "abc\ndef",
            "abc\x00def",
            "abc\x7fdef",
            "key-\u0100",
        ):
            with self.subTest(bad_key=bad_key):
                with self.assertRaises(MoneyCraftError) as ctx:
                    fuyao_client.validate_fuyao_key(bad_key)
                self.assertEqual(ctx.exception.kind, "invalid_configuration")

    def test_research_json_read_and_write_reject_secret_tokens(self) -> None:
        synthetic_token = "sk-" + "fuyao-" + "canary1234567890"
        with self.assertRaises(research_run.ResearchRunError) as write_ctx:
            research_run.encoded_json({"note": synthetic_token})
        self.assertEqual(write_ctx.exception.kind, "secret_material")

        with tempfile.TemporaryDirectory() as tmp_dir:
            leaked = Path(tmp_dir) / "leaked.json"
            leaked.write_text('{"note": "' + synthetic_token + '"}\n', encoding="utf-8")
            with self.assertRaises(research_run.ResearchRunError) as read_ctx:
                research_run.load_json(leaked)
            self.assertEqual(read_ctx.exception.kind, "secret_material")

    @unittest.skipIf(os.name == "nt", "POSIX permission bits are not portable to Windows")
    def test_read_private_text_rejects_world_readable_before_open(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            secret = Path(tmp_dir) / "api-key"
            secret.write_text("demo-key\n", encoding="utf-8")
            secret.chmod(0o644)
            with mock.patch("runtime_paths.os.open") as open_mock:
                with self.assertRaisesRegex(runtime_paths.PrivateFileError, "0600 or stricter"):
                    runtime_paths.read_private_text(secret, subject="api-key", max_bytes=128)
                open_mock.assert_not_called()

    def test_read_private_text_rejects_symlink_before_open(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            target = root / "real-key"
            target.write_text("demo-key\n", encoding="utf-8")
            if os.name != "nt":
                target.chmod(0o600)
            link = root / "link-key"
            link.symlink_to(target)
            with mock.patch("runtime_paths.os.open") as open_mock:
                with self.assertRaisesRegex(
                    runtime_paths.PrivateFileError,
                    "regular file, not a symlink",
                ):
                    runtime_paths.read_private_text(link, subject="link-key", max_bytes=128)
                open_mock.assert_not_called()

    def test_property_financial_audits_reject_duplicate_json_keys_and_nonstandard_constants(
        self,
    ) -> None:
        rng = random.Random(20261208)
        for index in range(50):
            a = rng.randint(1, 500)
            b = rng.randint(1, 500)
            expected = a + b
            bogus = expected + rng.randint(1, 999)
            cid = f"C{index + 10:03d}"
            if index % 2 == 0:
                raw_json = (
                    f'{{"id":"{cid}","operation":"add","inputs":["{a}","{b}"],'
                    f'"expected":"{bogus}","expected":"{expected}"}}'
                )
            else:
                raw_json = (
                    f'{{"id":"{cid}","operation":"add","inputs":["{a}","{b}"],'
                    f'"expected":"{expected}","tolerance":"0.0001","tolerance":"0.0001"}}'
                )
            result = financial_rigor.audit_text(f"<!-- money-craft-calc: {raw_json} -->")
            self.assertFalse(result["valid"], f"case {index}: duplicate key must fail")
            self.assertTrue(
                any("duplicate JSON object key" in err for err in result["errors"]),
                result["errors"],
            )

        for constant in ("NaN", "Infinity", "-Infinity"):
            raw_json = (
                f'{{"id":"C901","operation":"add","inputs":[1, {constant}],"expected":"1"}}'
            )
            result = financial_rigor.audit_text(f"<!-- money-craft-calc: {raw_json} -->")
            self.assertFalse(result["valid"])
            self.assertTrue(
                any("unsupported JSON constant" in err for err in result["errors"]),
                result["errors"],
            )

        with tempfile.TemporaryDirectory() as tmp_dir:
            artifact = Path(tmp_dir) / "recon-dup.json"
            artifact.write_text(
                '{"schema":"money-craft.financial-reconciliation.v1",'
                '"schema":"money-craft.financial-reconciliation.v1"}',
                encoding="utf-8",
            )
            recon_result = financial_reconciliation.audit_file(artifact)
            self.assertFalse(recon_result["valid"])
            self.assertTrue(
                any("duplicate JSON object key" in err for err in recon_result["errors"]),
                recon_result["errors"],
            )

            nan_artifact = Path(tmp_dir) / "recon-nan.json"
            nan_artifact.write_text(
                '{"schema":"money-craft.financial-reconciliation.v1","value":NaN}',
                encoding="utf-8",
            )
            nan_result = financial_reconciliation.audit_file(nan_artifact)
            self.assertFalse(nan_result["valid"])
            self.assertTrue(
                any("unsupported JSON constant" in err for err in nan_result["errors"]),
                nan_result["errors"],
            )


if __name__ == "__main__":
    unittest.main()
