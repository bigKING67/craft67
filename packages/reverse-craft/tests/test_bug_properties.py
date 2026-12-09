"""Seeded property & counterexample regression tests for reverse-craft (P1-12)."""

from __future__ import annotations

import json
import os
import random
import socket
import string
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from test_support import ROOT  # noqa: F401

from reverse_craft.case_store import (
    add_evidence,
    add_finding,
    build_manifest,
    case_dir,
    case_status,
    init_case,
    seal_case,
    validate_case,
)
from reverse_craft.common import (
    FileLock,
    ReverseCraftError,
    _reclaim_stale_lock,
    load_json,
    pid_is_alive,
    redact_sensitive_text,
    safe_component,
    slugify,
)
from reverse_craft.doctor import _transport_summary
from reverse_craft.setup_ops import PACKAGES, _plan_digest, apply_plan, create_plan


def _rand_token(rng: random.Random, length: int = 10) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(rng.choice(alphabet) for _ in range(length))


class ReverseCraftBugPropertyTests(unittest.TestCase):
    def test_property_redact_and_transport_summary_zero_leak_and_idempotent(self) -> None:
        """P1-12: zero-secret-leakage and idempotency on redact_sensitive_text & _transport_summary."""
        rng = random.Random(2026120912)
        key_bases = (
            "API_KEY",
            "api-key",
            "TOKEN",
            "GITHUB_TOKEN",
            "PASSWORD",
            "db_passwd",
            "SECRET",
            "client_secret",
            "authorization",
            "cookie",
            "credential",
            "private_key",
        )
        for idx in range(80):
            secret_a = f"SEC_A_{idx}_{_rand_token(rng, 10)}"
            secret_b = f"SEC_B_{idx}_{_rand_token(rng, 10)}"
            secret_c = f"SEC_C_{idx}_{_rand_token(rng, 10)}"
            key = rng.choice(key_bases)
            sep = rng.choice(["=", ": ", " = ", ":"])
            raw = (
                f"step={idx} {key}{sep}{secret_a}\n"
                f"Authorization: Bearer {secret_b}\n"
                f"prefix_{key}_suffix={secret_c} ok=1"
            )
            once = redact_sensitive_text(raw)
            twice = redact_sensitive_text(once)
            self.assertEqual(once, twice, f"not idempotent on idx={idx}")
            for secret in (secret_a, secret_b, secret_c):
                self.assertNotIn(secret, once)

            transport = {
                "type": f"stdio token={secret_a}",
                "command": f"node server.mjs --api_key={secret_b}",
                "cwd": f"/tmp/work cookie={secret_c}",
                "args": [f"--secret={secret_a}", secret_b],
                "env": {"MY_SECRET_TOKEN": secret_a, "NORMAL": secret_b},
                "headers": {"Authorization": f"Bearer {secret_b}", "X-Cookie": secret_c},
                "url": f"https://user:{secret_a}@mcp-{idx}.example.test:8443/rpc?token={secret_b}#{secret_c}",
            }
            summary = _transport_summary(transport)
            self.assertIsNotNone(summary)
            serialized = json.dumps(summary, sort_keys=True)
            for secret in (secret_a, secret_b, secret_c):
                self.assertNotIn(secret, serialized)
            assert summary is not None
            self.assertEqual(summary["url_origin"], f"https://mcp-{idx}.example.test:8443")
            self.assertEqual(summary["args_count"], 2)
            self.assertEqual(summary["env_keys"], ["MY_SECRET_TOKEN", "NORMAL"])
            self.assertEqual(summary["header_keys"], ["Authorization", "X-Cookie"])

    def test_property_setup_rejects_tampered_argv_with_recomputed_sha256(self) -> None:
        """P1-12: tampered argv with recomputed plan_sha256 is always rejected."""
        rng = random.Random(2026120913)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            home = root / "home"
            binaries = {
                "brew": "/opt/homebrew/bin/brew",
                "apt-get": None,
                "winget": None,
                "git": "/usr/bin/git",
                "file": "/usr/bin/file",
                "openssl": "/usr/bin/openssl",
                "jq": None,
            }
            tampered_argvs = (
                ["/bin/sh", "-c", "id"],
                ["/opt/homebrew/bin/brew", "install", "jq", "--HEAD"],
                ["/opt/homebrew/bin/brew", "install", "evil-pkg"],
                ["/usr/bin/curl", "https://example.invalid/x.sh"],
                ["/opt/homebrew/bin/brew", "uninstall", "jq"],
            )
            with (
                mock.patch("reverse_craft.setup_ops.shutil.which", side_effect=lambda name: binaries.get(name)),
                mock.patch("reverse_craft.setup_ops.subprocess.run") as run_mock,
            ):
                for idx in range(20):
                    plan_path = root / f"plan-{idx}.json"
                    create_plan("core", str(plan_path), str(home))
                    plan = json.loads(plan_path.read_text(encoding="utf-8"))
                    bad_argv = list(rng.choice(tampered_argvs))
                    if idx % 2 == 0:
                        bad_argv.append(f"--flag-{_rand_token(rng, 5)}")
                    plan["actions"][0]["argv"] = bad_argv
                    plan["plan_sha256"] = _plan_digest(plan)
                    plan_path.write_text(json.dumps(plan), encoding="utf-8")
                    with self.assertRaisesRegex(ReverseCraftError, "safe template"):
                        apply_plan(str(plan_path), plan["plan_sha256"], True, str(home))
                run_mock.assert_not_called()

    def test_property_slugify_always_passes_safe_component(self) -> None:
        """P1-12: slugify(s) always produces a value accepted by safe_component."""
        rng = random.Random(2026120914)
        adversarial = [
            "",
            "   ",
            "...",
            "../etc/passwd",
            "..\\..\\windows",
            ".hidden",
            "---",
            "///",
            "\x00\r\n\t",
            "中文标题🚀🔥",
            "A" * 500,
            "foo;rm -rf /",
        ]
        alphabet = string.printable + "中文日本語🚀./\\:;-"
        for _ in range(150):
            length = rng.randint(0, 120)
            adversarial.append("".join(rng.choice(alphabet) for _ in range(length)))
        for raw in adversarial:
            slug = slugify(raw)
            self.assertEqual(safe_component(slug, field="slug"), slug)

    def test_setup_timeout_redacts_stdout_and_stderr_and_rejects_naive_expires_at(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            home = root / "home"
            secret_out = "TIMEOUT_OUT_SECRET_9911"
            secret_err = "TIMEOUT_ERR_SECRET_8822"

            # Naive / malformed expires_at must fail cleanly with ReverseCraftError (not TypeError).
            for bad_expiry in ("2099-01-01T00:00:00", "not-a-timestamp", 12345, None):
                plan_path = root / f"naive-{abs(hash(str(bad_expiry)))}.json"
                create_plan("ios", str(plan_path), str(home))
                plan = json.loads(plan_path.read_text(encoding="utf-8"))
                plan["expires_at"] = bad_expiry
                plan["plan_sha256"] = _plan_digest(plan)
                plan_path.write_text(json.dumps(plan), encoding="utf-8")
                with self.assertRaises(ReverseCraftError):
                    apply_plan(str(plan_path), plan["plan_sha256"], True, str(home))

            # TimeoutExpired stdout/stderr (both str and bytes) must be redacted before writing journal.
            binaries = {
                "brew": "/opt/homebrew/bin/brew",
                "apt-get": None,
                "winget": None,
                "git": "/usr/bin/git",
                "file": "/usr/bin/file",
                "openssl": "/usr/bin/openssl",
                "jq": None,
            }
            for mode, out_val, err_val in (
                ("str", f"API_TOKEN={secret_out}", f"Authorization: Bearer {secret_err}"),
                ("bytes", f"API_TOKEN={secret_out}".encode(), f"password={secret_err}".encode()),
            ):
                with self.subTest(mode=mode):
                    plan_path = root / f"timeout-{mode}.json"
                    with mock.patch(
                        "reverse_craft.setup_ops.shutil.which",
                        side_effect=lambda name: binaries.get(name),
                    ):
                        receipt = create_plan("core", str(plan_path), str(home))
                        self.assertEqual(receipt["actions"], 1)
                        timeout_exc = subprocess.TimeoutExpired(
                            cmd=["/opt/homebrew/bin/brew", "install", PACKAGES["brew"]["jq"]],
                            timeout=1200,
                            output=out_val,
                            stderr=err_val,
                        )
                        with mock.patch(
                            "reverse_craft.setup_ops.subprocess.run", side_effect=timeout_exc
                        ):
                            with self.assertRaisesRegex(ReverseCraftError, "setup action failed"):
                                apply_plan(str(plan_path), receipt["sha256"], True, str(home))

                    plan_id = json.loads(plan_path.read_text(encoding="utf-8"))["id"]
                    journal_text = (home / "setup" / "transactions" / f"{plan_id}.json").read_text(
                        encoding="utf-8"
                    )
                    self.assertNotIn(secret_out, journal_text)
                    self.assertNotIn(secret_err, journal_text)
                    self.assertIn("[REDACTED]", journal_text)

    def test_file_lock_rejects_bool_nonpositive_pid_and_resists_aba_race(self) -> None:
        with mock.patch("reverse_craft.common.os.kill") as kill_mock:
            for bad_pid in (False, True, 0, -1, -42):
                self.assertIsNone(pid_is_alive(bad_pid))  # type: ignore[arg-type]
            kill_mock.assert_not_called()

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            lock_path = root / "bad-pid.lock"
            for bad_pid in (False, True, 0, -1):
                lock_path.write_text(
                    json.dumps({"pid": bad_pid, "host": socket.gethostname(), "created_at": "2026-01-01T00:00:00Z"}),
                    encoding="utf-8",
                )
                with mock.patch("reverse_craft.common.os.kill") as kill_mock:
                    with self.assertRaisesRegex(ReverseCraftError, "timed out waiting for lock"):
                        with FileLock(lock_path, timeout=0.02, stale_after=3600.0):
                            self.fail("invalid PID lock should not be reclaimed before stale_after")
                    kill_mock.assert_not_called()

            # ABA race guard: if lock file inode changed between observation and reclaim, do NOT unlink new lock.
            aba_lock = root / "aba.lock"
            aba_lock.write_text('{"pid": 999999}\n', encoding="utf-8")
            old_stat = aba_lock.lstat()
            old_id = (old_stat.st_dev, old_stat.st_ino)
            # Replace with a brand-new file (different inode) simulating another winner acquiring the lock.
            replacement = root / "aba.lock.new"
            replacement.write_text(json.dumps({"pid": os.getpid(), "host": socket.gethostname()}), encoding="utf-8")
            os.replace(replacement, aba_lock)
            new_stat = aba_lock.lstat()
            if (new_stat.st_dev, new_stat.st_ino) != old_id:
                reclaimed = _reclaim_stale_lock(aba_lock, old_id)
                self.assertFalse(reclaimed)
                self.assertTrue(aba_lock.exists())

    def test_load_json_rejects_non_finite_constants(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for payload in ('{"x": NaN}', '{"x": Infinity}', '{"x": -Infinity}'):
                path = root / f"bad-{abs(hash(payload))}.json"
                path.write_text(payload, encoding="utf-8")
                with self.assertRaisesRegex(ReverseCraftError, "non-finite"):
                    load_json(path)

    def test_reproduction_whitespace_seal_atomicity_and_manifest_symlink_posix(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            home = root / "home"
            sample = root / "sample.bin"
            sample.write_bytes(b"payload-01")
            case_id = init_case("Seal safety case", "offline test", "R0", str(home))["case"]["id"]
            ev_id = add_evidence(case_id, str(sample), "binary", home=str(home))["evidence"]["id"]
            directory = case_dir(case_id, str(home))

            # Whitespace-only reproduction must be rejected by add_finding AND validate_case.
            for bad_repro in ("", "   ", "\t\n "):
                with self.assertRaisesRegex(ReverseCraftError, "reproduction"):
                    add_finding(
                        case_id,
                        "Confirmed finding",
                        "high",
                        "confirmed",
                        [ev_id],
                        reproduction=bad_repro,
                        confidence="medium",
                        home=str(home),
                    )
            add_finding(
                case_id,
                "Valid confirmed finding",
                "high",
                "confirmed",
                [ev_id],
                reproduction="Replay step 1",
                confidence="medium",
                home=str(home),
            )
            findings_path = directory / "findings.json"
            original_findings = findings_path.read_text(encoding="utf-8")
            tampered_findings = json.loads(original_findings)
            tampered_findings["items"][0]["reproduction"] = "   \t "
            findings_path.write_text(json.dumps(tampered_findings), encoding="utf-8")
            invalid = validate_case(case_id, str(home))
            self.assertFalse(invalid["valid"])
            self.assertTrue(any("reproduction" in err for err in invalid["errors"]))
            findings_path.write_text(original_findings, encoding="utf-8")

            # Symlink inside artifacts/ must fail build_manifest AND fail seal_case WITHOUT wedging the case!
            outside = root / "outside.txt"
            outside.write_text("outside", encoding="utf-8")
            if os.name != "nt":
                sym = directory / "artifacts" / "planted-link.txt"
                sym.symlink_to(outside)
                with self.assertRaisesRegex(ReverseCraftError, "symlink"):
                    build_manifest(directory)
                with self.assertRaisesRegex(ReverseCraftError, "symlink"):
                    seal_case(case_id, str(home))
                # Case must remain cleanly open and valid after symlink removal!
                self.assertEqual(case_status(case_id, str(home))["case"]["state"], "open")
                self.assertFalse((directory / "seal.json").exists())
                sym.unlink()
                self.assertTrue(validate_case(case_id, str(home))["valid"])

            # Simulated crash during seal_case commit must roll back so case is NOT wedged.
            with mock.patch(
                "reverse_craft.case_store.atomic_write_bytes",
                side_effect=OSError("simulated disk full"),
            ):
                with self.assertRaises(OSError):
                    seal_case(case_id, str(home))
            self.assertEqual(case_status(case_id, str(home))["case"]["state"], "open")
            self.assertFalse((directory / "seal.json").exists())
            self.assertTrue(validate_case(case_id, str(home))["valid"])

            # Normal seal succeeds and all manifest paths use POSIX '/' separators.
            sealed = seal_case(case_id, str(home))
            self.assertTrue(sealed["valid"])
            for entry in sealed["seal"]["files"]:
                self.assertNotIn("\\", entry["path"])


if __name__ == "__main__":
    unittest.main()
