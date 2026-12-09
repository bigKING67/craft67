"""Seeded L4 Deterministic Simulation Testing (DST) for drama-craft."""

from __future__ import annotations

import datetime as dt
import random
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import check  # noqa: E402
import check_eval  # noqa: E402
import evidence  # noqa: E402

SEEDS = tuple(range(100))


def _oracle_level(
    prototype: str,
    rounds: list[dict],
    library: dict[str, dict],
    as_of: dt.date,
) -> str:
    strong = 0
    for entry in rounds:
        if entry.get("prototype") != prototype:
            continue
        raw_samples = entry.get("samples", 0)
        samples = 0 if isinstance(raw_samples, bool) else int(raw_samples)
        if (
            samples >= evidence.MIN_SAMPLES_PER_ROUND
            and entry.get("attribution") in evidence.ACCEPTED_ATTRIBUTION
            and entry.get("conclusion") in evidence.CONCLUSIONS
            and isinstance(entry.get("metrics"), dict)
            and bool(entry["metrics"])
        ):
            strong += 1
    if strong >= evidence.MIN_ROUNDS:
        return "A"
    record = library.get(prototype)
    if record is not None:
        raw_samples = record.get("samples", 0)
        samples = 0 if isinstance(raw_samples, bool) else int(raw_samples)
        reviewed = record.get("reviewed")
        fresh = False
        if isinstance(reviewed, str) and reviewed.strip():
            delta = (as_of - dt.date.fromisoformat(reviewed)).days
            fresh = 0 <= delta <= evidence.REVIEW_DAYS
        if samples >= evidence.MIN_LIBRARY_SAMPLES and fresh:
            return "B"
    return "C"


def _build_shot_doc(
    rng: random.Random,
    *,
    bad_time_gap: bool = False,
    bad_zero_duration: bool = False,
    bad_over_duration: bool = False,
    bad_dialogue: bool = False,
    bad_asset: bool = False,
    missing_mechanism_number: bool = False,
    bad_matrix_multi_var: bool = False,
    bad_matrix_component: bool = False,
) -> str:
    shot_count = rng.randint(2, 4)
    header = "| " + " | ".join(check_eval.SHOT_HEADER) + " |"
    sep = "| " + " | ".join("---" for _ in check_eval.SHOT_HEADER) + " |"
    rows = []
    cursor = 0.0
    for idx in range(shot_count):
        dur = round(rng.uniform(1.0, 4.5), 1)
        start = cursor + (0.5 if (bad_time_gap and idx == 1) else 0.0)
        end = round(start + dur, 1)
        cursor = end

        dur_str = f"{dur:.1f}s"
        if bad_zero_duration and idx == 0:
            dur_str = "0.0s"
        elif bad_over_duration and idx == 0:
            dur_str = f"{round(rng.uniform(5.1, 8.0), 1):.1f}s"

        source = rng.choice(sorted(check_eval.SOURCE_VALUES))
        asset = "BAD-99" if (bad_asset and idx == 0) else rng.choice(["—", "CH-01", "CH-01 / PD-02"])
        if idx == shot_count - 1:
            sell = "机制收口"
            line = "主角：限时优惠马上抢" if missing_mechanism_number else "主角：今天只要99元"
            scene = "特写包装无数字" if missing_mechanism_number else "产品特写标价99元"
        else:
            sell = "核心卖点"
            line = (
                "主角：这是一段故意超过十二个字的台词测试"
                if (bad_dialogue and idx == 0)
                else "主角（轻声）：真好用！"
            )
            scene = "中景室内自然光动作"
        row = [
            f"S{idx + 1}",
            f"{start:.1f}–{end:.1f}",
            dur_str,
            "中景",
            scene,
            line,
            "环境音",
            sell,
            source,
            asset,
            "稳定光线与主体",
            "注意手部细节",
        ]
        rows.append("| " + " | ".join(row) + " |")

    proto = rng.choice(["P9", "P10"]) if bad_matrix_component else rng.choice(sorted(check_eval.MAIN_PROTOTYPES))
    row1 = ["R1", "基线", proto, "开场冲突A", "钩子A"]
    if bad_matrix_multi_var:
        row2 = ["R2", "对照", proto, "开场冲突B", "钩子B"]
    else:
        row2 = ["R2", "对照", proto, "开场冲突B", "钩子A"]

    matrix = "\n".join(
        [
            "## 变量矩阵",
            "| 编号 | 本轮状态 | 原型 | 冲突 | 钩子 |",
            "| --- | --- | --- | --- | --- |",
            "| " + " | ".join(row1) + " |",
            "| " + " | ".join(row2) + " |",
        ]
    )
    return "\n".join(
        [
            "## 分镜脚本",
            header,
            sep,
            *rows,
            "",
            "## 冻结不变量",
            "主角人设与核心价格机制保持不变。",
            "",
            matrix,
            "",
        ]
    )


class DramaCraftDSTTests(unittest.TestCase):
    def test_seeded_evidence_level_state_machine_100_seeds(self) -> None:
        base_date = dt.date(2026, 6, 15)
        for seed in SEEDS:
            rng = random.Random(seed)
            as_of = base_date + dt.timedelta(days=rng.randint(-30, 30))
            rounds: list[dict] = []
            library_list: list[dict] = []

            for proto in evidence.PROTOTYPES:
                for r_idx in range(rng.randint(0, 5)):
                    samples = rng.choice([0, 1, 2, 3, 4, True, False])
                    rounds.append(
                        {
                            "round": f"{proto}-R{r_idx}",
                            "prototype": proto,
                            "samples": samples,
                            "attribution": rng.choice(
                                [*sorted(evidence.ACCEPTED_ATTRIBUTION), "unattributed"]
                            ),
                            "conclusion": rng.choice([*sorted(evidence.CONCLUSIONS), "pending"]),
                            "metrics": {"ctr": 0.05} if rng.random() > 0.25 else {},
                            "variable": "hook",
                        }
                    )
                if rng.random() < 0.6:
                    day_offset = rng.choice([-120, -91, -90, -30, 0, 1, 15])
                    reviewed = (
                        None
                        if rng.random() < 0.15
                        else (as_of + dt.timedelta(days=day_offset)).isoformat()
                    )
                    library_list.append(
                        {
                            "prototype": proto,
                            "samples": rng.choice([0, 4, 5, 7, True]),
                            "reviewed": reviewed,
                        }
                    )

            ledger = {"rounds": rounds, "library": library_list}
            lib_map = {e["prototype"]: e for e in library_list}
            computed = evidence.compute(ledger, as_of)
            expected = {
                p: _oracle_level(p, rounds, lib_map, as_of) for p in evidence.PROTOTYPES
            }
            self.assertEqual(expected, computed, f"seed={seed}")

            # Monotonicity 1: adding a valid strong round never lowers any level
            target_p = rng.choice(evidence.PROTOTYPES)
            grown_ledger = {
                "rounds": [
                    *rounds,
                    {
                        "round": f"{target_p}-extra",
                        "prototype": target_p,
                        "samples": 3,
                        "attribution": "hypothesis_supported",
                        "conclusion": "keep",
                        "metrics": {"ctr": 0.08},
                        "variable": "pacing",
                    },
                ],
                "library": library_list,
            }
            grown = evidence.compute(grown_ledger, as_of)
            for p in evidence.PROTOTYPES:
                self.assertGreaterEqual(
                    evidence.ORDER[grown[p]],
                    evidence.ORDER[computed[p]],
                    f"seed={seed} proto={p}",
                )

            # Drift check oracle: matching declared levels + matching README passes level parity
            all_c = all(v == "C" for v in computed.values())
            readme_ok = "所有原型均为 C 级。" if all_c else "部分原型已升级。"
            clean_rounds = [
                {
                    "round": f"{p}-ok-{i}",
                    "prototype": p,
                    "samples": 3,
                    "attribution": "hypothesis_supported",
                    "conclusion": "keep",
                    "metrics": {"ctr": 0.05},
                    "variable": "hook",
                }
                for i, p in enumerate([target_p] * (3 if rng.choice([True, False]) else 1))
            ]
            clean_ledger = {"rounds": clean_rounds, "library": []}
            clean_levels = evidence.compute(clean_ledger, as_of)
            clean_all_c = all(v == "C" for v in clean_levels.values())
            clean_readme = "均为 C 级" if clean_all_c else "包含 A 级原型"
            self.assertEqual(
                [],
                evidence.check(clean_ledger, {"levels": clean_levels}, clean_readme, as_of),
                f"seed={seed}",
            )
            # Contradicting README MUST produce an error
            bad_readme = "不含该声明" if clean_all_c else "均为 C 级"
            self.assertTrue(
                evidence.check(clean_ledger, {"levels": clean_levels}, bad_readme, as_of),
                f"seed={seed}",
            )
            # Drifting a declared level MUST produce an error
            drifted = dict(clean_levels)
            drifted[target_p] = "B" if clean_levels[target_p] != "B" else "C"
            self.assertTrue(
                evidence.check(clean_ledger, {"levels": drifted}, clean_readme, as_of),
                f"seed={seed}",
            )
            # Unused helper check: ensure readme_ok is also exercised
            self.assertIsInstance(readme_ok, str)

        # Duplicate JSON key guard in evidence.load
        with tempfile.TemporaryDirectory() as tmp:
            dup = Path(tmp) / "dup.json"
            dup.write_text('{"rounds": [], "rounds": []}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                evidence.load(dup)

    def test_seeded_shot_table_and_matrix_contract_oracle_100_seeds(self) -> None:
        case = {
            "require_shot_tables": True,
            "require_frozen_invariants": True,
        }
        faults = (
            None,
            "bad_time_gap",
            "bad_zero_duration",
            "bad_over_duration",
            "bad_dialogue",
            "bad_asset",
            "missing_mechanism_number",
            "bad_matrix_multi_var",
            "bad_matrix_component",
        )
        for seed in SEEDS:
            rng = random.Random(seed + 10_000)
            fault = rng.choice(faults)
            kwargs = {fault: True} if fault else {}
            doc = _build_shot_doc(rng, **kwargs)
            errors = check_eval.check_delivery(case, doc)
            if fault is None:
                self.assertEqual([], errors, f"seed={seed} unexpected errors: {errors}")
            else:
                self.assertTrue(errors, f"seed={seed} fault={fault} was not caught!")

    def test_seeded_skill_link_and_hygiene_oracle_100_seeds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            outside = base / "outside.md"
            outside.write_text("# external\n", encoding="utf-8")
            skill_copy = base / "drama-craft"
            shutil.copytree(ROOT / "skills" / "drama-craft", skill_copy)
            target_ref = skill_copy / "references" / "story-patterns.md"
            original_text = target_ref.read_text(encoding="utf-8")

            self.assertEqual([], check.check_skill(skill_copy))
            modes = ("clean", "escape_link", "missing_link", "placeholder", "abs_path")
            for seed in SEEDS:
                rng = random.Random(seed + 20_000)
                mode = rng.choice(modes)
                if mode == "clean":
                    suffix = "\n[内部引用](production-craft.md)\n"
                elif mode == "escape_link":
                    suffix = "\n[越界引用](../../outside.md)\n"
                elif mode == "missing_link":
                    suffix = f"\n[断链](missing-{seed}.md)\n"
                elif mode == "placeholder":
                    suffix = f"\n{rng.choice(check.PLACEHOLDERS)} 占位\n"
                else:
                    suffix = f"\n路径 {rng.choice(check.ABSOLUTE_MARKERS)}demo\n"
                target_ref.write_text(original_text + suffix, encoding="utf-8")
                errs = check.check_skill(skill_copy)
                if mode == "clean":
                    self.assertEqual([], errs, f"seed={seed} errs={errs}")
                else:
                    self.assertTrue(errs, f"seed={seed} mode={mode} was not caught!")


if __name__ == "__main__":
    unittest.main()
