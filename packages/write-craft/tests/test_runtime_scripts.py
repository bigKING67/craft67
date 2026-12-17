"""Unit and seeded property tests for skills/write-craft/scripts/ runtime tools."""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / "skills" / "write-craft"
SKILL_SCRIPTS = SKILL_DIR / "scripts"
sys.dont_write_bytecode = True
if str(SKILL_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SKILL_SCRIPTS))

import doc_check  # noqa: E402
import lint_copy  # noqa: E402
import md_structure  # noqa: E402
import unwrap_paragraphs  # noqa: E402


def _run_skill_script(script_name: str, *args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(
        [sys.executable, "-B", str(SKILL_SCRIPTS / script_name), *args],
        cwd=SKILL_DIR,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


class RuntimeScriptsTests(unittest.TestCase):
    def test_lint_copy_detects_typos_casing_quantity_and_protects_code(self) -> None:
        sample = (
            "---\n"
            "title: 阀值测试\n"
            "---\n\n"
            "上周布署 postgresql 时把阀值缩小了 2 倍，截止 4 月 12 日前登陆系统排查。\n"
            "我们需要全面赋能团队实现闭环。\n"
            "保留代码：`postgresql 阀值 --timeout 200ms` 和链接 [说明](https://example.com/postgresql/阀值)。\n"
            "忽略行：阀值布署 <!-- write-craft-lint-disable-line -->\n"
            "```python\n"
            "# 阀值 postgresql 缩小了 3 倍\n"
            "```\n"
        )
        violations = lint_copy.lint_markdown_text(sample, include_typography=False)
        rules = {(v.rule, v.severity, v.snippet) for v in violations}
        self.assertIn(("E001", "error", "布署"), rules)
        self.assertIn(("E001", "error", "阀值"), rules)
        self.assertIn(("E002", "error", "postgresql"), rules)
        self.assertIn(("W001", "warning", "缩小了 2 倍"), rules)
        self.assertIn(("W002", "warning", "截止 4 月 12 日"), rules)
        self.assertIn(("W002", "warning", "登陆系统"), rules)
        self.assertIn(("W003", "warning", "赋能"), rules)
        self.assertIn(("W003", "warning", "闭环"), rules)
        # Protected spans (front matter, inline code, URL target, ignore comment, code fence) must NOT fire.
        self.assertTrue(all(v.lineno in {5, 6} for v in violations), violations)

    def test_typography_fixes_spacing_idempotently_and_preserves_quotes_and_cli_flags(self) -> None:
        sample = (
            "使用API获取数据，等待3秒。\n"
            "文件大小不能超过10GB，耗时200ms，温度25°C，增长 50 %，旋转 90 °。\n"
            "运行`npm install`安装依赖，见 [API](https://example.com) 说明。\n"
            "命令行如 --timeout 200ms 应跳过本行排版。\n"
            "已包好的命令 `python3 -B scripts/lint_copy.py --fix` 不应误报T011。\n"
            "混用“弯引号”和「直角引号」只提示不强改。\n"
        )
        updated, issues = lint_copy.format_markdown_typography(sample)
        second_pass, _ = lint_copy.format_markdown_typography(updated)
        self.assertEqual(updated, second_pass)

        lines = updated.splitlines()
        self.assertEqual(lines[0], "使用 API 获取数据，等待 3 秒。")
        self.assertEqual(lines[1], "文件大小不能超过 10 GB，耗时 200 ms，温度 25 °C，增长 50%，旋转 90°。")
        self.assertEqual(lines[2], "运行 `npm install` 安装依赖，见 [API](https://example.com) 说明。")
        # Unquoted CLI option line skipped and flagged as T011.
        self.assertEqual(lines[3], "命令行如 --timeout 200ms 应跳过本行排版。")
        # Backtick-wrapped CLI option line IS formatted and NOT flagged as T011.
        self.assertEqual(lines[4], "已包好的命令 `python3 -B scripts/lint_copy.py --fix` 不应误报 T011。")
        # Mixed quote line is not auto-mutated, only advised as T010.
        self.assertEqual(lines[5], "混用“弯引号”和「直角引号」只提示不强改。")

        rule_lines = {(item.rule, item.lineno) for item in issues}
        self.assertIn(("T011", 4), rule_lines)
        self.assertNotIn(("T011", 5), rule_lines)
        self.assertIn(("T010", 6), rule_lines)

    def test_seeded_typography_idempotency_50_seeds(self) -> None:
        fragments = ["使用", "API", "等待", "3", "秒", "10GB", "200ms", "50 %", "`cmd`", "，", "。", "测试"]
        for seed in range(50):
            rng = random.Random(seed + 88_000)
            lines = [
                "".join(rng.choice(fragments) + rng.choice(["", " ", "  "]) for _ in range(rng.randint(3, 8))).strip()
                for _ in range(rng.randint(2, 5))
            ]
            doc = "\n\n".join(lines) + "\n"
            once, _ = lint_copy.format_markdown_typography(doc)
            twice, _ = lint_copy.format_markdown_typography(once)
            self.assertEqual(once, twice, f"non-idempotent at seed={seed}: {once!r} vs {twice!r}")

    def test_unwrap_paragraphs_preserves_blocks_and_disable_marker(self) -> None:
        wrapped = (
            "# 标题\n\n"
            "中文段落第一行\n"
            "第二行接着写\n"
            "API 接口说明。\n\n"
            "- 列表第一行\n"
            "  列表续行\n\n"
            "显式换行行尾两空格  \n"
            "必须保持下一行。\n\n"
            "```sh\n"
            "echo one\n"
            "echo two\n"
            "```\n\n"
            "> 引用第一行\n"
            "> 引用第二行\n"
        )
        expected = (
            "# 标题\n\n"
            "中文段落第一行第二行接着写 API 接口说明。\n\n"
            "- 列表第一行列表续行\n\n"
            "显式换行行尾两空格  \n"
            "必须保持下一行。\n\n"
            "```sh\n"
            "echo one\n"
            "echo two\n"
            "```\n\n"
            "> 引用第一行\n"
            "> 引用第二行\n"
        )
        self.assertEqual(unwrap_paragraphs.unwrap_markdown(wrapped), expected)
        # Idempotency check
        self.assertEqual(unwrap_paragraphs.unwrap_markdown(expected), expected)

        # Standalone disable marker skips the file, whereas marker inside code fence does NOT.
        disabled = "<!-- unwrap-disable-file -->\n\n第一行\n第二行\n"
        self.assertEqual(unwrap_paragraphs.unwrap_markdown(disabled), disabled)
        fenced_marker = "```markdown\n<!-- unwrap-disable-file -->\n```\n\n第一行\n第二行\n"
        self.assertIn("第一行第二行", unwrap_paragraphs.unwrap_markdown(fenced_marker))

    def test_doc_check_han_budget_and_links_cli(self) -> None:
        with tempfile.TemporaryDirectory(prefix="wc-doc-check-") as raw:
            base = Path(raw)
            (base / "guide.md").write_text("# 指南\n\n## 安装步骤\n\n正文。\n", encoding="utf-8")
            readme = base / "README.md"
            readme.write_text(
                "# 项目首页\n\n"
                "## 快速开始\n\n"
                "查看 [快速开始](#快速开始) 和 [安装](guide.md#安装步骤) 与 [坏链](missing.md) 与 [坏锚点](#不存在)。\n"
                "行内代码中的 `[假链接](missing2.md)` 不应报错。\n",
                encoding="utf-8",
            )
            broken = doc_check.check_document_links(readme, readme.read_text(encoding="utf-8"))
            targets = {item["target"] for item in broken}
            self.assertEqual(targets, {"missing.md", "#不存在"})

            # CLI exit code checks for --max-han and --check-links
            fail_links = _run_skill_script("doc_check.py", "--check-links", "--json", str(readme))
            self.assertEqual(fail_links.returncode, 1)
            payload = json.loads(fail_links.stdout)
            self.assertEqual(len(payload[str(readme)]["broken_links"]), 2)

            over_budget = _run_skill_script("doc_check.py", "--max-han", "5", str(base / "guide.md"))
            self.assertEqual(over_budget.returncode, 1)
            within_budget = _run_skill_script("doc_check.py", "--max-han", "50", "--check-links", str(base / "guide.md"))
            self.assertEqual(within_budget.returncode, 0, within_budget.stdout + within_budget.stderr)

    def test_lint_copy_cli_fix_diff_and_keep(self) -> None:
        with tempfile.TemporaryDirectory(prefix="wc-lint-cli-") as raw:
            doc = Path(raw) / "sample.md"
            doc.write_text("使用API调用示例App接口，等待3秒。\n", encoding="utf-8")

            preview = _run_skill_script("lint_copy.py", "--fix", "--diff", str(doc))
            self.assertEqual(preview.returncode, 0)
            self.assertIn("+使用 API 调用示例 App 接口，等待 3 秒。", preview.stdout)
            # --diff must not mutate the file on disk.
            self.assertEqual(doc.read_text(encoding="utf-8"), "使用API调用示例App接口，等待3秒。\n")

            kept = _run_skill_script("lint_copy.py", "--fix", "--diff", "--keep", "示例App", str(doc))
            self.assertEqual(kept.returncode, 0)
            self.assertEqual(kept.stdout.strip(), "")

            applied = _run_skill_script("lint_copy.py", "--fix", str(doc))
            self.assertEqual(applied.returncode, 0)
            self.assertEqual(doc.read_text(encoding="utf-8"), "使用 API 调用示例 App 接口，等待 3 秒。\n")

    def test_write_craft_skill_markdown_passes_own_strict_scripts(self) -> None:
        lint_res = _run_skill_script("lint_copy.py", "--strict", "SKILL.md", "references")
        self.assertEqual(lint_res.returncode, 0, lint_res.stdout + lint_res.stderr)

        unwrap_res = _run_skill_script("unwrap_paragraphs.py", "--check", "SKILL.md", "references")
        self.assertEqual(unwrap_res.returncode, 0, unwrap_res.stdout + unwrap_res.stderr)

        links_res = _run_skill_script("doc_check.py", "--check-links", "--check-structure", "SKILL.md", "references")
        self.assertEqual(links_res.returncode, 0, links_res.stdout + links_res.stderr)

    def test_doc_check_structure_catches_heading_jump_unlabeled_fence_and_ragged_table(self) -> None:
        bad_md = (
            "# 一级标题\n\n"
            "### 跳级三级标题\n\n"
            "```\n"
            "echo no language\n"
            "```\n\n"
            "| 列一 | 列二 |\n"
            "| --- | --- |\n"
            "| 只有一列 |\n"
        )
        issues = doc_check.check_markdown_structure(bad_md)
        kinds = {item["kind"] for item in issues}
        self.assertEqual(kinds, {"heading_jump", "missing_code_language", "table_columns"})

        good_md = (
            "# 一级标题\n\n"
            "## 二级标题\n\n"
            "### 三级标题\n\n"
            "```bash\n"
            "echo ok\n"
            "```\n\n"
            "| 列一 | 列二 |\n"
            "| --- | --- |\n"
            "| `a|b` | 值二 |\n"
        )
        self.assertEqual(doc_check.check_markdown_structure(good_md), [])

    def test_doc_check_target_hints_for_feishu_and_wechat(self) -> None:
        feishu_md = (
            "---\n"
            "title: test\n"
            "---\n\n"
            "# 标题\n\n"
            "- 一层\n"
            "  - 二层\n"
            "      - 三层深嵌套\n\n"
            "| A | B | C | D | E | F |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| 1 | 2 | 3 | 4 | 5 | 6 |\n"
        )
        feishu_kinds = {item["kind"] for item in doc_check.check_target_format(feishu_md, "feishu")}
        self.assertEqual(feishu_kinds, {"feishu_frontmatter", "feishu_deep_list", "feishu_wide_table"})

        wechat_md = (
            "# 文章标题\n\n"
            + ("这是一段很长的手机端段落测试内容用于检验超过二百二十字提示。" * 10)
            + "\n\n正文里有外链 [文档](https://example.com/a)。\n\n"
            "| 列一 | 列二 | 列三 | 列四 |\n"
            "| --- | --- | --- | --- |\n"
            "| 1 | 2 | 3 | 4 |\n\n"
            "```python\n"
            + ("x = " + "a" * 80)
            + "\n```\n\n"
            "## 参考链接\n\n"
            "1. https://example.com/ok-in-ref\n"
        )
        wechat_hints = doc_check.check_target_format(wechat_md, "wechat")
        wechat_kinds = {item["kind"] for item in wechat_hints}
        self.assertEqual(
            wechat_kinds,
            {"wechat_long_paragraph", "wechat_inline_link", "wechat_wide_table", "wechat_wide_code"},
        )
        # URL inside 参考链接 section must NOT trigger wechat_inline_link.
        link_lines = [item["line"] for item in wechat_hints if item["kind"] == "wechat_inline_link"]
        self.assertEqual(len(link_lines), 1)

    def test_md_structure_handles_nested_fences_inside_list_items(self) -> None:
        text = "- 列表项\n  ```bash\n  阀值 postgresql\n  ```\n正文。\n"
        scanned = md_structure.scan_markdown(text)
        kinds = [row.kind for row in scanned]
        self.assertEqual(kinds, [md_structure.KIND_LIST_ITEM, md_structure.KIND_VERBATIM, md_structure.KIND_VERBATIM, md_structure.KIND_VERBATIM, md_structure.KIND_TEXT])

    def test_doc_check_prose_style_detects_cliches_monotony_bullets_and_fragmentation(self) -> None:
        ai_slop = (
            "# 一份平庸的文档\n\n"
            "在当今技术快速发展的时代，我们完成了这一轮系统升级任务，效果值得期待。\n"
            "这不仅是一次技术迭代，更是团队工程能力迈上新台阶的鲜明标志与体现。\n"
            "值得注意的是，本轮改造在多个业务模块上都保持了平稳的推进节奏状态。\n"
            "不难发现，现有流程在日常协作中已经展现出较为明显的稳定性提升趋势。\n"
            "与此同时，团队在日常研发实践里也积累了不少可供后续参考的宝贵经验。\n"
            "总而言之，技术架构演进从来没有银弹，我们依然需要持续探索和稳步推进。\n\n"
            "## 维度一\n\n"
            "- **性能提升**：接口响应时间进一步优化。\n"
            "- **架构清晰**：模块之间职责更加分明。\n"
            "- **体验改善**：页面交互变得更为流畅。\n"
            "- **安全增强**：权限校验逻辑全面覆盖。\n\n"
            "## 维度二\n\n短句。\n\n"
            "## 维度三\n\n短句。\n\n"
            "## 维度四\n\n短句。\n"
        )
        diag = doc_check.check_prose_style(ai_slop)
        self.assertGreaterEqual(int(diag["ai_cliche_count"]), 5)
        hint_kinds = {item["kind"] for item in diag["hints"]}
        self.assertTrue(
            {"ai_warmup", "hollow_antithesis", "filler_transition", "hollow_elevation", "monotonous_cadence", "bold_bullet_wall", "fragmented_headings"}
            <= hint_kinds,
            hint_kinds,
        )

        # Crisp varied prose with short punchy turns should trigger zero style hints and return exit 0.
        crisp = (
            "# 慢 SQL 全在 20 ms 内，P99 却冲到了 3 秒\n\n"
            "上周线上订单接口间歇抖动，P99 一头撞上 3 秒。我先翻慢日志，全在 20 ms 以内。网络也正常。\n\n"
            "真正捅破窗户纸的是抖动时抓到的线程栈：大量请求根本没在跑 SQL，全卡在连接池门口排队。\n\n"
            "把默认上限从 10 调到 50 后，灰度观察两天，P99 回落到 180 ms。代价很直白：数据库 CPU 峰值从 25% 升到了 38%。\n"
        )
        crisp_diag = doc_check.check_prose_style(crisp)
        self.assertEqual(crisp_diag["ai_cliche_count"], 0)
        self.assertEqual(crisp_diag["hints"], [])

        with tempfile.TemporaryDirectory(prefix="wc-style-") as raw:
            slop_file = Path(raw) / "slop.md"
            slop_file.write_text(ai_slop, encoding="utf-8")
            # --check-style is advisory and must return exit code 0 when no hard failure occurs.
            res = _run_skill_script("doc_check.py", "--check-style", "--json", str(slop_file))
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            payload = json.loads(res.stdout)
            self.assertGreaterEqual(payload[str(slop_file)]["style_diagnostics"]["ai_cliche_count"], 5)

    def test_doc_check_prose_style_detects_table_fatigue_and_brick_paragraph(self) -> None:
        table_block = "| 项 | 说明 |\n| --- | --- |\n| 甲 | 乙 |\n\n"
        brick_text = "这是一段把五个理由全挤成一整块不给读者喘气空间的超长砖头段落，里面连续堆砌了大量术语、条件和数字说明。" * 5
        clump_text = (
            "**第一，只拿历史稀疏数据，根本训不出任何有效模型。** "
            + "近四十七天产出的成片中绝大多数消耗不足百元，真正跑过五百元的样本寥寥无几，强行微调大模型只会立刻过拟合，必须引入外部高质量专家样本联合建模，同时建立独立时间后置评测集验证泛化能力与稳定性。" * 2
        )
        dense_rfc = (
            "# 工程方案\n\n"
            + (table_block + "两句总述。\n\n") * 5
            + brick_text
            + "\n\n"
            + clump_text
            + "\n"
        )
        diag = doc_check.check_prose_style(dense_rfc)
        kinds = {item["kind"] for item in diag["hints"]}
        self.assertIn("table_fatigue", kinds)
        self.assertIn("brick_paragraph", kinds)
        self.assertIn("bold_leadin_clump", kinds)
        self.assertEqual(diag["structure_habits"]["table_count"], 5)
        self.assertEqual(diag["structure_habits"]["brick_paragraphs"], 1)

    def test_doc_check_prose_style_detects_session_leakage_and_protects_code(self) -> None:
        leaky = (
            "# 接口文档\n\n"
            "如决策 7 与上一轮评审所述，本次仅重组表达，并将在 a later PR in this stack 补齐。\n"
            "行内代码中的 `决策 7` 和 `(audit C2)` 不应触发告警。\n"
            "```text\n"
            "设计稿 §4 (decision 9)\n"
            "```\n"
        )
        diag = doc_check.check_prose_style(leaky)
        self.assertEqual(diag["session_leakage_count"], 4)
        leak_hints = [item for item in diag["hints"] if item["kind"] == "session_leakage"]
        self.assertEqual(len(leak_hints), 4)
        self.assertTrue(all(item["line"] == 3 for item in leak_hints), leak_hints)

    def test_doc_check_parent_headings_and_table_sections_avoid_fragmented_false_positive(self) -> None:
        structured = (
            "# 工程入职指南\n\n"
            "## 1. 架构与分工\n\n"
            "### 1.1 核心主线\n\n"
            "系统将视频采集、镜头抽取、规则拆解与批量混剪连成流水线，日常排查先看任务回执与接口日志，再比对规则命中结果。\n\n"
            "### 1.2 节点协同\n\n"
            "四台节点通过内网隧道互联，大文件直连对象存储，既避免挤占线上主站带宽，也让按量算力节点在空闲时保持关机状态。\n\n"
            "## 2. 命令与速查\n\n"
            "### 2.1 高频命令表\n\n"
            "| 命令 | 用途 |\n"
            "| --- | --- |\n"
            "| `npm run dev` | 启动前端开发服务并监听本地三千端口以便页面实时联调 |\n"
            "| `npm run verify:ci` | 运行完整静态质量门禁并核对前后端测试与构建产物 |\n\n"
            "### 2.2 排障步骤\n\n"
            "线上节点已配置免密只读排障白名单，排查接口异常时直接拉取主服务日志。\n\n"
            "```bash\n"
            "# 查看线上主服务最近一百行日志并持续跟踪输出异常与超时状态\n"
            "sudo docker logs --tail 100 aios-production-api-1\n"
            "```\n"
        )
        diag = doc_check.check_prose_style(structured)
        kinds = {item["kind"] for item in diag["hints"]}
        self.assertNotIn("fragmented_headings", kinds, diag["hints"])


if __name__ == "__main__":
    unittest.main()
