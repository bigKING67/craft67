"""Seeded property and counterexample regression tests for 3d-craft (P2-14A)."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import math
import random
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
SKILL_SCRIPTS_DIR = ROOT / "skills" / "3d-craft" / "scripts"
SEEDS = tuple(range(100))


def _load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


three_d = _load_module("three_d_craft_bug_props", SKILL_SCRIPTS_DIR / "3d_craft.py")
package_skill = _load_module("three_d_package_bug_props", SCRIPTS_DIR / "package_skill.py")


def _gen_finite_value(rng: random.Random, depth: int = 0) -> Any:
    if depth >= 3:
        return rng.choice([None, True, False, 0, -7, 42, 0.25, -3.5, "", "mesh", "glb"])
    kind = rng.randrange(6)
    if kind < 3:
        return rng.choice([None, True, False, rng.randint(-100, 100), round(rng.uniform(-50, 50), 3), f"v{rng.randint(0, 99)}"])
    if kind == 3:
        return [_gen_finite_value(rng, depth + 1) for _ in range(rng.randint(0, 3))]
    return {
        f"k{i}": _gen_finite_value(rng, depth + 1)
        for i in range(rng.randint(1, 3))
    }


def _gen_finite_dict(rng: random.Random) -> dict[str, Any]:
    return {
        f"field_{i}": _gen_finite_value(rng, 1)
        for i in range(rng.randint(1, 4))
    }


def _inject_nonfinite_at_random_leaf(obj: dict[str, Any], rng: random.Random, bad: float) -> dict[str, Any]:
    mutated = copy.deepcopy(obj)
    depth = rng.randint(0, 3)
    cursor: dict[str, Any] = mutated
    for level in range(depth):
        key = f"nest_{level}"
        cursor[key] = {}
        cursor = cursor[key]
    if rng.random() < 0.5:
        cursor["poison"] = bad
    else:
        cursor["poison_list"] = [1, bad, 2]
    return mutated


class ThreeDCraftBugPropertyTests(unittest.TestCase):
    def test_seeded_write_json_atomic_roundtrip_and_nonfinite_rejection(self) -> None:
        nonfinite_values = (math.nan, math.inf, -math.inf)

        with tempfile.TemporaryDirectory(prefix="3dc-atomic-") as raw:
            base = Path(raw).resolve()
            for seed in SEEDS:
                rng = random.Random(seed + 61_000)
                target = base / f"sub-{seed % 7}" / f"doc-{seed}.json"
                finite_doc = _gen_finite_dict(rng)

                # Finite JSON round-trips cleanly with zero leftover temp files.
                three_d.write_json_atomic(target, finite_doc)
                self.assertEqual(finite_doc, three_d.load_json(target), f"seed={seed}")
                self.assertEqual([], list(target.parent.glob(f".{target.name}.*.tmp")))

                # Injecting NaN / ±Inf at a random leaf MUST raise ValueError,
                # preserve the pre-existing file verbatim, and leave no temp files.
                before_bytes = target.read_bytes()
                poisoned = _inject_nonfinite_at_random_leaf(
                    finite_doc, rng, rng.choice(nonfinite_values)
                )
                with self.assertRaises(ValueError, msg=f"seed={seed} allowed non-finite write"):
                    three_d.write_json_atomic(target, poisoned)
                self.assertEqual(before_bytes, target.read_bytes(), f"seed={seed} corrupted destination")
                self.assertEqual([], list(target.parent.glob(f".{target.name}.*.tmp")))

    def test_write_json_atomic_rejects_symlink_target_and_symlink_parent(self) -> None:
        with tempfile.TemporaryDirectory(prefix="3dc-atomic-sym-") as raw:
            base = Path(raw).resolve()
            outside = base / "outside"
            outside.mkdir()
            sentinel = outside / "sentinel.json"
            sentinel.write_text('{"preserve": true}\n', encoding="utf-8")

            # 1) Symlink target pointing to an existing file
            sym_target = base / "link.json"
            sym_target.symlink_to(sentinel)
            with self.assertRaisesRegex(ValueError, "symlink"):
                three_d.write_json_atomic(sym_target, {"overwrite": True})
            self.assertEqual('{"preserve": true}\n', sentinel.read_text(encoding="utf-8"))

            # 2) Dangling symlink target
            dangling_dest = outside / "never-created.json"
            dangling_link = base / "dangling.json"
            dangling_link.symlink_to(dangling_dest)
            with self.assertRaisesRegex(ValueError, "symlink"):
                three_d.write_json_atomic(dangling_link, {"overwrite": True})
            self.assertFalse(dangling_dest.exists())

            # 3) Symlink parent directory
            sym_parent = base / "sym-dir"
            sym_parent.symlink_to(outside, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symlink"):
                three_d.write_json_atomic(sym_parent / "escape.json", {"escape": True})
            self.assertFalse((outside / "escape.json").exists())

    def test_seeded_load_json_rejects_nonfinite_constants(self) -> None:
        tokens = ("NaN", "Infinity", "-Infinity")
        with tempfile.TemporaryDirectory(prefix="3dc-load-nan-") as raw:
            base = Path(raw).resolve()
            for seed in SEEDS[:50]:
                rng = random.Random(seed + 62_000)
                token = rng.choice(tokens)
                path = base / f"bad-{seed}.json"
                if seed % 2 == 0:
                    payload = f'{{"metric": {token}, "seed": {seed}}}\n'
                else:
                    payload = f'{{"nested": {{"arr": [1, {token}, 2]}}, "seed": {seed}}}\n'
                path.write_text(payload, encoding="utf-8")
                self.assertIsNone(
                    three_d.load_json(path),
                    f"seed={seed} token={token} was unexpectedly accepted by load_json",
                )

    def test_tree_sha256_rejects_symlinks_and_matches_clean_tree(self) -> None:
        with tempfile.TemporaryDirectory(prefix="3dc-tree-") as raw:
            base = Path(raw).resolve()
            outside = base / "outside.txt"
            outside.write_text("secret\n", encoding="utf-8")
            outside_dir = base / "outside-dir"
            outside_dir.mkdir()
            (outside_dir / "nested.txt").write_text("secret-dir\n", encoding="utf-8")

            clean = base / "clean"
            (clean / "sub").mkdir(parents=True)
            (clean / "a.txt").write_text("alpha\n", encoding="utf-8")
            (clean / "sub" / "b.txt").write_text("beta\n", encoding="utf-8")

            # Clean tree digest matches independent oracle
            oracle = hashlib.sha256()
            for rel, content in (("a.txt", b"alpha\n"), ("sub/b.txt", b"beta\n")):
                oracle.update(f"{hashlib.sha256(content).hexdigest()}  ./{rel}\n".encode())
            self.assertEqual(oracle.hexdigest(), three_d.tree_sha256(clean))

            # Symlink root rejected
            sym_root = base / "sym-root"
            sym_root.symlink_to(clean, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symlink"):
                three_d.tree_sha256(sym_root)

            # Symlink file inside tree rejected
            (clean / "link.txt").symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "symlink"):
                three_d.tree_sha256(clean)
            (clean / "link.txt").unlink()

            # Symlink directory inside tree rejected
            (clean / "link-dir").symlink_to(outside_dir, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symlink"):
                three_d.tree_sha256(clean)
            (clean / "link-dir").unlink()

            # Broken symlink inside tree rejected
            (clean / "broken-link").symlink_to(base / "does-not-exist")
            with self.assertRaisesRegex(ValueError, "symlink"):
                three_d.tree_sha256(clean)

    def test_skill_version_matches_version_files(self) -> None:
        root_version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        skill_version = (ROOT / "skills" / "3d-craft" / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(root_version, skill_version)
        self.assertEqual(root_version, three_d.SKILL_VERSION)
        self.assertEqual(root_version, three_d.doctor_payload()["skill_version"])

    def test_package_zip_normalizes_external_attr_deterministically(self) -> None:
        with tempfile.TemporaryDirectory(prefix="3dc-zip-attr-") as raw:
            archive_path = Path(raw).resolve() / "deterministic.zip"
            package_skill.build(archive_path)
            with zipfile.ZipFile(archive_path, "r") as zf:
                infos = zf.infolist()
                self.assertTrue(infos)
                for info in infos:
                    self.assertEqual(3, info.create_system, info.filename)
                    self.assertEqual(
                        (stat.S_IFREG | 0o644) << 16,
                        info.external_attr,
                        f"{info.filename} should have deterministic 0o644 regular-file mode",
                    )
                    self.assertEqual(package_skill.FIXED_ZIP_TIME, info.date_time, info.filename)


if __name__ == "__main__":
    unittest.main()
