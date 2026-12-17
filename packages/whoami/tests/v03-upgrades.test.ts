import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { LunarUtil, Solar } from "lunar-typescript";
import { buildChart, BRANCHES, STEMS } from "../src/chart.js";
import { contextFor, buildEvidence } from "../src/evidence.js";
import {
  baziCycleTenGods,
  baziNatalSupplement,
  lifeStageOf,
  naYinOf,
  xunKongOf,
} from "../src/bazi-supplement.js";
import { ziweiDecadalScopes, ziweiPalaceAnalysis } from "../src/ziwei-supplement.js";
import { ziweiFlyingTransforms } from "../src/ziwei-flying.js";
import { buildBriefData, renderBrief } from "../src/brief.js";
import { diagnoseReport, reportTemplate, validateReport } from "../src/report.js";
import { validateReportTemporalText } from "../src/report-time.js";
import { checkAnswer } from "../src/answer-check.js";
import { assertZiweiPalaceScope, ziweiScopes } from "../src/ziwei-palace-scope.js";
import { InputError } from "../src/input.js";

const birth = JSON.parse(readFileSync("examples/birth.json", "utf8"));
const boundary = JSON.parse(readFileSync("examples/acceptance/boundary/birth.json", "utf8"));

function cli(args: string[], stdinValue?: unknown) {
  return spawnSync(
    process.execPath,
    ["--import", "tsx", "src/cli.ts", ...args],
    {
      input: stdinValue === undefined ? undefined : JSON.stringify(stdinValue),
      encoding: "utf8",
    },
  );
}

test("bazi-supplement: 60 甲子纳音与旬空 100% 与 lunar-typescript 一致", () => {
  const seen = new Set<string>();
  for (let d = 0; d < 60; d += 1) {
    const ec = Solar.fromYmd(2000, 1, 1).next(d).getLunar().getEightChar();
    const gz = ec.getDay();
    seen.add(gz);
    assert.equal(naYinOf(gz), ec.getDayNaYin(), `nayin mismatch on ${gz}`);
    assert.equal(xunKongOf(gz).join(""), LunarUtil.getXunKong(gz), `xunkong mismatch on ${gz}`);
  }
  assert.equal(seen.size, 60);
});

test("bazi-supplement: 十干十二长生全表与 lunar-typescript EightChar DiShi 一致", () => {
  // 遍历连续 60 天覆盖全部十干与十二支组合。
  for (let d = 0; d < 60; d += 1) {
    const ec = Solar.fromYmd(2001, 1, 1).next(d).getLunar().getEightChar();
    const dm = ec.getDayGan();
    assert.equal(lifeStageOf(dm, ec.getYearZhi()), ec.getYearDiShi());
    assert.equal(lifeStageOf(dm, ec.getMonthZhi()), ec.getMonthDiShi());
    assert.equal(lifeStageOf(dm, ec.getDayZhi()), ec.getDayDiShi());
    assert.equal(lifeStageOf(dm, ec.getTimeZhi()), ec.getTimeDiShi());
  }
  // 10 stems x 12 branches 全部产生非空传统长生名。
  for (const s of STEMS)
    for (const b of BRANCHES) assert.ok(lifeStageOf(s, b).length > 0);
});

test("bazi-supplement: 本命补充含旬空、四季五行状态、十干透藏与丙申核验路由", () => {
  const c = buildChart(birth, [2026]).candidates[0]!;
  const supp = baziNatalSupplement(c.bazi);
  assert.deepEqual(supp.xunkong.dayBranches, ["寅", "卯"]);
  assert.deepEqual(supp.xunkong.dayHitPositions, [{ position: "hour", branch: "寅" }]);
  assert.deepEqual(supp.xunkong.yearBranches, ["申", "酉"]);
  assert.deepEqual(supp.xunkong.yearHitPositions, [{ position: "month", branch: "申" }]);
  assert.equal(supp.seasonContext.season, "秋");
  assert.equal(supp.seasonContext.dayMasterSeasonState, "囚");
  assert.equal(supp.seasonContext.verifiedClimateEntry.status, "verified-entry");
  assert.equal(Object.keys(supp.stemPresence).length, 10);
  assert.deepEqual(supp.stemPresence["庚"]!.visibleAt, ["year", "hour"]);
  assert.deepEqual(supp.stemPresence["辛"]!.visibleAt, []);
  assert.deepEqual(supp.stemPresence["辛"]!.hiddenAt, []);

  // 非丙申命盘（1996-07-19 为未月）绝不冒充已核验调候条目。
  const nonBingShen = buildChart({ ...birth, date: "1996-07-19", time: "09:40" }, [2026]).candidates[0]!;
  const supp2 = baziNatalSupplement(nonBingShen.bazi);
  assert.equal(supp2.seasonContext.verifiedClimateEntry.status, "no-scan-verified-entry");
});

test("bazi-supplement: 大运与流年十神/藏干/长生/空亡精确派生", () => {
  const c = buildChart(birth, [2026]).candidates[0]!;
  const cyc = baziCycleTenGods(c.bazi);
  assert.equal(cyc.decades.length, 10);
  const d3 = cyc.decades[2]!;
  assert.equal(d3.pillar, "辛巳");
  assert.equal(d3.stemTenGod, "正财");
  assert.equal(d3.dayMasterStage, "临官");
  assert.equal(d3.inDayXunKong, false);
  assert.deepEqual(d3.hiddenStems.map((h) => `${h.stem}:${h.tenGod}`), ["丙:比肩", "戊:食神", "庚:偏财"]);
  const y2026 = cyc.yearly[0]!;
  assert.equal(y2026.pillar, "丙午");
  assert.equal(y2026.stemTenGod, "比肩");
  assert.equal(y2026.dayMasterStage, "帝旺");
});

test("ziwei-supplement: 大限十二宫职、大限四化双宫职、空宫借星与流年主题三方四正", () => {
  const chart = buildChart(birth, [2026]);
  const c = chart.candidates[0]!;
  const dec = ziweiDecadalScopes(c.representativeTime.chartClock, chart.input, c.ziwei);
  assert.equal(dec.decadals.length, 1);
  const d = dec.decadals[0]!;
  assert.deepEqual(d.yearRangeInclusive, [2022, 2031]);
  assert.equal(d.palaceNames.length, 12);
  assert.equal(d.palaceNames[d.decadalLifePalaceIndex], "命宫");
  for (const t of d.transformations) {
    assert.equal(t.status, "located");
    assert.ok(t.targets[0]!.scopePalace, `decadal transform ${t.mutagen} must carry scopePalace`);
    assert.equal(t.targets[0]!.scopePalace, d.palaceNames[t.targets[0]!.palaceIndex]);
  }
  assert.ok(d.decadalStars.length > 0);

  const flying = ziweiFlyingTransforms(c.ziwei);
  const pa = ziweiPalaceAnalysis(c.ziwei, flying);
  // 合成样例中父母(5)、田宅(7)为空宫，借对宫疾厄(11)、子女(1)主星但不改原宫。
  assert.deepEqual(pa.emptyPalaces.map((p) => p.palace), ["父母", "田宅"]);
  assert.deepEqual(pa.emptyPalaces[0]!.borrowedMajorStars.map((s) => s.name), ["天同", "巨门"]);
  assert.equal(c.ziwei.palaces[5]!.majorStars.length, 0);
  assert.ok(pa.inwardSelfTransforms.length > 0);
  assert.equal(pa.yearlyTopicAnchors.length, 1);
  assert.equal(pa.yearlyTopicAnchors[0]!.topics["官禄"]!.surroundedPalaces.length, 4);
});

test("evidence v4: 相对 v3 只增不删、修正命宫标签与外格无气解释，月度同步附加十神", () => {
  const v3 = contextFor(birth, [2026], "whoami.evidence.v3");
  const v4 = contextFor(birth, [2026], "whoami.evidence.v4");
  assert.equal(v4.schema, "whoami.evidence.v4");
  const cid = v4.candidateIds[0]!;
  assert.equal(v3.facts.find((f) => f.id === `${cid}.ziwei.palace-4`)!.label, "命宫宫");
  assert.equal(v4.facts.find((f) => f.id === `${cid}.ziwei.palace-4`)!.label, "命宫");
  for (const suffix of ["bazi.natalSupplement", "bazi.cycleTenGods", "ziwei.decadalScopes", "ziwei.palaceAnalysis"]) {
    assert.ok(v4.facts.some((f) => f.id === `${cid}.${suffix}`), `v4 missing ${suffix}`);
    assert.ok(!v3.facts.some((f) => f.id === `${cid}.${suffix}`), `v3 must not contain ${suffix}`);
  }
  const extV4 = v4.facts.find((f) => f.id === `${cid}.bazi.externalPatterns`)!.value as { candidates: { id: string; entry: { interpretation?: string }[] }[] };
  const fw = extV4.candidates.find((x) => x.id === "follow-wealth")!;
  assert.match(fw.entry[1]!.interpretation!, /透印单列为排除条件/);

  const v4Month = contextFor(birth, [2026], "whoami.evidence.v4", "month");
  const monthlyFact = v4Month.facts.find((f) => f.id === `${cid}.bazi.monthlyCycles`)!.value as { months: { stemTenGod?: string; dayMasterStage?: string }[] }[];
  assert.ok(monthlyFact[0]!.months.every((m) => Boolean(m.stemTenGod) && Boolean(m.dayMasterStage)));
});

test("brief 命令与库函数：支持 md/json、三模式、月度、多候选、大幅压缩且保留精确绑定", () => {
  const chart = buildChart(birth, [2024, 2025, 2026, 2027, 2028]);
  const ev = buildEvidence(chart);
  const md = renderBrief(chart, ev, "combined");
  const rawBytes = Buffer.byteLength(JSON.stringify(ev, null, 2));
  const briefBytes = Buffer.byteLength(md);
  assert.ok(briefBytes < rawBytes / 5, `brief (${briefBytes}B) must be dramatically smaller than raw context (${rawBytes}B)`);
  assert.ok(md.includes(ev.chartId));
  assert.ok(md.includes(ev.evidenceId));
  assert.ok(md.includes("大限宫职"));
  assert.ok(md.includes("空宫借对宫参考"));

  const data = buildBriefData(chart, ev, "bazi");
  assert.equal(data.schema, "whoami.brief.v1");
  assert.ok(data.candidates[0]!.bazi);
  assert.equal("ziwei" in data.candidates[0]!, false);

  const cliMd = cli(["brief", "--input", "-", "--years", "2026", "--granularity", "month"], birth);
  assert.equal(cliMd.status, 0);
  assert.equal(cliMd.stderr, "");
  assert.ok(cliMd.stdout.includes("八字节气流月"));
  assert.ok(cliMd.stdout.includes("紫微农历流月"));

  const cliJson = cli(["brief", "--input", "-", "--years", "2026", "--format", "json", "--mode", "ziwei"], boundary);
  assert.equal(cliJson.status, 0);
  const parsed = JSON.parse(cliJson.stdout);
  assert.equal(parsed.candidates.length, 2);
  assert.equal(parsed.status, "ambiguous");

  const missing = cli(["brief", "--input", "-"], { ...birth, time: null });
  assert.equal(missing.status, 2);
  assert.equal(JSON.parse(missing.stdout).status, "needs-input");
});

test("report-template --prefill 与 report-check --all-errors：预填合法锚点并一次暴露多项错误", () => {
  const ev = contextFor(birth, [2026]);
  const prefilled = reportTemplate(ev, "combined", { prefill: true });
  assert.equal(prefilled.baziReasoning.length, 6);
  assert.equal(prefilled.ziweiReasoning.length, 5);
  for (const r of prefilled.baziReasoning) {
    assert.ok(r.supportRefs.length > 0, `prefilled ${r.topic} must include supportRefs`);
    assert.ok(r.ruleRefs.length > 0, `prefilled ${r.topic} must include ruleRefs`);
    assert.equal(r.conclusion, "", "prefill must not fabricate narratives");
  }
  for (const r of prefilled.ziweiReasoning) {
    assert.ok(r.supportRefs.length > 0, `prefilled ${r.topic} must include supportRefs`);
    assert.ok(r.ruleRefs.length > 0, `prefilled ${r.topic} must include ruleRefs`);
  }
  // 空白预填模板仍须被 report-check / diagnoseReport 拒绝，且一次性返回多项问题。
  const diag = diagnoseReport(prefilled, ev);
  assert.equal(diag.status, "invalid");
  assert.ok(diag.errorCount >= 10, `expected many diagnostics on empty template, got ${diag.errorCount}`);
  assert.ok(diag.issues.some((i) => i.location === "timeReference"));
  assert.ok(diag.issues.some((i) => i.location === "uncertainty"));
  assert.ok(diag.issues.some((i) => i.location.startsWith("section.")));

  // CLI --prefill 与 --all-errors 端到端。
  const dir = mkdtempSync(join(tmpdir(), "whoami-v03-cli-"));
  try {
    const birthFile = join(dir, "birth.json");
    const tplFile = join(dir, "tpl.json");
    writeFileSync(birthFile, JSON.stringify(birth));
    const tplRes = cli(["report-template", "--input", birthFile, "--years", "2026", "--prefill"]);
    assert.equal(tplRes.status, 0);
    writeFileSync(tplFile, tplRes.stdout);
    const checkRes = cli(["report-check", "--input", birthFile, "--report", tplFile, "--years", "2026", "--all-errors"]);
    assert.equal(checkRes.status, 1);
    const body = JSON.parse(checkRes.stderr);
    assert.equal(body.status, "invalid");
    assert.ok(body.errorCount >= 10);
    assert.ok(Array.isArray(body.issues));
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("report-time 修复传统干支/流月词组误伤，且 100-seed 属性测试保证真实细分预测零绕过", () => {
  const evMonth = contextFor(birth, [2026], undefined, "month");
  const safePhrases = [
    "在2026年八字流月中需要结合本命和大运来看，仅作条件性参考。",
    "申月中藏有庚、壬、戊三干，是否透出须结合全局判断。",
    "寅月初春虽木气初生，但余寒尚存，不直接等同身强。",
    "巳月初夏火势渐旺、申月初秋转凉、亥月初冬转寒，均属季节背景。",
    "在闰月中需要注明1–15日归上月、16日起归下月与整月归上月的流派分歧。",
    "在农历月中与节气月中边界不同，不可混为一谈。",
  ];
  for (const text of safePhrases) {
    assert.equal(checkAnswer(text, evMonth, "2026-09-28").status, "valid", `should allow domain phrase: ${text}`);
  }

  const forbidden = [
    "2026年3月初会有机会。",
    "预计月中适合签约。",
    "这个月中会有结果。",
    "下个月初可以行动。",
    "下月适合签约。",
    "上月运势转强。",
    "2026年寅月初会升职。",
    "5月中财运会转好。",
    "月初需要留意签单。",
    "月底会有好消息。",
    "2026年上半年适合跳槽。",
  ];
  for (const text of forbidden) {
    assert.throws(
      () => validateReportTemporalText(text, "probe", [2026], 2026, { role: "prose", asOfDate: "2026-09-28", birth }),
      (err: unknown) => err instanceof InputError && err.code === "UNSUPPORTED_TIME_GRANULARITY",
      `must still reject subannual expression: ${text}`,
    );
  }

  // 100 seeds: 任何允许的干支/流月词组拼接真实细分时间，仍必被拦截。
  let state = 0x76303301;
  const next = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
  for (let seed = 0; seed < 100; seed += 1) {
    const ok = safePhrases[Math.floor(next() * safePhrases.length)]!;
    const bad = forbidden[Math.floor(next() * forbidden.length)]!;
    const combined = next() < 0.5 ? `${ok}${bad}` : `${bad}${ok}`;
    assert.throws(
      () => validateReportTemporalText(combined, "prop", [2026], 2026, { role: "prose", asOfDate: "2026-09-28", birth }),
      (err: unknown) => err instanceof InputError && err.code === "UNSUPPORTED_TIME_GRANULARITY",
      `seed=${seed} must not bypass: ${combined}`,
    );
  }
});

test("ziwei-palace-scope: 扩展核对流年命宫与大限命/官/财/夫落宫及三方四正", () => {
  const ev = contextFor(birth, [2026]);
  const scope = ziweiScopes(ev).get(ev.candidateIds[0]!)!;
  const dec = scope.decadalScopes![0]!;
  const decCareer = scope.palaces.find((p) => dec.palaceNames[p.index] === "官禄")!;
  const decInside = scope.palaces.find((p) => p.index === decCareer.surroundedIndices[1])!;
  const decOutside = scope.palaces.find((p) => !decCareer.surroundedIndices.includes(p.index) && p.majorStars.length)!;
  const wrongPalace = scope.palaces.find((p) => p.index !== decCareer.index)!;

  // 合法大限段落通过（年份形式与区间形式）
  assertZiweiPalaceScope(
    `2026年大限官禄落本命${decCareer.name}（${decCareer.branch}），三方四正连${decInside.name}${decInside.branch}。`,
    scope,
    "dec-year",
  );
  assertZiweiPalaceScope(
    `2022—2031大限官禄落本命${decCareer.name}（${decCareer.branch}），三方四正连${decInside.name}${decInside.branch}。`,
    scope,
    "dec-range",
  );
  // 段首大限落宫写错被拒
  assert.throws(
    () => assertZiweiPalaceScope(`2026年大限官禄落本命${wrongPalace.name}（${wrongPalace.branch}）。`, scope, "dec-wrong"),
    { code: "PALACE_SCOPE_MISMATCH" },
  );
  // 大限段内引用三方四正之外宫位被拒
  assert.throws(
    () => assertZiweiPalaceScope(`2026年大限官禄落本命${decCareer.name}（${decCareer.branch}），另见${decOutside.name}${decOutside.majorStars[0]!.name}。`, scope, "dec-out"),
    { code: "PALACE_SCOPE_MISMATCH" },
  );
  // 流年命宫同样受核对
  const yearLife = scope.palaces.find((p) => scope.yearly[0]!.palaceNames[p.index] === "命宫")!;
  const lifeOutside = scope.palaces.find((p) => !yearLife.surroundedIndices.includes(p.index) && p.majorStars.length)!;
  assert.throws(
    () => assertZiweiPalaceScope(`2026年流年命宫落本命${yearLife.name}（${yearLife.branch}），另见${lifeOutside.name}${lifeOutside.majorStars[0]!.name}。`, scope, "year-life"),
    { code: "PALACE_SCOPE_MISMATCH" },
  );
});

test("answer-audit: 识别阳刃格/月劫格/调候触发词，并接受 v4 新事实作为依据", () => {
  const ev = contextFor(birth, [2026]);
  const c = ev.candidateIds[0]!;
  // 含“调候”或“阳刃格”的句子漏登记必被拦截
  const gapAudit = {
    schema: "whoami.answer-audit.v1",
    evidenceId: ev.evidenceId,
    answer: "日主丙火生于申月。调候层面目前只确认壬水进入复核候选，尚未定论。",
    claims: [
      { text: "日主丙火生于申月。", kinds: ["fact"], stance: "fact-restatement", factRefs: [`${c}.bazi.dayMaster`] },
    ],
  };
  assert.throws(() => checkAnswer(gapAudit.answer, ev, undefined, gapAudit), { code: "AUDIT_COVERAGE_GAP" });

  // 引用 v4 natalSupplement + decadalScopes 可正常通过审计
  const okAudit = {
    schema: "whoami.answer-audit.v1",
    evidenceId: ev.evidenceId,
    answer: "调候层面目前只确认壬水进入复核候选，尚未定论。2026年大限官禄落本命福德（申），暂作条件性参考。",
    claims: [
      {
        text: "调候层面目前只确认壬水进入复核候选，尚未定论。",
        kinds: ["pattern"],
        stance: "conditional",
        factRefs: [`${c}.bazi.natalSupplement`],
      },
      {
        text: "2026年大限官禄落本命福德（申），暂作条件性参考。",
        kinds: ["timing", "palace"],
        stance: "conditional",
        factRefs: [`${c}.ziwei.decadalScopes`],
      },
    ],
  };
  assert.equal(checkAnswer(okAudit.answer, ev, undefined, okAudit).status, "valid");
});

test("diagnoseReport 数学一致性：合法报告返回 valid，注入违例必返回 invalid 且包含对应错误码", () => {
  const ev = contextFor(birth, [2024, 2025, 2026, 2027, 2028], "whoami.evidence.v1");
  const report = JSON.parse(readFileSync("examples/report.json", "utf8"));
  report.chartId = ev.chartId;
  report.evidenceId = ev.evidenceId;
  validateReport(report, ev);
  assert.deepEqual(diagnoseReport(report, ev), { status: "valid", issues: [] });

  // 同时注入两处独立错误，diagnoseReport 须一次都报出
  const broken = structuredClone(report);
  broken.sections[0].claims[0].text = "2026年你一定会升职。";
  broken.assertions.push({ factRef: `${ev.candidateIds[0]}.bazi.dayMaster`, value: "错日主" });
  const diag = diagnoseReport(broken, ev);
  assert.equal(diag.status, "invalid");
  assert.ok(diag.issues.some((i) => i.code === "UNSAFE_REPORT_CLAIM"));
  assert.ok(diag.issues.some((i) => i.code === "FACT_MISMATCH"));

  // 兜底完备性：即便是跨主题重复叙事等全局不变量，diagnoseReport 也绝不漏报。
  const dup = structuredClone(report);
  for (const field of ["conclusion", "counterReview", "conditions", "alternatives"])
    dup.baziReasoning[1][field] = dup.baziReasoning[0][field];
  const diagDup = diagnoseReport(dup, ev);
  assert.equal(diagDup.status, "invalid");
  assert.ok(diagDup.issues.some((i) => i.code === "DUPLICATE_REASONING_NARRATIVE"));
});
