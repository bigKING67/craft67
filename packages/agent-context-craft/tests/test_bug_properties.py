"""Seeded property & counterexample regression tests for agent-context-craft (P1-9)."""

from __future__ import annotations

import json
import os
import random
import statistics
import string
import subprocess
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


def _rand_token(rng: random.Random, length: int = 8) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return "".join(rng.choice(alphabet) for _ in range(length))


def _git(repo: Path, *args: str) -> str:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


class AgentContextCraftBugPropertyTests(unittest.TestCase):
    def test_property_parse_transcript_jsonl_multi_format_oracle_and_permutation_invariance(
        self,
    ) -> None:
        """P1-9: Codex/OpenAI/Anthropic telemetry oracle, system isolation, missing usage, permutation invariance."""
        rng = random.Random(2026120901)
        codex_tool_types = sorted(ablation.CODEX_TOOL_ITEM_TYPES)
        codex_non_tool_types = ("agent_message", "reasoning", "plan_update")

        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            for seed in range(60):
                include_usage = rng.choice([True, False])
                expected_turns = 0
                expected_calls = 0
                expected_in = 0
                expected_out = 0
                expected_total = 0
                saw_in = False
                saw_out = False
                saw_total = False
                system_canaries: list[str] = []
                tool_canaries: list[str] = []
                lines: list[str] = []

                event_count = rng.randint(4, 18)
                for step in range(event_count):
                    kind = rng.choice(
                        [
                            "system_role",
                            "system_type",
                            "openai_tool_calls",
                            "codex_tool_done",
                            "codex_tool_started",
                            "codex_non_tool_done",
                            "anthropic_tool_use",
                            "tool_result",
                            "malformed",
                            "non_dict",
                        ]
                    )
                    if kind == "system_role":
                        canary = f"SYS_ROLE_{seed}_{step}_{_rand_token(rng, 6)}"
                        system_canaries.append(canary)
                        lines.append(
                            json.dumps(
                                {
                                    "role": "system",
                                    "systemMessage": canary,
                                    "tool_calls": [{"name": "never_count", "args": {"Path": canary}}],
                                }
                            )
                        )
                    elif kind == "system_type":
                        canary = f"SYS_TYPE_{seed}_{step}_{_rand_token(rng, 6)}"
                        system_canaries.append(canary)
                        lines.append(
                            json.dumps(
                                {
                                    "type": rng.choice(["system", "system_message", "session_meta"]),
                                    "instructions": canary,
                                    "command": canary,
                                }
                            )
                        )
                    elif kind == "openai_tool_calls":
                        n_calls = rng.randint(1, 4)
                        expected_turns += 1
                        expected_calls += n_calls
                        sys_canary = f"SYS_NESTED_{seed}_{step}_{_rand_token(rng, 5)}"
                        system_canaries.append(sys_canary)
                        tcalls = []
                        for c_idx in range(n_calls):
                            tc = f"docs/f_{seed}_{step}_{c_idx}.md"
                            tool_canaries.append(tc)
                            tcalls.append(
                                {
                                    "name": "read_file",
                                    "args": {"Path": tc},
                                    "system_prompt": sys_canary,
                                }
                            )
                        ev: dict[str, object] = {"role": "assistant", "tool_calls": tcalls}
                        if include_usage and rng.random() < 0.7:
                            in_t = rng.randint(10, 500)
                            out_t = rng.randint(5, 200)
                            expected_in += in_t
                            expected_out += out_t
                            expected_total += in_t + out_t
                            saw_in = saw_out = saw_total = True
                            ev["usage"] = {"prompt_tokens": in_t, "completion_tokens": out_t}
                        lines.append(json.dumps(ev))
                    elif kind == "codex_tool_done":
                        expected_calls += 1
                        tc = f"src/codex_{seed}_{step}.py"
                        tool_canaries.append(tc)
                        ev = {
                            "type": "item.completed",
                            "item": {
                                "id": f"item-{step}",
                                "type": rng.choice(codex_tool_types),
                                "command": f"cat {tc}",
                            },
                        }
                        lines.append(json.dumps(ev))
                    elif kind == "codex_tool_started":
                        tc = f"src/start_{seed}_{step}.py"
                        tool_canaries.append(tc)
                        lines.append(
                            json.dumps(
                                {
                                    "type": "item.started",
                                    "item": {
                                        "id": f"item-{step}",
                                        "type": rng.choice(codex_tool_types),
                                        "path": tc,
                                    },
                                }
                            )
                        )
                    elif kind == "codex_non_tool_done":
                        lines.append(
                            json.dumps(
                                {
                                    "type": "item.completed",
                                    "item": {"type": rng.choice(codex_non_tool_types), "text": "ok"},
                                }
                            )
                        )
                    elif kind == "anthropic_tool_use":
                        expected_turns += 1
                        expected_calls += 1
                        tc = f"docs/anth_{seed}_{step}.md"
                        tool_canaries.append(tc)
                        ev = {
                            "role": "assistant",
                            "type": "tool_use",
                            "tool_use": {"name": "read", "input": {"file_path": tc}},
                        }
                        if include_usage and rng.random() < 0.7:
                            in_t = rng.randint(10, 400)
                            out_t = rng.randint(5, 150)
                            tot_t = in_t + out_t + rng.randint(0, 20)
                            expected_in += in_t
                            expected_out += out_t
                            expected_total += tot_t
                            saw_in = saw_out = saw_total = True
                            ev["message"] = {
                                "usage": {
                                    "input_tokens": in_t,
                                    "output_tokens": out_t,
                                    "total_tokens": tot_t,
                                }
                            }
                        lines.append(json.dumps(ev))
                    elif kind == "tool_result":
                        lines.append(
                            json.dumps(
                                {
                                    "role": "tool",
                                    "type": "tool_result",
                                    "output": "done",
                                }
                            )
                        )
                    elif kind == "malformed":
                        lines.append("{not-valid-json")
                    else:
                        lines.append(json.dumps([1, 2, 3]))

                t_orig = base / f"orig-{seed}.jsonl"
                t_orig.write_text("\n".join(lines) + "\n", encoding="utf-8")
                parsed_orig = ablation._parse_transcript_jsonl(t_orig)

                eff = parsed_orig["efficiency"]
                self.assertEqual(eff["assistant_turns"], expected_turns, f"seed={seed}")
                self.assertEqual(eff["tool_calls"], expected_calls, f"seed={seed}")
                self.assertEqual(eff["input_tokens"], expected_in if saw_in else None, f"seed={seed}")
                self.assertEqual(eff["output_tokens"], expected_out if saw_out else None, f"seed={seed}")
                self.assertEqual(eff["total_tokens"], expected_total if saw_total else None, f"seed={seed}")

                joined_strings = "\n".join(parsed_orig["strings"])
                for sc in system_canaries:
                    self.assertNotIn(sc, joined_strings)
                for tc in tool_canaries:
                    self.assertIn(tc, joined_strings)

                # Line-permutation invariance
                shuffled = list(lines)
                rng.shuffle(shuffled)
                t_shuf = base / f"shuf-{seed}.jsonl"
                t_shuf.write_text("\n".join(shuffled) + "\n", encoding="utf-8")
                parsed_shuf = ablation._parse_transcript_jsonl(t_shuf)
                self.assertEqual(parsed_shuf["lines_parsed"], parsed_orig["lines_parsed"])
                self.assertEqual(parsed_shuf["efficiency"], parsed_orig["efficiency"])
                self.assertEqual(sorted(parsed_shuf["strings"]), sorted(parsed_orig["strings"]))

    def test_property_cleanup_blocks_subdirs_inside_repo_and_allows_external_out_dir(self) -> None:
        rng = random.Random(2026120902)
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            repo = base / "repo"
            repo.mkdir()
            for idx in range(25):
                sub_name = f"pkg_{idx}_{_rand_token(rng, 4)}"
                inner_out = repo / f"out_{idx}"
                inner_wt = inner_out / sub_name
                inner_wt.mkdir(parents=True)
                sentinel = inner_wt / "keep.py"
                sentinel.write_text("keep = True\n", encoding="utf-8")

                with self.assertRaisesRegex(ValueError, "overlapping repo"):
                    ablation._assert_safe_child(inner_wt, inner_out, protected_repo=repo)

                bad_manifest = {
                    "repo": str(repo),
                    "out_dir": str(inner_out),
                    "runs": [{"run_id": "A-r1", "worktree": str(inner_wt)}],
                }
                with self.assertRaisesRegex(ValueError, "overlaps repo"):
                    ablation.cleanup_logic(manifest=bad_manifest, dry_run=False)
                self.assertTrue(sentinel.is_file())

                # Dedicated external out_dir outside repo is allowed.
                ext_out = base / f"ext_out_{idx}"
                ext_wt = ext_out / "work" / sub_name
                ext_wt.mkdir(parents=True)
                self.assertEqual(
                    ablation._assert_safe_child(ext_wt, ext_out, protected_repo=repo),
                    ext_wt.resolve(),
                )

    def test_property_score_rejects_duplicate_omitted_unknown_order_and_nonfinite_threshold(
        self,
    ) -> None:
        keymap = {
            "entries": [
                {"candidate_id": f"cand-{i:02d}", "run_id": f"{c}-r{r}", "condition": c, "replicate": r}
                for i, (c, r) in enumerate(
                    [(c, r) for c in ("A", "B", "C") for r in (1, 2)], start=1
                )
            ]
        }
        grades = {
            "grades": [
                {"candidate_id": f"cand-{i:02d}", "score": 80 + i, "probe_passed": True}
                for i in range(1, 7)
            ]
        }
        for bad_order in (
            ["A", "A"],
            ["A", "A", "B"],
            ["A", "B"],
            ["A"],
            [],
            ["A", "B", "C", "D"],
            ["A", "B", "Z"],
        ):
            with self.subTest(order=bad_order), self.assertRaises(ValueError):
                ablation.score_logic(
                    keymap, grades, min_replicates=2, prune_threshold=2.0, order=bad_order
                )

        for bad_threshold in (float("nan"), float("inf"), float("-inf"), True, False):
            with self.subTest(threshold=bad_threshold), self.assertRaises(ValueError):
                ablation.score_logic(
                    keymap,
                    grades,
                    min_replicates=2,
                    prune_threshold=bad_threshold,  # type: ignore[arg-type]
                    order=["A", "B", "C"],
                )

        rc, ok_res = ablation.score_logic(
            keymap, grades, min_replicates=2, prune_threshold=2.0, order=["A", "B", "C"]
        )
        self.assertEqual(rc, 0)
        self.assertEqual(ok_res["status"], "ok")

    def test_property_summarize_efficiency_rejects_bool_as_int(self) -> None:
        rng = random.Random(2026120903)
        for _ in range(40):
            real_turns = [rng.randint(1, 20) for _ in range(rng.randint(1, 5))]
            real_calls = [rng.randint(0, 40) for _ in range(rng.randint(1, 5))]
            real_tokens = [rng.randint(100, 9000) for _ in range(rng.randint(1, 5))]
            rows = [
                {"assistant_turns": True, "tool_calls": False, "total_tokens": True},
                {"assistant_turns": False, "tool_calls": True, "total_tokens": False},
            ]
            for idx in range(max(len(real_turns), len(real_calls), len(real_tokens))):
                rows.append(
                    {
                        "assistant_turns": real_turns[idx] if idx < len(real_turns) else None,
                        "tool_calls": real_calls[idx] if idx < len(real_calls) else None,
                        "total_tokens": real_tokens[idx] if idx < len(real_tokens) else None,
                    }
                )
            summary = ablation._summarize_efficiency(rows)
            self.assertEqual(summary["assistant_turns"], round(float(statistics.median(real_turns)), 3))
            self.assertEqual(summary["tool_calls"], round(float(statistics.median(real_calls)), 3))
            self.assertEqual(summary["total_tokens"], round(float(statistics.median(real_tokens)), 3))

        only_bools = ablation._summarize_efficiency(
            [{"assistant_turns": True, "tool_calls": False, "total_tokens": True}]
        )
        self.assertEqual(
            only_bools,
            {"assistant_turns": None, "tool_calls": None, "total_tokens": None},
        )

    def test_short_extra_redact_tokens_are_honored_and_empty_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td).resolve()
            repo = base / "demo"
            repo.mkdir()
            _git(repo, "init", "-b", "main")
            _git(repo, "config", "user.name", "Test")
            _git(repo, "config", "user.email", "test@example.invalid")
            (repo / "AGENTS.md").write_text("Rule A.\n", encoding="utf-8")
            (repo / "app.py").write_text("x = 1\n", encoding="utf-8")
            _git(repo, "add", ".")
            _git(repo, "commit", "-m", "A")
            sha_a = _git(repo, "rev-parse", "HEAD")

            _git(repo, "checkout", "-b", "cond-b", sha_a)
            (repo / "AGENTS.md").write_text("Rule B.\n", encoding="utf-8")
            _git(repo, "add", "AGENTS.md")
            _git(repo, "commit", "-m", "B")
            sha_b = _git(repo, "rev-parse", "HEAD")
            _git(repo, "checkout", "main")

            rc_prep, plan = ablation.prep_worktrees_logic(
                repo, base / "ws-short", {"A": sha_a, "B": sha_b}, ["AGENTS.md"], replicates=1, seed=1
            )
            self.assertEqual(rc_prep, 0)
            wt = Path(plan["runs"][0]["worktree"])
            (wt / "app.py").write_text("x = 'foo'\ny = 'k9'\n", encoding="utf-8")

            judge_dir = base / "judge-short"
            keymap_path = base / "keymap-short.json"
            rc_exp, exp = ablation.blind_export_logic(
                plan, judge_dir, keymap_path, seed=9, extra_redact=["foo", "k9", ""]
            )
            self.assertEqual(rc_exp, 0, exp)
            self.assertEqual(exp["leak_check"], "passed")
            all_patches = "\n".join(
                p.read_text(encoding="utf-8") for p in (judge_dir / "candidates").rglob("diff.patch")
            )
            self.assertNotIn("foo", all_patches)
            self.assertNotIn("k9", all_patches)
            self.assertIn("<REDACTED>", all_patches)
            ablation.cleanup_logic(manifest=plan, dry_run=False)

    def test_property_inventory_git_status_z_handles_worktree_renames_and_copies(self) -> None:
        rng = random.Random(2026120904)
        for idx in range(40):
            code = rng.choice(["R ", " R", "RM", "C ", " C", "CM"])
            new_path = f"docs/new_{idx}_{_rand_token(rng, 4)}.md"
            old_path = f"docs/old_{idx}_{_rand_token(rng, 4)}.md"
            other_dirty = f"src/mod_{idx}.py"
            untracked = f"docs/untracked_{idx}.md"
            raw = f"{code} {new_path}\0{old_path}\0 M {other_dirty}\0?? {untracked}\0"
            dirty, untracked_agent = inventory._parse_git_status_z(raw)
            self.assertEqual(dirty, [new_path, other_dirty], f"code={code!r}")
            self.assertEqual(untracked_agent, [untracked], f"code={code!r}")
            self.assertNotIn(old_path, dirty)
            self.assertNotIn(old_path, untracked_agent)


if __name__ == "__main__":
    unittest.main()
