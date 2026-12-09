"""Seeded L4 Deterministic Simulation Testing (DST) for write-craft."""

from __future__ import annotations

import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import eval_contracts  # noqa: E402
import package_check  # noqa: E402
import style_metrics  # noqa: E402
import validate  # noqa: E402

SEEDS = tuple(range(100))


class WriteCraftDSTTests(unittest.TestCase):
    def test_seeded_package_boundary_oracle_100_seeds(self) -> None:
        base_paths = sorted(package_check.REQUIRED_PATHS)
        faults = (
            None,
            "missing_required",
            "outside_boundary",
            "cache_leak",
            "unsafe_dot",
            "unsafe_traversal",
            "unsafe_backslash",
            "unsafe_nul",
            "bool_size",
            "negative_size",
            "oversize",
            "too_many_entries",
        )
        for seed in SEEDS:
            rng = random.Random(seed)
            fault = rng.choice(faults)
            paths = list(base_paths)
            size: object = rng.randint(1024, package_check.MAX_UNPACKED_BYTES)

            if fault == "missing_required":
                paths.pop(rng.randrange(len(paths)))
            elif fault == "outside_boundary":
                paths.append(f"scripts/dev-{seed}.py")
            elif fault == "cache_leak":
                paths.append(
                    rng.choice(
                        [
                            "skills/write-craft/__pycache__/x.pyc",
                            f"skills/write-craft/leak-{seed}.pyc",
                        ]
                    )
                )
            elif fault == "unsafe_dot":
                paths.append(rng.choice([".", "./.", "skills/./write-craft/a.md"]))
            elif fault == "unsafe_traversal":
                paths.append(rng.choice(["../escape.txt", "/etc/hosts"]))
            elif fault == "unsafe_backslash":
                paths.append(f"skills\\write-craft\\x-{seed}.md")
            elif fault == "unsafe_nul":
                paths.append(f"skills/write-craft/bad\x00{seed}.md")
            elif fault == "bool_size":
                size = rng.choice([True, False])
            elif fault == "negative_size":
                size = -rng.randint(1, 100)
            elif fault == "oversize":
                size = package_check.MAX_UNPACKED_BYTES + rng.randint(1, 1000)
            elif fault == "too_many_entries":
                extra = package_check.MAX_ENTRIES - len(paths) + 1
                for idx in range(extra):
                    paths.append(f"skills/write-craft/extra-{idx}.md")

            payload = [
                {
                    "unpackedSize": size,
                    "entryCount": len(paths),
                    "files": [{"path": p} for p in paths],
                }
            ]
            errors = package_check.validate_pack(payload)
            if fault is None:
                self.assertEqual([], errors, f"seed={seed} unexpected errors: {errors}")
            else:
                self.assertTrue(errors, f"seed={seed} fault={fault} was not caught!")

    def test_seeded_eval_contracts_and_fixture_isolation_100_seeds(self) -> None:
        contract_faults = (
            None,
            "missing_key",
            "extra_key",
            "empty_facts",
            "empty_forbidden",
            "dup_list_item",
            "bad_unknown_state",
            "dup_unknown_topic",
        )
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            fixtures = base / "evals" / "fixtures"
            fixtures.mkdir(parents=True)
            outside = base / "outside-secret.md"
            outside.write_text("secret\n", encoding="utf-8")
            (fixtures / "escape-link.md").symlink_to(outside)

            for seed in SEEDS:
                rng = random.Random(seed + 10_000)
                fault = rng.choice(contract_faults)
                contract: dict[str, object] = {
                    "facts": [f"fact-a-{seed}", f"fact-b-{seed}"],
                    "allowed_inferences": [f"allow-{seed}"],
                    "forbidden_inferences": [f"forbid-{seed}"],
                    "reader_truths": [f"truth-{seed}"],
                    "reader_misreadings": [f"misread-{seed}"],
                    "unknowns": [
                        {"topic": f"topic-1-{seed}", "state": "not_stated"},
                        {"topic": f"topic-2-{seed}", "state": "explicitly_unknown"},
                    ],
                }
                if fault == "missing_key":
                    contract.pop("reader_truths")
                elif fault == "extra_key":
                    contract["unexpected"] = []
                elif fault == "empty_facts":
                    contract["facts"] = []
                elif fault == "empty_forbidden":
                    contract["forbidden_inferences"] = []
                elif fault == "dup_list_item":
                    contract["facts"] = [f"dup-{seed}", f"dup-{seed}"]
                elif fault == "bad_unknown_state":
                    contract["unknowns"] = [{"topic": "budget", "state": "guessed"}]
                elif fault == "dup_unknown_topic":
                    contract["unknowns"] = [
                        {"topic": "same", "state": "not_stated"},
                        {"topic": "same", "state": "explicitly_unknown"},
                    ]

                errs = eval_contracts.semantic_contract_errors(contract, "semantic")
                if fault is None:
                    self.assertEqual([], errs, f"seed={seed} errs={errs}")
                else:
                    self.assertTrue(errs, f"seed={seed} fault={fault} was not caught!")

                # Fixture path isolation oracle
                valid_fix = fixtures / f"case-{seed}.md"
                valid_fix.write_text(f"# Case {seed}\n", encoding="utf-8")
                resolved = eval_contracts.resolve_fixture(base, f"evals/fixtures/case-{seed}.md")
                self.assertEqual(valid_fix.resolve(), resolved)

                bad_fix = rng.choice(
                    [
                        str(valid_fix),
                        "evals/fixtures/../../outside-secret.md",
                        "evals/fixtures/escape-link.md",
                        f"evals/fixtures/missing-{seed}.md",
                    ]
                )
                with self.assertRaises(eval_contracts.ContractError):
                    eval_contracts.resolve_fixture(base, bad_fix)

                # Duplicate JSON key guard in validate.read_json
                dup_json = base / f"dup-{seed}.json"
                dup_json.write_text(f'{{"k": {seed}, "k": {seed + 1}}}\n', encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                    validate.read_json(dup_json)

    def test_seeded_style_metrics_invariants_100_seeds(self) -> None:
        han_pool = list("方案决策风险范围成本收益架构评审测试验证边界合同证据文档读者行动目标路径结论")
        contrasts = ("不是", "不代表", "不能证明", "不等于", "并非", "不要求", "不影响", "仅用于")
        for seed in SEEDS:
            rng = random.Random(seed + 20_000)
            window = rng.choice([8, 12, 16])
            # Build random prose + deliberate repeated passage of length >= window
            clause = "".join(rng.choice(han_pool) for _ in range(window + 3))
            filler_a = "".join(rng.choice(han_pool) for _ in range(rng.randint(10, 30)))
            filler_b = "".join(rng.choice(han_pool) for _ in range(rng.randint(10, 30)))
            chosen_contrasts = [rng.choice(contrasts) for _ in range(rng.randint(0, 4))]
            text = (
                f"{filler_a}，{clause}。"
                + "；".join(chosen_contrasts)
                + f" {filler_b}，{clause}。"
            )

            m1 = style_metrics.style_metrics(text, window=window)
            m2 = style_metrics.style_metrics(text, window=window)
            self.assertEqual(m1, m2)
            self.assertGreaterEqual(int(m1["han_characters"]), 2 * len(clause))
            self.assertGreaterEqual(int(m1["contrast_phrases"]), len(chosen_contrasts))
            breakdown = m1["contrast_breakdown"]
            assert isinstance(breakdown, dict)
            self.assertEqual(int(m1["contrast_phrases"]), sum(breakdown.values()))
            self.assertGreaterEqual(int(m1["repeated_passages"]), 1)

            # Every reported repeated passage MUST have length >= window and occur >= 2 times
            han_only = "".join(style_metrics.HAN.findall(text))
            examples = m1["repeated_examples"]
            assert isinstance(examples, list)
            for passage in examples:
                self.assertGreaterEqual(len(passage), window)
                # Count overlapping occurrences in han_only
                hits = sum(
                    1
                    for i in range(len(han_only) - len(passage) + 1)
                    if han_only[i : i + len(passage)] == passage
                )
                self.assertGreaterEqual(hits, 2, f"seed={seed} passage={passage!r}")

            # Monotonicity: appending a contrast phrase increases contrast_phrases
            grown = style_metrics.style_metrics(text + " 这并非最终方案。", window=window)
            self.assertGreater(int(grown["contrast_phrases"]), int(m1["contrast_phrases"]))

            # Empty / ASCII-only edge case yields 0.0 rate without division by zero
            empty_m = style_metrics.style_metrics(f"ASCII only {seed}!", window=window)
            self.assertEqual(0, empty_m["han_characters"])
            self.assertEqual(0.0, empty_m["contrast_per_1000_han"])


if __name__ == "__main__":
    unittest.main()
