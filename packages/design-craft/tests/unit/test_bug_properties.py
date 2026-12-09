from __future__ import annotations

import binascii
import json
import random
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path, PurePosixPath
from unittest.mock import patch

from tools.design_craft.repo import REPO_ROOT

LIB_DIR = REPO_ROOT / "skills/design-craft/lib"
SCRIPTS_DIR = REPO_ROOT / "scripts"
for _entry in (LIB_DIR, SCRIPTS_DIR):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))

import design_craft_install_verify as install_verify  # noqa: E402
import design_craft_package_validate as package_validate  # noqa: E402
from design_craft.authority import _pattern_matches, workspace_declaration, workspace_owns  # noqa: E402
from design_craft.comp_fidelity import (  # noqa: E402
    CompFidelityError,
    PNG_SIGNATURE,
    PngImage,
    _decode_png,
    _metrics,
    _paeth,
)
from tools.design_craft.evaluation.comparative import trials  # noqa: E402
from tools.design_craft.evaluation.comparative.contract import REQUIRED_DEFINITION_FILES  # noqa: E402
from tools.design_craft.release.native_archive import extract_entries  # noqa: E402

SOURCE_CASE = REPO_ROOT / "evals/comparative/emil-motion-ablation"
SEED_COUNT = 30


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    crc = binascii.crc32(kind + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", crc)


def _filter_scanline(row: bytes, prev: bytes, filter_type: int, channels: int) -> bytes:
    out = bytearray(len(row))
    for i, val in enumerate(row):
        left = row[i - channels] if i >= channels else 0
        above = prev[i]
        upper_left = prev[i - channels] if i >= channels else 0
        if filter_type == 0:
            pred = 0
        elif filter_type == 1:
            pred = left
        elif filter_type == 2:
            pred = above
        elif filter_type == 3:
            pred = (left + above) // 2
        else:
            pred = _paeth(left, above, upper_left)
        out[i] = (val - pred) & 0xFF
    return bytes(out)


def _encode_png(
    width: int,
    height: int,
    color_type: int,
    rows: list[bytes],
    filter_types: list[int],
    *,
    palette: bytes = b"",
    transparency: bytes = b"",
) -> bytes:
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    stride = width * channels
    prev = bytes(stride)
    raw = bytearray()
    for row, ftype in zip(rows, filter_types):
        raw.append(ftype)
        raw.extend(_filter_scanline(row, prev, ftype, channels))
        prev = row
    chunks = [
        PNG_SIGNATURE,
        _png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)),
    ]
    if palette:
        chunks.append(_png_chunk(b"PLTE", palette))
    if transparency:
        chunks.append(_png_chunk(b"tRNS", transparency))
    chunks.append(_png_chunk(b"IDAT", zlib.compress(bytes(raw))))
    chunks.append(_png_chunk(b"IEND", b""))
    return b"".join(chunks)


def _make_trial_case(root: Path) -> Path:
    case = root / SOURCE_CASE.name
    case.mkdir(parents=True)
    for name in REQUIRED_DEFINITION_FILES:
        shutil.copy2(SOURCE_CASE / name, case / name)
    return case


def _write_trial(case: Path, number: int, scores: dict[str, int], seed: str) -> None:
    path = trials.prepare_trial(case, number)
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    winner = ranked[0][0] if len(ranked) > 1 and ranked[0][1] > ranked[1][1] else None
    (path / "comparison.json").write_text(
        json.dumps(
            {
                "case_id": case.name,
                "results": {k: {"score": v} for k, v in scores.items()},
                "winner": winner,
            }
        ),
        encoding="utf-8",
    )
    (path / "blind-map.json").write_text(json.dumps({"seed_sha256": seed}), encoding="utf-8")


class DesignCraftBugPropertyTests(unittest.TestCase):
    def test_png_roundtrip_all_filters_color_types_and_trns(self) -> None:
        rng = random.Random(0xDC0701)
        for color_type in (0, 2, 3, 4, 6):
            for filter_type in (0, 1, 2, 3, 4):
                width = rng.randint(2, 6)
                height = rng.randint(2, 6)
                filter_types = [filter_type if y == 0 else rng.randint(0, 4) for y in range(height)]
                palette = b""
                transparency = b""
                rows: list[bytes] = []
                expected_rgba = bytearray()

                if color_type == 0:
                    gray_key = rng.randint(0, 255)
                    transparency = struct.pack(">H", gray_key)
                    for y in range(height):
                        row = bytearray()
                        for x in range(width):
                            g = gray_key if (x == 0 and y == 0) else rng.randint(0, 255)
                            row.append(g)
                            expected_rgba.extend((g, g, g, 0 if g == gray_key else 255))
                        rows.append(bytes(row))
                elif color_type == 2:
                    rgb_key = (rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255))
                    transparency = struct.pack(">HHH", *rgb_key)
                    for y in range(height):
                        row = bytearray()
                        for x in range(width):
                            rgb = rgb_key if (x == 0 and y == 0) else (
                                rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255)
                            )
                            row.extend(rgb)
                            expected_rgba.extend((*rgb, 0 if rgb == rgb_key else 255))
                        rows.append(bytes(row))
                elif color_type == 3:
                    colors = [(rng.randint(0, 255), rng.randint(0, 255), rng.randint(0, 255)) for _ in range(4)]
                    alphas = [0, 128, 255]
                    palette = b"".join(bytes(c) for c in colors)
                    transparency = bytes(alphas)
                    for _ in range(height):
                        row = bytearray()
                        for _ in range(width):
                            idx = rng.randint(0, 3)
                            row.append(idx)
                            a = alphas[idx] if idx < len(alphas) else 255
                            expected_rgba.extend((*colors[idx], a))
                        rows.append(bytes(row))
                elif color_type == 4:
                    for _ in range(height):
                        row = bytearray()
                        for _ in range(width):
                            g, a = rng.randint(0, 255), rng.randint(0, 255)
                            row.extend((g, a))
                            expected_rgba.extend((g, g, g, a))
                        rows.append(bytes(row))
                else:
                    for _ in range(height):
                        row = bytes(rng.randint(0, 255) for _ in range(width * 4))
                        rows.append(row)
                        expected_rgba.extend(row)

                encoded = _encode_png(
                    width,
                    height,
                    color_type,
                    rows,
                    filter_types,
                    palette=palette,
                    transparency=transparency,
                )
                decoded = _decode_png(encoded)
                self.assertEqual((decoded.width, decoded.height), (width, height))
                self.assertEqual(
                    decoded.rgba,
                    bytes(expected_rgba),
                    f"color_type={color_type} filter_type={filter_type}",
                )

    def test_png_crc_truncation_and_trailing_byte_fuzz_rejection(self) -> None:
        rng = random.Random(0xDC0702)
        base = _encode_png(3, 3, 6, [bytes([10, 20, 30, 255] * 3) for _ in range(3)], [0, 1, 2])
        self.assertEqual(_decode_png(base).width, 3)

        # Every truncation shorter than full length must raise CompFidelityError.
        for cut in range(0, len(base), max(1, len(base) // 25)):
            with self.assertRaises(CompFidelityError):
                _decode_png(base[:cut])

        # Trailing bytes after IEND must always be rejected.
        for extra in (b"\x00", b"trail", bytes(rng.randint(0, 255) for _ in range(16))):
            with self.assertRaises(CompFidelityError):
                _decode_png(base + extra)

        # Single-byte flips inside chunks (signature, length, type, payload, CRC) must fail.
        for _ in range(SEED_COUNT):
            pos = rng.randrange(len(base))
            mutated = bytearray(base)
            mutated[pos] ^= rng.randint(1, 255)
            with self.assertRaises(CompFidelityError):
                _decode_png(bytes(mutated))

    def test_comp_fidelity_metric_axioms(self) -> None:
        rng = random.Random(0xDC0703)
        for _ in range(SEED_COUNT):
            w, h = rng.randint(2, 6), rng.randint(2, 6)
            rgba_a = bytes(rng.randint(0, 255) for _ in range(w * h * 4))
            rgba_b = bytes(rng.randint(0, 255) for _ in range(w * h * 4))
            img_a = PngImage(w, h, rgba_a)
            img_b = PngImage(w, h, rgba_b)
            box = [0, 0, w, h]
            delta = 0.05

            same = _metrics(img_a, img_a, box, delta)
            self.assertEqual(same["mean_delta"], 0.0)
            self.assertEqual(same["rmse"], 0.0)
            self.assertEqual(same["changed_pixel_ratio"], 0.0)
            self.assertEqual(same["signed_luminance_shift"], 0.0)
            self.assertEqual(same["edge_energy_delta"], 0.0)

            ab = _metrics(img_a, img_b, box, delta)
            ba = _metrics(img_b, img_a, box, delta)
            self.assertEqual(ab["mean_delta"], ba["mean_delta"])
            self.assertEqual(ab["rmse"], ba["rmse"])
            self.assertEqual(ab["changed_pixel_ratio"], ba["changed_pixel_ratio"])
            self.assertEqual(ab["edge_energy_delta"], ba["edge_energy_delta"])
            self.assertAlmostEqual(ab["signed_luminance_shift"], -ba["signed_luminance_shift"], places=7)
            self.assertGreaterEqual(ab["mean_delta"], 0.0)
            self.assertLessEqual(ab["mean_delta"], ab["rmse"] + 1e-8)
            self.assertLessEqual(ab["rmse"], 1.0)

    def test_trials_stray_gaps_permutation_invariance_and_ties(self) -> None:
        rng = random.Random(0xDC0704)
        with patch("tools.design_craft.evaluation.comparative.case.validate_case", return_value=[]):
            for seed in range(15):
                trial_scores = [
                    {
                        "baseline": rng.randint(60, 95),
                        "emil": rng.randint(60, 95),
                        "design-craft": rng.randint(60, 95),
                    }
                    for _ in range(4)
                ]
                permuted = list(trial_scores)
                rng.shuffle(permuted)
                with tempfile.TemporaryDirectory() as raw:
                    root = Path(raw)
                    c1 = _make_trial_case(root / "c1")
                    c2 = _make_trial_case(root / "c2")
                    for idx, scores in enumerate(trial_scores, start=1):
                        _write_trial(c1, idx, scores, f"seed-{seed}-{idx}")
                    for idx, scores in enumerate(permuted, start=1):
                        _write_trial(c2, idx, scores, f"seed-{seed}-p-{idx}")
                    agg1 = trials.build_aggregate(c1)
                    agg2 = trials.build_aggregate(c2)
                    self.assertEqual(agg1["mean_scores"], agg2["mean_scores"])
                    self.assertEqual(agg1["mean_winner"], agg2["mean_winner"])

            # Tie handling: equal top mean scores must yield mean_winner is None.
            with tempfile.TemporaryDirectory() as raw:
                case = _make_trial_case(Path(raw))
                _write_trial(case, 1, {"baseline": 80, "emil": 90, "design-craft": 90}, "tie-1")
                _write_trial(case, 2, {"baseline": 80, "emil": 92, "design-craft": 88}, "tie-2")
                _write_trial(case, 3, {"baseline": 80, "emil": 88, "design-craft": 92}, "tie-3")
                agg = trials.build_aggregate(case)
                self.assertEqual(agg["mean_scores"]["emil"], agg["mean_scores"]["design-craft"])
                self.assertIsNone(agg["mean_winner"])

                # Stray entry rejection.
                (case / "trials" / "stray-note.txt").write_text("stray", encoding="utf-8")
                _, scan_errors = trials.scan_trials(case)
                self.assertTrue(any("unexpected entry" in err for err in scan_errors))
                (case / "trials" / "stray-note.txt").unlink()

                # Numbering gap rejection.
                (case / "trials" / "3").rename(case / "trials" / "5")
                _, gap_errors = trials.validate_trial_set(case, require_current_source=False)
                self.assertTrue(any("without gaps" in err for err in gap_errors))

    def test_authority_workspace_declaration_equivalence_and_non_right_anchored_glob(self) -> None:
        rng = random.Random(0xDC0705)
        for seed in range(SEED_COUNT):
            tag = f"pkg{seed}"
            patterns = [f"packages/*", f"apps/#{tag}/*", f"!packages/private-{seed}"]
            block_yaml = (
                "packages:\n"
                f'  - "packages/*" # inline comment\n'
                f"  - 'apps/#{tag}/*' # hash inside quotes preserved\n"
                f'  - "!packages/private-{seed}"\n'
            )
            flow_yaml = (
                f'packages: ["packages/*", "apps/#{tag}/*", "!packages/private-{seed}"] # trailing comment\n'
            )
            pkg_json = json.dumps({"workspaces": patterns})

            with tempfile.TemporaryDirectory() as raw:
                base = Path(raw).resolve()
                roots = [base / "json", base / "block", base / "flow"]
                for r in roots:
                    r.mkdir()
                (roots[0] / "package.json").write_text(pkg_json, encoding="utf-8")
                (roots[1] / "pnpm-workspace.yaml").write_text(block_yaml, encoding="utf-8")
                (roots[2] / "pnpm-workspace.yaml").write_text(flow_yaml, encoding="utf-8")

                decls = [workspace_declaration(r) for r in roots]
                self.assertEqual(decls[0].state, "valid")
                self.assertEqual(decls[0].patterns, decls[1].patterns)
                self.assertEqual(decls[0].patterns, decls[2].patterns)

                probe_paths = [
                    f"packages/app-{seed}/src",
                    f"apps/#{tag}/web/src",
                    f"packages/private-{seed}/src",
                    f"vendor/third_party/packages/rogue-{seed}",
                    f"other/apps/#{tag}/rogue",
                ]
                for rel in probe_paths:
                    expected = workspace_owns(roots[0], roots[0] / rel)
                    self.assertEqual(workspace_owns(roots[1], roots[1] / rel), expected, rel)
                    self.assertEqual(workspace_owns(roots[2], roots[2] / rel), expected, rel)

                # Non-right-anchored matching must never match nested vendor/packages/*
                self.assertFalse(workspace_owns(roots[0], roots[0] / f"vendor/third_party/packages/rogue-{seed}"))
                self.assertTrue(workspace_owns(roots[0], roots[0] / f"packages/app-{seed}/src"))
                self.assertTrue(workspace_owns(roots[1], roots[1] / f"apps/#{tag}/web"))
                self.assertFalse(_pattern_matches(PurePosixPath("vendor/third_party/packages/rogue"), "packages/*"))
                self.assertTrue(_pattern_matches(PurePosixPath("packages/app"), "packages/*"))

                # Randomized deep prefix never accidentally matches top-level glob.
                prefix = "/".join(f"pre{rng.randint(1, 9)}" for _ in range(rng.randint(1, 3)))
                self.assertFalse(_pattern_matches(PurePosixPath(f"{prefix}/packages/x"), "packages/*"))

    def test_regression_native_archive_ancestor_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            outside = root / "outside"
            outside.mkdir()
            target = root / "target"
            target.mkdir()
            (target / "a").symlink_to(outside, target_is_directory=True)

            with self.assertRaisesRegex(ValueError, "unsafe"):
                extract_entries({"a/b/c.txt": b"escape"}, target)
            self.assertFalse((outside / "b").exists())
            self.assertFalse((outside / "b" / "c.txt").exists())

            # Target root itself being a symlink must fail too.
            target_link = root / "target-link"
            target_link.symlink_to(outside, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symlink"):
                extract_entries({"safe.txt": b"nope"}, target_link)
            self.assertFalse((outside / "safe.txt").exists())

    def test_regression_package_validate_rejects_bool_and_negative_sizes(self) -> None:
        base_files = [{"path": path} for path in sorted(package_validate.REQUIRED_PACKED_PATHS)]
        valid = {"size": 1024, "unpackedSize": 2048, "entryCount": len(base_files), "files": base_files}
        self.assertEqual(package_validate.pack_errors(valid), [])

        for field in ("size", "unpackedSize", "entryCount"):
            for bad_value in (True, False, -1, -100):
                mutated = dict(valid)
                mutated[field] = bad_value
                errs = package_validate.pack_errors(mutated)
                self.assertTrue(errs, f"{field}={bad_value!r} unexpectedly passed")

    def test_regression_install_verify_symlinks_and_strict_installed_at(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            outside = root / "secret.txt"
            outside.write_text("secret", encoding="utf-8")

            tree = root / "installed"
            tree.mkdir()
            (tree / "SKILL.md").write_text("# skill\n", encoding="utf-8")
            (tree / "leak.md").symlink_to(outside)
            with self.assertRaisesRegex(ValueError, "symlink"):
                install_verify.snapshot(tree)
            (tree / "leak.md").unlink()

            # Symlinked subdirectory must also be rejected.
            outside_dir = root / "outside-dir"
            outside_dir.mkdir()
            (tree / "refs").symlink_to(outside_dir, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, "symlink"):
                install_verify.snapshot(tree)
            (tree / "refs").unlink()

            # verify() reports symlink cleanly as ok=False instead of following it.
            source = root / "source"
            source.mkdir()
            (source / "SKILL.md").write_text("# skill\n", encoding="utf-8")
            (tree / "dangling.md").symlink_to(root / "missing.txt")
            report = install_verify.verify(
                source,
                tree,
                expected_name="design-craft",
                expected_version="0.0.0",
                require_metadata=False,
            )
            self.assertFalse(report["ok"])
            self.assertTrue(any("symlink" in err for err in report["errors"]))
            (tree / "dangling.md").unlink()

            # Strict ISO-8601 UTC installed_at check.
            base_meta = {
                "schema": install_verify.METADATA_SCHEMA_V2,
                "installer_version": 3,
                "skill_name": "design-craft",
                "version": "0.0.0",
                "release_state": "unknown",
                "source_root": str(source.resolve()),
                "source_path": str(source.resolve()),
                "source_repo": "https://example.invalid/design-craft",
                "source_commit": "unavailable",
                "source_dirty": True,
                "skill_source_dirty": True,
                "repo_dirty": True,
                "source_tree_sha256": install_verify.tree_digest(install_verify.snapshot(source)),
                "installed_at": "2026-08-23T12:34:56Z",
            }
            meta_path = tree / install_verify.METADATA_NAME
            meta_path.write_text(json.dumps(base_meta), encoding="utf-8")
            _, ok_errors = install_verify.validate_metadata(
                tree,
                expected_name="design-craft",
                expected_version="0.0.0",
                expected_tree_digest=base_meta["source_tree_sha256"],
                expected_source_root=source.resolve(),
                expected_source_path=source.resolve(),
                expected_source_commit="unavailable",
                expected_skill_source_dirty=True,
                expected_release_state="unknown",
            )
            self.assertEqual(ok_errors, [])

            for bad_ts in ("not-a-dateZ", "Z", "2026-02-30T00:00:00Z", "2026-01-01T25:00:00Z", "2026-01-01Z", 123, True):
                bad_meta = dict(base_meta)
                bad_meta["installed_at"] = bad_ts
                meta_path.write_text(json.dumps(bad_meta), encoding="utf-8")
                _, bad_errors = install_verify.validate_metadata(
                    tree,
                    expected_name="design-craft",
                    expected_version="0.0.0",
                    expected_tree_digest=base_meta["source_tree_sha256"],
                    expected_source_root=source.resolve(),
                    expected_source_path=source.resolve(),
                    expected_source_commit="unavailable",
                    expected_skill_source_dirty=True,
                    expected_release_state="unknown",
                )
                self.assertTrue(
                    any("installed_at" in err for err in bad_errors),
                    f"installed_at={bad_ts!r} unexpectedly passed",
                )


if __name__ == "__main__":
    unittest.main()
