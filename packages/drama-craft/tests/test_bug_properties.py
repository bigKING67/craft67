"""Seeded property and counterexample regression tests for drama-craft (P1-11)."""

from __future__ import annotations

import datetime as dt
import random
import stat
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_release  # noqa: E402
import check_eval  # noqa: E402
import evidence  # noqa: E402

SEEDS = tuple(range(100))
TODAY = dt.date(2026, 11, 18)


class DramaCraftBugPropertyTests(unittest.TestCase):
    def test_seeded_multichain_variable_matrix_oracle(self) -> None:
        main_protos = sorted(check_eval.MAIN_PROTOTYPES)
        var_cols = ("原型", "钩子形态", "转化镜", "机制收口")

        for seed in SEEDS:
            rng = random.Random(seed + 51_000)
            num_chains = rng.randint(1, 4)
            rows: list[list[str]] = []
            expected_violation = False
            row_idx = 0

            for chain in range(num_chains):
                state_vec = [
                    rng.choice(main_protos),
                    f"hook-c{chain}-0",
                    f"conv-c{chain}-0",
                    f"mech-c{chain}-0",
                ]
                row_idx += 1
                rows.append([f"R{row_idx}", "基线", *state_vec])

                steps = rng.randint(1, 4)
                for step in range(1, steps + 1):
                    k = rng.choice([0, 1, 1, 1, 2, 3])
                    next_vec = list(state_vec)
                    chosen_cols = rng.sample(range(len(var_cols)), k=k)
                    for col in chosen_cols:
                        if col == 0:
                            alternatives = [p for p in main_protos if p != next_vec[0]]
                            next_vec[0] = rng.choice(alternatives)
                        else:
                            next_vec[col] = f"v{col}-c{chain}-s{step}-{rng.randint(1, 999)}"
                    hamming = sum(a != b for a, b in zip(state_vec, next_vec, strict=True))
                    if hamming != 1:
                        expected_violation = True
                    row_idx += 1
                    rows.append([f"R{row_idx}", f"第{step}轮对照", *next_vec])
                    state_vec = next_vec

            table_lines = [
                "| 编号 | 本轮状态 | " + " | ".join(var_cols) + " |",
                "| --- | --- | " + " | ".join("---" for _ in var_cols) + " |",
                *("| " + " | ".join(row) + " |" for row in rows),
            ]
            sections = [("变量矩阵", "\n".join(table_lines))]
            errors: list[str] = []
            check_eval.check_matrix(sections, errors)

            if expected_violation:
                self.assertTrue(
                    any("may change exactly one" in err for err in errors),
                    f"seed={seed} expected Hamming violation error, got {errors}",
                )
            else:
                self.assertEqual([], errors, f"seed={seed} unexpected errors: {errors}")

    def test_seeded_dialogue_chars_metamorphic_invariance(self) -> None:
        cjk_pool = "你我他她试试看买今天送粉扑真好用省钱快抢"
        alnum_pool = "0123456789abcXYZ"
        content_pool = cjk_pool + alnum_pool
        strip_chars = [ch for ch in check_eval.STRIP if ch not in "：:（）()"]
        stage_notes = ("（轻声）", "（微笑点头）", "(停顿2秒)", "(压低声音)", "（看镜头）")
        speakers = ("", "主角：", "店员：", "闺蜜:", "Narrator:")

        for seed in SEEDS:
            rng = random.Random(seed + 52_000)
            base_len = rng.randint(0, 18)
            base_chars = [rng.choice(content_pool) for _ in range(base_len)]

            # Sprinkle punctuation/whitespace and stage directions arbitrarily around content.
            pieces: list[str] = []
            for ch in base_chars:
                if rng.random() < 0.35:
                    pieces.append(rng.choice(strip_chars))
                if rng.random() < 0.2:
                    pieces.append(rng.choice(stage_notes))
                pieces.append(ch)
            if rng.random() < 0.5:
                pieces.append(rng.choice(stage_notes))
            if rng.random() < 0.5:
                pieces.append(rng.choice(strip_chars))

            prefix = rng.choice(speakers)
            if prefix and rng.random() < 0.5:
                prefix = prefix[:-1] + rng.choice(stage_notes) + prefix[-1]

            transformed = prefix + "".join(pieces)
            self.assertEqual(
                base_len,
                check_eval.dialogue_chars(transformed),
                f"seed={seed} base={''.join(base_chars)!r} transformed={transformed!r}",
            )

    def test_seeded_validate_archive_members_zip_fuzzer(self) -> None:
        expected = {
            "drama-craft/SKILL.md": "a" * 64,
            "drama-craft/references/story-patterns.md": "b" * 64,
        }
        faults = (
            "valid",
            "absolute",
            "backslash",
            "traversal",
            "symlink",
            "extra_member",
            "missing_member",
        )

        with tempfile.TemporaryDirectory(prefix="drama-zip-fuzz-") as td:
            root = Path(td)
            for seed in SEEDS[:80]:
                rng = random.Random(seed + 53_000)
                fault = rng.choice(faults)
                archive_path = root / f"fuzz-{seed}.zip"

                with zipfile.ZipFile(archive_path, "w") as zf:
                    if fault == "missing_member":
                        names = ["drama-craft/SKILL.md"]
                    else:
                        names = list(expected.keys())

                    for name in names:
                        info = zipfile.ZipInfo(name, date_time=build_release.ZIP_TIMESTAMP)
                        info.create_system = 3
                        info.flag_bits |= 0x800
                        if fault == "symlink" and name == "drama-craft/SKILL.md":
                            info.external_attr = (stat.S_IFLNK | 0o777) << 16
                        else:
                            info.external_attr = (stat.S_IFREG | 0o644) << 16
                        zf.writestr(info, b"content")

                    if fault == "absolute":
                        zf.writestr(f"/abs/evil-{seed}.md", b"x")
                    elif fault == "backslash":
                        zf.writestr(f"drama-craft\\win-{seed}.md", b"x")
                    elif fault == "traversal":
                        zf.writestr(f"drama-craft/../escape-{seed}.md", b"x")
                    elif fault == "extra_member":
                        zf.writestr(f"drama-craft/extra-{seed}.md", b"x")

                with zipfile.ZipFile(archive_path, "r") as zf:
                    if fault == "valid":
                        build_release._validate_archive_members(zf, expected)
                    else:
                        with self.assertRaises(ValueError, msg=f"seed={seed} fault={fault}"):
                            build_release._validate_archive_members(zf, expected)

    def test_evidence_rejects_unknown_declared_level_strings(self) -> None:
        ledger = {"schema_version": 1, "rounds": [], "library": []}
        for bad_level in ("S+", "D", "", None, "a", "B+", 2):
            levels = {f"P{n}": "C" for n in range(1, 12)}
            levels["P1"] = bad_level
            errors = evidence.check(ledger, {"schema_version": 1, "levels": levels}, "部分原型", TODAY)
            self.assertTrue(
                any("unknown level" in err and "P1" in err for err in errors),
                f"bad_level={bad_level!r} was not rejected: {errors}",
            )

    def test_evidence_undated_library_entries_default_to_unfresh(self) -> None:
        for undated in ({}, {"reviewed": None}, {"reviewed": ""}, {"reviewed": "   "}):
            entry = {"prototype": "P3", "samples": 12, **undated}
            computed = evidence.compute({"rounds": [], "library": [entry]}, TODAY)
            self.assertEqual(
                "C",
                computed["P3"],
                f"undated library entry {entry!r} must NOT reach level B",
            )

        # Fresh dated entry reaches B; >90d stale and future-dated remain C.
        fresh_entry = {"prototype": "P3", "samples": 5, "reviewed": (TODAY - dt.timedelta(days=90)).isoformat()}
        stale_entry = {"prototype": "P3", "samples": 5, "reviewed": (TODAY - dt.timedelta(days=91)).isoformat()}
        future_entry = {"prototype": "P3", "samples": 5, "reviewed": (TODAY + dt.timedelta(days=1)).isoformat()}
        self.assertEqual("B", evidence.compute({"rounds": [], "library": [fresh_entry]}, TODAY)["P3"])
        self.assertEqual("C", evidence.compute({"rounds": [], "library": [stale_entry]}, TODAY)["P3"])
        self.assertEqual("C", evidence.compute({"rounds": [], "library": [future_entry]}, TODAY)["P3"])

    def test_release_zip_sets_deterministic_cross_os_metadata(self) -> None:
        with tempfile.TemporaryDirectory(prefix="drama-zip-meta-") as td:
            archive_path = Path(td) / "drama-craft-test.zip"
            build_release.write_deterministic_zip(build_release.SKILL_ROOT, archive_path)
            with zipfile.ZipFile(archive_path, "r") as zf:
                infos = zf.infolist()
                self.assertGreaterEqual(len(infos), 6)
                for info in infos:
                    self.assertEqual(3, info.create_system, info.filename)
                    self.assertEqual(
                        (stat.S_IFREG | 0o644) << 16,
                        info.external_attr,
                        info.filename,
                    )
                    self.assertEqual(build_release.ZIP_TIMESTAMP, info.date_time, info.filename)
                    expected_utf8_flag = 0 if info.filename.isascii() else 0x800
                    self.assertEqual(expected_utf8_flag, info.flag_bits & 0x800, info.filename)

            # Non-ASCII member names must also emit create_system=3 and UTF-8 flag bit 0x800.
            utf8_root = Path(td) / "utf8-skill"
            utf8_root.mkdir()
            (utf8_root / "中文说明.md").write_text("内容\n", encoding="utf-8")
            utf8_zip = Path(td) / "utf8.zip"
            build_release.write_deterministic_zip(utf8_root, utf8_zip)
            with zipfile.ZipFile(utf8_zip, "r") as zf:
                info = zf.infolist()[0]
                self.assertEqual(3, info.create_system)
                self.assertEqual(0x800, info.flag_bits & 0x800)
                self.assertEqual((stat.S_IFREG | 0o644) << 16, info.external_attr)


if __name__ == "__main__":
    unittest.main()
