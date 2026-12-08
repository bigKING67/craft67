"""Seeded L4 Deterministic Simulation Testing (DST) for Creative Craft."""

from __future__ import annotations

import argparse
import json
import math
import random
import tempfile
import unittest
from pathlib import Path
from typing import Any

from support import ROOT, cc, write_json
from video_support import edit_document, production_plan, render_qa

SEEDS = tuple(range(100))


def _make_ledger_args(
    action: str,
    item_id: str,
    *,
    stage: str | None = None,
    description: str | None = None,
    estimate: float | None = None,
    actual: float | None = None,
    provider_job_id: str | None = None,
) -> argparse.Namespace:
    return argparse.Namespace(
        action=action,
        id=item_id,
        stage=stage,
        description=description,
        estimate=estimate,
        actual=actual,
        provider_job_id=provider_job_id,
    )


class CreativeCraftVideoDSTTests(unittest.TestCase):
    def _step_ledger_oracle(
        self,
        rng: random.Random,
        data: dict[str, Any],
        shadow: dict[str, dict[str, Any]],
        counter: list[int],
    ) -> None:
        budget_cfg = data["policy"]["budget"]
        cap = budget_cfg["cap"]
        mode = budget_cfg["mode"]

        # Occasional adversarial amount must fail closed without mutating ledger
        if rng.random() < 0.25:
            before_len = len(data["ledger"])
            bad_val = rng.choice([math.nan, math.inf, -1.0, True])
            with self.assertRaises(cc.video.VideoError):
                cc.video.ledger_action(
                    data,
                    _make_ledger_args(
                        "reserve",
                        f"bad-{counter[0]}",
                        stage="generate",
                        description="bad",
                        estimate=bad_val,
                    ),
                )
            self.assertEqual(before_len, len(data["ledger"]))

        reserved_ids = [k for k, v in shadow.items() if v["status"] == "reserved"]
        action = rng.choice(["reserve", "settle", "release"])
        if action == "reserve" or not reserved_ids:
            counter[0] += 1
            item_id = f"l-{counter[0]}"
            est = round(rng.uniform(0.5, 15.0), 2)
            committed = sum(
                v["estimate"] for v in shadow.values() if v["status"] == "reserved"
            ) + sum(v["actual"] for v in shadow.values() if v["status"] == "settled")
            args = _make_ledger_args(
                "reserve", item_id, stage="generate", description="clip", estimate=est
            )
            if cap is not None and mode == "cap" and committed + est > cap:
                with self.assertRaises(cc.video.VideoError):
                    cc.video.ledger_action(data, args)
            else:
                cc.video.ledger_action(data, args)
                shadow[item_id] = {"status": "reserved", "estimate": est, "actual": None}
        elif action == "settle":
            target = rng.choice(reserved_ids)
            actual = round(rng.uniform(0.0, 12.0), 2)
            cc.video.ledger_action(data, _make_ledger_args("settle", target, actual=actual))
            shadow[target]["status"] = "settled"
            shadow[target]["actual"] = actual
        else:
            target = rng.choice(reserved_ids)
            cc.video.ledger_action(data, _make_ledger_args("release", target))
            shadow[target]["status"] = "released"

        # Shadow oracle invariant: reserved, settled, committed must match exact totals
        actual_budget = cc.video._budget(data)
        expected_reserved = sum(
            v["estimate"] for v in shadow.values() if v["status"] == "reserved"
        )
        expected_settled = sum(
            v["actual"] for v in shadow.values() if v["status"] == "settled"
        )
        self.assertAlmostEqual(expected_reserved, actual_budget["reserved"], places=6)
        self.assertAlmostEqual(expected_settled, actual_budget["settled"], places=6)
        self.assertAlmostEqual(
            expected_reserved + expected_settled, actual_budget["committed"], places=6
        )

    def _assert_round_trip_valid(self, root: Path, data: dict[str, Any]) -> None:
        cc.video.save_production(root, data)
        reloaded = cc.video.load_production(root)
        self.assertEqual(data["current_revision"], reloaded["current_revision"])
        self.assertEqual(data["revision_rounds"], reloaded["revision_rounds"])

    def test_seeded_video_production_state_machine_100_seeds(self) -> None:
        template = cc.load_json(ROOT / "skills/creative-craft/templates/video-production.json")
        for seed in SEEDS:
            rng = random.Random(seed)
            with self.subTest(seed=seed), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp) / "prod"
                root.mkdir()
                data = json.loads(json.dumps(template))
                data["production_id"] = f"dst-{seed}"
                max_rounds = rng.randint(1, 3)
                require_plan_approval = rng.choice([True, False])
                require_human_review = rng.choice([True, False])
                data["policy"]["approval_required"] = (
                    ["plan"] if require_plan_approval else []
                )
                data["policy"]["max_revision_rounds"] = max_rounds
                data["policy"]["export_requires_human_review"] = require_human_review
                budget_mode = rng.choice(["observe", "warn", "cap"])
                budget_cap = (
                    rng.choice([20.0, 40.0])
                    if budget_mode in {"cap", "warn"}
                    else rng.choice([None, 20.0, 40.0])
                )
                data["policy"]["budget"] = {
                    "currency": "USD",
                    "cap": budget_cap,
                    "mode": budget_mode,
                }
                self._assert_round_trip_valid(root, data)

                ledger_shadow: dict[str, dict[str, Any]] = {}
                ledger_counter = [0]

                # Invariant: ALWAYS_REQUIRED stages can never be skipped
                must_keep = rng.choice(sorted(cc.video.ALWAYS_REQUIRED))
                with self.assertRaises(cc.video.VideoError):
                    cc.video.skip_stage(root, data, must_keep, "attempt skip")

                # Stage 1: brief (record or skip)
                if rng.choice([True, False]):
                    brief_path = root / "brief.md"
                    brief_path.write_text(f"# Brief {seed}\n", encoding="utf-8")
                    cc.video.record_artifact(root, data, "brief", "brief", "brief.md")
                    gate = cc.video.complete_stage(root, data, "brief")
                    self.assertEqual("completed", gate.outcome)
                    # Completed-stage immutability invariant
                    with self.assertRaises(cc.video.VideoError):
                        cc.video.record_artifact(root, data, "brief", "note", "brief.md")
                else:
                    cc.video.skip_stage(root, data, "brief", "seeded skip")
                self._step_ledger_oracle(rng, data, ledger_shadow, ledger_counter)

                # Stage 2: reference (record or skip)
                if rng.choice([True, False]):
                    ref_path = root / "ref.md"
                    ref_path.write_text(f"# Ref {seed}\n", encoding="utf-8")
                    cc.video.record_artifact(root, data, "reference", "note", "ref.md")
                    self.assertEqual(
                        "completed", cc.video.complete_stage(root, data, "reference").outcome
                    )
                else:
                    cc.video.skip_stage(root, data, "reference", "seeded skip")

                # Out-of-order invariant: assemble must block before plan/select/generate
                premature = cc.video.evaluate_gate(root, data, "assemble")
                self.assertEqual("blocked", premature.outcome)

                # Stage 3: plan
                plan_path = root / "plan.json"
                write_json(plan_path, production_plan(broll_status="confirmed"))
                cc.video.record_artifact(root, data, "plan", "production-plan", "plan.json")
                plan_gate = cc.video.complete_stage(root, data, "plan")
                if require_plan_approval:
                    self.assertEqual("awaiting_approval", plan_gate.outcome)
                    cc.video.approve_stage(root, data, "plan", "producer", "ok")
                else:
                    self.assertEqual("completed", plan_gate.outcome)

                # Fault injection: tamper with bound plan.json -> drift MUST block next stage
                original_plan_bytes = plan_path.read_bytes()
                plan_path.write_bytes(original_plan_bytes + b"\n")
                drift = cc.video.drift_report(root, data)
                self.assertEqual(1, len(drift))
                self.assertEqual("modified", drift[0]["state"])
                self.assertEqual("blocked", cc.video.evaluate_gate(root, data, "select").outcome)
                plan_path.write_bytes(original_plan_bytes)
                self.assertEqual([], cc.video.drift_report(root, data))

                # Stage 4: select, Stage 5: generate (skip since no generate beats)
                self.assertEqual(
                    "completed", cc.video.complete_stage(root, data, "select").outcome
                )
                cc.video.skip_stage(root, data, "generate", "footage only")
                self._step_ledger_oracle(rng, data, ledger_shadow, ledger_counter)

                # Stage 6: assemble (revision 1 — 20s cut; revision 2+ — 15s cut within 12..18s)
                rev = 1
                doc_path = root / f"edit/r{rev}.json"
                doc_path.parent.mkdir(parents=True, exist_ok=True)
                doc = edit_document(revision=rev)
                write_json(doc_path, doc)
                edit_art = cc.video.record_artifact(
                    root, data, "assemble", "edit-document", f"edit/r{rev}.json"
                )
                self.assertEqual(1, data["current_revision"])
                self.assertEqual(
                    "completed", cc.video.complete_stage(root, data, "assemble").outcome
                )

                # Stage 7 & 8: randomized inspect <-> revise loop (including cap + optional extension)
                planned_revisions = rng.randint(0, max_rounds + 1)
                expected_rounds = 0
                for step_idx in range(planned_revisions):
                    qa_path = root / f"qa/revise-{step_idx}.json"
                    qa_path.parent.mkdir(parents=True, exist_ok=True)
                    write_json(
                        qa_path,
                        render_qa(doc, edit_art["sha256"], decision="revise", status="warn"),
                    )
                    cc.video.record_artifact(
                        root, data, "inspect", "render-qa", f"qa/revise-{step_idx}.json"
                    )
                    inspect_gate = cc.video.complete_stage(root, data, "inspect")
                    if expected_rounds >= data["policy"]["max_revision_rounds"]:
                        self.assertEqual("blocked", inspect_gate.outcome)
                        self.assertEqual("blocked", cc.video._stage(data, "revise")["status"])
                        # Extend rounds once and continue cleanly
                        cc.video.extend_revision_rounds(data, "director", "need one more cut", 1)
                        self.assertEqual("in_progress", cc.video._stage(data, "revise")["status"])
                    else:
                        self.assertEqual("revise", inspect_gate.outcome)

                    # Non-monotonic revision invariant: same revision number MUST be rejected
                    stale_path = root / f"edit/stale-{step_idx}.json"
                    write_json(stale_path, edit_document(revision=rev))
                    with self.assertRaises(cc.video.VideoError):
                        cc.video.record_artifact(
                            root, data, "revise", "edit-document", f"edit/stale-{step_idx}.json"
                        )

                    # Valid next revision (15s cut passes duration promise 12..18s)
                    rev += 1
                    doc_path = root / f"edit/r{rev}.json"
                    doc = edit_document(revision=rev, parent=edit_art["sha256"])
                    write_json(doc_path, doc)
                    edit_art = cc.video.record_artifact(
                        root, data, "revise", "edit-document", f"edit/r{rev}.json"
                    )
                    self.assertEqual(rev, data["current_revision"])
                    self.assertEqual(
                        "completed", cc.video.complete_stage(root, data, "revise").outcome
                    )
                    expected_rounds += 1
                    self.assertEqual(expected_rounds, data["revision_rounds"])
                    self._step_ledger_oracle(rng, data, ledger_shadow, ledger_counter)

                # If we never revised, r1 is 20s (outside 12..18s); verify duration promise fails on r1 or pass via revised cut
                # Ensure final inspected cut is within duration promise (rev >= 2 -> 15s) or adjust duration range when rev == 1
                final_qa_path = root / "qa/final-accept.json"
                final_qa_path.parent.mkdir(parents=True, exist_ok=True)
                write_json(
                    final_qa_path,
                    render_qa(doc, edit_art["sha256"], decision="accept", status="pass"),
                )
                cc.video.record_artifact(
                    root, data, "inspect", "render-qa", "qa/final-accept.json"
                )
                accept_gate = cc.video.complete_stage(root, data, "inspect")
                if require_human_review:
                    self.assertEqual("awaiting_approval", accept_gate.outcome)
                    # Export MUST stay blocked before human approval of inspect
                    self.assertEqual(
                        "blocked", cc.video.evaluate_gate(root, data, "export").outcome
                    )
                    cc.video.approve_stage(root, data, "inspect", "reviewer", "approved")
                else:
                    self.assertEqual("accepted", accept_gate.outcome)
                    self.assertEqual("completed", cc.video._stage(data, "inspect")["status"])

                # Stage 9: export
                cc.video.record_artifact(
                    root, data, "export", "edit-document", f"edit/r{rev}.json"
                )
                media_path = root / "deliver/final.mp4"
                media_path.parent.mkdir(parents=True, exist_ok=True)
                media_path.write_bytes(f"mp4-payload-{seed}".encode("ascii"))
                media_art = cc.video.record_artifact(
                    root, data, "export", "media", "deliver/final.mp4"
                )
                export_qa_path = root / "qa/export-qa.json"
                write_json(
                    export_qa_path,
                    render_qa(
                        doc,
                        edit_art["sha256"],
                        decision="accept",
                        status="pass",
                        kind="export",
                        render_file="deliver/final.mp4",
                        render_sha=media_art["sha256"],
                    ),
                )
                cc.video.record_artifact(
                    root, data, "export", "render-qa", "qa/export-qa.json"
                )
                export_gate = cc.video.complete_stage(root, data, "export")
                if rev == 1:
                    # 20s cut violates plan's 12..18s duration promise -> MUST block!
                    self.assertEqual("blocked", export_gate.outcome)
                    self.assertTrue(
                        any("delivery promise" in r for r in export_gate.reasons),
                        export_gate.reasons,
                    )
                else:
                    self.assertEqual("completed", export_gate.outcome)

                self._assert_round_trip_valid(root, data)
                status = cc.video.production_status(root, data)
                self.assertEqual([], status["drift"])


class CreativeCraftPathAndSchemaDSTTests(unittest.TestCase):
    def test_seeded_path_and_schema_equality_oracle_100_seeds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            root.mkdir()
            outside = Path(tmp) / "outside.txt"
            outside.write_text("secret\n", encoding="utf-8")
            (root / "sym").symlink_to(outside)

            schema_path = Path(tmp) / "schema.json"
            write_json(
                schema_path,
                {
                    "type": "object",
                    "properties": {
                        "items": {"type": "array", "uniqueItems": True},
                        "count": {"type": "number", "minimum": 0, "maximum": 100},
                        "code": {"enum": [0, 1, "ok"]},
                    },
                },
            )

            atom_pool: list[Any] = [0, 1, 0.0, 1.0, True, False, None, "0", "1", "ok"]
            for seed in SEEDS:
                rng = random.Random(seed + 10_000)

                # Path safety oracle
                seg = f"dir{rng.randint(0, 9)}/file{rng.randint(0, 9)}.json"
                safe_p, safe_err = cc._safe_relative_path(root, seg)
                self.assertIsNone(safe_err)
                self.assertEqual(root / seg, safe_p)

                bad_path = rng.choice(
                    [
                        ".",
                        "./",
                        "../outside.txt",
                        f"a/../../outside-{seed}.txt",
                        "/etc/hosts",
                        f"a\\b{seed}",
                        f"a\x00b{seed}",
                        "sym",
                        "sym/nested",
                    ]
                )
                bad_p, bad_err = cc._safe_relative_path(root, bad_path)
                self.assertIsNone(bad_p, f"seed={seed} path={bad_path!r}")
                self.assertIsNotNone(bad_err, f"seed={seed} path={bad_path!r}")

                # uniqueItems oracle matches brute-force pairwise _json_values_equal
                arr = [rng.choice(atom_pool) for _ in range(rng.randint(2, 6))]
                expected_dup = any(
                    cc.contracts._json_values_equal(arr[i], arr[j])
                    for i in range(len(arr))
                    for j in range(i + 1, len(arr))
                )
                code_val = rng.choice([0, 1, True, False, "ok", "bad"])
                expected_code_ok = any(
                    cc.contracts._json_values_equal(code_val, allowed)
                    for allowed in (0, 1, "ok")
                )
                num_val = rng.choice([0, 50.5, 100, -1, 101, True, math.nan, math.inf])
                expected_num_ok = (
                    isinstance(num_val, (int, float))
                    and not isinstance(num_val, bool)
                    and math.isfinite(num_val)
                    and 0 <= num_val <= 100
                )
                res = cc.validate_against_schema(
                    {"items": arr, "count": num_val, "code": code_val}, schema_path
                )
                self.assertEqual(
                    (not expected_dup) and expected_code_ok and expected_num_ok,
                    res.ok,
                    f"seed={seed} arr={arr!r} num={num_val!r} code={code_val!r} errs={res.errors}",
                )


if __name__ == "__main__":
    unittest.main()
