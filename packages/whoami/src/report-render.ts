import type { Evidence } from "./evidence.js";
import { wealthReviewFacts, wealthReviewSummary } from "./rule-review.js";
import { describeLayerEntry, ziweiLayerFacts } from "./ziwei-layer-review.js";
import {
  BAZI_TITLES,
  BAZI_TOPICS,
  CROSS_SYSTEM_TARGET_TITLES,
  SECTION_IDS,
  TITLES,
  validateReport,
  ZIWEI_TITLES,
  type BaziReasoning,
  type Claim,
  type ReasoningRef,
  type ZiweiReasoning,
} from "./report.js";

const BAZI_GLOSSARY = [
  ["日主", "八字日柱的天干，是传统分析其他干支关系时的参照点，不等于完整人格。"],
  ["月令", "出生月份的地支及其季节背景；它很重要，但不能单独决定旺衰或格局。"],
  ["藏干／透干", "藏干是地支中传统分配的天干；透干是相关天干出现在可见天干位置。出现不等于作用已经成立。"],
  ["通根", "日主同五行在地支藏干中有线索；是否足以发挥仍要结合月令、位置、冲合与制化。"],
  ["十神", "其他干支相对日主形成的传统关系标签，如财、官、印、食伤；不是固定性格或现实事件。"],
  ["旺衰", "对日主承受支持与负荷能力的传统判断，不是精确分数或现实成功概率。"],
  ["格局", "围绕月令、透藏和组合条件形成的结构取法；看到某个组合不等于已经成格。"],
  ["调候", "从寒暖燥湿角度讨论传统取用，不能当作实际天气或健康诊断。"],
  ["扶抑", "在强弱假设下讨论扶助或制约方向；前提改变时，取舍也应重审。"],
  ["用神／喜忌", "某一传统取法下的条件性取舍，不是唯一答案，也不是现实决策指令。"],
  ["大运／流年", "八字中的阶段与年度层；边界按本报告口径计算，不能直接等同具体事件时间。"],
] as const;

const ZIWEI_GLOSSARY = [
  ["命宫／身宫", "紫微盘中的结构参照宫位，用于组织主题，不是对命运或身体的字面判决。"],
  ["主星／辅星", "宫位中的传统星曜分类；单颗星不能脱离宫位、关联宫和时间层直接下结论。"],
  ["三方四正", "与目标宫位一同联读的关联宫位范围，不是多份独立证据或概率加成。"],
  ["四化", "禄、权、科、忌四种传统变化标签；不同时间层可并存，不自动等于吉凶事件。"],
  ["大限／流年", "紫微的阶段与年度层；大限按盘中年龄区间，流年按农历年标签，不能混成本命结论。"],
  ["本命宫位／流年宫职", "前者是星曜在原盘的物理位置，后者是同一位置在某年的主题职责，两层不能互相替代。"],
] as const;

function cycleUncertaintyFacts(e: Evidence) {
  return e.facts.flatMap((fact) => {
    if (!fact.id.endsWith(".bazi.cycles") || !fact.value || typeof fact.value !== "object")
      return [];
    const cycles = fact.value as {
      uncertainty?: {
        status?: string;
        sampleCount?: number;
        distinctStartCount?: number;
        birthOffsetMinutes?: { min?: number; max?: number };
        solarShiftMinutes?: { min?: number; max?: number };
        startCivil?: { earliest?: string; latest?: string };
      };
    };
    if (cycles.uncertainty?.status !== "range") return [];
    return [{
      candidate: fact.candidate,
      factId: fact.id,
      uncertainty: cycles.uncertainty,
    }];
  });
}

export function renderReport(raw: unknown, e: Evidence): string {
  const r = validateReport(raw, e);
  const factMap = new Map(
    e.facts.map((f, i) => [f.id, { ...f, number: i + 1 }]),
  );
  const referenceLinks = (ids: string[]) =>
    ids
      .map((id) => {
        const f = factMap.get(id)!;
        return `[${f.label}](#fact-${f.number})`;
      })
      .join("、");
  const confidence = { low: "较低", medium: "中等", high: "较高" };
  const relation = {
    supports: "同向支持",
    complements: "互补",
    conflicts: "存在分歧",
    insufficient: "依据不足",
  };
  const candidateLabel = (candidate: string) => {
    const index = e.candidateIds.indexOf(candidate);
    if (index < 0) return candidate;
    return e.candidateIds.length === 1 ? "当前命盘" : `候选 ${index + 1}`;
  };
  const premiseDisplay = (item: {
    premiseStatus: Claim["premiseStatus"];
    reasoningRefs: ReasoningRef[];
  }) => {
    if (item.premiseStatus === "not-applicable") return null;
    const grouped = new Map<string, string[]>();
    const systems = new Set<"八字" | "紫微">();
    for (const ref of item.reasoningRefs) {
      const topics = grouped.get(ref.candidate) ?? [];
      if (BAZI_TOPICS.includes(ref.topic as BaziReasoning["topic"])) {
        systems.add("八字");
        topics.push(
          `八字·${BAZI_TITLES[ref.topic as BaziReasoning["topic"]]}`,
        );
      } else {
        systems.add("紫微");
        topics.push(
          `紫微·${ZIWEI_TITLES[ref.topic as ZiweiReasoning["topic"]]}`,
        );
      }
      grouped.set(ref.candidate, topics);
    }
    const refs = [...grouped]
      .map(([candidate, topics]) => `${candidateLabel(candidate)}：${topics.join("、")}`)
      .join("；");
    const status = item.premiseStatus === "unresolved" ? "未决" : "条件性";
    const scope = [...systems].join("与");
    return {
      status,
      summary:
        status === "未决"
          ? `${scope}论证前提仍未决`
          : `${scope}论证前提为条件性`,
      details: `${scope}论证前提：${status}（${refs}）。`,
    };
  };
  const lines = [
    `# ${r.title}`,
    "",
    "## 资料与口径",
    "",
    `${e.input.calendar === "solar" ? "公历" : "农历"} ${e.input.date}${e.input.leapMonth ? "（闰月）" : ""} ${e.input.time}；${e.input.place}（${e.input.longitude}°），${e.input.timeZone}。`,
    `时间口径：${e.input.timeBasis === "true-solar" ? "真太阳时" : "当地法定时间"}；${e.input.dayBoundary === "zi" ? "23:00 子初换日" : "00:00 午夜换日"}。`,
    ...(r.timeReference
      ? [`报告相对时间基准：${r.timeReference.asOfDate}（${r.timeReference.timeZone}）；“今年／明年”等相对年份均按此日期解析。`]
      : []),
    `资料来源：${[
      `地点=${e.input.provenance?.placeSource ?? "未核验"}`,
      `经度=${e.input.provenance?.longitudeSource ?? "未核验"}`,
      `时区=${e.input.provenance?.timeZoneSource ?? "未核验"}`,
      e.input.provenance?.verifiedAt &&
        `核对时间=${e.input.provenance.verifiedAt}`,
    ].filter(Boolean).join("；")}。`,
    "",
    r.uncertainty,
    "",
    ...e.warnings.map((w) => `> ${w}`),
    "",
  ];
  const glossary = [
    ...(r.mode === "ziwei" ? [] : BAZI_GLOSSARY),
    ...(r.mode === "bazi" ? [] : ZIWEI_GLOSSARY),
  ];
  const supportingLines: string[] = [];
  supportingLines.push(
    "## 术语速查",
    "",
    "以下解释只说明这些词在本报告中的用法，帮助阅读，不替代正文中的具体依据与条件。",
    "",
    "| 术语 | 白话解释 |",
    "|---|---|",
    ...glossary.map(([term, meaning]) => `| ${term} | ${meaning} |`),
    "",
  );
  const cycleReviews = r.mode === "ziwei" ? [] : cycleUncertaintyFacts(e);
  if (cycleReviews.length) {
    supportingLines.push(
      "## 出生时间与起运范围（自动生成）",
      "",
      "以下范围直接来自当前候选内的全部分钟采样。cycles 顶层起运值只是代表样本，不能写成已经确认的唯一时点。",
      "",
    );
    for (const review of cycleReviews) {
      const u = review.uncertainty;
      supportingLines.push(
        `### ${candidateLabel(review.candidate)}`,
        "",
        `- 采样：${u.sampleCount} 个样本，${u.distinctStartCount} 个不同起运结果。`,
        `- 出生时间偏移：${u.birthOffsetMinutes?.min} 至 ${u.birthOffsetMinutes?.max} 分钟；太阳时筛查偏移：${u.solarShiftMinutes?.min} 至 ${u.solarShiftMinutes?.max} 分钟。`,
        `- 起运民用时间范围：${u.startCivil?.earliest} 至 ${u.startCivil?.latest}。`,
        `- 核对依据：${referenceLinks([review.factId])}。`,
        "",
      );
    }
  }
  const coreReviews = r.mode === "ziwei" ? [] : wealthReviewFacts(e);
  if (coreReviews.length) {
    supportingLines.push("## 核心规则复核（自动生成）", "",
      "以下内容直接来自计算证据，覆盖当前财格规则，不是完整格局裁定。正文如提出成格或救应判断，必须回应这里的反例与未决条件；程序不会自动认证正文已完成论证。", "");
    for (const review of coreReviews) {
      supportingLines.push(`### ${candidateLabel(review.candidate)}`, "",
        ...wealthReviewSummary(review.value).map(line => `- ${line}`), "",
        `核对依据：${referenceLinks([review.factId])}。`, "");
    }
  }
  const ziweiReviews = r.mode === "bazi" ? [] : ziweiLayerFacts(e);
  if (ziweiReviews.length) {
    supportingLines.push("## 四化分层核对（自动生成）", "",
      "按请求的农历年份标签，列出同星在生年、对应大限与流年中的不同四化。它们同时保留，不是吉凶评分，不自动抵消，也不证明现实事件；未列出差异不等于已判吉凶。", "");
    for (const review of ziweiReviews) {
      supportingLines.push(`### ${candidateLabel(review.candidate)}`, "");
      for (const year of review.years) {
        supportingLines.push(`**${year.year}年范围**`, "");
        if (!year.contrasts.length) supportingLines.push("本轮可定位项未见同星不同四化；仍需核对作用条件与下列缺口。", "");
        for (const contrast of year.contrasts)
          supportingLines.push(`- ${contrast.star}：${contrast.entries.map(describeLayerEntry).join("；")}。`);
        if (year.contrasts.length) supportingLines.push("");
        for (const gap of year.gaps)
          supportingLines.push(`- 定位缺口：${gap.layer}化${gap.mutagen}，${gap.star ?? "星名缺失"}（${gap.status}），${gap.status === "missing-yearly-palace" ? "本命落宫已定位，流年宫职不补猜" : gap.status === "missing-decadal-palace" ? "本命落宫已定位，大限宫职不补猜" : "不推断唯一落宫"}。`);
        if (year.gaps.length) supportingLines.push("");
      }
      supportingLines.push(
        review.hasDecadalScope && review.decadalFactId
          ? `核对依据：${referenceLinks([review.factId, review.decadalFactId])}。大限宫职与流年宫职已分别保留，不与本命宫位混称。`
          : `核对依据：${referenceLinks([review.factId])}。大限宫职未计算，不由本命宫名补猜。`,
        "",
      );
    }
  }
  for (const id of SECTION_IDS) {
    const s = r.sections.find((x) => x.id === id)!;
    lines.push(`## ${TITLES[id]}`, "");
    for (const c of s.claims) {
      const premise = premiseDisplay(c);
      lines.push(
        c.text,
        "",
        `> **解释边界**：传统解释把握为${confidence[c.confidence]}（非发生概率）${premise ? `；${premise.summary}` : ""}。${c.conditions}`,
        "",
        "<details>",
        `<summary>查看本段命盘依据${premise ? "与论证主题" : ""}</summary>`,
        "",
        `命盘依据：${referenceLinks(c.factRefs)}。`,
        ...(premise ? [premise.details] : []),
        "",
        "</details>",
        "",
      );
    }
  }
  if (r.crossSystem.length) {
    lines.push("## 八字与紫微对照", "");
    for (const x of r.crossSystem) {
      const premise = premiseDisplay(x);
      const scope = x.target
        ? `> **对照范围**：${CROSS_SYSTEM_TARGET_TITLES[x.target]}；${
            x.years?.length
              ? `${x.years.join("、")} 年`
              : "不限定具体流年"
          }。`
        : null;
      lines.push(
        `**${relation[x.relationship]}**：${x.text}`,
        ...(scope ? ["", scope] : []),
        ...(premise ? ["", `> **对照边界**：${premise.summary}。`] : []),
        "",
        "<details>",
        `<summary>查看对照依据${premise ? "与论证主题" : ""}</summary>`,
        "",
        `命盘依据：${referenceLinks(x.factRefs)}。`,
        ...(premise ? [premise.details] : []),
        "",
        "</details>",
        "",
      );
    }
  }
  lines.push(...supportingLines);
  if (r.baziReasoning.length) {
    lines.push("## 八字判断的依据与分歧", "");
    for (const a of r.baziReasoning) {
      lines.push(`### ${BAZI_TITLES[a.topic]}（${candidateLabel(a.candidate)}）`, "",
        `**${a.status === "unresolved" ? "尚未定论" : "条件性判断"}**：${a.conclusion}`, "",
        ...(a.topic === "bazi-timing"
          ? [`适用年份：${a.years?.length ? a.years.join("、") : "未请求具体流年"}。`]
          : []),
        `判断依据：${referenceLinks(a.supportRefs)}。`,
        `反证核对：${a.counterReview}${a.counterRefs.length ? ` 相关依据：${referenceLinks(a.counterRefs)}。` : ""}`,
        `成立条件／资料缺口：${a.conditions}`,
        `替代解释与取舍：${a.alternatives}`);
      if (a.timingChain) {
        const target = {
          career: "事业",
          wealth: "财运",
          relationships: "关系",
          general: "综合",
        }[a.timingChain.target];
        lines.push(
          `作用链目标：${target}。`,
          `大运／流年事实：${referenceLinks(a.timingChain.cycleRefs)}。`,
          ...a.timingChain.annualReviews.map(annual =>
            `${annual.review} 年度边界：立春；本命依据：${referenceLinks(annual.natalRefs)}。`
          ),
          `本命—大运—流年复核：${a.timingChain.crossLayerReview}`,
          `现实触发资料：${a.timingChain.realityBasis.status === "provided" ? `已提供（${a.timingChain.realityBasis.source}）` : "未提供"}；${a.timingChain.realityBasis.summary}`,
          `未闭合环节：${a.timingChain.missingLinks.length ? a.timingChain.missingLinks.join("；") : "无"}`,
          `撤回条件：${a.timingChain.withdrawalConditions}`,
        );
      }
      lines.push("");
    }
  }
  if (r.ziweiReasoning.length) {
    lines.push("## 紫微判断的依据与分歧", "");
    for (const a of r.ziweiReasoning) {
      lines.push(
        `### ${ZIWEI_TITLES[a.topic]}（${candidateLabel(a.candidate)}）`,
        "",
        `**${a.status === "unresolved" ? "尚未定论" : "条件性判断"}**：${a.conclusion}`,
        "",
        `判断依据：${referenceLinks(a.supportRefs)}。`,
        `反证核对：${a.counterReview}${a.counterRefs.length ? ` 相关依据：${referenceLinks(a.counterRefs)}。` : ""}`,
        `成立条件／资料缺口：${a.conditions}`,
        `替代解释与取舍：${a.alternatives}`,
      );
      if (a.timingChain) {
        const target = {
          career: "事业",
          wealth: "财运",
          relationships: "关系",
          general: "综合",
        }[a.timingChain.target];
        lines.push(
          `作用链目标：${target}；年份：${a.timingChain.years.join("、")}。`,
          `四化层依据：${referenceLinks(a.timingChain.transformationRefs)}。`,
          `大限／流年依据：${referenceLinks(a.timingChain.cycleRefs)}。`,
          `主题宫依据：${referenceLinks(a.timingChain.palaceRefs)}。`,
          `跨层复核：${a.timingChain.crossLayerReview}`,
          `现实触发资料：${a.timingChain.realityBasis.status === "provided" ? `已提供（${a.timingChain.realityBasis.source}）` : "未提供"}；${a.timingChain.realityBasis.summary}`,
          `未闭合环节：${a.timingChain.missingLinks.length ? a.timingChain.missingLinks.join("；") : "无"}`,
          `撤回条件：${a.timingChain.withdrawalConditions}`,
        );
      }
      lines.push("");
    }
  }
  const used = new Set(
    r.sections
      .flatMap((s) => s.claims.flatMap((c) => c.factRefs))
      .concat(r.crossSystem.flatMap((x) => x.factRefs),
        r.baziReasoning.flatMap(a => [...a.supportRefs, ...a.counterRefs]),
        r.ziweiReasoning.flatMap(a => [...a.supportRefs, ...a.counterRefs])),
  );
  for (const review of coreReviews) used.add(review.factId);
  for (const review of ziweiReviews) {
    used.add(review.factId);
    if (review.decadalFactId) used.add(review.decadalFactId);
  }
  for (const review of cycleReviews) used.add(review.factId);
  lines.push("## 可核对的命盘依据", "");
  lines.push(
    "<details>",
    "<summary>展开计算事实与来源</summary>",
    "",
    `命盘版本：${e.chartId}；证据包：${e.evidenceId}。`,
    "",
  );
  for (const f of e.facts.filter((f) => used.has(f.id)))
    lines.push(
      `<a id="fact-${factMap.get(f.id)!.number}"></a>`,
      "",
      `### ${f.label}（${f.candidate}）`,
      "",
      `来源：${f.source}；引用标识：${f.id}`,
      "",
      "```json",
      JSON.stringify(f.value, null, 2),
      "```",
      "",
    );
  const usedRules = new Set(
    r.sections.flatMap((s) => s.claims.flatMap((c) => c.ruleRefs))
      .concat(
        r.baziReasoning.flatMap(a => a.ruleRefs),
        r.ziweiReasoning.flatMap(a => a.ruleRefs),
      ),
  );
  for (const review of coreReviews) usedRules.add(review.ruleId);
  for (const review of ziweiReviews) usedRules.add(review.ruleId);
  lines.push("### 所用分析规则", "");
  for (const rule of e.rules.filter((rule) => usedRules.has(rule.id)))
    lines.push(`- ${rule.label}：${rule.guidance}（${rule.id}）`);
  lines.push("", "</details>");
  lines.push(
    "",
    "本报告是传统命理框架下的条件性解读，不是对现实事件的保证。计算一致性与传统解释质量，不等于现实预测能力。",
    "",
  );
  return lines.join("\n");
}
