import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { buildChart } from "../src/chart.js";
import { buildEvidence, contextFor } from "../src/evidence.js";
import { pairBirths, renderPairMarkdown } from "../src/pair.js";
import { checkPairAnswer } from "../src/pair-check.js";
import { checkAnswer } from "../src/answer-check.js";
import { inspectAnswerAudit } from "../src/answer-audit.js";
import { renderHtml } from "../src/render-html.js";
import { renderPairHtml } from "../src/render-pair-html.js";

const birthA = JSON.parse(readFileSync("examples/birth.json", "utf8"));
const birthB = JSON.parse(readFileSync("examples/acceptance/full-1996/birth.json", "utf8"));
const boundary = JSON.parse(readFileSync("examples/acceptance/boundary/birth.json", "utf8"));

function runCli(args: string[], stdin?: string) {
  return spawnSync(process.execPath, ["--import", "tsx", "src/cli.ts", ...args], {
    input: stdin,
    encoding: "utf8",
  });
}

test("pair-check: 放行零打分合盘答复，拦截打分/宿命断语与未请求独立年份，并支持 CLI 与多候选退出 2", () => {
  const paired = pairBirths(birthA, birthB, [2026, 2027], {
    labelA: "甲方",
    labelB: "乙方",
    ziweiSchool: "zhongzhou",
  });
  assert.equal(paired.status, "paired");

  // 合规零打分答复（含出生年、1926 文献引用与免责声明）放行
  const okText =
    "本双盘结构对照基于 2000 年与 1996 年出生资料，不计算合盘分数，也不提供匹配度 88% 或天作之合这类断语。2026 年与 2027 年双方大运与流年宫职节奏不同，暂未计算 2029 年走势；实际关系质量仍取决于现实沟通。";
  const ok = checkPairAnswer(okText, paired, "2026-12-17");
  assert.equal(ok.status, "valid");
  assert.equal(ok.ziweiSchool, "zhongzhou");

  // 拦截合盘打分/百分比与宿命断语
  assert.throws(
    () => checkPairAnswer("综合合盘匹配度 88%，属于天作之合。", paired, "2026-12-17"),
    { code: "UNSAFE_REPORT_CLAIM" },
  );
  assert.throws(
    () => checkPairAnswer("此盘严重克夫，日支相冲必离婚。", paired, "2026-12-17"),
    { code: "UNSAFE_REPORT_CLAIM" },
  );

  // 拦截独立的未请求显式年份（如 2029 年）
  assert.throws(
    () => checkPairAnswer("两人 2029 年关系更稳。", paired, "2026-12-17"),
    { code: "YEAR_OUT_OF_SCOPE" },
  );

  // 区间越界提示合盘语境（pair 而非单盘报告）
  assert.throws(
    () => checkPairAnswer("两人 2026—2029 年关系更稳。", paired, "2026-12-17"),
    (err: Error & { code?: string }) =>
      err.code === "TIME_RANGE_OUT_OF_SCOPE" && err.message.includes("重新运行 pair"),
  );

  // 非 paired 状态拒绝校验
  const ambig = pairBirths(birthA, boundary, [2026]);
  assert.throws(() => checkPairAnswer(okText, ambig), { code: "PAIR_NOT_READY" });

  // CLI: 正常通过、拦截越界年份退出 1、多候选退出 2、双 stdin 退出 1
  const cliOk = runCli(
    [
      "pair-check", "--a", "examples/birth.json", "--b", "examples/acceptance/full-1996/birth.json",
      "--years", "2026,2027", "--ziwei-school", "zhongzhou", "--as-of", "2026-12-17", "--text", "-",
    ],
    okText,
  );
  assert.equal(cliOk.status, 0, cliOk.stderr);
  assert.equal(JSON.parse(cliOk.stdout).status, "valid");

  const cliBadYear = runCli(
    [
      "pair-check", "--a", "examples/birth.json", "--b", "examples/acceptance/full-1996/birth.json",
      "--years", "2026,2027", "--as-of", "2026-12-17", "--text", "-",
    ],
    "两人 2029 年关系更稳。",
  );
  assert.equal(cliBadYear.status, 1);
  assert.equal(JSON.parse(cliBadYear.stderr).code, "YEAR_OUT_OF_SCOPE");

  const cliNeedSel = runCli(
    [
      "pair-check", "--a", "examples/birth.json", "--b", "examples/acceptance/boundary/birth.json",
      "--years", "2026", "--text", "-",
    ],
    okText,
  );
  assert.equal(cliNeedSel.status, 2);
  assert.equal(JSON.parse(cliNeedSel.stdout).status, "needs-selection");

  const cliDual = runCli(["pair-check", "--a", "-", "--b", "examples/birth.json", "--text", "-"], "{}");
  assert.equal(cliDual.status, 1);
  assert.equal(JSON.parse(cliDual.stderr).code, "INVALID_ARGUMENT");
});

test("v0.6.0 E2E 回归：农历初几不误触月初、1926 文献不误触 timing、独立未请求年份被拦且 audit-inspect 暴露 preflightIssues", () => {
  const ev = contextFor(birthB, [2026, 2027]);
  const cid = ev.candidateIds[0]!;

  // 1. 农历“六月初四”“正月初一”不再误触细分时间“月初”；真正的“6月初机会”“下月初”仍拦截
  const lunarBirthDraft =
    "本盘农历一九九六年六月初四生，调候索引属传统共识参考（尚未经 1926 年国立北平图书馆文明书局影印扫描本逐页校勘核验），2026 年与 2027 年须结合现实条件看待。";
  assert.equal(checkAnswer(lunarBirthDraft, ev, "2026-12-17").status, "valid");
  assert.throws(() => checkAnswer("六月初会有机会升职。", ev, "2026-12-17"), {
    code: "UNSUPPORTED_TIME_GRANULARITY",
  });
  assert.throws(() => checkAnswer("下月初事业可能变化。", ev, "2026-12-17"), {
    code: "UNSUPPORTED_TIME_GRANULARITY",
  });

  // 2. 单盘 answer-check 拦截独立未请求年份 2029 年
  assert.throws(() => checkAnswer("2029 年事业可能更稳。", ev, "2026-12-17"), {
    code: "YEAR_OUT_OF_SCOPE",
  });

  // 3. audit-inspect：1926 文献引文不误触 timing；preflightIssues 提前预警高风险或细分时间问题；紫微 structuralClues 可支撑格局词
  const climateOnly = "本盘调候索引尚未经 1926 影印扫描本核验，仅作条件性参考线索，不能据此定最终用神。";
  const insClimate = inspectAnswerAudit(climateOnly, ev);
  assert.equal(insClimate.preflightIssues.length, 0);
  assert.ok(!insClimate.skeleton.claims[0]!.kinds.includes("timing"), "1926 citation should not trigger timing");
  assert.ok(insClimate.availableFactRefsByCandidate[cid]!.pattern.includes(`${cid}.ziwei.structuralClues`));

  const badPreflight = inspectAnswerAudit("下月初必升职。", ev);
  assert.ok(badPreflight.preflightIssues.some((i) => i.code === "UNSAFE_REPORT_CLAIM"));
  assert.ok(badPreflight.preflightIssues.some((i) => i.code === "UNSUPPORTED_TIME_GRANULARITY"));
});

test("render-html 2.5 与 render-pair-html 2.0：出版级 PDF 排印、十年时间轴联动、双盘四流派实时切换与 MD 完整输出", () => {
  const chart = buildChart(birthA, [2024, 2025, 2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033]);
  const ev = buildEvidence(chart);
  const html = renderHtml(chart, ev, { ziweiSchool: "zhongzhou" });
  assert.match(html, /@page\s*\{/);
  assert.match(html, /@media print/);
  assert.match(html, /print-masthead/);
  assert.match(html, /print-seal/);
  assert.match(html, /year-timeline-track/);
  assert.match(html, /导出 PDF/);
  assert.match(html, /switches-within-year.*年内换运/);
  const scripts = [...html.matchAll(/<script(?:[^>]*)>([\s\S]*?)<\/script>/gu)];
  assert.equal(scripts.length, 2);
  assert.ok(!/https?:\/\//iu.test(scripts[1]![1]!));
  assert.doesNotThrow(() => new Function(scripts[1]![1]!));

  // 双盘 MD 与 HTML 2.0
  const paired = pairBirths(birthA, birthB, [2026, 2027], { ziweiSchool: "zhongzhou" });
  assert.equal(paired.status, "paired");
  assert.equal(paired.ziweiCross.schoolSensitive, true);
  assert.ok(paired.ziweiCross.divergentStems.length >= 1);
  assert.equal(Object.keys(paired.ziweiCross.bySchool).length, 4);

  const md = renderPairMarkdown(paired);
  assert.match(md, /流派敏感提示/);
  assert.match(md, /命\/夫\/财\/官 · 流年四化/);
  assert.ok(md.includes(paired.evidenceBinding.aEvidenceId), "MD should show full aEvidenceId");

  // 缺 provenance 时在 pair MD 披露来源未核验
  const { provenance: _omit, ...noProvB } = birthB;
  const unverifiedPair = pairBirths(birthA, noProvB, [2026]);
  assert.equal(unverifiedPair.status, "paired");
  assert.match(renderPairMarkdown(unverifiedPair), /未附核验元数据/);

  const pairHtml = renderPairHtml(paired);
  assert.match(pairHtml, /@page\s*\{/);
  assert.match(pairHtml, /print-masthead/);
  assert.match(pairHtml, /print-seal/);
  assert.match(pairHtml, /导出 PDF/);
  assert.match(pairHtml, /palace-ring/);
  assert.match(pairHtml, /fly-row-btn/);
  const pScripts = [...pairHtml.matchAll(/<script(?:[^>]*)>([\s\S]*?)<\/script>/gu)];
  assert.equal(pScripts.length, 2);
  assert.ok(!/https?:\/\//iu.test(pScripts[1]![1]!));
  assert.doesNotThrow(() => new Function(pScripts[1]![1]!));
});
