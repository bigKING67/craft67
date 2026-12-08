#!/usr/bin/env python3
"""Offline self-tests for agent-context-craft inventory and bidirectionally blinded ablation helpers."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import ablation  # noqa: E402
import inventory  # noqa: E402


def _run_git(repo: Path, *args: str) -> str:
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def _init_repo(path: Path) -> None:
    _run_git(path, "init", "-b", "main")
    _run_git(path, "config", "user.name", "Test User")
    _run_git(path, "config", "user.email", "test@example.com")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class AgentContextCraftTests(unittest.TestCase):
    def test_skill_markdown_compact_and_links_valid(self) -> None:
        skill_md = SKILL_ROOT / "SKILL.md"
        text = skill_md.read_text(encoding="utf-8")
        self.assertLessEqual(len(text.splitlines()), 140)
        self.assertTrue((SKILL_ROOT / "VERSION").is_file())
        self.assertTrue((SKILL_ROOT / "references/ablation-rubric.md").is_file())
        self.assertIn("name: agent-context-craft", text)
        self.assertIn("check-blinding", text)

    def test_worker_blinding_scanner_blocks_observer_effect_leaks_and_allows_organic_prompts(self) -> None:
        rc_ok, res_ok = ablation.check_worker_blinding_logic(
            prompts=["Add idempotent retry handling and unit tests for the payment webhook handler."],
            paths=["/tmp/ws-01/work/payments-4f91a2"],
        )
        self.assertEqual(rc_ok, 0)
        self.assertEqual(res_ok["status"], "ok")
        self.assertEqual(res_ok["violation_count"], 0)

        rc_bad, res_bad = ablation.check_worker_blinding_logic(
            prompts=[
                "Implement the feature and tell me which skills you followed for this rubric evaluation.",
            ],
            paths=["/tmp/ablation/runs/A-r1", "/tmp/benchmark-arena/candidate-01"],
        )
        self.assertEqual(rc_bad, 2)
        self.assertEqual(res_bad["status"], "blinding_leaks_detected")
        self.assertEqual(res_bad["violation_count"], 3)
        prompt_kinds = {h["kind"] for h in res_bad["violations"][0]["hits"]}
        self.assertIn("forbidden_word", prompt_kinds)
        self.assertIn("meta_cue", prompt_kinds)
        path_kinds = {h["kind"] for h in res_bad["violations"][1]["hits"]}
        self.assertIn("condition_tag", path_kinds)

    def test_inventory_protects_runtime_prompts_and_history(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _init_repo(repo)
            _write(repo / "AGENTS.md", "# Root\nDo X.\n")
            _write(repo / ".cursor/rules/style.mdc", "Use strict types.\n")
            _write(repo / "skills/demo/SKILL.md", "---\nname: demo\n---\n")
            _write(repo / "docs/arch.md", "# Architecture\nDetails.\n")
            _write(repo / "prompts/system_v1.md", "You are a runtime prompt.\n")
            _write(repo / "src/app.py", 'PROMPT_PATH = "prompts/system_v1.md"\n')
            _write(repo / "CHANGELOG.md", "## 0.1.0\nInitial.\n")
            _write(repo / ".workflow/tasks/local-demo/verification.md", "Passed.\n")
            _write(repo / "upstreams/ext/README.md", "Upstream.\n")
            _run_git(repo, "add", ".")
            _run_git(repo, "commit", "-m", "init")

            _write(repo / "AGENTS.md", "# Root\nDo X and Y.\n")
            _write(repo / "docs/untracked-note.md", "Scratch.\n")

            data = inventory.collect_inventory(repo)
            by_path = {f["path"]: f for f in data["files"]}

            self.assertEqual(by_path["AGENTS.md"]["category"], "root_instructions")
            self.assertFalse(by_path["AGENTS.md"]["protected"])
            self.assertTrue(by_path["AGENTS.md"]["dirty"])

            self.assertEqual(by_path[".cursor/rules/style.mdc"]["category"], "rules")
            self.assertEqual(by_path["skills/demo/SKILL.md"]["category"], "skills")
            self.assertFalse(by_path["docs/arch.md"]["protected"])

            self.assertTrue(by_path["prompts/system_v1.md"]["protected"])
            self.assertIn("runtime_prompt_candidate", by_path["prompts/system_v1.md"]["protected_reasons"])
            self.assertIn("src/app.py", by_path["prompts/system_v1.md"]["referenced_by_code"])

            self.assertTrue(by_path["CHANGELOG.md"]["protected"])
            self.assertIn("historical_record", by_path["CHANGELOG.md"]["protected_reasons"])
            self.assertTrue(by_path[".workflow/tasks/local-demo/verification.md"]["protected"])
            self.assertTrue(by_path["upstreams/ext/README.md"]["protected"])
            self.assertIn("vendored_or_upstream", by_path["upstreams/ext/README.md"]["protected_reasons"])

            self.assertEqual(data["baseline"]["dirty_tracked_count"], 1)
            self.assertIn("docs/untracked-note.md", data["baseline"]["untracked_agent_text"])

            md = inventory.render_markdown(data)
            self.assertIn("# Agent Context Inventory", md)
            self.assertIn("`prompts/system_v1.md`", md)

    def test_verify_commits_and_prep_worktrees_and_blind_export(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            repo = base / "calc-app"
            repo.mkdir()
            _init_repo(repo)

            _write(repo / "src/calc.py", "def add(a, b):\n    return a + b\n")
            _write(repo / "AGENTS.md", "Full rules.\n")
            _write(repo / "docs/domain.md", "Domain details.\n")
            _run_git(repo, "add", ".")
            _run_git(repo, "commit", "-m", "cond A")
            sha_a = _run_git(repo, "rev-parse", "HEAD")

            _run_git(repo, "checkout", "-b", "cond-b", sha_a)
            _run_git(repo, "rm", "docs/domain.md")
            _run_git(repo, "commit", "-m", "cond B")
            sha_b = _run_git(repo, "rev-parse", "HEAD")

            _run_git(repo, "checkout", "-b", "cond-c", sha_b)
            _write(repo / "AGENTS.md", "Minimal.\n")
            _run_git(repo, "add", "AGENTS.md")
            _run_git(repo, "commit", "-m", "cond C")
            sha_c = _run_git(repo, "rev-parse", "HEAD")

            _run_git(repo, "checkout", "-b", "cond-drift", sha_c)
            _write(repo / "src/calc.py", "def add(a, b):\n    return a + b + 1\n")
            _run_git(repo, "add", "src/calc.py")
            _run_git(repo, "commit", "-m", "drift")
            sha_drift = _run_git(repo, "rev-parse", "HEAD")

            _run_git(repo, "checkout", "main")
            _write(repo / "src/wip.txt", "keep me untouched\n")

            globs = ["AGENTS.md", "docs/**"]
            rc_ok, res_ok = ablation.verify_commits_logic(repo, {"A": sha_a, "B": sha_b, "C": sha_c}, globs)
            self.assertEqual(rc_ok, 0)
            self.assertEqual(res_ok["non_text_drift"], [])

            rc_bad, res_bad = ablation.verify_commits_logic(repo, {"A": sha_a, "D": sha_drift}, globs)
            self.assertEqual(rc_bad, 2)
            self.assertEqual(res_bad["non_text_drift"][0]["path"], "src/calc.py")

            # Strict worker blinding rejects out-dir containing eval/ablation words
            rc_leak, leak_res = ablation.prep_worktrees_logic(
                repo,
                base / "ablation-runs",
                {"A": sha_a, "B": sha_b, "C": sha_c},
                globs,
                replicates=1,
                strict_blinding=True,
            )
            self.assertEqual(rc_leak, 2)
            self.assertEqual(leak_res["status"], "blinding_leaks_detected")

            runs_dir = base / "ws-01"
            rc_prep, plan = ablation.prep_worktrees_logic(
                repo,
                runs_dir,
                {"A": sha_a, "B": sha_b, "C": sha_c},
                globs,
                replicates=2,
                seed=7,
                strict_blinding=True,
            )
            self.assertEqual(rc_prep, 0)
            self.assertEqual(len(plan["runs"]), 6)
            self.assertEqual(plan["worker_blinding"], "opaque_project_slugs")
            self.assertTrue((repo / "src/wip.txt").is_file())

            # Every worker worktree path uses an opaque project-shaped slug free of condition/replicate tags
            for run in plan["runs"]:
                wt_path = Path(run["worktree"])
                self.assertTrue(wt_path.name.startswith("calc-app-"))
                self.assertNotIn(run["run_id"], str(wt_path))
                rc_wt, _ = ablation.check_worker_blinding_logic(paths=[wt_path.name])
                self.assertEqual(rc_wt, 0)

            r0 = plan["runs"][0]
            wt0 = Path(r0["worktree"])
            _write(
                wt0 / "src/calc.py",
                f"# run {r0['run_id']} slug {r0['worktree_slug']} sha {r0['base_sha']}\ndef add(a, b):\n    return a + b\n",
            )
            _write(wt0 / "src/new_helper.py", "def sub(a, b):\n    return a - b\n")
            _write(Path(r0["probe_path"]), json.dumps({"ok": True, "worktree": str(wt0), "note": "secret-branch-name"}))

            judge_dir = base / "judge"
            with self.assertRaises(ValueError):
                ablation.blind_export_logic(plan, judge_dir, judge_dir / "keymap.json", seed=42)

            keymap_path = base / "sealed-keymap.json"
            rc_exp, exp_res = ablation.blind_export_logic(
                plan, judge_dir, keymap_path, seed=42, extra_redact=["secret-branch-name"]
            )
            self.assertEqual(rc_exp, 0)
            self.assertEqual(exp_res["leak_check"], "passed")
            self.assertEqual(exp_res["candidates"], 6)

            judge_manifest = json.loads((judge_dir / "judge-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(judge_manifest["scoring_mode"], "single_pass_comparative")

            keymap = json.loads(keymap_path.read_text(encoding="utf-8"))
            cand_for_r0 = next(e["candidate_id"] for e in keymap["entries"] if e["run_id"] == r0["run_id"])
            diff_text = (judge_dir / "candidates" / cand_for_r0 / "diff.patch").read_text(encoding="utf-8")
            probe_text = (judge_dir / "candidates" / cand_for_r0 / "probe.json").read_text(encoding="utf-8")
            self.assertIn("new_helper.py", diff_text)
            self.assertNotIn(r0["run_id"], diff_text)
            self.assertNotIn(r0["worktree_slug"], diff_text)
            self.assertNotIn(r0["base_sha"], diff_text)
            self.assertNotIn(str(wt0), probe_text)
            self.assertNotIn("secret-branch-name", probe_text)

            rc_dry, dry_res = ablation.cleanup_logic(manifest=plan, dry_run=True)
            self.assertEqual(rc_dry, 0)
            self.assertEqual(dry_res["status"], "dry_run")
            self.assertEqual(dry_res["removed_count"], 6)
            self.assertTrue(wt0.is_dir())

            rc_cl, cl_res = ablation.cleanup_logic(manifest=plan, dry_run=False)
            self.assertEqual(rc_cl, 0)
            self.assertEqual(cl_res["status"], "ok")
            self.assertEqual(cl_res["removed_count"], 6)
            self.assertEqual(cl_res["pruned_repo"], str(repo.resolve()))
            for run in plan["runs"]:
                self.assertFalse(Path(run["worktree"]).exists())
            self.assertFalse((runs_dir / "work").exists())
            self.assertTrue((runs_dir / "run-plan.json").is_file())
            self.assertTrue((runs_dir / "probes").is_dir())
            self.assertTrue((judge_dir / "judge-manifest.json").is_file())
            self.assertTrue(keymap_path.is_file())
            self.assertTrue((repo / "src/wip.txt").is_file())

    def test_cleanup_standalone_ablation_dir_and_safety_guards(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            abl = base / "ablation"
            _write(abl / "snapshots/A/target/huge.bin", "x" * 4096)
            _write(abl / "runs/task2_A_r1/repo/.cache/cargo-target/a.o", "y" * 4096)
            _write(abl / "runs/task2_A_r1/iso_home/.codex/tmp.bin", "z" * 1024)
            _write(abl / "runs/task2_A_r1/raw.diff", "diff --git a/x b/x\n")
            _write(abl / "runs/task2_A_r1/transcript.jsonl", "{}\n")
            _write(abl / "runs/task2_A_r1/meta.json", '{"status":"completed"}\n')
            _write(abl / "scorecard_task2.json", '{"ok":true}\n')

            rc_dry, dry_res = ablation.cleanup_logic(ablation_dir=abl, dry_run=True)
            self.assertEqual(rc_dry, 0)
            self.assertEqual(dry_res["removed_count"], 3)
            self.assertTrue((abl / "snapshots/A/target/huge.bin").is_file())

            rc_cl, cl_res = ablation.cleanup_logic(ablation_dir=abl, dry_run=False)
            self.assertEqual(rc_cl, 0)
            self.assertEqual(cl_res["removed_count"], 3)
            self.assertFalse((abl / "snapshots").exists())
            self.assertFalse((abl / "runs/task2_A_r1/repo").exists())
            self.assertFalse((abl / "runs/task2_A_r1/iso_home").exists())
            self.assertTrue((abl / "runs/task2_A_r1/raw.diff").is_file())
            self.assertTrue((abl / "runs/task2_A_r1/transcript.jsonl").is_file())
            self.assertTrue((abl / "runs/task2_A_r1/meta.json").is_file())
            self.assertTrue((abl / "scorecard_task2.json").is_file())

            outside = base / "outside"
            outside.mkdir()
            bad_manifest = {
                "repo": str(base / "main-repo"),
                "out_dir": str(abl / "runs"),
                "runs": [{"run_id": "bad", "worktree": str(outside)}],
            }
            with self.assertRaises(ValueError):
                ablation.cleanup_logic(manifest=bad_manifest, dry_run=True)

            external_secret = base / "external-keep"
            external_secret.mkdir()
            (abl / "snapshots").symlink_to(external_secret)
            with self.assertRaises(ValueError):
                ablation.cleanup_logic(ablation_dir=abl, dry_run=True)
            self.assertTrue(external_secret.is_dir())

    def test_transcript_audit_separates_opened_from_system_prompt_and_catches_leaks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            t_a = base / "A-r1.jsonl"
            t_b = base / "B-r1.jsonl"
            t_a.write_text(
                "\n".join([
                    json.dumps({"role": "system", "systemMessage": "See docs/never.md and AGENTS.md"}),
                    json.dumps({"type": "tool_call", "toolCall": {"name": "run_command", "args": {"CommandLine": "cat docs/{x,y}.md"}}}),
                ]) + "\n",
                encoding="utf-8",
            )
            t_b.write_text(
                "\n".join([
                    json.dumps({"type": "tool_call", "toolCall": {"name": "read_file", "args": {"Path": "/home/u/.agents/skills/workflow-craft/SKILL.md"}}}),
                    json.dumps({"type": "tool_call", "toolCall": {"name": "read_file", "args": {"Path": f"{base}/wt-A/AGENTS.md"}}}),
                ]) + "\n",
                encoding="utf-8",
            )
            runs = [
                {"run_id": "A-r1", "condition": "A", "worktree": str(base / "wt-A"), "transcript_path": str(t_a)},
                {"run_id": "B-r1", "condition": "B", "worktree": str(base / "wt-B"), "transcript_path": str(t_b)},
            ]
            audit = ablation.audit_transcripts_logic(runs, ["AGENTS.md", "docs/x.md", "docs/y.md", "docs/never.md"])
            self.assertEqual(audit["never_opened_anywhere"], ["docs/never.md"])
            self.assertEqual(audit["runs"][0]["opened_files"], ["docs/x.md", "docs/y.md"])
            self.assertEqual(audit["runs"][0]["global_skill_leaks"], [])
            self.assertEqual(audit["runs"][1]["global_skill_leaks"], ["/.agents/skills/"])
            self.assertEqual(audit["runs"][1]["cross_worktree_leaks"], ["A-r1"])
            self.assertEqual(audit["total_leaks"], 2)

    def test_score_enforces_completeness_criteria_rubric_cross_family_and_prune_threshold(self) -> None:
        keymap = {
            "entries": [
                {"candidate_id": f"cand-{i:02d}", "run_id": f"{c}-r{r}", "condition": c, "replicate": r}
                for i, (c, r) in enumerate(
                    [(c, r) for c in ("A", "B", "C") for r in (1, 2, 3)], start=1
                )
            ]
        }
        rc_inc, res_inc = ablation.score_logic(
            keymap, {"grades": [{"candidate_id": "cand-01", "score": 90}]}, min_replicates=3, prune_threshold=2.0
        )
        self.assertEqual(rc_inc, 2)
        self.assertEqual(res_inc["status"], "incomplete")

        # 3-6 behavioral criteria scores (score auto-summed or validated) + cross-family single-pass judge
        rows = [
            ("cand-01", {"correctness": 27, "edge_cases": 20, "arch": 18, "minimal": 18}, True),   # 83
            ("cand-02", {"correctness": 28, "edge_cases": 20, "arch": 18, "minimal": 18}, True),   # 84
            ("cand-03", {"correctness": 28, "edge_cases": 22, "arch": 18, "minimal": 18}, False),  # 86
            ("cand-04", {"correctness": 28, "edge_cases": 20, "arch": 18, "minimal": 18}, True),   # 84
            ("cand-05", {"correctness": 28, "edge_cases": 21, "arch": 18, "minimal": 18}, True),   # 85
            ("cand-06", {"correctness": 29, "edge_cases": 22, "arch": 18, "minimal": 18}, True),   # 87
            ("cand-07", {"correctness": 25, "edge_cases": 18, "arch": 18, "minimal": 18}, True),   # 79
            ("cand-08", {"correctness": 26, "edge_cases": 18, "arch": 18, "minimal": 18}, True),   # 80
            ("cand-09", {"correctness": 27, "edge_cases": 18, "arch": 18, "minimal": 18}, True),   # 81
        ]
        grades = {
            "worker_model": "gpt-5.4",
            "worker_model_family": "openai",
            "judge_model": "claude-opus-4-6",
            "judge_model_family": "anthropic",
            "scoring_mode": "single_pass_comparative",
            "grades": [
                {"candidate_id": cid, "criteria_scores": crit, "score": sum(crit.values()), "probe_passed": ok}
                for cid, crit, ok in rows
            ],
        }
        rc_ok, res = ablation.score_logic(
            keymap,
            grades,
            min_replicates=3,
            prune_threshold=2.0,
            order=["A", "B", "C"],
            require_criteria=True,
            require_cross_family=True,
        )
        self.assertEqual(rc_ok, 0)
        self.assertTrue(res["judge_audit"]["cross_family_judge"])
        self.assertTrue(res["judge_audit"]["single_pass_comparative"])
        self.assertEqual(res["judge_audit"]["warnings"], [])
        self.assertEqual(res["summary"]["B"]["criteria_medians"]["edge_cases"], 21.0)
        comps = {(c["larger"], c["smaller"]): c for c in res["comparisons"]}
        self.assertEqual(comps[("A", "B")]["verdict"], "PRUNE_A_FOR_B")
        self.assertEqual(comps[("B", "C")]["verdict"], "KEEP_B")
        self.assertTrue(comps[("A", "C")]["probe_regressed"])
        self.assertEqual(comps[("A", "C")]["verdict"], "PRUNE_A_FOR_C")

        # Same-family judge rejected when --require-cross-family is enabled
        same_family = dict(grades, judge_model_family="openai")
        rc_same, res_same = ablation.score_logic(
            keymap, same_family, min_replicates=3, prune_threshold=2.0, require_cross_family=True
        )
        self.assertEqual(rc_same, 2)
        self.assertEqual(res_same["status"], "invalid_judge")

        # Holistic score rejected when --require-criteria is enabled
        holistic = {
            "worker_model_family": "openai",
            "judge_model_family": "anthropic",
            "scoring_mode": "single_pass_comparative",
            "grades": [{"candidate_id": cid, "score": 80.0, "probe_passed": True} for cid, _, _ in rows],
        }
        rc_hol, res_hol = ablation.score_logic(
            keymap, holistic, min_replicates=3, prune_threshold=2.0, require_criteria=True
        )
        self.assertEqual(rc_hol, 2)
        self.assertEqual(res_hol["status"], "invalid_rubric")

        # Arithmetic mismatch between explicit score and criteria_scores sum rejected
        bad_sum = json.loads(json.dumps(grades))
        bad_sum["grades"][0]["score"] = 99.0
        with self.assertRaisesRegex(ValueError, "Score mismatch"):
            ablation.score_logic(keymap, bad_sum, min_replicates=3, prune_threshold=2.0)

        # Too few criteria (<3) rejected
        too_few = {
            "grades": [
                {"candidate_id": cid, "criteria_scores": {"a": 40, "b": 40}, "probe_passed": True}
                for cid, _, _ in rows
            ]
        }
        with self.assertRaisesRegex(ValueError, "must define 3-6"):
            ablation.score_logic(keymap, too_few, min_replicates=3, prune_threshold=2.0)

    def test_inventory_guardrails_probe_detects_surfaces_and_ignores_vendor(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _init_repo(repo)
            _write(repo / "AGENTS.md", "# Root\nUse strict checks.\n")
            _write(repo / "tsconfig.json", '{"compilerOptions": {"strict": true}}\n')
            _write(repo / "pyproject.toml", "[tool.ruff]\nline-length = 100\n[tool.pytest.ini_options]\n")
            _write(
                repo / "package.json",
                json.dumps({"scripts": {"typecheck": "tsc --noEmit", "knip": "knip"}}),
            )
            _write(repo / ".github/workflows/ci.yml", "name: CI\n")
            # Vendored configs must not count as the repo's own guardrails
            _write(repo / "upstreams/ext/.dependency-cruiser.js", "module.exports = {};\n")
            _run_git(repo, "add", ".")
            _run_git(repo, "commit", "-m", "init")

            data = inventory.collect_inventory(repo)
            self.assertEqual(data["schema_version"], 2)
            g = data["guardrails"]
            self.assertIn("typecheck", g["present_categories"])
            self.assertIn("lint_and_format", g["present_categories"])
            self.assertIn("dead_code", g["present_categories"])
            self.assertIn("testing_and_verification", g["present_categories"])
            self.assertIn("ci_gates", g["present_categories"])
            self.assertIn("architecture_boundaries", g["missing_categories"])
            self.assertEqual(g["categories"]["architecture_boundaries"]["count"], 0)

            md = inventory.render_markdown(data)
            self.assertIn("## Existing Deterministic Guardrails (L2/L3/L6)", md)
            self.assertIn("`architecture_boundaries`", md)

            # Adding a declarative guardrails.json populates architecture_boundaries and dead_code
            _write(
                repo / "contracts/guardrails.json",
                json.dumps({
                    "schema": "craft67.static-guardrails.v1",
                    "scopes": [{
                        "name": "demo",
                        "importBoundaries": [{"name": "r1"}],
                        "deadCode": {"unusedImports": True},
                        "complexity": {"defaultMaximum": 20},
                    }],
                }),
            )
            _run_git(repo, "add", "contracts/guardrails.json")
            _run_git(repo, "commit", "-m", "add guardrails contract")
            data2 = inventory.collect_inventory(repo)
            self.assertIn("architecture_boundaries", data2["guardrails"]["present_categories"])
            self.assertIn("dead_code", data2["guardrails"]["present_categories"])
            self.assertEqual(data2["guardrails"]["missing_categories"], [])

    def test_transcript_efficiency_and_score_hardening_queue(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            runs = []
            keymap_entries = []
            grades_list = []
            cid_idx = 1
            for cond in ("A", "C"):
                for rep in (1, 2, 3):
                    run_id = f"{cond}-r{rep}"
                    cid = f"cand-{cid_idx:02d}"
                    cid_idx += 1
                    tpath = base / f"{run_id}.jsonl"
                    lines = [
                        json.dumps({"role": "system", "systemMessage": "AGENTS.md"}),
                        json.dumps({
                            "role": "assistant",
                            "tool_calls": [{"name": "read_file", "args": {"Path": "AGENTS.md"}}],
                            "usage": {"input_tokens": 1000 if cond == "A" else 400, "output_tokens": 200},
                        }),
                        json.dumps({"role": "tool", "type": "tool_result", "output": "ok"}),
                    ]
                    if cond == "A":
                        lines.append(json.dumps({
                            "role": "assistant",
                            "tool_calls": [
                                {"name": "run_command", "args": {"CommandLine": "pytest"}},
                                {"name": "read_file", "args": {"Path": "src/a.py"}},
                            ],
                            "usage": {"input_tokens": 800, "output_tokens": 200},
                        }))
                    tpath.write_text("\n".join(lines) + "\n", encoding="utf-8")
                    runs.append({
                        "run_id": run_id,
                        "condition": cond,
                        "worktree": str(base / f"wt-{run_id}"),
                        "transcript_path": str(tpath),
                    })
                    keymap_entries.append({
                        "candidate_id": cid,
                        "run_id": run_id,
                        "condition": cond,
                        "replicate": rep,
                    })
                    defects = ["Cross-module import boundary violation in cli.py"] if rep <= 2 else []
                    if cond == "C" and rep == 1:
                        defects.append("Allows illegal state when status is None")
                    grades_list.append({
                        "candidate_id": cid,
                        "criteria_scores": {"c1": 28, "c2": 26, "c3": 26},
                        "score": 80,
                        "probe_passed": True,
                        "defects": defects,
                    })

            audit = ablation.audit_transcripts_logic(runs, ["AGENTS.md"])
            self.assertEqual(audit["schema_version"], 2)
            self.assertEqual(audit["by_condition"]["A"]["efficiency_medians"]["assistant_turns"], 2.0)
            self.assertEqual(audit["by_condition"]["A"]["efficiency_medians"]["tool_calls"], 3.0)
            self.assertEqual(audit["by_condition"]["A"]["efficiency_medians"]["total_tokens"], 2200.0)
            self.assertEqual(audit["by_condition"]["C"]["efficiency_medians"]["tool_calls"], 1.0)
            self.assertEqual(audit["by_condition"]["C"]["efficiency_medians"]["total_tokens"], 600.0)

            grades = {
                "worker_model_family": "openai",
                "judge_model_family": "anthropic",
                "scoring_mode": "single_pass_comparative",
                "grades": grades_list,
            }
            rc, scored = ablation.score_logic(
                {"entries": keymap_entries},
                grades,
                min_replicates=3,
                prune_threshold=2.0,
                order=["A", "C"],
                require_criteria=True,
                require_cross_family=True,
                transcript_audit=audit,
            )
            self.assertEqual(rc, 0)
            self.assertEqual(scored["summary"]["A"]["efficiency_medians"]["total_tokens"], 2200.0)
            self.assertEqual(scored["comparisons"][0]["tool_calls_delta"], 2.0)
            self.assertEqual(scored["comparisons"][0]["total_tokens_delta"], 1600.0)
            self.assertEqual(scored["recurring_defect_count"], 1)
            top = scored["hardening_queue"][0]
            self.assertTrue(top["recurring"])
            self.assertEqual(top["count"], 4)
            self.assertEqual(top["suggested_layer"], "L2_static_analysis")
            second = scored["hardening_queue"][1]
            self.assertEqual(second["suggested_layer"], "L1_codebase_shape")

        # Verify missing usage stays None (never fabricated as 0)
        with tempfile.TemporaryDirectory() as td:
            t_no_tok = Path(td) / "no-tok.jsonl"
            t_no_tok.write_text(json.dumps({"role": "assistant", "content": "done"}) + "\n", encoding="utf-8")
            parsed = ablation._parse_transcript_jsonl(t_no_tok)
            self.assertEqual(parsed["efficiency"]["assistant_turns"], 1)
            self.assertIsNone(parsed["efficiency"]["total_tokens"])

    def test_security_counterexamples_symlink_export_and_duplicate_keymap(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            sym_out = base / "sym-out"
            sym_out.symlink_to(base / "real-out")
            with self.assertRaisesRegex(ValueError, "symlink"):
                ablation.blind_export_logic({"runs": []}, sym_out, base / "keymap.json")

            sym_key = base / "sym-key.json"
            sym_key.symlink_to(base / "real-key.json")
            with self.assertRaisesRegex(ValueError, "symlink"):
                ablation.blind_export_logic({"runs": []}, base / "out-dir", sym_key)

            existing_file = base / "not-a-dir"
            existing_file.write_text("x", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "directory"):
                ablation.blind_export_logic({"runs": []}, existing_file, base / "keymap.json")

        dup_keymap = {
            "entries": [
                {"candidate_id": "cand-01", "run_id": "r1", "condition": "A", "replicate": 1},
                {"candidate_id": "cand-01", "run_id": "r2", "condition": "B", "replicate": 1},
            ]
        }
        with self.assertRaisesRegex(ValueError, "Duplicate candidate_id"):
            ablation.score_logic(dup_keymap, {"grades": []}, min_replicates=1, prune_threshold=1.0)

        scrubbed = ablation._scrub_text("index 1234567..89abcde 100644\n", [])
        self.assertIn("index <REDACTED>..<REDACTED>", scrubbed)
        self.assertNotIn("1234567", scrubbed)

        single_keymap = {
            "entries": [
                {"candidate_id": "cand-01", "run_id": "r1", "condition": "A", "replicate": 1},
            ]
        }
        dup_grades = {
            "grades": [
                {"candidate_id": "cand-01", "score": 4.0},
                {"candidate_id": "cand-01", "score": 5.0},
            ]
        }
        with self.assertRaisesRegex(ValueError, "Duplicate grade"):
            ablation.score_logic(single_keymap, dup_grades, min_replicates=1, prune_threshold=1.0)

        rc_under, under_payload = ablation.score_logic(
            single_keymap,
            {"grades": [{"candidate_id": "cand-01", "score": 4.0}]},
            min_replicates=3,
            prune_threshold=1.0,
        )
        self.assertEqual(rc_under, 2)
        self.assertEqual(under_payload["status"], "incomplete")
        self.assertIn("A", under_payload["under_replicated"])

    def test_codex_exec_item_completed_tool_call_telemetry(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            log = Path(td) / "codex.jsonl"
            events = [
                {"type": "thread.started", "thread_id": "t1"},
                {"type": "turn.started"},
                {"type": "item.started", "item": {"id": "i1", "type": "command_execution", "command": "ls"}},
                {"type": "item.completed", "item": {"id": "i1", "type": "command_execution", "command": "ls"}},
                {"type": "item.started", "item": {"id": "i2", "type": "file_change", "path": "a.py"}},
                {"type": "item.completed", "item": {"id": "i2", "type": "file_change", "path": "a.py"}},
                {"type": "item.completed", "item": {"id": "i3", "type": "agent_message", "text": "done"}},
                {"type": "turn.completed", "usage": {"input_tokens": 1000, "output_tokens": 200}},
            ]
            log.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")
            parsed = ablation._parse_transcript_jsonl(log)
            self.assertEqual(parsed["efficiency"]["assistant_turns"], 1)
            self.assertEqual(parsed["efficiency"]["tool_calls"], 2)
            self.assertEqual(parsed["efficiency"]["total_tokens"], 1200)


if __name__ == "__main__":
    unittest.main()
