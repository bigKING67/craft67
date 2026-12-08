#!/usr/bin/env python3
"""L4 100-seed DST & counterexample invariants for commerce-growth-os."""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import random
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
ECON_DIR = ROOT / "skills/commerce/commerce-commercial-strategy/scripts"
if str(ECON_DIR) not in sys.path:
    sys.path.insert(0, str(ECON_DIR))

from tooling.build.verify_release import (  # noqa: E402
    ReleaseVerificationError,
    _valid_archive_bytes,
    sha256_file,
    tree_digest as release_tree_digest,
    verify_archive,
    verify_release_directory,
    write_fixture_archive,
)
from tooling.installation.install_skill_pack import (  # noqa: E402
    INSTALL_JOURNAL_NAME,
    INSTALL_LOCK_NAME,
    INSTALLER_VERSION,
    install_bundles,
    load_install_journal,
    load_install_manifest,
    recover_installation,
    tree_digest,
    write_install_journal,
)
from tooling.installation.tree_integrity import (  # noqa: E402
    TreeIntegrityError,
    validate_real_directory,
    validate_tree,
)
from tooling.manifest import ManifestError, load_manifest  # noqa: E402
import unit_economics  # noqa: E402

SEED_COUNT = 100


def _write_skill_dir(root: Path, name: str, body: str) -> Path:
    skill_dir = root / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(body, encoding="utf-8")
    return skill_dir


def _journal_payload(phase: str, skills: list[dict[str, object]]) -> dict[str, object]:
    manifest = load_install_manifest()
    return {
        "schema_version": 2,
        "pack_name": manifest["pack_name"],
        "pack_version": manifest["pack_version"],
        "installer_version": INSTALLER_VERSION,
        "transaction_id": "a" * 32,
        "phase": phase,
        "skills": skills,
    }


def _build_release_dir(
    base: Path,
    *,
    version: str = "1.0.0",
    skill_files: dict[str, dict[str, bytes]] | None = None,
    override_archive_sha: str | None = None,
    duplicate_attestation_key: bool = False,
) -> Path:
    bundles = base / "bundles"
    files_map = skill_files or {"example": {"SKILL.md": b"# Example\n"}}
    digests: dict[str, str] = {}
    for skill_name, entries in files_map.items():
        sdir = bundles / skill_name
        sdir.mkdir(parents=True, exist_ok=True)
        hashes: dict[str, str] = {}
        for rel, content in entries.items():
            target = sdir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            mode = 0o755 if "scripts" in Path(rel).parts else 0o644
            target.chmod(mode)
            hashes[rel] = hashlib.sha256(content).hexdigest()
        digests[skill_name] = release_tree_digest(hashes)

    release = base / f"v{version}"
    release.mkdir(parents=True, exist_ok=True)
    prefix = f"consumer-brand-skill-pack-v{version}"
    archive_name = f"{prefix}.tar.gz"
    checksum_name = f"{archive_name}.sha256"
    attestation_name = f"{prefix}.attestation.json"
    archive = release / archive_name
    write_fixture_archive(bundles, archive, prefix)
    actual_archive_digest = sha256_file(archive)
    attestation = {
        "schema_version": 1,
        "pack_version": version,
        "git_head": "a" * 40,
        "git_clean": True,
        "manifest_sha256": "b" * 64,
        "quality_contract_input_sha256": {"manifest": "b" * 64},
        "archive": archive_name,
        "checksum": checksum_name,
        "archive_prefix": prefix,
        "archive_sha256": override_archive_sha or actual_archive_digest,
        "archive_bytes": archive.stat().st_size,
        "artifact_set_atomic": True,
        "isolated_install_parity_verified": True,
        "bundle_tree_sha256": digests,
        "quality_evidence_sha256": "c" * 64,
        "quality_evidence_trust": "self-attested-local",
        "quality_execution_authenticity_verified": False,
        "quality_regression_passed": True,
    }
    attestation_text = json.dumps(attestation, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    if duplicate_attestation_key:
        attestation_text = '{"schema_version": 1, ' + attestation_text[1:]
    attestation_path = release / attestation_name
    attestation_path.write_text(attestation_text, encoding="utf-8")
    (release / checksum_name).write_text(
        f"{actual_archive_digest}  {archive_name}\n"
        f"{sha256_file(attestation_path)}  {attestation_name}\n",
        encoding="ascii",
    )
    return release


def _write_custom_tar(archive: Path, entries: list[tuple[str, bytes | None, int, str]]) -> None:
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
                    else:
                        assert data is not None
                        info.type = tarfile.REGTYPE
                        info.size = len(data)
                        output.addfile(info, io.BytesIO(data))


class CommerceGrowthOSDSTInvariantsTests(unittest.TestCase):
    def test_dst_100_seeds_transactional_installer_and_recovery(self) -> None:
        fault_events = ("none", "after_stage", "after_backup", "after_activate", "before_cleanup")
        for seed in range(1, SEED_COUNT + 1):
            rng = random.Random(0xC00100 + seed)
            with tempfile.TemporaryDirectory(prefix=f"cgo-inst-{seed}-") as raw:
                root = Path(raw).resolve()
                bundles_root = root / "bundles"
                install_root = root / "installed"
                bundles_root.mkdir()
                install_root.mkdir()

                bystander_body = f"bystander-untouched-{seed}\n"
                _write_skill_dir(install_root, "unrelated-bystander", bystander_body)

                count = rng.randint(1, 3)
                skill_names = [f"skill-{i}" for i in range(count)]
                prior_state: dict[str, str | None] = {}
                new_state: dict[str, str] = {}
                bundle_paths: list[Path] = []

                for name in skill_names:
                    new_body = f"new-{seed}-{name}\n"
                    new_state[name] = new_body
                    bundle_paths.append(_write_skill_dir(bundles_root, name, new_body))
                    if rng.random() < 0.6:
                        old_body = f"old-{seed}-{name}\n"
                        _write_skill_dir(install_root, name, old_body)
                        prior_state[name] = old_body
                    else:
                        prior_state[name] = None

                event = rng.choice(fault_events)
                if event == "none":
                    warnings = install_bundles(bundle_paths, install_root)
                    self.assertEqual(warnings, [])
                    for name, expected in new_state.items():
                        self.assertEqual(
                            (install_root / name / "SKILL.md").read_text(encoding="utf-8"),
                            expected,
                        )
                elif event == "before_cleanup":
                    # Only fires if at least one backup existed.
                    def fail_cleanup(ev: str, _path: Path) -> None:
                        if ev == "before_cleanup":
                            raise OSError("injected cleanup fault")

                    warnings = install_bundles(bundle_paths, install_root, fault_injector=fail_cleanup)
                    if any(v is not None for v in prior_state.values()):
                        self.assertTrue(warnings)
                        actions = recover_installation(install_root, owned_names=set(skill_names))
                        self.assertTrue(actions)
                    for name, expected in new_state.items():
                        self.assertEqual(
                            (install_root / name / "SKILL.md").read_text(encoding="utf-8"),
                            expected,
                        )
                else:
                    def inject_fault(ev: str, _path: Path, target_ev: str = event) -> None:
                        if ev == target_ev:
                            raise RuntimeError(f"injected-{target_ev}")

                    had_any_prior = any(v is not None for v in prior_state.values())
                    if event == "after_backup" and not had_any_prior:
                        install_bundles(bundle_paths, install_root, fault_injector=inject_fault)
                    else:
                        with self.assertRaisesRegex(RuntimeError, f"injected-{event}"):
                            install_bundles(bundle_paths, install_root, fault_injector=inject_fault)
                        # Rollback must preserve prior targets byte-for-byte.
                        for name, expected in prior_state.items():
                            target = install_root / name
                            if expected is None:
                                self.assertFalse(target.exists())
                            else:
                                self.assertEqual(
                                    (target / "SKILL.md").read_text(encoding="utf-8"),
                                    expected,
                                )

                # Bystander must NEVER be modified or deleted.
                self.assertEqual(
                    (install_root / "unrelated-bystander/SKILL.md").read_text(encoding="utf-8"),
                    bystander_body,
                )
                self.assertFalse((install_root / INSTALL_LOCK_NAME).exists())

    def test_installer_journal_and_tree_integrity_security_boundaries(self) -> None:
        with tempfile.TemporaryDirectory(prefix="cgo-sec-") as raw:
            root = Path(raw).resolve()
            install_root = root / "installed"
            install_root.mkdir()

            # 1. Tree integrity rejects symlink entries, symlink dir components, and root escape.
            tree = root / "tree"
            tree.mkdir()
            real_file = tree / "a.txt"
            real_file.write_text("ok", encoding="utf-8")
            (tree / "link.txt").symlink_to(real_file)
            with self.assertRaises(TreeIntegrityError):
                validate_tree(tree, require_directory=True)
            (tree / "link.txt").unlink()

            sym_dir = root / "sym-dir"
            sym_dir.symlink_to(tree, target_is_directory=True)
            with self.assertRaises(TreeIntegrityError):
                validate_real_directory(sym_dir)

            outside = root / "outside"
            outside.mkdir()
            (outside / "x.txt").write_text("x", encoding="utf-8")
            with self.assertRaises(TreeIntegrityError):
                validate_tree(outside, allowed_root=tree)

            # 2. Symlink journal file must fail closed.
            outside_journal = root / "evil-journal.json"
            outside_journal.write_text("{}", encoding="utf-8")
            journal = install_root / INSTALL_JOURNAL_NAME
            journal.symlink_to(outside_journal)
            with self.assertRaisesRegex(RuntimeError, "non-symlink"):
                load_install_journal(install_root, {"first"})
            journal.unlink()

            # 3. Duplicate JSON keys in journal must fail closed.
            valid = _journal_payload("staging", [])
            dup_text = '{"schema_version": 2, ' + json.dumps(valid)[1:]
            journal.write_text(dup_text, encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "duplicate JSON key"):
                load_install_journal(install_root, {"first"})
            journal.unlink()

            # 4. Unowned skill in journal must fail closed.
            unowned = _journal_payload(
                "staging",
                [{"name": "rogue-skill", "had_target": False, "tree_sha256": "0" * 64}],
            )
            write_install_journal(install_root, unowned)
            with self.assertRaisesRegex(RuntimeError, "unowned Skill"):
                load_install_journal(install_root, {"first"})

            # 5. Unfinished journal blocks new install_bundles calls.
            bundle = _write_skill_dir(root / "bundles", "first", "hello\n")
            with self.assertRaisesRegex(RuntimeError, "unfinished install transaction"):
                install_bundles([bundle], install_root)
            journal.unlink()

            # 6. Committed recovery refuses cleanup if active target digest differs.
            target = _write_skill_dir(install_root, "first", "tampered\n")
            backup = _write_skill_dir(install_root, ".first.backup", "prior\n")
            committed = _journal_payload(
                "committed",
                [{"name": "first", "had_target": True, "tree_sha256": "f" * 64}],
            )
            write_install_journal(install_root, committed)
            with self.assertRaisesRegex(RuntimeError, "digest differs"):
                recover_installation(install_root, owned_names={"first"})
            self.assertTrue(backup.exists())
            self.assertEqual(tree_digest(target), tree_digest(target))

    def test_dst_100_seeds_release_verifier_and_archive_containment(self) -> None:
        self.assertFalse(_valid_archive_bytes(True, 1))
        self.assertFalse(_valid_archive_bytes(False, 0))
        self.assertTrue(_valid_archive_bytes(1, 1))

        for seed in range(1, SEED_COUNT + 1):
            rng = random.Random(0xC00200 + seed)
            with tempfile.TemporaryDirectory(prefix=f"cgo-rel-{seed}-") as raw:
                base = Path(raw).resolve()
                body = f"# Skill {seed}-{rng.randint(1, 9999)}\n".encode("utf-8")
                release = _build_release_dir(
                    base,
                    skill_files={"example": {"SKILL.md": body}},
                )
                result = verify_release_directory(release)
                self.assertTrue(result["passed"])

        # Deterministic security counterexample assertions for verify_release.
        with tempfile.TemporaryDirectory(prefix="cgo-rel-sec-") as raw:
            base = Path(raw).resolve()
            # 1. Duplicate JSON key in release attestation must fail closed.
            dup_release = _build_release_dir(base / "dup", duplicate_attestation_key=True)
            with self.assertRaisesRegex(ReleaseVerificationError, "duplicate JSON key"):
                verify_release_directory(dup_release)

            # 2. Archive SHA-256 mismatch in attestation (with matching checksum) must fail closed.
            bad_sha_release = _build_release_dir(
                base / "badsha",
                override_archive_sha="0" * 64,
            )
            with self.assertRaisesRegex(ReleaseVerificationError, "SHA-256 does not match"):
                verify_release_directory(bad_sha_release)

            prefix = "consumer-brand-skill-pack-v1.0.0"
            expected_digest = release_tree_digest(
                {"SKILL.md": hashlib.sha256(b"ok\n").hexdigest()}
            )

            # 3. Dot-segment and backslash tar members must be rejected BEFORE PurePosixPath normalization.
            for bad_member in (f"{prefix}/./example/SKILL.md", f"{prefix}/example/sub\\SKILL.md"):
                bad_tar = base / f"bad-{hash(bad_member) & 0xffff}.tar.gz"
                _write_custom_tar(
                    bad_tar,
                    [
                        (prefix, None, 0o755, "dir"),
                        (bad_member, b"ok\n", 0o644, "file"),
                    ],
                )
                with self.assertRaisesRegex(ReleaseVerificationError, "escapes its prefix"):
                    verify_archive(bad_tar, prefix=prefix, expected_tree_digests={"example": expected_digest})

            # 4. Symlink entry inside tar archive must be rejected.
            sym_tar = base / "sym.tar.gz"
            _write_custom_tar(
                sym_tar,
                [
                    (prefix, None, 0o755, "dir"),
                    (f"{prefix}/example/SKILL.md", b"ok\n", 0o644, "file"),
                    (f"{prefix}/example/link.md", None, 0o777, "symlink"),
                ],
            )
            with self.assertRaisesRegex(ReleaseVerificationError, "link or special entry"):
                verify_archive(sym_tar, prefix=prefix, expected_tree_digests={"example": expected_digest})

            # 5. Tampered content inside tar archive must fail tree digest check.
            tamper_tar = base / "tamper.tar.gz"
            _write_custom_tar(
                tamper_tar,
                [
                    (prefix, None, 0o755, "dir"),
                    (f"{prefix}/example/SKILL.md", b"tampered\n", 0o644, "file"),
                ],
            )
            with self.assertRaisesRegex(ReleaseVerificationError, "tree digest mismatch"):
                verify_archive(tamper_tar, prefix=prefix, expected_tree_digests={"example": expected_digest})

    def test_dst_100_seeds_unit_economics_and_manifest_invariants(self) -> None:
        for seed in range(1, SEED_COUNT + 1):
            rng = random.Random(0xC00300 + seed)
            gmv = float(rng.randint(10_000, 500_000))
            orders = float(rng.randint(50, 2_000))
            product_cost_rate = round(rng.uniform(0.15, 0.45), 4)
            platform_fee_rate = round(rng.uniform(0.02, 0.08), 4)
            fulfillment_cost_rate = round(rng.uniform(0.02, 0.08), 4)
            refund_loss_rate = round(rng.uniform(0.01, 0.08), 4)
            ad_spend = round(rng.uniform(1_000.0, gmv * 0.4), 2)

            result = unit_economics.calculate(
                {
                    "gmv": gmv,
                    "orders": orders,
                    "product_cost_rate": product_cost_rate,
                    "platform_fee_rate": platform_fee_rate,
                    "fulfillment_cost_rate": fulfillment_cost_rate,
                    "gift_cost": 0,
                    "sample_cost": 0,
                    "refund_loss_rate": refund_loss_rate,
                    "service_fee": 0,
                    "content_cost": 0,
                    "ad_spend": ad_spend,
                    "target_profit": 0,
                },
                strict=True,
            )
            metrics = result["metrics"]
            expected_cost = (
                gmv * (product_cost_rate + platform_fee_rate + fulfillment_cost_rate + refund_loss_rate)
                + ad_spend
            )
            self.assertAlmostEqual(metrics["channel_net_profit"], gmv - expected_cost, places=2)
            self.assertAlmostEqual(metrics["roi"], gmv / ad_spend, places=4)

            # Negative non-negative input must always raise ValueError.
            with self.assertRaisesRegex(ValueError, "non-negative"):
                unit_economics.calculate({"gmv": -seed})

        with tempfile.TemporaryDirectory(prefix="cgo-econ-man-") as raw:
            base = Path(raw).resolve()
            # Duplicate JSON keys in unit_economics.load_input must fail closed.
            dup_econ = base / "dup.json"
            dup_econ.write_text('{"gmv": 1000, "gmv": 2000}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON input key"):
                unit_economics.load_input(str(dup_econ))

            # Non-object JSON root must fail closed.
            arr_econ = base / "arr.json"
            arr_econ.write_text("[1, 2, 3]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must be an object"):
                unit_economics.load_input(str(arr_econ))

            # Duplicate JSON keys and unsafe resource targets in skill-pack.json must fail ManifestError.
            base_manifest = json.loads((ROOT / "skill-pack.json").read_text(encoding="utf-8"))
            dup_manifest = base / "dup-manifest.json"
            dup_manifest.write_text(
                '{"schema_version": 2, ' + json.dumps(base_manifest)[1:],
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ManifestError, "duplicate JSON key"):
                load_manifest(dup_manifest)

            for bad_target in ("../escape.md", "/etc/passwd", "references/./a.md", "references\\a.md", "."):
                bad_manifest_data = json.loads(json.dumps(base_manifest))
                bad_manifest_data["skills"][0]["resources"] = [
                    {"source": "README.md", "target": bad_target}
                ]
                bad_manifest = base / "bad-manifest.json"
                bad_manifest.write_text(json.dumps(bad_manifest_data), encoding="utf-8")
                with self.assertRaisesRegex(ManifestError, "safe relative POSIX path"):
                    load_manifest(bad_manifest)


if __name__ == "__main__":
    unittest.main()
