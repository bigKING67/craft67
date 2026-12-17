import type { Chart } from "./chart.js";
import type { Evidence } from "./evidence.js";
import { InputError } from "./input.js";
import { buildBriefData, type BriefMode } from "./brief.js";
import {
  BAZI_TITLES,
  CROSS_SYSTEM_TARGET_TITLES,
  TITLES,
  validateReport,
  ZIWEI_TITLES,
  type Report,
} from "./report.js";
import type {
  baziCycleTenGods,
  baziNatalStructure,
  baziNatalSupplement,
} from "./bazi-supplement.js";
import type { cycleRelations } from "./cycle-relations.js";
import type { ziweiTransforms } from "./ziwei-transforms.js";
import type { ziweiFlyingTransforms } from "./ziwei-flying.js";
import type {
  ziweiDecadalScopes,
  ziweiPalaceAnalysis,
  ziweiStructuralClues,
} from "./ziwei-supplement.js";
import type { baziClimateIndex } from "./bazi-climate.js";
import {
  lunarYearStem,
  mutagensForSchool,
  ZIWEI_MUTAGEN_SCHOOLS,
  ZIWEI_SCHOOL_META,
  type ziweiMutagenSchoolDiff,
  type ZiweiMutagenSchool,
} from "./ziwei-schools.js";
import { STEMS } from "./chart.js";
import { escapeHtml, OFFLINE_CSP, safeJsonForHtml } from "./render-html-shared.js";
import { SINGLE_CHART_CSS } from "./render-html-styles.js";
import { SINGLE_CHART_CLIENT_JS } from "./render-html-client.js";

export { escapeHtml, safeJsonForHtml } from "./render-html-shared.js";

type MonthlyBaziEntry = ReturnType<typeof import("./bazi-supplement.js").enrichMonthlyCycles>[number];

function factVal<T>(e: Evidence, candidate: string, suffix: string): T | undefined {
  return e.facts.find((f) => f.id === `${candidate}.${suffix}`)?.value as T | undefined;
}

function buildHtmlPayload(
  chart: Chart,
  evidence: Evidence,
  mode: BriefMode,
  validatedReport?: Report,
  defaultZiweiSchool: ZiweiMutagenSchool = "iztro",
) {
  if (chart.status === "needs-input")
    throw new InputError("MISSING_TIME", chart.questions[0]!);

  const brief = buildBriefData(chart, evidence, mode);
  const includeBazi = mode !== "ziwei";
  const includeZiwei = mode !== "bazi";

  const candidates = chart.candidates.map((c, idx) => {
    const id = c.id;
    const briefCand = brief.candidates[idx]!;
    const label = briefCand.label;

    let bazi: Record<string, unknown> | undefined;
    if (includeBazi) {
      const supp = factVal<ReturnType<typeof baziNatalSupplement>>(evidence, id, "bazi.natalSupplement");
      const structure = factVal<ReturnType<typeof baziNatalStructure>>(evidence, id, "bazi.natalStructure");
      const climateIndex = factVal<ReturnType<typeof baziClimateIndex>>(evidence, id, "bazi.climateIndex");
      const cycleTG = factVal<ReturnType<typeof baziCycleTenGods>>(evidence, id, "bazi.cycleTenGods");
      const cycleRels = factVal<ReturnType<typeof cycleRelations>>(evidence, id, "bazi.cycleRelations") ?? [];
      const monthly = factVal<MonthlyBaziEntry[]>(evidence, id, "bazi.monthlyCycles");
      const briefBazi = (briefCand.bazi ?? {}) as Record<string, unknown>;

      const tgByDecade = new Map((cycleTG?.decades ?? []).map((d) => [d.index, d]));
      const allDecades = c.bazi.cycles.decades.map((d) => {
        const tg = tgByDecade.get(d.index);
        return {
          index: d.index,
          pillar: d.pillar,
          startCivil: d.startCivil,
          endExclusiveCivil: d.endExclusiveCivil,
          stemTenGod: tg?.stemTenGod ?? "",
          hiddenStems: tg?.hiddenStems ?? [],
          dayMasterStage: tg?.dayMasterStage ?? "",
          inDayXunKong: tg?.inDayXunKong ?? false,
        };
      });

      const tgByYear = new Map((cycleTG?.yearly ?? []).map((y) => [y.year, y]));
      const relByYear = new Map(cycleRels.map((y) => [y.year, y]));
      const allYears = c.bazi.cycles.yearly.map((y) => {
        const tg = tgByYear.get(y.year);
        const rel = relByYear.get(y.year);
        return {
          year: y.year,
          pillar: y.pillar,
          boundary: y.boundary,
          stemTenGod: tg?.stemTenGod ?? "",
          hiddenStems: tg?.hiddenStems ?? [],
          dayMasterStage: tg?.dayMasterStage ?? "",
          inDayXunKong: tg?.inDayXunKong ?? false,
          decadeStatus: rel?.decadeStatus ?? "",
          decades: rel?.decades ?? [],
          relations: rel?.relations ?? [],
        };
      });

      bazi = {
        dayMaster: c.bazi.dayMaster,
        pillars: briefBazi.pillars ?? [],
        xunkong: supp?.xunkong ?? null,
        seasonContext: supp?.seasonContext ?? null,
        climateIndex: climateIndex ?? null,
        roots: briefBazi.roots ?? [],
        natalRelations: briefBazi.natalRelations ?? [],
        stemRelations: structure?.stemRelations ?? [],
        classicalStars: (structure?.classicalStars ?? []).filter((s) => s.hitPositions.length > 0),
        wealthReview: briefBazi.wealthReview ?? null,
        activePatterns: briefBazi.activePatterns ?? [],
        activeExternalPatterns: briefBazi.activeExternalPatterns ?? null,
        cycles: {
          direction: c.bazi.cycles.direction,
          startAge: c.bazi.cycles.startAge,
          startCivil: c.bazi.cycles.startCivil,
          uncertainty: c.bazi.cycles.uncertainty,
          decades: allDecades,
          yearly: allYears,
          monthly: monthly ?? [],
        },
      };
    }

    let ziwei: Record<string, unknown> | undefined;
    if (includeZiwei) {
      const transforms = factVal<ReturnType<typeof ziweiTransforms>>(evidence, id, "ziwei.transformations");
      const flying = factVal<ReturnType<typeof ziweiFlyingTransforms>>(evidence, id, "ziwei.flyingTransforms");
      const decadalScopes = factVal<ReturnType<typeof ziweiDecadalScopes>>(evidence, id, "ziwei.decadalScopes");
      const palaceAnalysis = factVal<ReturnType<typeof ziweiPalaceAnalysis>>(evidence, id, "ziwei.palaceAnalysis");
      const structuralClues = factVal<ReturnType<typeof ziweiStructuralClues>>(evidence, id, "ziwei.structuralClues");
      const mutagenSchoolDiff = factVal<ReturnType<typeof ziweiMutagenSchoolDiff>>(evidence, id, "ziwei.mutagenSchoolDiff");
      const monthly = factVal<NonNullable<Chart["candidates"][number]["ziwei"]["monthly"]>>(evidence, id, "ziwei.monthly");

      ziwei = {
        base: {
          lunarDate: c.ziwei.lunarDate,
          birthLunarYear: c.ziwei.settings.birthLunarYear,
          birthStem: lunarYearStem(c.ziwei.settings.birthLunarYear),
          soulPalace: c.ziwei.soulPalace,
          bodyPalace: c.ziwei.bodyPalace,
          soul: c.ziwei.soul,
          body: c.ziwei.body,
          fiveElementsClass: c.ziwei.fiveElementsClass,
        },
        palaces: c.ziwei.palaces.map((p) => ({
          index: p.index,
          name: p.name,
          stem: p.stem,
          branch: p.branch,
          isBodyPalace: p.isBodyPalace,
          majorStars: p.majorStars,
          minorStars: p.minorStars,
          adjectiveStars: p.adjectiveStars,
          decadalRange: p.decadal?.range ?? null,
          surroundedIndices: p.surroundedIndices,
        })),
        decadals: c.ziwei.decadals,
        decadalScopes: decadalScopes?.decadals ?? [],
        yearly: c.ziwei.yearly,
        originTransforms: transforms?.origin ?? null,
        decadalTransforms: transforms?.decadals ?? [],
        yearlyTransforms: transforms?.yearly ?? [],
        emptyPalaces: palaceAnalysis?.emptyPalaces ?? [],
        selfTransforms: flying?.selfTransforms ?? [],
        inwardSelfTransforms: palaceAnalysis?.inwardSelfTransforms ?? [],
        flankingClues: structuralClues?.flankingClues ?? [],
        sanfangClues: structuralClues?.sanfangClues ?? [],
        mutagenSchoolDiff: mutagenSchoolDiff ?? null,
        monthly: monthly ?? [],
      };
    }

    return {
      id,
      label,
      representativeTime: c.representativeTime,
      ...(bazi ? { bazi } : {}),
      ...(ziwei ? { ziwei } : {}),
    };
  });

  const factMap = new Map(evidence.facts.map((f) => [f.id, f]));
  const reportBlock = validatedReport
    ? (() => {
        const usedFactIds = new Set<string>([
          ...validatedReport.sections.flatMap((s) => s.claims.flatMap((c) => c.factRefs)),
          ...validatedReport.crossSystem.flatMap((x) => x.factRefs),
          ...validatedReport.baziReasoning.flatMap((a) => [...a.supportRefs, ...a.counterRefs]),
          ...validatedReport.ziweiReasoning.flatMap((a) => [...a.supportRefs, ...a.counterRefs]),
        ]);
        return {
          title: validatedReport.title,
          mode: validatedReport.mode,
          timeReference: validatedReport.timeReference,
          uncertainty: validatedReport.uncertainty,
          sections: validatedReport.sections.map((s) => ({
            id: s.id,
            title: TITLES[s.id] ?? s.id,
            claims: s.claims.map((cl) => ({
              ...cl,
              factLabels: cl.factRefs.map((fid) => factMap.get(fid)?.label ?? fid),
            })),
          })),
          crossSystem: validatedReport.crossSystem.map((x) => ({
            ...x,
            targetTitle: x.target ? CROSS_SYSTEM_TARGET_TITLES[x.target] ?? x.target : "综合",
          })),
          baziReasoning: validatedReport.baziReasoning.map((a) => ({
            ...a,
            topicTitle: BAZI_TITLES[a.topic] ?? a.topic,
          })),
          ziweiReasoning: validatedReport.ziweiReasoning.map((a) => ({
            ...a,
            topicTitle: ZIWEI_TITLES[a.topic] ?? a.topic,
          })),
          usedFacts: evidence.facts
            .filter((f) => usedFactIds.has(f.id))
            .map((f) => ({
              id: f.id,
              candidate: f.candidate,
              label: f.label,
              source: f.source,
              value: f.value,
            })),
        };
      })()
    : null;

  return {
    schema: "whoami.html.v1" as const,
    meta: {
      evidenceSchema: evidence.schema,
      chartId: evidence.chartId,
      evidenceId: evidence.evidenceId,
      status: chart.status,
      mode,
      years: evidence.years,
      granularity: evidence.granularity,
      place: chart.input.place ?? "",
      calendar: chart.input.calendar,
      gender: chart.input.gender,
      timeMode: chart.input.timeBasis,
      uncertaintyMinutes: chart.input.uncertaintyMinutes ?? 0,
      timeZone: chart.input.timeZone,
      civilRange: chart.civilComparison,
      warnings: chart.warnings,
      limitations: evidence.limits,
      defaultZiweiSchool,
      ziweiSchools: ZIWEI_MUTAGEN_SCHOOLS.map((id) => ({
        id,
        label: ZIWEI_SCHOOL_META[id].label,
        shortLabel:
          id === "iztro" ? "iztro默认" : id === "zhongzhou" ? "中州派" : id === "beipai" ? "北派" : "全书异文",
        table: Object.fromEntries(STEMS.map((stem) => [stem, mutagensForSchool(id, stem)])),
      })),
    },
    candidateDiff: brief.candidateDiff ?? null,
    candidates,
    report: reportBlock,
  };
}

export function renderHtml(
  chart: Chart,
  evidence: Evidence,
  options?: { mode?: BriefMode; report?: unknown; ziweiSchool?: ZiweiMutagenSchool },
): string {
  if (chart.status === "needs-input")
    throw new InputError("MISSING_TIME", chart.questions[0]!);
  const validatedReport =
    options?.report !== undefined
      ? validateReport(options.report, evidence)
      : undefined;
  const mode: BriefMode = options?.mode ?? validatedReport?.mode ?? "combined";
  const payload = buildHtmlPayload(
    chart,
    evidence,
    mode,
    validatedReport,
    options?.ziweiSchool ?? "iztro",
  );
  const pageTitle = validatedReport
    ? validatedReport.title
    : `whoami 命盘检视器${chart.input.place ? ` · ${chart.input.place}` : ""}`;

  return [
    "<!DOCTYPE html>",
    '<html lang="zh-CN">',
    "<head>",
    '<meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1">',
    `<meta http-equiv="Content-Security-Policy" content="${OFFLINE_CSP}">`,
    `<title>${escapeHtml(pageTitle)}</title>`,
    `<style>${SINGLE_CHART_CSS}</style>`,
    "</head>",
    "<body>",
    '<div class="viewport">',
    '<div id="app"></div>',
    "<noscript>",
    '<div class="window"><div class="content"><div class="banner-warn">',
    `<strong>${escapeHtml(pageTitle)}</strong>：需要启用浏览器 JavaScript 以展示交互式四柱与紫微十二宫方盘。`,
    `命盘版本：${escapeHtml(evidence.chartId)}；证据包：${escapeHtml(evidence.evidenceId)}。`,
    "</div></div></div>",
    "</noscript>",
    "</div>",
    `<script type="application/json" id="whoami-data">${safeJsonForHtml(payload)}</script>`,
    `<script>${SINGLE_CHART_CLIENT_JS}</script>`,
    "</body>",
    "</html>",
    "",
  ].join("\n");
}
