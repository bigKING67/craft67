"""Seeded property and counterexample regression tests for write-craft."""

from __future__ import annotations

import copy
import math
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
import validate  # noqa: E402

SEEDS = tuple(range(100))


class WriteCraftBugPropertyTests(unittest.TestCase):
    def test_seeded_duplicate_source_id_rejected_in_case_and_artifact_sources(self) -> None:
        for seed in SEEDS[:60]:
            rng = random.Random(seed + 71_000)
            count = rng.randint(2, 5)
            ids = [f"src-{i}" for i in range(count)]
            unique_sources = [
                {"source_id": sid, "text": f"line {seed} {sid}"} for sid in ids
            ]
            resolved = eval_contracts.case_sources({"sources": unique_sources})
            self.assertEqual([item["source_id"] for item in resolved], ids)

            # Artifact sources accept unique ids with valid digests.
            valid_artifact = {"sources": resolved}
            self.assertEqual(
                resolved,
                eval_contracts.artifact_sources(valid_artifact, {"sources": unique_sources}),
            )

            # Duplicating any source_id MUST raise ContractError in both case_sources and artifact_sources.
            dup_id = rng.choice(ids)
            dup_case_sources = [*unique_sources, {"source_id": dup_id, "text": f"dup {seed}"}]
            rng.shuffle(dup_case_sources)
            with self.assertRaisesRegex(eval_contracts.ContractError, "duplicate source_id"):
                eval_contracts.case_sources({"sources": dup_case_sources})

            dup_text = f"dup-art {seed}"
            dup_artifact_sources = [
                *resolved,
                {
                    "source_id": dup_id,
                    "text": dup_text,
                    "text_sha256": eval_contracts.sha256_text(dup_text),
                },
            ]
            rng.shuffle(dup_artifact_sources)
            with self.assertRaisesRegex(eval_contracts.ContractError, "duplicate source_id"):
                eval_contracts.artifact_sources(
                    {"sources": dup_artifact_sources}, {"sources": unique_sources}
                )

    def test_seeded_canonical_json_rejects_nonfinite_and_normalizes_key_order(self) -> None:
        nonfinite = (math.nan, math.inf, -math.inf)
        for seed in SEEDS[:60]:
            rng = random.Random(seed + 72_000)
            keys = [f"k{i}" for i in range(rng.randint(2, 6))]
            vals = [rng.choice([0, 1, -2.5, True, False, None, f"s{seed}"]) for _ in keys]
            d1 = dict(zip(keys, vals, strict=True))
            shuffled_pairs = list(d1.items())
            rng.shuffle(shuffled_pairs)
            d2 = dict(shuffled_pairs)
            self.assertEqual(
                eval_contracts.canonical_json(d1),
                eval_contracts.canonical_json(d2),
                f"seed={seed}",
            )

            bad = rng.choice(nonfinite)
            poisoned = copy.deepcopy(d1)
            if seed % 2 == 0:
                poisoned["nested"] = {"score": bad}
            else:
                poisoned["items"] = [1, bad]
            with self.assertRaises(ValueError, msg=f"seed={seed} bad={bad!r}"):
                eval_contracts.canonical_json(poisoned)

    def test_seeded_resolve_fixture_rejects_traversal_and_symlinks(self) -> None:
        with tempfile.TemporaryDirectory(prefix="wc-fix-prop-") as raw:
            base = Path(raw).resolve()
            fixtures = base / "evals" / "fixtures"
            sub = fixtures / "nested"
            sub.mkdir(parents=True)
            outside = base / "outside.md"
            outside.write_text("outside secret\n", encoding="utf-8")

            # Clean real files
            real_top = fixtures / "clean.md"
            real_top.write_text("clean top\n", encoding="utf-8")
            real_sub = sub / "inner.md"
            real_sub.write_text("clean inner\n", encoding="utf-8")

            # Symlinks pointing BOTH inside and outside evals/fixtures
            sym_file_in = fixtures / "sym-in.md"
            sym_file_in.symlink_to(real_top)
            sym_file_out = fixtures / "sym-out.md"
            sym_file_out.symlink_to(outside)
            sym_dir_in = fixtures / "sym-dir"
            sym_dir_in.symlink_to(sub, target_is_directory=True)

            # Valid clean fixture paths resolve cleanly
            self.assertEqual(real_top, eval_contracts.resolve_fixture(base, "evals/fixtures/clean.md"))
            self.assertEqual(real_sub, eval_contracts.resolve_fixture(base, "evals/fixtures/nested/inner.md"))

            # `..` segments MUST be rejected even when resolving right back inside evals/fixtures!
            traversal_paths = (
                "evals/fixtures/nested/../clean.md",
                "evals/fixtures/../fixtures/clean.md",
                "evals/fixtures/nested/../../fixtures/nested/inner.md",
                "evals/fixtures/../../outside.md",
                "evals\\fixtures\\clean.md",
            )
            for bad_path in traversal_paths:
                with self.assertRaises(eval_contracts.ContractError, msg=bad_path):
                    eval_contracts.resolve_fixture(base, bad_path)

            # Symlinks MUST be rejected whether target stays inside or escapes evals/fixtures!
            symlink_paths = (
                "evals/fixtures/sym-in.md",
                "evals/fixtures/sym-out.md",
                "evals/fixtures/sym-dir/inner.md",
            )
            for bad_path in symlink_paths:
                with self.assertRaises(eval_contracts.ContractError, msg=bad_path):
                    eval_contracts.resolve_fixture(base, bad_path)

    def test_seeded_package_check_rejects_manifest_tampering(self) -> None:
        base_paths = sorted(package_check.REQUIRED_PATHS)
        modes = (
            "clean",
            "missing_entry_count",
            "bool_entry_count",
            "wrong_entry_count",
            "duplicate_path",
            "non_dict_entry",
            "missing_path_field",
        )
        for seed in SEEDS[:70]:
            rng = random.Random(seed + 73_000)
            mode = rng.choice(modes)
            files: list[object] = [{"path": p} for p in base_paths]
            entry: dict[str, object] = {
                "files": files,
                "entryCount": len(files),
                "unpackedSize": rng.randint(512, package_check.MAX_UNPACKED_BYTES),
            }

            if mode == "missing_entry_count":
                entry.pop("entryCount")
            elif mode == "bool_entry_count":
                entry["entryCount"] = rng.choice([True, False])
            elif mode == "wrong_entry_count":
                delta = rng.choice([-2, -1, 1, 2])
                entry["entryCount"] = len(files) + delta
            elif mode == "duplicate_path":
                dup = rng.choice(base_paths)
                files.append({"path": dup})
                entry["entryCount"] = len(files)
            elif mode == "non_dict_entry":
                files.append(rng.choice([None, "LICENSE", 42, ["VERSION"]]))
                entry["entryCount"] = len(files)
            elif mode == "missing_path_field":
                files.append(rng.choice([{}, {"path": 123}, {"path": None}]))
                entry["entryCount"] = len(files)

            errors = package_check.validate_pack([entry])
            if mode == "clean":
                self.assertEqual([], errors, f"seed={seed} unexpected errors: {errors}")
            else:
                self.assertTrue(errors, f"seed={seed} mode={mode} was not caught!")

    def test_seeded_validate_baseline_integrity_rejects_tampering(self) -> None:
        baseline_files = sorted((ROOT / "evals" / "baselines").glob("pi-v*.json"))
        self.assertTrue(baseline_files)
        baseline_path = baseline_files[-1]
        clean_baseline = validate.read_json(baseline_path)
        self.assertEqual([], validate.validate_baseline_integrity(baseline_path, clean_baseline))

        tamper_modes = (
            "schema",
            "version",
            "independent_contexts",
            "cross_model_non_bool",
            "raw_artifact_root_escape",
            "duplicate_case_id",
            "acceptance_count",
            "candidate_sha256",
            "candidate_metrics",
            "judgment_sha256",
            "blocking_issues",
            "invalid_lineage",
            "source_artifact_outside_roots",
        )
        for seed in SEEDS[:65]:
            rng = random.Random(seed + 74_000)
            mode = rng.choice(tamper_modes)
            mutated = copy.deepcopy(clean_baseline)
            idx = rng.randrange(len(mutated["results"]))
            row = mutated["results"][idx]

            if mode == "schema":
                mutated["schema"] = "write-craft.behavior-baseline.v999"
            elif mode == "version":
                mutated["version"] = "9.9.9"
            elif mode == "independent_contexts":
                mutated["provenance"]["independent_contexts"] = False
            elif mode == "cross_model_non_bool":
                mutated["provenance"]["cross_model_verification"] = "yes"
            elif mode == "raw_artifact_root_escape":
                mutated["provenance"]["raw_artifact_roots"] = [".artifacts/write-craft-evals/../escape"]
            elif mode == "duplicate_case_id":
                mutated["results"].append(copy.deepcopy(row))
                n = len(mutated["results"])
                mutated["acceptance"]["full_cases"] = f"{n}/{n} PASS"
            elif mode == "acceptance_count":
                mutated["acceptance"]["full_cases"] = "0/0 PASS"
            elif mode == "candidate_sha256":
                row["candidate_sha256"] = "0" * 64
            elif mode == "candidate_metrics":
                row["candidate_metrics"] = {"han_characters": -1}
            elif mode == "judgment_sha256":
                row["judgment_sha256"] = "f" * 64
            elif mode == "blocking_issues":
                row["judgment"]["blocking_issues"] = ["injected blocker"]
                row["judgment_sha256"] = eval_contracts.sha256_text(
                    eval_contracts.canonical_json(row["judgment"])
                )
            elif mode == "invalid_lineage":
                row["lineage"] = "explicit_rejudge_after_"
            elif mode == "source_artifact_outside_roots":
                row["source_artifact"] = ".artifacts/write-craft-evals/unregistered/case.json"

            errors = validate.validate_baseline_integrity(baseline_path, mutated)
            self.assertTrue(errors, f"seed={seed} mode={mode} was not caught!")


if __name__ == "__main__":
    unittest.main()
