#!/usr/bin/env python3
"""P1-10 seeded bug property tests and counterexample regressions for commerce-growth-os."""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import random
import re
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
ECON_DIR = ROOT / "skills/commerce/commerce-commercial-strategy/scripts"
if str(ECON_DIR) not in sys.path:
    sys.path.insert(0, str(ECON_DIR))

from tooling.build import verify_release  # noqa: E402
from tooling.build.verify_release import (  # noqa: E402
    ReleaseVerificationError,
    read_attestation,
    require_artifact_name,
    tree_digest as release_tree_digest,
    verify_archive,
)
from tooling.evaluation.live_runtime import (  # noqa: E402
    _resolve_reported_model,
    summarize_exec_events,
)
from tooling.installation.install_skill_pack import (  # noqa: E402
    INSTALL_JOURNAL_NAME,
    INSTALLER_VERSION,
    install_bundles,
    load_install_journal,
    load_install_manifest,
)
from tooling.manifest import ManifestError, load_manifest  # noqa: E402
import unit_economics  # noqa: E402

SEED_COUNT = 50


def _write_tar_gz(archive: Path, entries: list[tuple[str, bytes | None, int, str]]) -> None:
    with archive.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as output:
                for name, data, mode, kind in entries:
                    info = tarfile.TarInfo(name=name)
                    info.uid = 0
                    info.gid = 0
                    info.mtime = 0
                    info.uname = ""
                    info.gname = ""
                    info.mode = mode
                    if kind == "dir":
                        info.type = tarfile.DIRTYPE
                        output.addfile(info)
                    elif kind == "symlink":
                        info.type = tarfile.SYMTYPE
                        info.linkname = "SKILL.md"
                        output.addfile(info)
                    elif kind == "hardlink":
                        info.type = tarfile.LNKTYPE
                        info.linkname = "SKILL.md"
                        output.addfile(info)
                    else:
                        payload = b"" if data is None else data
                        info.type = tarfile.REGTYPE
                        info.size = len(payload)
                        output.addfile(info, io.BytesIO(payload))


def _oracle_provenance(
    stderr_lines: list[str],
    requested_model: str | None,
    returncode: int,
    turn_completed: int,
) -> tuple[str | None, str]:
    for line in stderr_lines:
        match = re.match(r"^model:\s*(.+)$", line)
        if match:
            return match.group(1).strip(), "stderr_header"
    if returncode == 0 and turn_completed > 0 and isinstance(requested_model, str) and requested_model.strip():
        return requested_model.strip(), "cli_flag_fallback"
    return None, "unreported"


class CommerceGrowthOSBugPropertyTests(unittest.TestCase):
    def test_live_runtime_seeded_model_provenance_oracle(self) -> None:
        rng = random.Random(0xC60A01)
        models = ("gpt-5.4", "o4-mini", "claude-4", "  trimmed-model  ", "", "   ", None)
        noise_lines = (
            "OpenAI Codex v0.1",
            "  model: indented-not-header",
            "reasoning effort: high",
            "workdir: /tmp/neutral",
            "notice: model: embedded-not-header",
        )
        for _ in range(SEED_COUNT * 2):
            lines = [rng.choice(noise_lines) for _ in range(rng.randint(0, 4))]
            if rng.random() < 0.45:
                header_model = rng.choice(("gpt-5.4", "gpt-5.3-codex", "  o3-mini  "))
                pos = rng.randint(0, len(lines))
                lines.insert(pos, f"model: {header_model}")
            requested_model = rng.choice(models)
            returncode = rng.choice((0, 0, 1, 2, 124))
            turn_completed = rng.choice((0, 1, 2))

            expected = _oracle_provenance(lines, requested_model, returncode, turn_completed)
            actual = _resolve_reported_model(
                "\n".join(lines),
                requested_model=requested_model,
                returncode=returncode,
                turn_completed=turn_completed,
            )
            self.assertEqual(actual, expected)

    def test_live_runtime_jsonl_summarizer_zero_canary_leakage_and_usage_safety(self) -> None:
        rng = random.Random(0xC60A02)
        known_types = (
            "thread.started",
            "turn.started",
            "turn.completed",
            "turn.failed",
            "item.started",
            "item.updated",
            "item.completed",
            "error",
        )
        usage_keys = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")

        for seed in range(SEED_COUNT):
            canary = f"CANARY_SECRET_{seed:04d}_{rng.randint(10000, 99999)}"
            lines: list[str] = []
            expected_counts = {name: 0 for name in known_types}
            expected_usage: dict[str, int] = {}
            expected_malformed = 0
            expected_unknown = 0

            for _ in range(rng.randint(5, 18)):
                roll = rng.random()
                if roll < 0.15:
                    lines.append(f"{{malformed {canary}")
                    expected_malformed += 1
                elif roll < 0.25:
                    lines.append(json.dumps({"not_type": canary}))
                    expected_malformed += 1
                elif roll < 0.40:
                    lines.append(json.dumps({"type": f"custom.{canary}", "payload": canary}))
                    expected_unknown += 1
                else:
                    ev_type = rng.choice(known_types)
                    expected_counts[ev_type] += 1
                    event: dict[str, object] = {
                        "type": ev_type,
                        "message": canary,
                        "tool_output": {"secret": canary},
                        "runtime_skill_loading_verified": True,
                    }
                    if ev_type == "turn.completed":
                        usage_obj: dict[str, object] = {}
                        for key in usage_keys:
                            choice = rng.choice(("int", "bool_true", "bool_false", "neg", "float", "str"))
                            if choice == "int":
                                val = rng.randint(0, 500)
                                usage_obj[key] = val
                                expected_usage[key] = expected_usage.get(key, 0) + val
                            elif choice == "bool_true":
                                usage_obj[key] = True
                            elif choice == "bool_false":
                                usage_obj[key] = False
                            elif choice == "neg":
                                usage_obj[key] = -rng.randint(1, 50)
                            elif choice == "float":
                                usage_obj[key] = 12.5
                            else:
                                usage_obj[key] = canary
                        event["usage"] = usage_obj
                    lines.append(json.dumps(event))

            summary = summarize_exec_events("\n".join(lines) + "\n")
            serialized = json.dumps(summary)
            self.assertNotIn(canary, serialized)
            self.assertIs(summary["runtime_skill_loading_verified"], False)
            self.assertEqual(summary["loading_evidence_status"], "UNSUPPORTED_BY_CURRENT_ADAPTER")
            self.assertEqual(summary["event_counts"], expected_counts)
            self.assertEqual(summary["malformed_lines"], expected_malformed)
            self.assertEqual(summary["unknown_events"], expected_unknown)
            self.assertEqual(summary["usage"], expected_usage)

    def test_verify_release_and_manifest_randomized_adversarial_paths_and_links(self) -> None:
        rng = random.Random(0xC60A03)
        prefix = "consumer-brand-skill-pack-v1.0.0"
        expected_digest = release_tree_digest({"SKILL.md": hashlib.sha256(b"# ok\n").hexdigest()})
        base_manifest = json.loads((ROOT / "skill-pack.json").read_text(encoding="utf-8"))

        bad_segments = (".", "..", "", "a\\b", "a\x00b")
        with tempfile.TemporaryDirectory(prefix="cgo-fuzz-") as raw:
            base = Path(raw).resolve()
            for seed in range(SEED_COUNT):
                bad_seg = rng.choice(bad_segments)
                template = rng.choice((
                    f"{prefix}/example/{bad_seg}/SKILL.md",
                    f"{prefix}/{bad_seg}/example/SKILL.md",
                    f"{prefix}/example//SKILL.md",
                    f"/{prefix}/example/SKILL.md",
                    f"{prefix}/example/SKILL.md/",
                ))
                archive = base / f"bad-path-{seed}.tar.gz"
                _write_tar_gz(
                    archive,
                    [
                        (prefix, None, 0o755, "dir"),
                        (template, b"# ok\n", 0o644, "file"),
                    ],
                )
                with self.assertRaises(ReleaseVerificationError, msg=f"seed={seed}: {template!r}"):
                    verify_archive(archive, prefix=prefix, expected_tree_digests={"example": expected_digest})

                # Manifest resource target fuzzer with randomized bad path forms.
                bad_target = rng.choice((
                    f"references/{bad_seg}/file.md",
                    f"{bad_seg}/file.md",
                    "references//file.md",
                    "/etc/passwd",
                    "references/file.md/",
                    ".",
                    "..",
                ))
                mutated = json.loads(json.dumps(base_manifest))
                mutated["skills"][0]["resources"] = [{"source": "README.md", "target": bad_target}]
                manifest_path = base / f"bad-manifest-{seed}.json"
                manifest_path.write_text(json.dumps(mutated), encoding="utf-8")
                with self.assertRaises(ManifestError, msg=f"seed={seed}: {bad_target!r}"):
                    load_manifest(manifest_path)

            # Both symlink and hardlink tar members must be rejected.
            for link_kind in ("symlink", "hardlink"):
                link_tar = base / f"{link_kind}.tar.gz"
                _write_tar_gz(
                    link_tar,
                    [
                        (prefix, None, 0o755, "dir"),
                        (f"{prefix}/example/SKILL.md", b"# ok\n", 0o644, "file"),
                        (f"{prefix}/example/extra.md", None, 0o644, link_kind),
                    ],
                )
                with self.assertRaisesRegex(ReleaseVerificationError, "link or special entry"):
                    verify_archive(link_tar, prefix=prefix, expected_tree_digests={"example": expected_digest})

    def test_regression_gzip_tar_bomb_bounded_decompression(self) -> None:
        prefix = "consumer-brand-skill-pack-v1.0.0"
        with tempfile.TemporaryDirectory(prefix="cgo-bomb-") as raw:
            base = Path(raw).resolve()
            bomb = base / "bomb.tar.gz"
            # Highly compressible 2 MiB zero payload compresses to ~3 KiB.
            _write_tar_gz(
                bomb,
                [
                    (prefix, None, 0o755, "dir"),
                    (f"{prefix}/example/SKILL.md", b"\x00" * (2 * 1024 * 1024), 0o644, "file"),
                ],
            )
            self.assertLess(bomb.stat().st_size, 32 * 1024)
            with patch.object(verify_release, "MAX_ARCHIVE_BYTES", 32 * 1024), patch.object(
                verify_release, "MAX_ARCHIVE_STREAM_BYTES", 64 * 1024
            ):
                with self.assertRaisesRegex(ReleaseVerificationError, "limits"):
                    verify_archive(
                        bomb,
                        prefix=prefix,
                        expected_tree_digests={"example": "0" * 64},
                    )

            # Trailing decompressed garbage after valid tar EOF must also be bounded.
            valid_tar = base / "valid.tar.gz"
            _write_tar_gz(
                valid_tar,
                [
                    (prefix, None, 0o755, "dir"),
                    (f"{prefix}/example/SKILL.md", b"# ok\n", 0o644, "file"),
                ],
            )
            with valid_tar.open("ab") as handle:
                with gzip.GzipFile(filename="", mode="wb", fileobj=handle, mtime=0) as extra_gz:
                    extra_gz.write(b"\x00" * (512 * 1024))
            expected_digest = release_tree_digest({"SKILL.md": hashlib.sha256(b"# ok\n").hexdigest()})
            with patch.object(verify_release, "MAX_ARCHIVE_BYTES", 32 * 1024), patch.object(
                verify_release, "MAX_ARCHIVE_STREAM_BYTES", 64 * 1024
            ):
                with self.assertRaisesRegex(ReleaseVerificationError, "limits"):
                    verify_archive(
                        valid_tar,
                        prefix=prefix,
                        expected_tree_digests={"example": expected_digest},
                    )

    def test_regression_bool_schema_version_and_backslash_names(self) -> None:
        with tempfile.TemporaryDirectory(prefix="cgo-schema-bs-") as raw:
            base = Path(raw).resolve()

            # 1. verify_release.read_attestation rejects bool schema_version (True == 1).
            rel_dir = base / "rel"
            rel_dir.mkdir()
            (rel_dir / "pack.attestation.json").write_text(
                json.dumps({"schema_version": True}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ReleaseVerificationError, "schema_version"):
                read_attestation(rel_dir)

            # 2. verify_release rejects backslashes in artifact name and archive prefix on POSIX.
            for bad_name in ("a\\b.tar.gz", "sub/file.tar.gz", "a\x00b", ".", "..", ""):
                with self.assertRaises(ReleaseVerificationError):
                    require_artifact_name(bad_name, "archive")
            with self.assertRaisesRegex(ReleaseVerificationError, "archive prefix"):
                verify_archive(base / "missing.tar.gz", prefix="bad\\prefix", expected_tree_digests={"a": "0" * 64})

            # 3. install_skill_pack rejects bool schema_version and backslash skill names.
            manifest = load_install_manifest()
            install_root = base / "installed"
            install_root.mkdir()
            journal = install_root / INSTALL_JOURNAL_NAME
            journal.write_text(
                json.dumps(
                    {
                        "schema_version": True,
                        "pack_name": manifest["pack_name"],
                        "pack_version": manifest["pack_version"],
                        "installer_version": INSTALLER_VERSION,
                        "transaction_id": "a" * 32,
                        "phase": "staging",
                        "skills": [],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(RuntimeError, "unsupported install transaction journal"):
                load_install_journal(install_root, {"a"})

            journal.write_text(
                json.dumps(
                    {
                        "schema_version": 2,
                        "pack_name": manifest["pack_name"],
                        "pack_version": manifest["pack_version"],
                        "installer_version": INSTALLER_VERSION,
                        "transaction_id": "a" * 32,
                        "phase": "staging",
                        "skills": [
                            {"name": "bad\\skill", "had_target": False, "tree_sha256": "0" * 64}
                        ],
                    }
                ),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(RuntimeError, "unsafe install transaction entry"):
                load_install_journal(install_root, {"bad\\skill"})
            journal.unlink()

            bad_bundle = base / "bundles" / "bad\\skill"
            bad_bundle.mkdir(parents=True)
            (bad_bundle / "SKILL.md").write_text("# bad\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "unsafe skill name"):
                install_bundles([bad_bundle], install_root)

            # 4. manifest.load_manifest rejects bool schema_version.
            raw_manifest = json.loads((ROOT / "skill-pack.json").read_text(encoding="utf-8"))
            raw_manifest["schema_version"] = True
            bad_manifest = base / "bool-manifest.json"
            bad_manifest.write_text(json.dumps(raw_manifest), encoding="utf-8")
            with self.assertRaisesRegex(ManifestError, "unsupported manifest schema"):
                load_manifest(bad_manifest)

    def test_regression_unit_economics_strict_sensitivity_refund_floor_and_dup_pairs(self) -> None:
        # 1. Duplicate CLI k=v keys rejected in parse_pairs.
        with self.assertRaisesRegex(ValueError, "duplicate CLI input key"):
            unit_economics.parse_pairs(["gmv=1000", "orders=10", "gmv=2000"])
        self.assertEqual(
            unit_economics.parse_pairs(["gmv=1000", "orders=10"]),
            {"gmv": "1000", "orders": "10"},
        )

        # 2. --strict --sensitivity keeps gmv/orders/aov consistent (valid=True).
        strict_base = {
            "gmv": 100000,
            "orders": 100,
            "aov": 1000,
            "product_cost_rate": 40,
            "platform_fee_rate": 5,
            "fulfillment_cost_per_order": 10,
            "gift_cost": 0,
            "sample_cost": 0,
            "refund_loss_rate": 5,
            "service_fee": 0,
            "content_cost": 0,
            "ad_spend": 10000,
            "target_profit": 0,
        }
        res = unit_economics.calculate(strict_base, strict=True, sensitivity=True)
        for name, variant in res["sensitivity"].items():
            self.assertTrue(variant["valid"], f"strict sensitivity scenario failed: {name}: {variant}")

        # Also works in strict mode when only orders + aov (no gmv) are provided.
        orders_aov_only = dict(strict_base)
        orders_aov_only.pop("gmv")
        res_oa = unit_economics.calculate(orders_aov_only, strict=True, sensitivity=True)
        for name, variant in res_oa["sensitivity"].items():
            self.assertTrue(variant["valid"], f"orders+aov strict sensitivity failed: {name}: {variant}")

        # 3. Refund stress floor when refund_loss > gmv must NEVER make downside stress look better!
        heavy_refund = dict(strict_base)
        heavy_refund.pop("refund_loss_rate")
        heavy_refund["refund_loss"] = 150000  # 150% of GMV
        res_heavy = unit_economics.calculate(heavy_refund, strict=True, sensitivity=True)
        base_profit = res_heavy["metrics"]["channel_net_profit"]
        for key, delta in (("refund_loss_rate_plus_3pt", 0.03), ("refund_loss_rate_plus_5pt", 0.05)):
            variant = res_heavy["sensitivity"][key]
            self.assertTrue(variant["valid"], f"{key}: {variant}")
            self.assertLess(variant["channel_net_profit"], base_profit)
            self.assertAlmostEqual(
                variant["channel_net_profit"],
                base_profit - delta * strict_base["gmv"],
                places=2,
            )

        # Same monotonic downside invariant for creator_commission > gmv.
        heavy_comm = dict(strict_base)
        heavy_comm["creator_commission"] = 120000
        heavy_comm["pit_fee"] = 0
        res_comm = unit_economics.calculate(heavy_comm, strict=True, scenario="talent", sensitivity=True)
        comm_base_profit = res_comm["metrics"]["channel_net_profit"]
        comm_var = res_comm["sensitivity"]["creator_commission_rate_plus_5pt"]
        self.assertTrue(comm_var["valid"], comm_var)
        self.assertLess(comm_var["channel_net_profit"], comm_base_profit)
        self.assertAlmostEqual(
            comm_var["channel_net_profit"],
            comm_base_profit - 0.05 * strict_base["gmv"],
            places=2,
        )


if __name__ == "__main__":
    unittest.main()
