import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import iztro from "iztro";
import { BRANCHES, buildChart, STEMS } from "../src/chart.js";
import { buildEvidence, contextFor } from "../src/evidence.js";
import {
  allClimateIndexEntries,
  baziClimateIndex,
  lookupClimateIndex,
} from "../src/bazi-climate.js";
import {
  mutagensForSchool,
  ZIWEI_MUTAGEN_SCHOOLS,
  ziweiMutagenSchoolDiff,
} from "../src/ziwei-schools.js";
import { renderBrief } from "../src/brief.js";
import { pairBirths, renderPairMarkdown } from "../src/pair.js";
import { renderPairHtml } from "../src/render-pair-html.js";
import { renderHtml } from "../src/render-html.js";

const birthA = JSON.parse(readFileSync("examples/birth.json", "utf8"));
const birthB = {
  ...birthA,
  date: "1995-11-08",
  time: "14:20:00",
  place: "合成伴侣测试点（东经116.4度）",
  longitude: 116.4,
  gender: "male" as const,
};
const boundary = JSON.parse(readFileSync("examples/acceptance/boundary/birth.json", "utf8"));

function runCli(args: string[], stdin?: string) {
  return spawnSync(process.execPath, ["--import", "tsx", "src/cli.ts", ...args], {
    encoding: "utf8",
    input: stdin,
  });
}

test("bazi-climate: 120 组十干十二月令完整覆盖，严格区分丙申扫描核验与 119 组传统共识索引", () => {
  const all = allClimateIndexEntries();
  assert.equal(all.length, 120);
  const verified = all.filter((e) => e.scanVerified);
  assert.equal(verified.length, 1);
  assert.equal(verified[0]!.dayMaster, "丙");
  assert.equal(verified[0]!.monthBranch, "申");
  assert.equal(verified[0]!.provenanceTier, "scan-verified-1926");
  assert.equal(verified[0]!.reference, "references/climate.md");

  for (const dm of STEMS) {
    for (const mb of BRANCHES) {
      const entry = lookupClimateIndex(dm, mb);
      assert.ok(entry, `missing climate entry for ${dm}${mb}`);
      assert.ok(entry.primaryStems.length >= 1);
      for (const s of [...entry.primaryStems, ...entry.secondaryStems, ...entry.counterCheckStems])
        assert.ok(STEMS.includes(s), `invalid stem ${s} in ${dm}${mb}`);
      if (!(dm === "丙" && mb === "申")) {
        assert.equal(entry.scanVerified, false);
        assert.equal(entry.provenanceTier, "traditional-consensus-index");
        assert.equal(entry.reference, null);
      }
    }
  }

  // 实盘检验：examples/birth.json（庚辰 甲申 丙午 庚寅）-> 丙申，壬仅藏于申、戊仅藏于辰申寅
  const chartA = buildChart(birthA, [2026]);
  assert.equal(chartA.status, "ready");
  const ciA = baziClimateIndex(chartA.candidates[0]!.bazi);
  assert.equal(ciA.scanVerified, true);
  assert.equal(ciA.judgment, "unresolved");
  assert.equal(ciA.primaryCandidates[0]!.stem, "壬");
  assert.equal(ciA.primaryCandidates[0]!.status, "hidden-only");
  assert.equal(ciA.counterChecks[0]!.stem, "戊");
  assert.equal(ciA.counterChecks[0]!.status, "hidden-only");

  // 非丙申实盘检验（癸日亥月）-> scanVerified=false
  const chartB = buildChart(birthB, [2026]);
  assert.equal(chartB.status, "ready");
  const ciB = baziClimateIndex(chartB.candidates[0]!.bazi);
  assert.equal(ciB.dayMaster, "癸");
  assert.equal(ciB.monthBranch, "亥");
  assert.equal(ciB.scanVerified, false);
  assert.equal(ciB.provenanceTier, "traditional-consensus-index");
  assert.equal(ciB.judgment, "unresolved");
});

test("ziwei-schools: 四流派十干四化表精确对齐 iztro 与传统分歧干，自动检测生年/大限/流年敏感度", () => {
  for (const stem of STEMS) {
    const iz = iztro.util.getMutagensByHeavenlyStem(stem as any);
    assert.deepEqual([...mutagensForSchool("iztro", stem)], [...iz], `iztro mismatch on ${stem}`);
  }
  assert.deepEqual(mutagensForSchool("zhongzhou", "庚"), ["太阳", "武曲", "天府", "天同"]);
  assert.deepEqual(mutagensForSchool("zhongzhou", "壬"), ["天梁", "紫微", "天府", "武曲"]);
  assert.deepEqual(mutagensForSchool("beipai", "庚"), ["太阳", "武曲", "天同", "天相"]);
  assert.deepEqual(mutagensForSchool("quanshu", "戊"), ["贪狼", "太阴", "太阳", "天机"]);
  assert.equal(ZIWEI_MUTAGEN_SCHOOLS.length, 4);

  // examples/birth.json：2000 庚辰年生、2022-2031 庚辰大限、2028 戊申流年 -> 均有分歧干！
  const chartA = buildChart(birthA, [2026, 2028]);
  assert.equal(chartA.status, "ready");
  const diffA = ziweiMutagenSchoolDiff(chartA.candidates[0]!.ziwei);
  assert.equal(diffA.allActiveLayersIdentical, false);
  const originDiff = diffA.divergentLayers.find((l) => l.layer === "origin");
  assert.ok(originDiff && originDiff.stem === "庚");
  const keSlot = originDiff!.divergentSlots.find((s) => s.mutagen === "科")!;
  assert.equal((keSlot.bySchool as any).iztro.star, "太阴");
  assert.equal((keSlot.bySchool as any).zhongzhou.star, "天府");
  assert.equal((keSlot.bySchool as any).beipai.star, "天同");
  const jiSlot = originDiff!.divergentSlots.find((s) => s.mutagen === "忌")!;
  assert.equal((jiSlot.bySchool as any).iztro.star, "天同");
  assert.equal((jiSlot.bySchool as any).beipai.star, "天相");
  const y2028Diff = diffA.divergentLayers.find((l) => l.layer === "yearly" && l.stem === "戊");
  assert.ok(y2028Diff, "2028 戊年应触发全书异文分歧");

  // 非分歧干场景（1995 乙亥年，2026 丙午年，大限干非戊/庚/壬时）
  const chartB = buildChart(birthB, [2026]);
  assert.equal(chartB.status, "ready");
  const diffB = ziweiMutagenSchoolDiff(chartB.candidates[0]!.ziwei);
  assert.equal(diffB.divergentLayers.some((l) => l.layer === "origin"), false);
  assert.equal(diffB.divergentLayers.some((l) => l.layer === "yearly"), false);
});

test("evidence v6: 相对冻结 v5 只增不删，brief 呈现调候索引与流派差异", () => {
  const v5 = contextFor(birthA, [2026], "whoami.evidence.v5");
  const v6 = contextFor(birthA, [2026]);
  assert.equal(v6.schema, "whoami.evidence.v6");
  const cid = v6.candidateIds[0]!;
  for (const suffix of ["bazi.climateIndex", "ziwei.mutagenSchoolDiff"]) {
    assert.ok(v6.facts.some((f) => f.id === `${cid}.${suffix}`), `v6 missing ${suffix}`);
    assert.ok(!v5.facts.some((f) => f.id === `${cid}.${suffix}`), `v5 must not contain ${suffix}`);
  }
  const baziRule = v6.rules.find((r) => r.id === `${cid}.R-bazi-structure`)!;
  assert.ok(baziRule.factRefs.includes(`${cid}.bazi.climateIndex`));
  const zwRule = v6.rules.find((r) => r.id === `${cid}.R-ziwei-transformations`)!;
  assert.ok(zwRule.factRefs.includes(`${cid}.ziwei.mutagenSchoolDiff`));

  // 月度粒度相对年度仍只增两条月度事实
  const v6Year = contextFor(birthA, [2025], "whoami.evidence.v6", "year");
  const v6Month = contextFor(birthA, [2025], "whoami.evidence.v6", "month");
  const yearIds = new Set(v6Year.facts.map((f) => f.id));
  const added = v6Month.facts.filter((f) => !yearIds.has(f.id)).map((f) => f.id.split(".").slice(1).join("."));
  assert.deepEqual(added.sort(), ["bazi.monthlyCycles", "ziwei.monthly"]);

  const chart = buildChart(birthA, [2026]);
  const md = renderBrief(chart, v6, "combined");
  assert.match(md, /120 组调候索引（1926扫描本核验/);
  assert.match(md, /紫微四化流派差异/);
});

test("pair 双人合盘：确定性交叉互动、四化互飞、多候选显式选择、离线 HTML 与 XSS 免疫", () => {
  const paired = pairBirths(birthA, birthB, [2026, 2027], {
    labelA: "小红",
    labelB: "小明",
    ziweiSchool: "zhongzhou",
  });
  assert.equal(paired.status, "paired");
  assert.equal(paired.schema, "whoami.pair.v1");
  assert.equal(paired.judgment, "unresolved");
  assert.equal(paired.ziweiSchool.id, "zhongzhou");
  assert.equal(paired.baziCross.dayMasterPair.stemA, "丙");
  assert.equal(paired.baziCross.dayMasterPair.stemB, "癸");
  assert.equal(paired.baziCross.dayMasterPair.bSeenByA, "正官");
  assert.equal(paired.baziCross.dayMasterPair.aSeenByB, "正财");
  assert.equal(paired.baziCross.sharedYearly.length, 2);
  assert.equal(paired.ziweiCross.originCrossFlying.aOriginIntoB.length, 4);
  // 中州派 2000 庚年生年科为天府
  const aKe = paired.ziweiCross.originCrossFlying.aOriginIntoB.find((x) => x.mutagen === "科")!;
  assert.equal(aKe.star, "天府");
  assert.equal(paired.ziweiCross.palaceComparison.length, 6);

  const md = renderPairMarkdown(paired);
  assert.match(md, /whoami 双人结构对照（小红 × 小明）/);
  assert.match(md, /中州派/);
  assert.match(md, /不计算合盘分数/);

  // 多候选不得静默自动选盘
  const ambig = pairBirths(birthA, boundary, [2026]);
  assert.equal(ambig.status, "needs-selection");
  assert.throws(() => renderPairHtml(ambig));
  const explicit = pairBirths(birthA, boundary, [2026], {
    bCandidate: ambig.b.candidates[0]!.id,
  });
  assert.equal(explicit.status, "paired");

  // 缺时辰返回 needs-input
  const missing = pairBirths({ ...birthA, time: null }, birthB, [2026]);
  assert.equal(missing.status, "needs-input");

  // 离线双盘 HTML：严格 CSP、零外链、合法 JS 与 XSS 转义
  const xss = '</script><img src=x onerror=alert(1)>';
  const xssPaired = pairBirths(
    { ...birthA, place: xss },
    birthB,
    [2026],
    { labelA: `甲${xss}`, labelB: "乙" },
  );
  const html = renderPairHtml(xssPaired);
  assert.match(html, /^<!DOCTYPE html>/);
  assert.match(html, /Content-Security-Policy" content="default-src 'none'/);
  assert.ok(!html.includes("<img src=x"));
  assert.ok(!/<(?:script|img|iframe)[^>]+src=/iu.test(html));
  const scripts = [...html.matchAll(/<script(?:[^>]*)>([\s\S]*?)<\/script>/gu)];
  assert.equal(scripts.length, 2);
  assert.ok(!/https?:\/\//iu.test(scripts[1]![1]!));
  assert.doesNotThrow(() => new Function(scripts[1]![1]!));
  const parsed = JSON.parse(scripts[0]![1]!);
  assert.equal(parsed.a.label, `甲${xss}`);

  // CLI: md / json / html / needs-selection exit 2 / dual-stdin exit 1
  const cliMd = runCli([
    "pair", "--a", "examples/birth.json", "--b", "-", "--years", "2026", "--ziwei-school", "beipai",
  ], JSON.stringify(birthB));
  assert.equal(cliMd.status, 0, cliMd.stderr);
  assert.match(cliMd.stdout, /北派/);

  const cliHtml = runCli([
    "pair", "--a", "examples/birth.json", "--b", "-", "--years", "2026", "--format", "html",
  ], JSON.stringify(birthB));
  assert.equal(cliHtml.status, 0, cliHtml.stderr);
  assert.match(cliHtml.stdout, /^<!DOCTYPE html>/);

  const cliNeedSel = runCli([
    "pair", "--a", "examples/birth.json", "--b", "examples/acceptance/boundary/birth.json", "--years", "2026",
  ]);
  assert.equal(cliNeedSel.status, 2);

  const cliDual = runCli(["pair", "--a", "-", "--b", "-"], "{}");
  assert.equal(cliDual.status, 1);
  assert.match(cliDual.stderr, /INVALID_ARGUMENT/);
});

test("render-html 2.0: 含四化流派切换器、宫干飞化 SVG 轨迹开关与 120 组调候卡，仍零外链且语法合法", () => {
  const chart = buildChart(birthA, [2026]);
  const ev = buildEvidence(chart);
  const html = renderHtml(chart, ev, { ziweiSchool: "zhongzhou" });
  assert.match(html, /zw-fly-svg/);
  assert.match(html, /飞化连线/);
  assert.match(html, /调候索引/);
  const scripts = [...html.matchAll(/<script(?:[^>]*)>([\s\S]*?)<\/script>/gu)];
  assert.equal(scripts.length, 2);
  assert.ok(!/https?:\/\//iu.test(scripts[1]![1]!));
  assert.doesNotThrow(() => new Function(scripts[1]![1]!));
  const payload = JSON.parse(scripts[0]![1]!);
  assert.equal(payload.meta.defaultZiweiSchool, "zhongzhou");
  assert.equal(payload.meta.ziweiSchools.length, 4);
  assert.ok(payload.candidates[0].bazi.climateIndex);
  assert.ok(payload.candidates[0].ziwei.mutagenSchoolDiff);

  const cliSchool = runCli([
    "render-html", "--input", "examples/birth.json", "--years", "2026", "--ziwei-school", "beipai",
  ]);
  assert.equal(cliSchool.status, 0, cliSchool.stderr);
  assert.match(cliSchool.stdout, /"defaultZiweiSchool":"beipai"/);

  const cliBadSchool = runCli([
    "render-html", "--input", "examples/birth.json", "--years", "2026", "--ziwei-school", "unknown-school",
  ]);
  assert.equal(cliBadSchool.status, 1);
  assert.match(cliBadSchool.stderr, /INVALID_ARGUMENT/);
});
