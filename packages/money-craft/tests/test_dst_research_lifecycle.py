from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import json
import os
import random
import re
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = Path(__file__).resolve().parent
SCRIPT_DIR = ROOT / "skills" / "money-craft" / "scripts"
TEMPLATE_ROOT = ROOT / "skills" / "money-craft" / "templates"
for _entry in (TESTS_DIR, SCRIPT_DIR):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))

import research_run  # noqa: E402
import tracking_workflow as tracking  # noqa: E402
from test_research_run import FakeProviderRunner, example_plan, valid_reconciliation  # noqa: E402
from test_tracking_workflow import INITIAL_UPDATE, NEXT_UPDATE, thesis_text  # noqa: E402

HYPOTHESIS_STATES = ("SUPPORTED", "WEAKENED", "DAMAGED", "BROKEN", "UNVERIFIED")
RED_LINE_STATES = ("CLEAR", "WATCH", "TRIGGERED", "UNVERIFIED")


def _oracle_health(
    hypotheses: list[str],
    red_lines: list[str],
) -> tuple[str, int | None]:
    unverified = "UNVERIFIED" in hypotheses or "UNVERIFIED" in red_lines
    broken = sum(s == "BROKEN" for s in hypotheses)
    damaged = sum(s == "DAMAGED" for s in hypotheses)
    weakened = sum(s == "WEAKENED" for s in hypotheses)
    triggered = sum(s == "TRIGGERED" for s in red_lines)
    watch = "WATCH" in red_lines
    raw_score = max(1, min(10, 10 - broken * 3 - damaged * 2 - weakened - triggered * 5))
    if broken or triggered:
        status = "BROKEN"
    elif damaged:
        status = "DAMAGED"
    elif weakened:
        status = "WEAKENED"
    elif unverified:
        status = "UNVERIFIED"
    elif watch:
        status = "WATCH"
    else:
        status = "SUPPORTED"
    return status, (None if unverified else raw_score)


def _seed_report(schema: str, workflow: str, a: int, b: int) -> str:
    extra = ""
    red_line = "事实发生重大变化。"
    update = ""
    if schema == "money-craft.thesis.v1":
        extra = (
            "\n## 核心假设\n\n"
            "| ID | 假设 | 指标与阈值 | 验证来源 | 频率 | 状态 |\n"
            "|---|---|---|---|---|---|\n"
            "| H01 | 收入质量可持续 | 收入与现金流匹配 | [S01][S11] | 季度 | UNVERIFIED |\n"
        )
        red_line = (
            "| ID | 条件 | 严重度 | 当前状态 | 证据 |\n"
            "|---|---|---|---|---|\n"
            "| R01 | 现金流连续恶化 | fatal | UNVERIFIED | [S01][S11] |"
        )
        update = (
            "\n## 更新记录\n\n"
            "| 日期 | 假设变化 | 估值变化 | 结论变化 | 来源 |\n"
            "|---|---|---|---|---|\n"
            "| 2026-08-23 | 初始建立 | 初始建立 | 初始建立 | [S01][S11] |\n"
        )
    return (
        f"---\nschema: {schema}\nworkflow: {workflow}\nsecurity: 美的集团\n"
        "thscode: 000333.SZ\nas_of: 2026-08-23\n"
        "data_cutoff: 2026-08-23T12:17:00+00:00\nbase_currency: CNY\n"
        "provider_status: configured\n---\n# 美的集团\n## 结论\n证据边界明确。\n"
        "## 事实与证据\n- 公司身份已经核验 [S01]\n- 正式报告已经导入 [S11]\n"
        f"{extra}"
        "## 重大披露与期后事项\n已按条件路由核对重大披露与期后事项 [S11]\n"
        "## 重述口径与三表勾稽\n口径和三表勾稽结果记录在结构化回执中 [S11]\n"
        "## 估值与假设\n情景输入仍需持续复核。\n"
        f'<!-- money-craft-calc: {{"id":"C01","operation":"add","inputs":["{a}","{b}"],'
        f'"expected":"{a + b}"}} -->\n'
        "## 风险与反方证据\n结构化数据可能存在缺口。\n## 证伪条件\n"
        f"{red_line}\n{update}"
        "## 来源索引\n- [S01] `evidence/S01-search.normalized.json`\n"
        "- [S11] `evidence/S11-official.pdf`\n"
    )


def _seed_reconciliation(rng: random.Random) -> dict[str, Any]:
    doc = valid_reconciliation()
    liabilities = rng.randint(10, 500)
    equity = rng.randint(10, 500)
    assets = liabilities + equity
    cash = rng.randint(5, 250)
    doc["checks"][0]["inputs"] = {
        "assets": str(assets),
        "liabilities": str(liabilities),
        "equity": str(equity),
    }
    doc["checks"][1]["inputs"] = {
        "balance_sheet_cash": str(cash),
        "cash_flow_ending_cash": str(cash),
    }
    return doc


def _tamper_research_workspace(rng: random.Random, workspace: Path) -> str:
    kind = rng.choice([
        "evidence_bitflip",
        "capture_bitflip",
        "automatic_trading_true",
        "event_tail_append",
        "secret_in_report",
        "duplicate_key_reconciliation",
        "plan_drift",
    ])
    if kind == "evidence_bitflip":
        target = workspace / "evidence" / "S11-official.pdf"
        raw = target.read_bytes()
        target.write_bytes(bytes([raw[0] ^ 0xFF]) + raw[1:])
    elif kind == "capture_bitflip":
        target = workspace / "evidence" / "captures" / "S02" / "response.json"
        raw = target.read_bytes()
        target.write_bytes(raw + b" ")
    elif kind == "automatic_trading_true":
        target = workspace / "completion-receipt.json"
        receipt = json.loads(target.read_text(encoding="utf-8"))
        receipt["automatic_trading"] = True
        target.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif kind == "event_tail_append":
        target = workspace / "run-state.json"
        state = json.loads(target.read_text(encoding="utf-8"))
        state["events"].append({"at": "2026-08-23T23:59:59Z", "event": "spurious_after_finalized"})
        target.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif kind == "secret_in_report":
        target = workspace / "report.md"
        synthetic = "sk-" + "fuyao-" + "dstcanary123456"
        target.write_text(target.read_text(encoding="utf-8") + f"\n{synthetic}\n", encoding="utf-8")
    elif kind == "duplicate_key_reconciliation":
        target = workspace / "financial-reconciliation.json"
        target.write_text(
            '{"schema":"money-craft.financial-reconciliation.v1",'
            '"schema":"money-craft.financial-reconciliation.v1"}\n',
            encoding="utf-8",
        )
    else:
        target = workspace / "plan.json"
        plan = json.loads(target.read_text(encoding="utf-8"))
        plan["as_of"] = "2020-01-01"
        target.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return kind


def _tamper_tracking_root(rng: random.Random, root: Path, base: Path) -> str:
    kind = rng.choice([
        "thesis_bitflip",
        "predecessor_chain_tamper",
        "checksums_corrupt",
        "missing_first_revision",
        "bad_current_pointer",
    ])
    rev2 = root / "revisions" / "t0002"
    if kind == "thesis_bitflip":
        thesis = rev2 / "thesis.md"
        os.chmod(rev2, 0o755)
        os.chmod(thesis, 0o644)
        thesis.write_bytes(thesis.read_bytes() + b"\n")
        tracking.set_tree_read_only(rev2)
    elif kind == "predecessor_chain_tamper":
        for path in [rev2, *rev2.iterdir()]:
            os.chmod(path, 0o755 if path.is_dir() else 0o644)
        for name in ("thesis-diff.json", "update-plan.json"):
            path = rev2 / name
            data = json.loads(path.read_text(encoding="utf-8"))
            data["previous"]["sha256"] = "0" * 64
            path.write_bytes(tracking.json_bytes(data))
        manifest_path = rev2 / "TRACKING.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["files"] = {
            name: tracking.file_record(rev2 / name) for name in sorted(tracking.REVISION_FILES)
        }
        manifest_path.write_bytes(tracking.json_bytes(manifest))
        (rev2 / "SHA256SUMS").write_bytes(tracking.make_checksums(rev2))
        tracking.set_tree_read_only(rev2)
        current_path = root / "current.json"
        current = json.loads(current_path.read_text(encoding="utf-8"))
        current["tracking_manifest_sha256"] = tracking.sha256_file(rev2 / "TRACKING.json")
        current["checksums_sha256"] = tracking.sha256_file(rev2 / "SHA256SUMS")
        current_path.write_bytes(tracking.json_bytes(current))
    elif kind == "checksums_corrupt":
        checksums = rev2 / "SHA256SUMS"
        os.chmod(rev2, 0o755)
        os.chmod(checksums, 0o644)
        checksums.write_text("0" * 64 + "  thesis.md\n", encoding="utf-8")
        tracking.set_tree_read_only(rev2)
    elif kind == "missing_first_revision":
        rev1 = root / "revisions" / "t0001"
        os.chmod(rev1, 0o755)
        rev1.rename(base / "moved-t0001")
    else:
        current_path = root / "current.json"
        current = json.loads(current_path.read_text(encoding="utf-8"))
        current["tracking_revision"] = "t0099"
        current["path"] = "revisions/t0099"
        current_path.write_bytes(tracking.json_bytes(current))
    return kind


def _publish_tracking_chain(base: Path, rng: random.Random) -> Path:
    previous = base / "previous.md"
    previous.write_text(
        thesis_text(
            as_of="2026-08-23",
            cutoff="2026-08-23T12:00:00+08:00",
            hypothesis_state="UNVERIFIED",
            update_rows=[INITIAL_UPDATE],
        ),
        encoding="utf-8",
    )
    root = base / "tracking"
    init1 = tracking.initialize_tracking(
        root, as_of="2026-11-01", previous=previous, template_root=TEMPLATE_ROOT
    )
    ws1 = Path(init1["workspace"])
    hyp1 = rng.choice(HYPOTHESIS_STATES)
    rl1 = rng.choice(RED_LINE_STATES)
    text1 = thesis_text(
        as_of="2026-11-01",
        cutoff="2026-11-01T12:00:00+08:00",
        hypothesis_state=hyp1,
        update_rows=[INITIAL_UPDATE, NEXT_UPDATE],
    )
    text1 = text1.replace("| CLEAR |", f"| {rl1} |")
    (ws1 / "thesis.md").write_text(text1, encoding="utf-8")
    (ws1 / "card.md").write_text(
        re.sub(r"\{\{[^{}]+\}\}", "已复核", (ws1 / "card.md").read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    state1 = tracking.initial_state(
        tracking.research_workflow.load_thesis(ws1 / "thesis.md"),
        as_of="2026-11-01",
        source_research=None,
    )
    state1["next_mandatory_review"] = {
        "event": "quarterly disclosure",
        "required_workflow": "earnings-review",
        "due_date": "2026-12-15",
    }
    (ws1 / "state.json").write_bytes(tracking.json_bytes(state1))
    tracking.finalize_tracking(ws1)

    init2 = tracking.initialize_tracking(root, as_of="2026-12-01", template_root=TEMPLATE_ROOT)
    ws2 = Path(init2["workspace"])
    t2 = (ws2 / "thesis.md").read_text(encoding="utf-8")
    t2 = t2.replace("as_of: 2026-11-01", "as_of: 2026-12-01").replace(
        "2026-11-01T12:00:00+08:00", "2026-12-01T12:00:00+08:00"
    )
    t2 = t2.replace(
        "## 来源索引",
        "| 2026-12-01 | H01 复核 | 维持 | 继续跟踪 | [S02] |\n## 来源索引",
    )
    (ws2 / "thesis.md").write_text(t2, encoding="utf-8")
    state2 = tracking.initial_state(
        tracking.research_workflow.load_thesis(ws2 / "thesis.md"),
        as_of="2026-12-01",
        source_research=None,
    )
    state2["next_mandatory_review"] = {
        "event": "annual disclosure",
        "required_workflow": "earnings-review",
        "due_date": "2027-04-30",
    }
    (ws2 / "state.json").write_bytes(tracking.json_bytes(state2))
    (ws2 / "card.md").write_text(
        re.sub(r"\{\{[^{}]+\}\}", "已复核", (ws2 / "card.md").read_text(encoding="utf-8")),
        encoding="utf-8",
    )
    tracking.finalize_tracking(ws2)
    return root


class MoneyCraftDSTTests(unittest.TestCase):
    def test_l4_dst_100_seed_health_contract_oracle(self) -> None:
        for seed in range(1, 101):
            rng = random.Random(seed * 7919)
            for step in range(15):
                h_states = [rng.choice(HYPOTHESIS_STATES) for _ in range(rng.randint(1, 5))]
                r_states = [rng.choice(RED_LINE_STATES) for _ in range(rng.randint(1, 4))]
                thesis = {
                    "hypotheses": [
                        {"ID": f"H{idx + 1:02d}", "状态": st} for idx, st in enumerate(h_states)
                    ],
                    "red_lines": [
                        {"ID": f"R{idx + 1:02d}", "当前状态": st}
                        for idx, st in enumerate(r_states)
                    ],
                }
                expected_status, expected_score = _oracle_health(h_states, r_states)
                actual = tracking.health_contract(thesis)
                self.assertEqual(
                    (actual["status"], actual["score"]),
                    (expected_status, expected_score),
                    f"seed={seed} step={step} h={h_states} r={r_states}",
                )
                if "UNVERIFIED" in h_states or "UNVERIFIED" in r_states:
                    self.assertIsNone(actual["score"])
                    self.assertNotEqual(actual["status"], "SUPPORTED")

    def test_l4_dst_seeded_tracking_revision_chain_and_tamper_detection(self) -> None:
        def run_seed(seed: int) -> None:
            rng = random.Random(seed * 104729)
            with tempfile.TemporaryDirectory() as raw:
                base = Path(raw)
                root = _publish_tracking_chain(base, rng)
                self.assertTrue(tracking.verify_tracking(root)["valid"], f"seed={seed} clean")
                status = tracking.tracking_status(root, today=dt.date(2026, 12, 15))
                self.assertTrue(status["valid"], f"seed={seed} clean status")

                tamper_kind = _tamper_tracking_root(rng, root, base)
                tampered = tracking.verify_tracking(root)
                self.assertFalse(
                    tampered["valid"],
                    f"seed={seed}: tamper {tamper_kind} must fail verify_tracking",
                )
                tampered_status = tracking.tracking_status(root, today=dt.date(2026, 12, 15))
                self.assertEqual(
                    tampered_status["assessment"]["integrity"],
                    "INVALID",
                    f"seed={seed}: tamper {tamper_kind} must mark integrity INVALID",
                )

        with ThreadPoolExecutor(max_workers=8) as pool:
            for _ in pool.map(run_seed, range(1, 21)):
                pass

    def test_l4_dst_seeded_research_run_finalization_and_tamper_detection(self) -> None:
        def run_seed(seed: int) -> None:
            rng = random.Random(seed * 31337)
            with tempfile.TemporaryDirectory() as raw:
                base = Path(raw)
                workspace = base / "run"
                init = research_run.initialize_workspace(
                    workspace,
                    example_plan(provider_mode="auto"),
                    template_root=TEMPLATE_ROOT,
                )
                self.assertTrue(init["valid"])
                runner = FakeProviderRunner()
                research_run.collect_workspace(
                    workspace, runtime=Path("fixture-runtime.py"), runner=runner
                )
                official_dir = base / "official"
                official_dir.mkdir()
                for sid, content in (
                    ("S11", f"%PDF-1.7\nq1-{seed}".encode()),
                    ("S12", f"%PDF-1.7\nannual-{seed}".encode()),
                    ("S13", f"<!doctype html><html>{seed}</html>".encode()),
                ):
                    src = official_dir / sid
                    src.write_bytes(content)
                    res = research_run.import_official_source(
                        workspace,
                        source_id=sid,
                        source_file=src,
                        url=f"https://example.invalid/{sid}",
                        retrieved_on="2026-08-23",
                    )
                    self.assertTrue(res["valid"])

                a, b = rng.randint(1, 200), rng.randint(1, 200)
                (workspace / "report.md").write_text(
                    _seed_report("money-craft.report.v1", "research", a, b), encoding="utf-8"
                )
                (workspace / "thesis.md").write_text(
                    _seed_report("money-craft.thesis.v1", "thesis", a, b), encoding="utf-8"
                )
                (workspace / "financial-reconciliation.json").write_text(
                    json.dumps(_seed_reconciliation(rng), ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )

                finalized = research_run.finalize_workspace(workspace)
                self.assertTrue(finalized["valid"], f"seed={seed}: clean finalize failed")
                status = research_run.research_status(workspace)
                self.assertTrue(status["complete"], f"seed={seed}: clean status incomplete")

                tamper_kind = _tamper_research_workspace(rng, workspace)
                try:
                    tampered_status = research_run.research_status(workspace)
                except research_run.ResearchRunError:
                    return
                self.assertFalse(
                    tampered_status["complete"] and tampered_status["valid"],
                    f"seed={seed}: tamper {tamper_kind} escaped detection",
                )

        with ThreadPoolExecutor(max_workers=8) as pool:
            for _ in pool.map(run_seed, range(1, 21)):
                pass


if __name__ == "__main__":
    unittest.main()
