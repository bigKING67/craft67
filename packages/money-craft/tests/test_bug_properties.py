from __future__ import annotations

import copy
import datetime as dt
import io
import random
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from decimal import Decimal, localcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = Path(__file__).resolve().parent
SCRIPT_DIR = ROOT / "skills" / "money-craft" / "scripts"
for _entry in (TESTS_DIR, SCRIPT_DIR):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))

import financial_rigor  # noqa: E402
import fuyao_client  # noqa: E402
import report_audit  # noqa: E402
import research_run  # noqa: E402
import tracking_workflow as tracking  # noqa: E402
from test_research_run import example_plan  # noqa: E402
from test_tracking_workflow import INITIAL_UPDATE, thesis_text  # noqa: E402

SEED_COUNT = 50


def _build_report(
    *,
    heading_ws: str,
    definitions: list[tuple[str, str]],
    cited_before: list[str],
    cited_after: list[str],
    extra_after_heading: str | None = None,
) -> str:
    h = lambda title: f"##{heading_ws}{title}"
    before_bullets = "\n".join(
        f"- 指标 {idx} 为 {100 + idx} 亿元 [{sid}]"
        for idx, sid in enumerate(cited_before, start=1)
    )
    if not before_bullets:
        before_bullets = "- 公司经营事实已核验 [S01]"
    source_lines = "\n".join(f"- [{sid}] {target}" for sid, target in definitions)
    after_block = ""
    if extra_after_heading is not None:
        after_citations = " ".join(f"[{sid}]" for sid in cited_after)
        after_block = f"\n{h(extra_after_heading)}\n补充核验说明 {after_citations}\n"
    return (
        "---\n"
        "schema: money-craft.report.v1\n"
        "workflow: research\n"
        "security: 示例公司\n"
        "security_id: CN-SH:600519\n"
        "as_of: 2026-08-23\n"
        "data_cutoff: 2026-08-23T12:00:00Z\n"
        "base_currency: CNY\n"
        "provider_status: configured\n"
        "---\n"
        f"# 示例公司\n"
        f"{h('结论')}\n结论稳定。\n"
        f"{h('事实与证据')}\n{before_bullets}\n"
        f"{h('估值与假设')}\n估值口径一致。\n"
        f"{h('风险与反方证据')}\n持续关注需求波动。\n"
        f"{h('证伪条件')}\n现金流连续转负。\n"
        f"{h('来源索引')}\n{source_lines}\n"
        f"{after_block}"
    )


class MoneyCraftBugPropertyTests(unittest.TestCase):
    def test_financial_rigor_localcontext_precision_invariance(self) -> None:
        rng = random.Random(0x4D4301)
        precisions = (2, 4, 6, 12, 28, 50)
        for _ in range(SEED_COUNT):
            a = f"{rng.randint(100, 99999)}.{rng.randint(1000, 9999)}"
            b = f"{rng.randint(100, 99999)}.{rng.randint(1000, 9999)}"
            c = f"{rng.randint(1, 99)}.{rng.randint(10, 99)}"
            cases = (
                ("add", [a, b, c]),
                ("subtract", [a, b]),
                ("multiply", [a, b]),
                ("divide", [a, b]),
                ("cagr", [c, a, str(rng.randint(1, 10))]),
                ("weighted_average", [a, "1", b, "3", c, "2"]),
            )
            for op, inputs in cases:
                baseline = financial_rigor.calculate(op, inputs)
                for prec in precisions:
                    with localcontext() as ctx:
                        ctx.prec = prec
                        self.assertEqual(financial_rigor.calculate(op, inputs), baseline)

    def test_financial_rigor_add_and_multiply_permutation_invariance(self) -> None:
        rng = random.Random(0x4D4302)
        for _ in range(SEED_COUNT):
            count = rng.randint(2, 6)
            values = [f"{rng.randint(-5000, 5000)}.{rng.randint(0, 999):03d}" for _ in range(count)]
            shuffled = list(values)
            rng.shuffle(shuffled)
            self.assertEqual(
                financial_rigor.calculate("add", values),
                financial_rigor.calculate("add", shuffled),
            )
            self.assertEqual(
                financial_rigor.calculate("multiply", values),
                financial_rigor.calculate("multiply", shuffled),
            )

    def test_financial_rigor_weighted_average_properties_and_negative_weight_rejection(self) -> None:
        rng = random.Random(0x4D4303)
        for _ in range(SEED_COUNT):
            count = rng.randint(2, 5)
            xs = [Decimal(f"{rng.randint(-500, 500)}.{rng.randint(0, 99):02d}") for _ in range(count)]
            ws = [Decimal(f"{rng.randint(1, 200)}.{rng.randint(0, 99):02d}") for _ in range(count)]
            scale = Decimal(rng.choice(["2", "5", "10", "0.25", "100"]))
            pairs = [item for pair in zip(xs, ws) for item in pair]
            scaled_pairs = [item for pair in zip(xs, [w * scale for w in ws]) for item in pair]

            avg = financial_rigor.calculate("weighted_average", pairs)
            scaled_avg = financial_rigor.calculate("weighted_average", scaled_pairs)
            self.assertLessEqual(abs(avg - scaled_avg), Decimal("1e-28"))
            self.assertGreaterEqual(avg, min(xs) - Decimal("1e-28"))
            self.assertLessEqual(avg, max(xs) + Decimal("1e-28"))

            neg_idx = rng.randrange(count)
            bad_ws = list(ws)
            bad_ws[neg_idx] = -abs(bad_ws[neg_idx])
            bad_pairs = [item for pair in zip(xs, bad_ws) for item in pair]
            with self.assertRaisesRegex(financial_rigor.CalculationError, "non-negative"):
                financial_rigor.calculate("weighted_average", bad_pairs)

        with self.assertRaisesRegex(financial_rigor.CalculationError, "non-negative"):
            financial_rigor.calculate("weighted_average", ["10", "-1", "20", "3"])

    def test_financial_rigor_malformed_or_unterminated_markers_always_fail(self) -> None:
        rng = random.Random(0x4D4304)
        malformed_samples = (
            '<!-- money-craft-calc: {"id":"C01","operation":"add","inputs":["1","2"],"expected":"3"}',
            '<!-- money-craft-calc: {not json} -->',
            '<!-- money-craft-calc: [] -->',
            '<!-- money-craft-calc: {"id":"C01","operation":"add","inputs":["1","2"],"expected":NaN} -->',
            '<!-- money-craft-calc: {"id":"C01","id":"C01","operation":"add","inputs":["1","2"],"expected":"3"} -->',
            '<!-- money-craft-calc: <!-- money-craft-calc: {"id":"C01","operation":"add","inputs":["1","2"],"expected":"3"} -->',
        )
        for sample in malformed_samples:
            prefix = "报告正文\n" * rng.randint(0, 3)
            suffix = "\n结尾" * rng.randint(0, 2)
            result = financial_rigor.audit_text(prefix + sample + suffix)
            self.assertFalse(result["valid"], sample)
            self.assertTrue(result["errors"], sample)

    def test_report_audit_heading_whitespace_and_post_index_citations(self) -> None:
        rng = random.Random(0x4D4305)
        spaces = (" ", "\t", "   ", " \t ")
        for seed in range(SEED_COUNT):
            ws = rng.choice(spaces)
            defs = [
                ("S01", "https://example.invalid/a"),
                ("S02", "`evidence/S02-snapshot.normalized.json`"),
                ("S03", "https://example.invalid/c"),
            ]
            # Valid citation in a section placed AFTER ## 来源索引 must resolve.
            valid_doc = _build_report(
                heading_ws=ws,
                definitions=defs,
                cited_before=["S01", "S02"],
                cited_after=["S03"],
                extra_after_heading="附录说明",
            )
            valid_res = report_audit.audit_text(valid_doc)
            self.assertTrue(valid_res["valid"], f"seed={seed}: {valid_res['errors']}")
            self.assertEqual(valid_res["citation_count"], 3)

            # Unresolved citation in a section placed AFTER ## 来源索引 must fail.
            bad_after = _build_report(
                heading_ws=ws,
                definitions=defs[:2],
                cited_before=["S01", "S02"],
                cited_after=["S99"],
                extra_after_heading="附录说明",
            )
            bad_res = report_audit.audit_text(bad_after)
            self.assertFalse(bad_res["valid"], f"seed={seed}: unresolved post-index citation passed")
            self.assertTrue(any("S99" in err for err in bad_res["errors"]))

            # Empty target in source index must always fail.
            empty_target_doc = _build_report(
                heading_ws=ws,
                definitions=[("S01", "https://example.invalid/a"), ("S02", "   ")],
                cited_before=["S01", "S02"],
                cited_after=[],
            )
            empty_res = report_audit.audit_text(empty_target_doc)
            self.assertFalse(empty_res["valid"])
            self.assertTrue(any("source target is missing" in err for err in empty_res["errors"]))

    def test_report_audit_strict_valid_iso_date(self) -> None:
        rng = random.Random(0x4D4306)
        start = dt.date(2000, 1, 1)
        for _ in range(SEED_COUNT):
            day = start + dt.timedelta(days=rng.randint(0, 10000))
            iso = day.isoformat()
            self.assertTrue(report_audit.valid_iso_date(iso))
            self.assertFalse(report_audit.valid_iso_date(iso.replace("-", "")))
        for bad in (
            "",
            "2026-2-3",
            "2026-02-30",
            "2026-13-01",
            "20260823",
            "2026-08-23T00:00:00Z",
            "2026-W34-1",
            " 2026-08-23",
            "2026-08-23 ",
        ):
            self.assertFalse(report_audit.valid_iso_date(bad), bad)

    def test_fuyao_client_rejects_control_non_ascii_keys_and_unsafe_redirects(self) -> None:
        rng = random.Random(0x4D4307)
        for codepoint in (0, 7, 10, 13, 31, 127, 128, 159, 256, 0x4E2D, 0xFF10):
            key = f"tok-{chr(codepoint)}-end"
            with self.assertRaises(fuyao_client.MoneyCraftError):
                fuyao_client.validate_fuyao_key(key)
        for _ in range(SEED_COUNT):
            bad_ch = chr(rng.choice([*range(0, 32), *range(127, 160), 0x03A9, 0x2028]))
            with self.assertRaises(fuyao_client.MoneyCraftError):
                fuyao_client.validate_fuyao_key("abc" + bad_ch + "def")
        self.assertEqual(fuyao_client.validate_fuyao_key("valid-key-123"), "valid-key-123")

        handler = fuyao_client.SameHostRedirectHandler()
        orig = urllib.request.Request("https://fuyao.aicubes.cn/api/v1/snapshot")
        unsafe_targets = (
            "https://evil.example/api/v1/snapshot",
            "http://fuyao.aicubes.cn/api/v1/snapshot",
            "https://user@fuyao.aicubes.cn/api/v1/snapshot",
            "https://user:pass@fuyao.aicubes.cn/api/v1/snapshot",
            "https://fuyao.aicubes.cn:8443/api/v1/snapshot",
            "ftp://fuyao.aicubes.cn/api/v1/snapshot",
        )
        for newurl in unsafe_targets:
            with self.subTest(newurl=newurl):
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    handler.redirect_request(orig, io.BytesIO(b""), 302, "Found", {}, newurl)
                caught.exception.close()

    def test_regression_research_run_thscode_and_statement_escape_and_nan(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "money"
            for bad_thscode in ("/tmp/x", "../../", "../escape", "000333/../../x", "000333\\x", "０００３３３.SZ", ""):
                plan = example_plan()
                plan["identity"]["thscode"] = bad_thscode
                with self.subTest(thscode=bad_thscode), self.assertRaises(research_run.ResearchRunError):
                    research_run.company_directory_name(plan)
                with self.subTest(alloc_thscode=bad_thscode), self.assertRaises(research_run.ResearchRunError):
                    research_run.allocate_default_workspace(plan, root=root)

            for bad_statement in ("../../evil", "/etc/passwd", "income/../../x", "a\\b", "", None):
                item = {"operation": "financials", "arguments": {"statement": bad_statement}}
                with self.subTest(statement=bad_statement), self.assertRaises(research_run.ResearchRunError):
                    research_run.operation_slug(item)

            bad_json = Path(directory) / "nan.json"
            for raw in ('{"x": NaN}', '{"x": Infinity}', '{"x": -Infinity}'):
                bad_json.write_text(raw, encoding="utf-8")
                with self.subTest(raw=raw), self.assertRaises(research_run.ResearchRunError):
                    research_run.load_json(bad_json)

    def test_regression_tracking_resolve_path_symlink_ancestor_and_dangling(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            real_dir = base / "real"
            real_dir.mkdir()
            (real_dir / "thesis.md").write_text("ok", encoding="utf-8")

            link_dir = base / "link_dir"
            link_dir.symlink_to(real_dir, target_is_directory=True)
            with self.assertRaises(tracking.TrackingError):
                tracking.resolve_path(link_dir / "thesis.md", "thesis")

            dangling = base / "dangling"
            dangling.symlink_to(base / "nonexistent")
            with self.assertRaises(tracking.TrackingError):
                tracking.resolve_path(dangling, "dangling")
            with self.assertRaises(tracking.TrackingError):
                tracking.resolve_path(dangling / "child.md", "dangling child")

            resolved = tracking.resolve_path(real_dir / "thesis.md", "real thesis")
            self.assertEqual(resolved, real_dir / "thesis.md")

    def test_regression_tracking_validate_state_rejects_bool_score(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            thesis_path = Path(directory) / "thesis.md"
            text = thesis_text(
                as_of="2026-08-23",
                cutoff="2026-08-23T12:00:00+08:00",
                hypothesis_state="BROKEN",
                update_rows=[INITIAL_UPDATE],
            ).replace(
                "| H01 | 收入质量可持续 | 收入与现金流匹配 | [S01][S02] | 季度 | BROKEN |",
                "| H01 | 收入质量可持续 | 收入与现金流匹配 | [S01][S02] | 季度 | BROKEN |\n"
                "| H02 | 毛利率稳定 | 毛利率不低于 40% | [S01][S02] | 季度 | BROKEN |",
            ).replace("| CLEAR |", "| TRIGGERED |")
            thesis_path.write_text(text, encoding="utf-8")
            snapshot = tracking.research_workflow.load_thesis(thesis_path)
            state = tracking.initial_state(snapshot, as_of="2026-08-23", source_research=None)
            state["next_mandatory_review"] = {"event": "quarterly", "required_workflow": "earnings-review"}
            self.assertEqual(state["health"]["score"], 1)
            tracking.validate_state(state, snapshot)

            bool_state = copy.deepcopy(state)
            bool_state["health"]["score"] = True
            with self.assertRaises(tracking.TrackingError):
                tracking.validate_state(bool_state, snapshot)

    def test_regression_unicode_digits_rejected(self) -> None:
        self.assertIsNone(tracking.TRACKING_REVISION_RE.fullmatch("t０００１"))
        self.assertIsNone(tracking.TRACKING_REVISION_RE.fullmatch("t٠٠٠١"))
        self.assertIsNotNone(tracking.TRACKING_REVISION_RE.fullmatch("t0001"))

        self.assertIsNone(research_run.SOURCE_ID_RE.fullmatch("S０１"))
        self.assertIsNone(research_run.SOURCE_ID_RE.fullmatch("S٠١"))
        self.assertIsNotNone(research_run.SOURCE_ID_RE.fullmatch("S01"))

        self.assertIsNone(report_audit.SOURCE_RE.search("[S０１]"))
        self.assertIsNone(report_audit.THSCODE_RE.fullmatch("０００３３３.SZ"))

        bad_calc = (
            '<!-- money-craft-calc: {"id":"C٠١","operation":"add","inputs":["1","2"],"expected":"3"} -->'
        )
        res = financial_rigor.audit_text(bad_calc)
        self.assertFalse(res["valid"])
        bad_calc_fw = (
            '<!-- money-craft-calc: {"id":"C０１","operation":"add","inputs":["1","2"],"expected":"3"} -->'
        )
        res_fw = financial_rigor.audit_text(bad_calc_fw)
        self.assertFalse(res_fw["valid"])


if __name__ == "__main__":
    unittest.main()
