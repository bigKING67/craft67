import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { buildChart } from "../src/chart.js";
import { buildEvidence, contextFor } from "../src/evidence.js";
import { baziNatalStructure } from "../src/bazi-supplement.js";
import { ziweiStructuralClues } from "../src/ziwei-supplement.js";
import { buildBriefData, renderBrief } from "../src/brief.js";
import { inspectAnswerAudit } from "../src/answer-audit.js";
import { checkAnswer } from "../src/answer-check.js";
import { escapeHtml, renderHtml, safeJsonForHtml } from "../src/render-html.js";
import {
  diagnoseReport,
  renderReport,
  reportTemplate,
  validateReport,
} from "../src/report.js";
import { diagnoseReport as directDiagnose } from "../src/report-diagnose.js";
import { renderReport as directRender } from "../src/report-render.js";

const birth = JSON.parse(readFileSync("examples/birth.json", "utf8"));
const boundary = JSON.parse(readFileSync("examples/acceptance/boundary/birth.json", "utf8"));
const exampleReport = JSON.parse(readFileSync("examples/report.json", "utf8"));

function runCli(args: string[], stdin?: string) {
  return spawnSync(process.execPath, ["--import", "tsx", "src/cli.ts", ...args], {
    encoding: "utf8",
    input: stdin,
  });
}

test("baziNatalStructure: 天干五合/四冲与七项古典神煞精确确定性派生", () => {
  const chart = buildChart(birth, [2026]);
  assert.equal(chart.status, "ready");
  const c = chart.candidates[0]!;
  // examples/birth.json: 庚辰 甲申 丙午 庚寅
  const st = baziNatalStructure(c.bazi);
  const clashes = st.stemRelations.filter((r) => r.kind === "冲");
  assert.equal(clashes.length, 2);
  assert.ok(clashes.some((r) => r.stems === "庚甲" && r.positions.join("-") === "year-month" && r.adjacent === true && !r.involvesDayMaster));
  assert.ok(clashes.some((r) => r.stems === "甲庚" && r.positions.join("-") === "month-hour" && r.adjacent === false && !r.involvesDayMaster));

  const findStar = (name: string, basisSub?: string) =>
    st.classicalStars.find((s) => s.name === name && (!basisSub || s.basis.includes(basisSub)));
  assert.deepEqual(findStar("阳刃")?.hitPositions, [{ position: "day", branch: "午" }]);
  assert.deepEqual(findStar("文昌")?.hitPositions, [{ position: "month", branch: "申" }]);
  assert.deepEqual(findStar("驿马", "年支")?.hitPositions, [{ position: "hour", branch: "寅" }]);
  assert.deepEqual(findStar("驿马", "日支")?.hitPositions, [{ position: "month", branch: "申" }]);
  assert.deepEqual(findStar("华盖", "年支")?.hitPositions, [{ position: "year", branch: "辰" }]);

  // 合成四柱验证天干五合（含日主）与禄神/天乙/桃花
  const syntheticBazi = {
    ...c.bazi,
    dayMaster: "甲",
    pillars: [
      { ...c.bazi.pillars[0]!, position: "year" as const, stem: "丁", branch: "卯", value: "丁卯" },
      { ...c.bazi.pillars[1]!, position: "month" as const, stem: "壬", branch: "寅", value: "壬寅" },
      { ...c.bazi.pillars[2]!, position: "day" as const, stem: "甲", branch: "子", value: "甲子" },
      { ...c.bazi.pillars[3]!, position: "hour" as const, stem: "己", branch: "未", value: "己未" },
    ],
  };
  const syn = baziNatalStructure(syntheticBazi);
  const combines = syn.stemRelations.filter((r) => r.kind === "五合");
  assert.ok(combines.some((r) => r.stems === "丁壬" && r.transformElement === "木" && r.adjacent && !r.involvesDayMaster));
  assert.ok(combines.some((r) => r.stems === "甲己" && r.transformElement === "土" && r.adjacent && r.involvesDayMaster));
  assert.ok(syn.classicalStars.some((s) => s.name === "禄神" && s.hitPositions.some((h) => h.position === "month" && h.branch === "寅")));
  assert.ok(syn.classicalStars.some((s) => s.name === "天乙贵人" && s.basis.includes("日干") && s.hitPositions.some((h) => h.position === "hour" && h.branch === "未")));
  assert.ok(syn.classicalStars.some((s) => s.name === "桃花（咸池）" && s.hitPositions.some((h) => h.position === "day" && h.branch === "子")));
});

test("ziweiStructuralClues: 夹宫与三方四正线索精确检出且恒标 unresolved", () => {
  const chart = buildChart(birth, [2026]);
  assert.equal(chart.status, "ready");
  const baseZiwei = chart.candidates[0]!.ziwei;
  const realClues = ziweiStructuralClues(baseZiwei);
  assert.ok(Array.isArray(realClues.flankingClues));
  assert.ok(Array.isArray(realClues.sanfangClues));
  assert.equal(realClues.judgment, "unresolved");
  assert.ok(realClues.flankingClues.length > 0);

  // 合成 12 宫覆盖羊陀夹、双禄夹、三奇嘉会、双禄交流、禄逢煞忌、杀破狼、紫府、机月同梁、日月庙旺
  const makeBlank = () =>
    baseZiwei.palaces.map((p) => ({
      ...p,
      majorStars: [] as typeof p.majorStars,
      minorStars: [] as typeof p.minorStars,
      adjectiveStars: [] as typeof p.adjectiveStars,
    }));
  const star = (name: string, brightness = "", mutagen = "") => ({ name, brightness, mutagen });

  // 场景 A：以真实命宫 index 构造羊陀夹/双禄夹/三奇嘉会/双禄交流/禄逢煞忌/杀破狼/紫府
  const pA = makeBlank();
  const lifeIdx = pA.find((p) => p.name === "命宫")!.index;
  const prevIdx = (lifeIdx + 11) % 12;
  const nextIdx = (lifeIdx + 1) % 12;
  const tri1 = (lifeIdx + 4) % 12;
  const tri2 = (lifeIdx + 8) % 12;
  const oppIdx = (lifeIdx + 6) % 12;
  pA[lifeIdx]!.majorStars = [star("紫微", "庙", "禄"), star("七杀", "旺")];
  pA[prevIdx]!.minorStars = [star("擎羊"), star("禄存")];
  pA[nextIdx]!.minorStars = [star("陀罗")];
  pA[nextIdx]!.majorStars = [star("天相", "庙", "禄")];
  pA[tri1]!.majorStars = [star("天府", "庙", "权"), star("破军", "旺")];
  pA[tri1]!.minorStars = [star("禄存")];
  pA[tri2]!.majorStars = [star("贪狼", "庙", "科")];
  pA[oppIdx]!.majorStars = [star("廉贞", "平", "忌")];
  const synA = ziweiStructuralClues({ ...baseZiwei, palaces: pA });
  assert.equal(synA.judgment, "unresolved");
  const flankKinds = synA.flankingClues.filter((f) => f.palaceIndex === lifeIdx).map((f) => f.kind);
  assert.ok(flankKinds.includes("yang-tuo"));
  assert.ok(flankKinds.includes("double-lu"));
  const lifeSanfang = synA.sanfangClues.filter((s) => s.anchorPalace === "命宫").map((s) => s.id);
  assert.ok(lifeSanfang.includes("san-qi-jia-hui"));
  assert.ok(lifeSanfang.includes("double-lu-meet"));
  assert.ok(lifeSanfang.includes("lu-meets-disruptor"));
  assert.ok(lifeSanfang.includes("sha-po-lang"));
  assert.ok(lifeSanfang.includes("zi-fu-sanfang"));

  // 场景 B：命宫三方四正验证机月同梁 + 日月庙旺
  const pB = makeBlank();
  pB[lifeIdx]!.majorStars = [star("天机", "庙"), star("太阳", "庙")];
  pB[tri1]!.majorStars = [star("太阴", "旺"), star("天同", "庙")];
  pB[oppIdx]!.majorStars = [star("天梁", "庙")];
  const synB = ziweiStructuralClues({ ...baseZiwei, palaces: pB });
  assert.equal(synB.judgment, "unresolved");
  const lifeSanfangB = synB.sanfangClues.filter((s) => s.anchorPalace === "命宫").map((s) => s.id);
  assert.ok(lifeSanfangB.includes("ji-yue-tong-liang"));
  assert.ok(lifeSanfangB.includes("sun-moon-bright"));
});

test("evidence v5: 相对冻结 v4 只增不删，并保持月度粒度纯净扩展", () => {
  const v4 = contextFor(birth, [2026], "whoami.evidence.v4");
  const v5 = contextFor(birth, [2026], "whoami.evidence.v5");
  assert.equal(v5.schema, "whoami.evidence.v5");
  const cid = v5.candidateIds[0]!;
  for (const suffix of ["bazi.natalStructure", "ziwei.structuralClues"]) {
    assert.ok(v5.facts.some((f) => f.id === `${cid}.${suffix}`), `v5 missing ${suffix}`);
    assert.ok(!v4.facts.some((f) => f.id === `${cid}.${suffix}`), `v4 must not contain ${suffix}`);
  }
  const baziStructRule = v5.rules.find((r) => r.id === `${cid}.R-bazi-structure`)!;
  assert.ok(baziStructRule.factRefs.includes(`${cid}.bazi.natalStructure`));
  const ziweiCareerRule = v5.rules.find((r) => r.id === `${cid}.R-ziwei-事业`)!;
  assert.ok(ziweiCareerRule.factRefs.includes(`${cid}.ziwei.structuralClues`));

  // 月度粒度相对年度仍只增两条月度事实
  const v5Year = contextFor(birth, [2025], "whoami.evidence.v5", "year");
  const v5Month = contextFor(birth, [2025], "whoami.evidence.v5", "month");
  const yearIds = new Set(v5Year.facts.map((f) => f.id));
  const added = v5Month.facts.filter((f) => !yearIds.has(f.id)).map((f) => f.id.split(".").slice(1).join("."));
  assert.deepEqual(added.sort(), ["bazi.monthlyCycles", "ziwei.monthly"]);
});

test("brief 多候选差异矩阵与 v5 结构线索渲染", () => {
  const singleChart = buildChart(birth, [2026]);
  const singleEv = buildEvidence(singleChart);
  const singleJson = buildBriefData(singleChart, singleEv, "combined");
  assert.equal(singleJson.candidateDiff, undefined);
  const singleMd = renderBrief(singleChart, singleEv, "combined");
  assert.match(singleMd, /本命天干关系/);
  assert.match(singleMd, /经典神煞落位/);
  assert.match(singleMd, /紫微夹宫与结构组合线索/);

  const multiChart = buildChart(boundary, [2026, 2027, 2028]);
  assert.equal(multiChart.status, "ambiguous");
  const multiEv = buildEvidence(multiChart);
  const multiJson = buildBriefData(multiChart, multiEv, "combined");
  assert.ok(multiJson.candidateDiff);
  assert.ok(multiJson.candidateDiff!.bazi);
  assert.ok(multiJson.candidateDiff!.bazi!.differingPillars.length >= 1);
  assert.ok(multiJson.candidateDiff!.ziwei);
  assert.equal(multiJson.candidateDiff!.ziwei!.lifePalaceSummaries.length, multiChart.candidates.length);
  const multiMd = renderBrief(multiChart, multiEv, "combined");
  assert.match(multiMd, /## 多候选共同点与差异速览/);
});

test("audit-inspect 库与 CLI：预检触发句与合法 factRefs，骨架默认不自动通过直到宿主填写", () => {
  const ev = contextFor(birth, [2026]);
  const cid = ev.candidateIds[0]!;
  const unhedged = "2026年事业上因身弱且属阳刃格，工作变动明显。";
  const ins1 = inspectAnswerAudit(unhedged, ev);
  assert.equal(ins1.schema, "whoami.answer-audit-inspect.v1");
  assert.equal(ins1.triggeredSentenceCount, 1);
  assert.equal(ins1.unhedgedSentenceCount, 1);
  assert.equal(ins1.sentences[0]!.hedgeIssue, true);
  assert.ok(ins1.availableFactRefsByCandidate[cid]!.pattern.includes(`${cid}.bazi.natalStructure`));
  // 防橡皮图章：直接把 skeleton 交给 checkAnswer 必须失败
  assert.throws(() => checkAnswer(unhedged, ev, undefined, ins1.skeleton));

  // 宿主补全限定语 + 显式填写 stance 与 factRefs 后通过
  const hedged = "2026年事业上因身弱与阳刃格前提未决，建议先核对现实条件。";
  const ins2 = inspectAnswerAudit(hedged, ev);
  assert.equal(ins2.unhedgedSentenceCount, 0);
  // 即使答复本身已含限定语，未填写的 skeleton 仍必须被 checkAnswer 拒绝（防橡皮图章）
  assert.throws(() => checkAnswer(hedged, ev, undefined, ins2.skeleton));
  const filledAudit = {
    ...ins2.skeleton,
    claims: ins2.skeleton.claims.map((c) => ({
      ...c,
      stance: "unresolved",
      factRefs: Array.from(
        new Set(
          c.kinds.flatMap((k) => [
            ins2.availableFactRefsByCandidate[cid]![k]?.[0] ?? `${cid}.bazi.month`,
          ]),
        ),
      ),
    })),
  };
  const checked = checkAnswer(hedged, ev, undefined, filledAudit);
  assert.equal(checked.status, "valid");
  assert.deepEqual(checked.audit, { claims: 1, unitsCovered: 1 });

  // CLI: stdin 正常读取、双 stdin 拒绝、needs-input 退出 2
  const cliOk = runCli(["audit-inspect", "--input", "examples/birth.json", "--years", "2026", "--text", "-"], hedged);
  assert.equal(cliOk.status, 0, cliOk.stderr);
  assert.equal(JSON.parse(cliOk.stdout).schema, "whoami.answer-audit-inspect.v1");

  const cliDualStdin = runCli(["audit-inspect", "--input", "-", "--text", "-"], hedged);
  assert.equal(cliDualStdin.status, 1);
  assert.match(cliDualStdin.stderr, /INVALID_ARGUMENT/);

  const unknownTime = { ...birth, time: null };
  const cliNeedsInput = runCli(["audit-inspect", "--input", "-", "--text", "examples/birth.json"], JSON.stringify(unknownTime));
  assert.equal(cliNeedsInput.status, 2);
});

test("render-html: 离线零外链、严格 CSP、JS 语法合法、支持多候选与报告、防御 XSS 且 fail-closed", () => {
  const chart = buildChart(birth, [2026]);
  const ev = buildEvidence(chart);
  const html = renderHtml(chart, ev, { mode: "combined" });
  assert.match(html, /^<!DOCTYPE html>/);
  assert.match(html, /Content-Security-Policy" content="default-src 'none'/);
  // 零外部资源引用
  assert.ok(!/<(?:script|img|iframe)[^>]+src=/iu.test(html));
  assert.ok(!/<link[^>]+href=/iu.test(html));
  assert.ok(!/@import|fetch\(|XMLHttpRequest/iu.test(html));

  const scripts = [...html.matchAll(/<script(?:[^>]*)>([\s\S]*?)<\/script>/gu)];
  assert.equal(scripts.length, 2);
  // 样式与可执行脚本段不得含任何 http(s)://
  const styleBlock = html.match(/<style>([\s\S]*?)<\/style>/u)![1]!;
  assert.ok(!/https?:\/\//iu.test(styleBlock));
  assert.ok(!/https?:\/\//iu.test(scripts[1]![1]!));
  // 客户端 JS 语法合法
  assert.doesNotThrow(() => new Function(scripts[1]![1]!));
  const payload = JSON.parse(scripts[0]![1]!);
  assert.equal(payload.schema, "whoami.html.v1");
  assert.equal(payload.meta.evidenceSchema, ev.schema);
  assert.equal(payload.candidates.length, 1);

  // 多候选 HTML 包含 candidateDiff
  const multiChart = buildChart(boundary, [2026, 2027, 2028]);
  const multiEv = buildEvidence(multiChart);
  const multiHtml = renderHtml(multiChart, multiEv);
  const multiData = JSON.parse(multiHtml.match(/<script type="application\/json" id="whoami-data">([\s\S]*?)<\/script>/u)![1]!);
  assert.equal(multiData.meta.status, "ambiguous");
  assert.ok(multiData.candidateDiff);

  // XSS 注入测试：在 place 与报告 title 中注入恶意 </script><img onerror=...>
  const xssPayload = '</script><img src=x onerror=alert(1)><svg/onload="alert(2)">';
  const xssBirth = { ...birth, place: xssPayload };
  const xssChart = buildChart(xssBirth, [2024, 2025, 2026, 2027, 2028]);
  const xssEvV1 = buildEvidence(xssChart, "whoami.evidence.v1");
  const xssReport = {
    ...exampleReport,
    chartId: xssEvV1.chartId,
    evidenceId: xssEvV1.evidenceId,
    title: `安全测试 ${xssPayload}`,
  };
  const xssHtml = renderHtml(xssChart, xssEvV1, { report: xssReport });
  // 不得出现未转义的 </script><img 或 <img src=x
  assert.ok(!xssHtml.includes("<img src=x"), "HTML must not contain raw injected <img> tag");
  assert.ok(!xssHtml.includes('<svg/onload='), "HTML must not contain raw injected <svg> tag");
  assert.ok(xssHtml.includes(escapeHtml(xssPayload)), "Title should contain HTML-escaped payload");
  const parsedXssData = JSON.parse(xssHtml.match(/<script type="application\/json" id="whoami-data">([\s\S]*?)<\/script>/u)![1]!);
  assert.equal(parsedXssData.meta.place, xssPayload);
  assert.equal(parsedXssData.report.title, `安全测试 ${xssPayload}`);
  assert.ok(!safeJsonForHtml({ a: "</script>" }).includes("</script>"));

  // Fail-closed：未校验通过的报告必须拒绝
  const invalidReport = { ...exampleReport, title: "今年必升职。" };
  assert.throws(() => renderHtml(chart, ev, { report: invalidReport }));

  // CLI 集成：基础渲染、带报告渲染、双 stdin 拒绝、needs-input 退出 2
  const cliBasic = runCli(["render-html", "--input", "examples/birth.json", "--years", "2026", "--mode", "ziwei"]);
  assert.equal(cliBasic.status, 0, cliBasic.stderr);
  assert.match(cliBasic.stdout, /^<!DOCTYPE html>/);

  const cliWithBadReport = runCli(["render-html", "--input", "examples/birth.json", "--years", "2026", "--report", "examples/report.json"]);
  assert.equal(cliWithBadReport.status, 1);

  const cliDual = runCli(["render-html", "--input", "-", "--report", "-"], "{}");
  assert.equal(cliDual.status, 1);
  assert.match(cliDual.stderr, /INVALID_ARGUMENT/);

  const cliNeeds = runCli(["render-html", "--input", "-"], JSON.stringify({ ...birth, time: null }));
  assert.equal(cliNeeds.status, 2);
});

test("report.ts 模块化重导出与直连模块完全等价", () => {
  assert.equal(diagnoseReport, directDiagnose);
  assert.equal(renderReport, directRender);
  const ev = contextFor(birth, [2026]);
  const tpl = reportTemplate(ev, "combined", { prefill: true });
  assert.ok(tpl.baziReasoning.some((r) => r.supportRefs.includes(`${ev.candidateIds[0]}.bazi.natalStructure`)));
  assert.ok(tpl.ziweiReasoning.some((r) => r.supportRefs.includes(`${ev.candidateIds[0]}.ziwei.structuralClues`)));
  assert.throws(() => validateReport(tpl, ev));
});

test("v0.4.1 真机浏览器与真实 E2E 实测回归：diagnoseReport 全量暴露 MISSING_REASONING_LINK、audit-inspect 标题与括号切分、brief 待核提示", () => {
  const ev = contextFor(birth, [2026]);
  const cid = ev.candidateIds[0]!;

  // 1. audit-inspect: 独立加粗小标题不误判，括号内分号不截断，更像/而非放行，且 skeleton 按自然段归并
  const multiParaDraft = [
    "1. **本命底图、旺衰与格局边界**",
    `2026年事业上（甲庚冲；未见合）更像是承压整理而非盲目扩张，身弱前提尚未确定。`,
    "",
    "### 2026 年（丙午）流年官禄与财帛",
    "2026年事业与财运变动需要结合现实条件，暂不构成确定结论。",
  ].join("\n");
  const ins = inspectAnswerAudit(multiParaDraft, ev);
  assert.equal(ins.unhedgedSentenceCount, 0);
  assert.equal(ins.skeleton.claims.length, 2); // 两段正文各 1 条，不重复拆成小标题

  // 2. diagnoseReport 一次性暴露多个不同位置的 MISSING_REASONING_LINK（带精确索引）
  const broken = reportTemplate(ev, "combined", { prefill: true }) as unknown as Record<string, any>;
  broken.timeReference = { asOfDate: "2026-12-17", timeZone: "Asia/Shanghai" };
  broken.sections[0].claims[0] = {
    text: "这里提到用神取舍与2026年变化，前提未决。",
    kind: "interpretation",
    factRefs: [`${cid}.bazi.month`, `${cid}.ziwei.base`],
    ruleRefs: [`${cid}.R-bazi-structure`, `${cid}.R-ziwei-事业`],
    reasoningRefs: [{ candidate: cid, topic: "strength" }],
    premiseStatus: "unresolved",
    conditions: "条件未决。",
    confidence: "low",
  };
  broken.sections[2].claims[0] = {
    text: "事业上旺衰与格局未定。",
    kind: "interpretation",
    factRefs: [`${cid}.bazi.month`],
    ruleRefs: [`${cid}.R-bazi-structure`],
    reasoningRefs: [],
    premiseStatus: "unresolved",
    conditions: "条件未决。",
    confidence: "low",
  };
  const diag = diagnoseReport(broken, ev);
  assert.equal(diag.status, "invalid");
  const linkIssues = diag.issues.filter((i) => i.code === "MISSING_REASONING_LINK");
  assert.ok(linkIssues.some((i) => i.location === "section.summary.claims[0]" && i.message.includes("selection")));
  assert.ok(linkIssues.some((i) => i.location === "section.summary.claims[0]" && i.message.includes("bazi-timing")));
  assert.ok(linkIssues.some((i) => i.location === "section.career.claims[0]" && i.message.includes("strength")));
  assert.ok(linkIssues.some((i) => i.location === "section.career.claims[0]" && i.message.includes("pattern")));

  // 3. brief 对 patternReview 已见显干保留（待核：...）提示
  const fastBirth = {
    ...birth,
    date: "1995-11-08",
    time: "14:20:00",
    gender: "male" as const,
  };
  const fastChart = buildChart(fastBirth, [2026]);
  const fastEv = buildEvidence(fastChart);
  const fastBrief = renderBrief(fastChart, fastEv, "bazi");
  assert.match(fastBrief, /待核：/);

  // 4. render-html 正确渲染生年四化数组与大限四化 transformations，无英文泄漏
  const html = renderHtml(buildChart(birth, [2024, 2025, 2026]), contextFor(birth, [2024, 2025, 2026]));
  assert.match(html, /ds\.transformations/);
  assert.match(html, /fmtUncertaintyRange/);
  assert.match(html, /落宫跳转/);
});
