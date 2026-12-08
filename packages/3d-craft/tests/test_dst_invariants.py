"""Seeded L4 Deterministic Simulation Testing (DST) for 3d-craft."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import math
import random
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SKILL_SCRIPTS_DIR = ROOT / "skills" / "3d-craft" / "scripts"
SEEDS = tuple(range(100))


def _load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


three_d = _load_module("three_d_craft_dst", SKILL_SCRIPTS_DIR / "3d_craft.py")


def _tree_snapshot(root: Path) -> dict[str, tuple[str, bytes | str | None]]:
    snap: dict[str, tuple[str, bytes | str | None]] = {}
    if not root.exists():
        return snap
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            snap[rel] = ("symlink", str(path.readlink()))
        elif path.is_dir():
            snap[rel] = ("dir", None)
        else:
            snap[rel] = ("file", path.read_bytes())
    return snap


class ThreeDCraftDSTTests(unittest.TestCase):
    def test_seeded_route_and_init_run_atomicity_100_seeds(self) -> None:
        targets = ("blender", "bridge", "web3d")
        intents = ("build", "repair", "validate")
        profiles = ("prop", "product-hero")
        tiers = ("draft", "production")
        modes = ("procedural", "template")
        evidences = ("static", "rendered", "runtime", "assured")

        for seed in SEEDS:
            rng = random.Random(seed)
            target = rng.choice(targets)
            intent = rng.choice(intents)
            profile = rng.choice(profiles)
            tier = rng.choice(tiers)
            mode = rng.choice(modes)
            evidence = rng.choice(evidences)

            expected_invalid = (target == "blender" and evidence == "runtime") or (
                target == "web3d" and evidence == "rendered"
            )

            with tempfile.TemporaryDirectory(prefix=f"3dc-dst-{seed}-") as raw:
                base = Path(raw).resolve()
                run_dir = base / f"run-{seed}"
                args = argparse.Namespace(
                    project_key=f"prop-{seed}",
                    run_id=f"run-seed-{seed:04d}",
                    run_dir=str(run_dir),
                    target=target,
                    intent=intent,
                    profile=profile,
                    quality_tier=tier,
                    authoring_mode=mode,
                    evidence_level=evidence,
                )
                if expected_invalid:
                    with self.assertRaises(ValueError):
                        three_d.init_run(args)
                    # Atomicity invariant: failed init_run MUST leave run_dir absent!
                    self.assertFalse(
                        run_dir.exists(),
                        f"seed={seed}: failed init_run polluted {run_dir}",
                    )
                    continue

                out = three_d.init_run(args)
                self.assertEqual("pass", out["status"])
                for sub in ("source", "assets", "evidence", "reports"):
                    self.assertTrue((run_dir / sub).is_dir())
                run_json = three_d.load_json(run_dir / "run.json")
                self.assertIsNotNone(run_json)
                assert run_json is not None
                self.assertEqual("3d-craft.run.v1", run_json["schema"])
                self.assertEqual(args.run_id, run_json["run_id"])

                # Gate-presence oracle
                gates = set(run_json["route"]["hard_gates"])
                self.assertTrue({"authority", "delivery"}.issubset(gates))
                if target in {"bridge", "web3d"}:
                    self.assertIn("gltf", gates)
                if target in {"bridge", "web3d"} and evidence in {"runtime", "assured"}:
                    self.assertIn("web_runtime", gates)
                else:
                    self.assertNotIn("web_runtime", gates)

                # Non-empty re-init refusal invariant
                with self.assertRaisesRegex(ValueError, "absent or empty"):
                    three_d.init_run(args)

    def test_seeded_verified_file_entry_and_json_integrity_100_seeds(self) -> None:
        with tempfile.TemporaryDirectory(prefix="3dc-file-dst-") as raw:
            base = Path(raw).resolve()
            inside = base / "inside"
            outside = base / "outside"
            inside.mkdir()
            outside.mkdir()

            for seed in SEEDS:
                rng = random.Random(seed + 10_000)
                size = rng.choice([0, 1, rng.randint(2, 256)])
                payload = rng.randbytes(size)
                f_in = inside / f"blob-{seed}.bin"
                f_in.write_bytes(payload)
                digest = hashlib.sha256(payload).hexdigest()

                # Valid entry MUST pass
                self.assertTrue(
                    three_d.verified_file_entry(
                        {"path": str(f_in), "sha256": digest, "bytes": size},
                        root=inside,
                        require_bytes=True,
                    )
                )

                # Bool bytes (False==0, True==1) MUST fail closed
                bool_bytes = size == 1
                self.assertFalse(
                    three_d.verified_file_entry(
                        {"path": str(f_in), "sha256": digest, "bytes": bool_bytes},
                        root=inside,
                        require_bytes=True,
                    )
                )

                # Wrong byte count or wrong hash MUST fail closed
                self.assertFalse(
                    three_d.verified_file_entry(
                        {"path": str(f_in), "sha256": digest, "bytes": size + 1},
                        root=inside,
                        require_bytes=True,
                    )
                )
                flipped_char = "0" if digest[0] != "0" else "1"
                bad_digest = flipped_char + digest[1:]
                self.assertFalse(
                    three_d.verified_file_entry(
                        {"path": str(f_in), "sha256": bad_digest, "bytes": size},
                        root=inside,
                        require_bytes=True,
                    )
                )

                # Outside file & symlink escape MUST fail closed
                f_out = outside / f"ext-{seed}.bin"
                f_out.write_bytes(payload)
                self.assertFalse(
                    three_d.verified_file_entry(
                        {"path": str(f_out), "sha256": digest, "bytes": size},
                        root=inside,
                        require_bytes=True,
                    )
                )
                sym = inside / f"sym-{seed}.bin"
                sym.symlink_to(f_out)
                self.assertFalse(
                    three_d.verified_file_entry(
                        {"path": str(sym), "sha256": digest, "bytes": size},
                        root=inside,
                        require_bytes=True,
                    )
                )

                # Duplicate-key JSON MUST fail closed (returns None)
                dup = inside / f"dup-{seed}.json"
                dup.write_text(f'{{"k": {seed}, "k": {seed + 1}}}\n', encoding="utf-8")
                self.assertIsNone(three_d.load_json(dup))

                # is_number oracle
                sample = rng.choice([0, 1, -3.5, True, False, math.nan, math.inf, -math.inf, "1", None])
                expected_num = (
                    isinstance(sample, (int, float))
                    and not isinstance(sample, bool)
                    and math.isfinite(sample)
                )
                self.assertEqual(expected_num, three_d.is_number(sample))

    def test_seeded_validate_run_read_only_and_fail_closed_100_seeds(self) -> None:
        for seed in SEEDS:
            rng = random.Random(seed + 20_000)
            with tempfile.TemporaryDirectory(prefix=f"3dc-val-{seed}-") as raw:
                base = Path(raw).resolve()
                run_dir = base / f"run-{seed}"
                three_d.init_run(
                    argparse.Namespace(
                        project_key=f"prop-{seed}",
                        run_id=f"run-val-{seed:04d}",
                        run_dir=str(run_dir),
                        target=rng.choice(["blender", "bridge", "web3d"]),
                        intent=rng.choice(["build", "validate"]),
                        profile="prop",
                        quality_tier="draft",
                        authoring_mode="procedural",
                        evidence_level="static",
                    )
                )

                fault = rng.choice(
                    [
                        "incomplete",
                        "delete_run_json",
                        "corrupt_json",
                        "duplicate_key_run_json",
                        "symlink_run_json",
                    ]
                )
                run_json_path = run_dir / "run.json"
                if fault == "delete_run_json":
                    run_json_path.unlink()
                elif fault == "corrupt_json":
                    run_json_path.write_text("{not valid json", encoding="utf-8")
                elif fault == "duplicate_key_run_json":
                    run_json_path.write_text(
                        '{"schema": "3d-craft.run.v1", "schema": "3d-craft.run.v1"}\n',
                        encoding="utf-8",
                    )
                elif fault == "symlink_run_json":
                    outside_run = base / "outside-run.json"
                    outside_run.write_text(run_json_path.read_text(encoding="utf-8"), encoding="utf-8")
                    run_json_path.unlink()
                    run_json_path.symlink_to(outside_run)

                before = _tree_snapshot(run_dir)
                if fault == "symlink_run_json":
                    with self.assertRaisesRegex(ValueError, "symlink"):
                        three_d.validate_run(argparse.Namespace(run_dir=str(run_dir)))
                    self.assertEqual(before, _tree_snapshot(run_dir), f"seed={seed}")
                    continue

                report, rc = three_d.validate_run(argparse.Namespace(run_dir=str(run_dir)))
                after = _tree_snapshot(run_dir)

                # Isolation invariant: validate_run NEVER touches source/assets/evidence,
                # and only updates run.json when run.json was already a valid regular file.
                allowed_writes = {"reports/validation.json"}
                if fault == "incomplete":
                    allowed_writes.add("run.json")
                before_preserved = {k: v for k, v in before.items() if k not in allowed_writes}
                after_preserved = {k: v for k, v in after.items() if k not in allowed_writes}
                self.assertEqual(before_preserved, after_preserved, f"seed={seed} fault={fault}")
                written = three_d.load_json(run_dir / "reports" / "validation.json")
                self.assertIsNotNone(written)
                self.assertEqual(
                    {k: v for k, v in report.items() if k != "command"},
                    written,
                )
                # Fail-closed invariant: none of these incomplete/corrupted runs can pass
                self.assertEqual(2, rc, f"seed={seed} fault={fault}")
                self.assertNotEqual("PASS", report.get("status"), f"seed={seed} fault={fault}")
                self.assertIsInstance(report.get("issues"), list)
                self.assertTrue(report["issues"], f"seed={seed} fault={fault}")


if __name__ == "__main__":
    unittest.main()
