"""Seeded L4 Deterministic Simulation Testing (DST) for agent-context-craft."""

from __future__ import annotations

import json
import random
import statistics
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "skills" / "agent-context-craft" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ablation  # noqa: E402
import inventory  # noqa: E402

SEEDS = tuple(range(100))


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class AgentContextCraftDSTTests(unittest.TestCase):
    def test_seeded_scoring_unblinding_and_decision_oracle_100_seeds(self) -> None:
        criteria_names = ("correctness", "edge_cases", "arch", "minimal")
        for seed in SEEDS:
            rng = random.Random(seed)
            replicates = rng.randint(2, 4)
            order = ["A", "B", "C"]
            raw_runs = [(cond, rep) for cond in order for rep in range(1, replicates + 1)]
            shuffled = list(raw_runs)
            rng.shuffle(shuffled)

            keymap_entries = []
            grade_rows = []
            scores_by_cond: dict[str, list[float]] = {c: [] for c in order}
            probes_by_cond: dict[str, list[bool]] = {c: [] for c in order}

            for idx, (cond, rep) in enumerate(shuffled, start=1):
                cid = f"cand-{idx:02d}"
                keymap_entries.append(
                    {
                        "candidate_id": cid,
                        "run_id": f"{cond}-r{rep}",
                        "condition": cond,
                        "replicate": rep,
                    }
                )
                crit = {name: rng.randint(10, 25) for name in criteria_names}
                total = sum(crit.values())
                probe_ok = rng.random() > 0.15
                scores_by_cond[cond].append(float(total))
                probes_by_cond[cond].append(probe_ok)
                grade_rows.append(
                    {
                        "candidate_id": cid,
                        "criteria_scores": crit,
                        "score": total,
                        "probe_passed": probe_ok,
                    }
                )

            keymap = {"entries": keymap_entries}
            threshold = rng.choice([1.0, 2.0, 5.0])
            grades_payload = {
                "worker_model": "gpt-5.4",
                "worker_model_family": "openai",
                "judge_model": "claude-opus-4-6",
                "judge_model_family": "anthropic",
                "scoring_mode": "single_pass_comparative",
                "grades": grade_rows,
            }

            rc, result = ablation.score_logic(
                keymap,
                grades_payload,
                min_replicates=replicates,
                prune_threshold=threshold,
                order=order,
                require_criteria=True,
                require_cross_family=True,
            )
            self.assertEqual(0, rc, f"seed={seed} res={result}")

            # Shadow oracle: exact condition medians & probe pass counts
            for cond in order:
                expected_med = statistics.median(scores_by_cond[cond])
                self.assertAlmostEqual(
                    expected_med, result["summary"][cond]["median"], places=6
                )
                expected_rate = round(
                    sum(1 for ok in probes_by_cond[cond] if ok) / len(probes_by_cond[cond]),
                    4,
                )
                self.assertEqual(
                    expected_rate,
                    result["summary"][cond]["probe_pass_rate"],
                )

            # Shadow oracle: pairwise PRUNE vs KEEP invariants
            for comp in result["comparisons"]:
                larger, smaller = comp["larger"], comp["smaller"]
                med_l = statistics.median(scores_by_cond[larger])
                med_s = statistics.median(scores_by_cond[smaller])
                rate_l = round(
                    sum(1 for ok in probes_by_cond[larger] if ok) / len(probes_by_cond[larger]),
                    4,
                )
                rate_s = round(
                    sum(1 for ok in probes_by_cond[smaller] if ok) / len(probes_by_cond[smaller]),
                    4,
                )
                probe_regressed = rate_l < rate_s
                delta = round(med_l - med_s, 3)
                earned = delta >= threshold and not probe_regressed
                expected_verdict = (
                    f"KEEP_{larger}" if earned else f"PRUNE_{larger}_FOR_{smaller}"
                )
                self.assertEqual(
                    expected_verdict,
                    comp["verdict"],
                    f"seed={seed} pair=({larger},{smaller}) delta={delta} thr={threshold}",
                )

            # Adversarial 1: missing 1 grade -> incomplete (rc=2)
            missing_payload = dict(grades_payload, grades=grade_rows[:-1])
            rc_inc, res_inc = ablation.score_logic(
                keymap, missing_payload, min_replicates=replicates, prune_threshold=threshold
            )
            self.assertEqual(2, rc_inc)
            self.assertEqual("incomplete", res_inc["status"])

            # Adversarial 2: duplicate candidate grade -> ValueError
            dup_grade_payload = dict(grades_payload, grades=[*grade_rows, grade_rows[0]])
            with self.assertRaises(ValueError):
                ablation.score_logic(
                    keymap, dup_grade_payload, min_replicates=replicates, prune_threshold=threshold
                )

            # Adversarial 3: duplicate keymap candidate_id -> ValueError
            dup_keymap = {"entries": [*keymap_entries, keymap_entries[0]]}
            with self.assertRaises(ValueError):
                ablation.score_logic(
                    dup_keymap, grades_payload, min_replicates=replicates, prune_threshold=threshold
                )

            # Adversarial 4: explicit score mismatch -> ValueError
            bad_sum_rows = json.loads(json.dumps(grade_rows))
            bad_sum_rows[0]["score"] += 1
            with self.assertRaises(ValueError):
                ablation.score_logic(
                    keymap,
                    dict(grades_payload, grades=bad_sum_rows),
                    min_replicates=replicates,
                    prune_threshold=threshold,
                )

            # Adversarial 5: same-family judge rejected when cross-family required
            same_family = dict(grades_payload, judge_model_family="openai")
            rc_same, res_same = ablation.score_logic(
                keymap,
                same_family,
                min_replicates=replicates,
                prune_threshold=threshold,
                require_cross_family=True,
            )
            self.assertEqual(2, rc_same)
            self.assertEqual("invalid_judge", res_same["status"])

    def test_seeded_blinding_and_scrubbing_invariants_100_seeds(self) -> None:
        clean_tasks = (
            "Add idempotent webhook retry logic and unit tests.",
            "Refactor CSV parser to reject malformed quotes cleanly.",
            "Fix pagination cursor off-by-one when results match page size.",
        )
        leak_tokens = ("ablation", "rubric", "benchmark", "A-r1", "cond-b", "candidate-01")
        for seed in SEEDS:
            rng = random.Random(seed + 10_000)
            slug = f"proj-{rng.randrange(16**6):06x}"
            rc_ok, res_ok = ablation.check_worker_blinding_logic(
                prompts=[rng.choice(clean_tasks)],
                paths=[f"/tmp/ws-{seed:02d}/work/{slug}"],
            )
            self.assertEqual(0, rc_ok, res_ok)
            self.assertEqual(0, res_ok["violation_count"])

            leak = rng.choice(leak_tokens)
            rc_bad, res_bad = ablation.check_worker_blinding_logic(
                prompts=[f"Please solve this task for {leak} scoring."],
                paths=[f"/tmp/{leak}/work/{slug}"],
            )
            self.assertEqual(2, rc_bad)
            self.assertGreaterEqual(res_bad["violation_count"], 1)

            # Diff scrubbing MUST strip git index hashes and all sensitive run tokens
            sha_a = f"{rng.randrange(16**10):010x}"
            sha_b = f"{rng.randrange(16**10):010x}"
            secret = f"secret-branch-{seed}"
            run_id = f"B-r{(seed % 3) + 1}"
            raw_diff = (
                f"diff --git a/app.py b/app.py\n"
                f"index {sha_a}..{sha_b} 100644\n"
                f"+# tag {run_id} slug {slug} token {secret}\n"
            )
            scrubbed = ablation._scrub_text(raw_diff, [run_id, slug, secret])
            self.assertNotIn(sha_a, scrubbed)
            self.assertNotIn(sha_b, scrubbed)
            self.assertNotIn(run_id, scrubbed)
            self.assertNotIn(slug, scrubbed)
            self.assertNotIn(secret, scrubbed)

    def test_seeded_cleanup_and_export_path_safety_100_seeds(self) -> None:
        for seed in SEEDS:
            rng = random.Random(seed + 20_000)
            with tempfile.TemporaryDirectory() as td:
                base = Path(td).resolve()
                abl = base / "ablation"
                external = base / "external-keep"
                _write(external / "keep.txt", f"keep-{seed}\n")

                run_count = rng.randint(1, 3)
                expected_removals = 1  # snapshots/
                _write(abl / "snapshots/A/build/blob.bin", "x" * 64)
                preserved_files: list[Path] = []
                for idx in range(run_count):
                    rdir = abl / "runs" / f"task_{seed}_r{idx}"
                    if rng.choice([True, False]):
                        _write(rdir / "repo/cache.o", "y" * 32)
                        expected_removals += 1
                    if rng.choice([True, False]):
                        _write(rdir / "iso_home/.cache/tmp.bin", "z" * 32)
                        expected_removals += 1
                    for keep_name, payload in (
                        ("raw.diff", "diff\n"),
                        ("transcript.jsonl", "{}\n"),
                        ("meta.json", '{"status":"completed"}\n'),
                    ):
                        p = rdir / keep_name
                        _write(p, payload)
                        preserved_files.append(p)
                scorecard = abl / f"scorecard_{seed}.json"
                _write(scorecard, '{"ok":true}\n')
                preserved_files.append(scorecard)

                rc_dry, dry_res = ablation.cleanup_logic(ablation_dir=abl, dry_run=True)
                self.assertEqual(0, rc_dry)
                self.assertEqual(expected_removals, dry_res["removed_count"])
                self.assertTrue((abl / "snapshots").is_dir())

                rc_run, run_res = ablation.cleanup_logic(ablation_dir=abl, dry_run=False)
                self.assertEqual(0, rc_run)
                self.assertEqual(expected_removals, run_res["removed_count"])
                self.assertFalse((abl / "snapshots").exists())
                for p in preserved_files:
                    self.assertTrue(p.is_file(), f"preserved file deleted: {p}")
                self.assertTrue((external / "keep.txt").is_file())

                # Idempotency invariant: second cleanup removes 0
                rc_again, again_res = ablation.cleanup_logic(ablation_dir=abl, dry_run=False)
                self.assertEqual(0, rc_again)
                self.assertEqual(0, again_res["removed_count"])

                # Symlink escape invariant: symlink snapshots MUST fail closed & keep external intact
                (abl / "snapshots").symlink_to(external)
                with self.assertRaises(ValueError):
                    ablation.cleanup_logic(ablation_dir=abl, dry_run=False)
                self.assertTrue((external / "keep.txt").is_file())

                # Export path safety invariant: symlink out_dir or keymap_out MUST fail closed
                sym_out = base / "sym-out"
                sym_out.symlink_to(external)
                with self.assertRaises(ValueError):
                    ablation._validate_export_paths(sym_out, base / "keymap.json")
                sym_keymap = base / "sym-keymap.json"
                sym_keymap.symlink_to(external / "keep.txt")
                with self.assertRaises(ValueError):
                    ablation._validate_export_paths(base / "judge-out", sym_keymap)

    def test_seeded_inventory_classifier_invariants_100_seeds(self) -> None:
        cases = (
            ("AGENTS.md", "root_instructions"),
            ("CLAUDE.md", "root_instructions"),
            (".github/copilot-instructions.md", "root_instructions"),
            ("skills/demo/SKILL.md", "skills"),
            (".codex/config.toml", "hooks_config"),
            ("docs/architecture.md", "docs_markdown"),
            ("src/main.py", None),
        )
        for seed in SEEDS:
            rng = random.Random(seed + 30_000)
            sample_path, expected_cat = rng.choice(cases)
            self.assertEqual(expected_cat, inventory.classify_surface(sample_path))
            self.assertEqual(expected_cat, inventory.classify_surface(sample_path))

            rule_path = f".cursor/rules/rule-{seed}.mdc"
            self.assertEqual("rules", inventory.classify_surface(rule_path))


if __name__ == "__main__":
    unittest.main()
