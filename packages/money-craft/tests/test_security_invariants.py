from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "skills" / "money-craft" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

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


if __name__ == "__main__":
    unittest.main()
