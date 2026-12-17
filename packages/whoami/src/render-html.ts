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

type MonthlyBaziEntry = ReturnType<typeof import("./bazi-supplement.js").enrichMonthlyCycles>[number];

export function escapeHtml(input: string): string {
  return input
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

export function safeJsonForHtml(value: unknown): string {
  return JSON.stringify(value).replace(/[<>&\u2028\u2029]/gu, (ch) => {
    switch (ch) {
      case "<":
        return "\\u003c";
      case ">":
        return "\\u003e";
      case "&":
        return "\\u0026";
      case "\u2028":
        return "\\u2028";
      case "\u2029":
        return "\\u2029";
      default:
        return ch;
    }
  });
}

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
        shortLabel: id === "iztro" ? "iztro默认" : id === "zhongzhou" ? "中州派" : id === "beipai" ? "北派" : "全书异文",
        table: Object.fromEntries(STEMS.map((stem) => [stem, mutagensForSchool(id, stem)])),
      })),
    },
    candidateDiff: brief.candidateDiff ?? null,
    candidates,
    report: reportBlock,
  };
}

const CSS = `
:root {
  color-scheme: light dark;
  --desktop-bg: radial-gradient(circle at 18% 12%, #dfe9f7 0%, #eef2f7 42%, #e6eaf2 100%);
  --window-bg: rgba(255, 255, 255, 0.78);
  --sidebar-bg: rgba(244, 246, 250, 0.64);
  --card-bg: rgba(255, 255, 255, 0.62);
  --card-strong: rgba(255, 255, 255, 0.86);
  --popover-bg: rgba(255, 255, 255, 0.92);
  --seg-bg: rgba(118, 118, 128, 0.12);
  --seg-active: #ffffff;
  --hairline: rgba(0, 0, 0, 0.08);
  --hairline-strong: rgba(0, 0, 0, 0.14);
  --top-highlight: rgba(255, 255, 255, 0.55);
  --text: #1d1d1f;
  --text-secondary: #515154;
  --text-muted: #6e6e73;
  --accent: #007aff;
  --accent-soft: rgba(0, 122, 255, 0.12);
  --accent-ring: rgba(0, 122, 255, 0.28);
  --opp-ring: rgba(88, 86, 214, 0.45);
  --trine-ring: rgba(48, 176, 199, 0.42);
  --warn-bg: rgba(255, 159, 10, 0.14);
  --warn-border: rgba(178, 80, 0, 0.28);
  --warn-text: #8a3d00;
  --shadow-window: 0 0 0 0.5px rgba(0,0,0,0.12), 0 18px 46px -12px rgba(0,0,0,0.18), 0 4px 12px rgba(0,0,0,0.06);
  --shadow-card: 0 0 0 0.5px rgba(0,0,0,0.07), 0 4px 14px -4px rgba(0,0,0,0.07);
  --el-wood: #1f7a37; --el-wood-bg: rgba(36, 138, 61, 0.12);
  --el-fire: #c4141f; --el-fire-bg: rgba(215, 0, 21, 0.11);
  --el-earth: #9a4700; --el-earth-bg: rgba(178, 80, 0, 0.12);
  --el-metal: #48484a; --el-metal-bg: rgba(99, 99, 102, 0.13);
  --el-water: #005bb5; --el-water-bg: rgba(0, 113, 227, 0.12);
  --mut-lu: #1f7a37; --mut-quan: #7d2ae8; --mut-ke: #0066cc; --mut-ji: #c4141f;
}
html[data-theme="dark"] {
  --desktop-bg: radial-gradient(circle at 18% 12%, #1b2434 0%, #14171f 48%, #0f1117 100%);
  --window-bg: rgba(40, 40, 44, 0.72);
  --sidebar-bg: rgba(30, 30, 34, 0.64);
  --card-bg: rgba(36, 36, 40, 0.58);
  --card-strong: rgba(46, 46, 52, 0.82);
  --popover-bg: rgba(50, 50, 56, 0.92);
  --seg-bg: rgba(255, 255, 255, 0.1);
  --seg-active: rgba(108, 108, 116, 0.72);
  --hairline: rgba(255, 255, 255, 0.11);
  --hairline-strong: rgba(255, 255, 255, 0.18);
  --top-highlight: rgba(255, 255, 255, 0.16);
  --text: #f5f5f7;
  --text-secondary: #d1d1d6;
  --text-muted: #98989f;
  --accent: #0a84ff;
  --accent-soft: rgba(10, 132, 255, 0.2);
  --accent-ring: rgba(10, 132, 255, 0.4);
  --opp-ring: rgba(125, 122, 255, 0.6);
  --trine-ring: rgba(64, 200, 224, 0.52);
  --warn-bg: rgba(255, 159, 10, 0.16);
  --warn-border: rgba(255, 159, 10, 0.36);
  --warn-text: #ffd08a;
  --shadow-window: 0 0 0 0.5px rgba(255,255,255,0.14), 0 24px 54px -10px rgba(0,0,0,0.58);
  --shadow-card: 0 0 0 0.5px rgba(255,255,255,0.1), 0 8px 22px -6px rgba(0,0,0,0.38);
  --el-wood: #32d74b; --el-wood-bg: rgba(50, 215, 75, 0.15);
  --el-fire: #ff6961; --el-fire-bg: rgba(255, 69, 58, 0.16);
  --el-earth: #ffb340; --el-earth-bg: rgba(255, 159, 10, 0.16);
  --el-metal: #d1d1d6; --el-metal-bg: rgba(174, 174, 178, 0.16);
  --el-water: #5ac8fa; --el-water-bg: rgba(10, 132, 255, 0.18);
  --mut-lu: #32d74b; --mut-quan: #bf5af2; --mut-ke: #64d2ff; --mut-ji: #ff6961;
}
* { box-sizing: border-box; }
html, body {
  margin: 0;
  min-height: 100%;
  font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
  -webkit-font-smoothing: antialiased;
  color: var(--text);
  background: var(--desktop-bg);
  line-height: 1.5;
}
.viewport {
  max-width: 1320px;
  margin: 0 auto;
  padding: 20px 16px 36px;
}
.window {
  position: relative;
  border-radius: 18px;
  background: var(--window-bg);
  backdrop-filter: blur(36px) saturate(165%);
  -webkit-backdrop-filter: blur(36px) saturate(165%);
  box-shadow: var(--shadow-window), inset 0 1px 0 0 var(--top-highlight);
  border: 0.5px solid var(--hairline);
  overflow: hidden;
}
.window::before {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0.015;
  background-image: repeating-radial-gradient(circle at 0 0, rgba(128,128,128,0.8) 0, rgba(128,128,128,0) 2px);
  background-size: 4px 4px;
}
.titlebar {
  position: relative;
  z-index: 2;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 18px;
  background: var(--sidebar-bg);
  backdrop-filter: blur(28px) saturate(150%);
  -webkit-backdrop-filter: blur(28px) saturate(150%);
  border-bottom: 0.5px solid var(--hairline);
}
.titlebar-left { display: flex; align-items: center; gap: 14px; min-width: 0; }
.traffic-lights { display: flex; gap: 8px; flex-shrink: 0; }
.tl {
  width: 12px; height: 12px; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 9px; font-weight: 700; color: transparent;
  box-shadow: inset 0 0 0 0.5px rgba(0,0,0,0.18);
  transition: color 150ms ease;
  user-select: none;
}
.traffic-lights:hover .tl { color: rgba(0,0,0,0.55); }
.tl-red { background: #ff5f57; }
.tl-yellow { background: #febc2e; }
.tl-green { background: #28c840; }
.title-meta h1 {
  margin: 0;
  font-size: 16px;
  font-weight: 650;
  letter-spacing: -0.02em;
}
.title-sub {
  font-size: 12px;
  color: var(--text-muted);
  letter-spacing: 0.01em;
  font-variant-numeric: tabular-nums;
}
.titlebar-controls { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.segmented {
  display: inline-flex;
  background: var(--seg-bg);
  border-radius: 9px;
  padding: 2px;
  gap: 2px;
  box-shadow: inset 0 1px 1px rgba(0,0,0,0.05);
}
.seg-btn {
  border: 0;
  background: transparent;
  color: var(--text-secondary);
  font-size: 12.5px;
  font-weight: 550;
  padding: 5px 11px;
  border-radius: 7px;
  cursor: pointer;
  transition: background 180ms cubic-bezier(0.22,1,0.36,1), color 180ms ease, transform 120ms ease, box-shadow 180ms ease;
  white-space: nowrap;
}
.seg-btn:hover { color: var(--text); }
.seg-btn:active { transform: scale(0.96); }
.seg-btn[aria-selected="true"] {
  background: var(--seg-active);
  color: var(--text);
  box-shadow: 0 1px 3px rgba(0,0,0,0.12), inset 0 0.5px 0 var(--top-highlight);
}
.seg-btn:focus-visible, .palace-cell:focus-visible, .pill-btn:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3.5px var(--accent-ring);
}
.content {
  position: relative;
  z-index: 1;
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.banner-warn {
  background: var(--warn-bg);
  border: 0.5px solid var(--warn-border);
  color: var(--warn-text);
  border-radius: 12px;
  padding: 12px 14px;
  font-size: 13px;
  box-shadow: inset 0 1px 0 var(--top-highlight);
}
.banner-warn strong { font-weight: 650; }
.card {
  background: var(--card-bg);
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  border-radius: 14px;
  border: 0.5px solid var(--hairline);
  box-shadow: var(--shadow-card), inset 0 1px 0 0 var(--top-highlight);
  padding: 15px 16px;
}
.card-title {
  margin: 0 0 10px;
  font-size: 14px;
  font-weight: 650;
  letter-spacing: -0.01em;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 6px 10px;
}
.subtle { font-size: 12px; font-weight: 500; color: var(--text-muted); }
.bento-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.bento-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.pillar-card {
  background: var(--card-strong);
  border-radius: 13px;
  border: 0.5px solid var(--hairline);
  box-shadow: var(--shadow-card), inset 0 1px 0 var(--top-highlight);
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  transition: transform 200ms cubic-bezier(0.22,1,0.36,1);
}
.pillar-card:hover { transform: translateY(-1px); }
.pillar-head { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--text-muted); }
.pillar-gz {
  display: flex;
  align-items: baseline;
  gap: 8px;
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.03em;
  line-height: 1.15;
}
.tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 7px;
  border-radius: 6px;
  font-size: 11.5px;
  font-weight: 550;
  border: 0.5px solid var(--hairline);
  background: var(--seg-bg);
  color: var(--text-secondary);
}
.tag-accent { background: var(--accent-soft); color: var(--accent); border-color: transparent; }
.tag-warn { background: var(--warn-bg); color: var(--warn-text); border-color: var(--warn-border); }
.el-木 { color: var(--el-wood); }
.el-火 { color: var(--el-fire); }
.el-土 { color: var(--el-earth); }
.el-金 { color: var(--el-metal); }
.el-水 { color: var(--el-water); }
.bg-木 { background: var(--el-wood-bg); color: var(--el-wood); border-color: transparent; }
.bg-火 { background: var(--el-fire-bg); color: var(--el-fire); border-color: transparent; }
.bg-土 { background: var(--el-earth-bg); color: var(--el-earth); border-color: transparent; }
.bg-金 { background: var(--el-metal-bg); color: var(--el-metal); border-color: transparent; }
.bg-水 { background: var(--el-water-bg); color: var(--el-water); border-color: transparent; }
.chip-row { display: flex; flex-wrap: wrap; gap: 6px; }
.kv-list { display: grid; grid-template-columns: auto 1fr; gap: 5px 12px; font-size: 12.5px; }
.kv-k { color: var(--text-muted); white-space: nowrap; }
.kv-v { color: var(--text); word-break: break-word; }
.timeline-strip { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
.pill-btn {
  border: 0.5px solid var(--hairline);
  background: var(--card-strong);
  color: var(--text-secondary);
  border-radius: 9px;
  padding: 6px 10px;
  font-size: 12px;
  cursor: pointer;
  display: inline-flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  font-variant-numeric: tabular-nums;
  transition: all 180ms cubic-bezier(0.22,1,0.36,1);
}
.pill-btn:hover { border-color: var(--accent); color: var(--text); }
.pill-btn[aria-selected="true"] {
  background: var(--accent);
  color: #fff;
  border-color: transparent;
  box-shadow: 0 3px 10px -2px var(--accent-ring);
}
.pill-btn[aria-selected="true"] .pill-sub { color: rgba(255,255,255,0.85); }
.pill-sub { font-size: 10.5px; color: var(--text-muted); }

/* 4x4 紫微传统方盘 */
.zw-layout { display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(280px, 0.85fr); gap: 14px; align-items: start; }
.zw-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  grid-template-rows: repeat(4, minmax(126px, auto));
  gap: 7px;
}
.palace-cell {
  position: relative;
  text-align: left;
  background: var(--card-strong);
  border: 0.5px solid var(--hairline);
  border-radius: 11px;
  padding: 8px 9px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 5px;
  cursor: pointer;
  color: var(--text);
  box-shadow: var(--shadow-card), inset 0 1px 0 var(--top-highlight);
  transition: transform 160ms cubic-bezier(0.22,1,0.36,1), box-shadow 180ms ease, border-color 180ms ease;
}
.palace-cell:hover { transform: scale(1.015); border-color: var(--hairline-strong); }
.palace-cell.is-selected {
  border-color: var(--accent);
  box-shadow: 0 0 0 2px var(--accent-ring), var(--shadow-card);
}
.palace-cell.is-opposite {
  border-color: var(--opp-ring);
  box-shadow: 0 0 0 2px var(--opp-ring);
}
.palace-cell.is-trine {
  border-color: var(--trine-ring);
  box-shadow: 0 0 0 1.5px var(--trine-ring);
}
.palace-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 4px; }
.palace-stars { display: flex; flex-direction: column; gap: 2px; min-height: 44px; }
.star-major { font-size: 12.5px; font-weight: 650; line-height: 1.25; }
.star-minor { font-size: 10.5px; color: var(--text-muted); line-height: 1.25; }
.star-empty { font-size: 11px; font-style: italic; color: var(--text-muted); }
.mut-badge {
  display: inline-block;
  font-size: 10px;
  font-weight: 700;
  padding: 0 4px;
  border-radius: 4px;
  margin-left: 3px;
  color: #fff;
  vertical-align: 1px;
}
.mut-禄 { background: var(--mut-lu); }
.mut-权 { background: var(--mut-quan); }
.mut-科 { background: var(--mut-ke); }
.mut-忌 { background: var(--mut-ji); }
.palace-foot {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 4px;
  border-top: 0.5px solid var(--hairline);
  padding-top: 4px;
  font-size: 11px;
}
.palace-name { font-weight: 650; font-size: 12px; }
.palace-scope-role {
  display: inline-block;
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 4px;
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 600;
}
.palace-gz { font-variant-numeric: tabular-nums; color: var(--text-muted); font-size: 11px; }
.zw-center {
  grid-column: 2 / 4;
  grid-row: 2 / 4;
  background: var(--sidebar-bg);
  border: 0.5px solid var(--hairline);
  border-radius: 13px;
  padding: 13px 14px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 10px;
  box-shadow: inset 0 1px 0 var(--top-highlight);
}
.zw-side { display: flex; flex-direction: column; gap: 12px; }
.zw-grid-wrap { position: relative; }
.zw-fly-svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 4;
  overflow: visible;
}
.zw-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 12px;
}
.zw-toolbar-right { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.mut-jump {
  border: 0.5px solid var(--hairline);
  background: var(--card-strong);
  color: var(--text);
  border-radius: 8px;
  padding: 6px 9px;
  font-size: 12px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  text-align: left;
  transition: border-color 160ms ease, background 160ms ease, transform 120ms ease;
}
.mut-jump:hover { border-color: var(--accent); background: var(--accent-soft); }
.mut-jump:active { transform: scale(0.98); }
.mut-jump:focus-visible { outline: none; box-shadow: 0 0 0 3px var(--accent-ring); }
.claim-boundary {
  margin-top: 8px;
  padding-top: 7px;
  border-top: 0.5px solid var(--hairline);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  color: var(--text-muted);
}
.pill-btn.is-active-range { border-color: var(--accent-ring); }
.zw-center h3 { margin: 0; font-size: 14px; font-weight: 650; }
.legend-row { display: flex; flex-wrap: wrap; gap: 8px; font-size: 11px; color: var(--text-muted); }
.legend-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; margin-right: 4px; }
.data-table { width: 100%; border-collapse: collapse; font-size: 12.5px; font-variant-numeric: tabular-nums; }
.data-table th, .data-table td {
  text-align: left;
  padding: 7px 8px;
  border-bottom: 0.5px solid var(--hairline);
  vertical-align: top;
}
.data-table th { color: var(--text-muted); font-weight: 600; font-size: 11.5px; }
.data-table tbody tr:nth-child(even) { background: rgba(128,128,128,0.035); }
.report-section { display: flex; flex-direction: column; gap: 10px; }
.claim-item {
  background: var(--card-strong);
  border: 0.5px solid var(--hairline);
  border-radius: 11px;
  padding: 11px 13px;
  font-size: 13.5px;
}
.claim-meta { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 7px; font-size: 11.5px; color: var(--text-muted); }
details.fold {
  border: 0.5px solid var(--hairline);
  border-radius: 10px;
  padding: 8px 12px;
  background: var(--card-strong);
}
details.fold summary { cursor: pointer; font-weight: 600; font-size: 13px; }
pre.json-box {
  margin: 8px 0 0;
  padding: 10px;
  border-radius: 8px;
  background: var(--sidebar-bg);
  font-size: 11.5px;
  overflow-x: auto;
  font-family: ui-monospace, "SF Mono", Menlo, monospace;
}
.footer {
  padding: 12px 18px;
  border-top: 0.5px solid var(--hairline);
  background: var(--sidebar-bg);
  font-size: 11.5px;
  color: var(--text-muted);
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
}
@media (max-width: 1020px) {
  .zw-layout { grid-template-columns: 1fr; }
  .bento-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .bento-2 { grid-template-columns: 1fr; }
}
@media (max-width: 680px) {
  .viewport { padding: 10px 8px 24px; }
  .titlebar { padding: 11px 13px; }
  .traffic-lights { display: none; }
  .zw-fly-svg { display: none; }
  .zw-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); grid-template-rows: auto; }
  .zw-center { grid-column: 1 / -1; grid-row: auto; order: -1; }
  .bento-4 { grid-template-columns: 1fr; }
}
@media print {
  body { background: #fff !important; color: #000 !important; }
  .window { box-shadow: none !important; border: 1px solid #ccc !important; backdrop-filter: none !important; }
  .titlebar-controls, .timeline-strip { display: none !important; }
}
`;

const CLIENT_JS = `
(function () {
  var rawEl = document.getElementById("whoami-data");
  if (!rawEl) return;
  var DATA = JSON.parse(rawEl.textContent || "{}");
  var STEM_EL = { "甲":"木","乙":"木","丙":"火","丁":"火","戊":"土","己":"土","庚":"金","辛":"金","壬":"水","癸":"水" };
  var BRANCH_EL = { "子":"水","丑":"土","寅":"木","卯":"木","辰":"土","巳":"火","午":"火","未":"土","申":"金","酉":"金","戌":"土","亥":"水" };
  var POS_LABEL = { year:"年柱", month:"月柱", day:"日柱", hour:"时柱" };
  var BRANCH_GRID = {
    "巳":[1,1],"午":[2,1],"未":[3,1],"申":[4,1],
    "辰":[1,2],"酉":[4,2],
    "卯":[1,3],"戌":[4,3],
    "寅":[1,4],"丑":[2,4],"子":[3,4],"亥":[4,4]
  };
  var MUTAGENS = ["禄","权","科","忌"];
  var STATUS_LABEL = { conditional: "条件性判断", unresolved: "未决", "not-applicable": "常规说明" };
  var CONF_LABEL = { low: "较低", medium: "中等", high: "较高" };
  var REL_LABEL = { supports: "同向支持", complements: "互补", conflicts: "存在分歧", insufficient: "证据不足" };
  var DIR_LABEL = { forward: "顺行", backward: "逆行" };
  var TIME_MODE_LABEL = { "true-solar": "真太阳时", civil: "法定时间" };
  var DECADE_STATUS_LABEL = {
    single: "单一大运",
    "pre-start": "起运前",
    transition: "年内换运",
    "post-last": "末步大运之后",
    "uncertain-transition": "起运范围跨年界（多分支）",
    "uncertain-pre-or-first": "起运边界不确定",
    "uncertain-boundary": "大运边界不确定"
  };
  var WEALTH_STATUS_LABEL = { "candidate-only": "仅满足候选入口（未定成格）", "outside-scope": "本模块入口未满足" };
  var EXT_STATUS_LABEL = { "entry-observed": "已见入口（未定成格）", blocked: "已见排除阻断", "not-observed": "未观察到" };

  function fmtPosToken(tok) {
    if (POS_LABEL[tok]) return POS_LABEL[tok];
    if (tok === "yearly") return "流年";
    if (tok.indexOf("decade-") === 0) return "第" + tok.slice(7) + "运";
    return tok;
  }

  function fmtUncertaintyRange(earliest, latest) {
    var e = String(earliest || "");
    var l = String(latest || "");
    if (e.slice(0, 10) && e.slice(0, 10) === l.slice(0, 10)) {
      return e.slice(0, 16).replace("T", " ") + " 至 " + l.slice(0, 16).replace("T", " ");
    }
    return e.slice(0, 10) + " 至 " + l.slice(0, 10);
  }

  function defaultDecadeIndexFor(cand) {
    if (!cand || !cand.bazi || !cand.bazi.cycles) return 0;
    var decades = cand.bazi.cycles.decades || [];
    var years = cand.bazi.cycles.yearly || [];
    if (years.length && years[0].decades && years[0].decades.length) {
      var targetIdx = years[0].decades[0].index;
      var found = decades.findIndex(function (d) { return d.index === targetIdx; });
      if (found >= 0) return found;
    }
    return 0;
  }

  var state = {
    theme: window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light",
    candidateIdx: 0,
    view: DATA.report ? "report" : (DATA.meta.mode === "bazi" ? "bazi" : DATA.meta.mode === "ziwei" ? "ziwei" : "overview"),
    baziYearIdx: 0,
    baziDecadeIdx: defaultDecadeIndexFor((DATA.candidates || [])[0]),
    ziweiLayer: "origin",
    ziweiSchool: (DATA.meta && DATA.meta.defaultZiweiSchool) || "iztro",
    showFlyLines: true,
    selectedPalaceIdx: null
  };

  var SVG_NS = ["http", "://www.w3.org/2000/svg"].join("");
  var MUT_COLOR = { "禄": "var(--mut-lu)", "权": "var(--mut-quan)", "科": "var(--mut-ke)", "忌": "var(--mut-ji)" };
  function svgEl(tag, attrs) {
    var node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      for (var k in attrs) {
        if (Object.prototype.hasOwnProperty.call(attrs, k) && attrs[k] !== undefined && attrs[k] !== null) {
          node.setAttribute(k, String(attrs[k]));
        }
      }
    }
    return node;
  }
  function schoolObj(id) {
    var list = (DATA.meta && DATA.meta.ziweiSchools) || [];
    return list.find(function (s) { return s.id === id; }) || list[0] || null;
  }
  function schoolMutagens(schoolId, stem) {
    var s = schoolObj(schoolId);
    return (s && s.table && s.table[stem]) || null;
  }
  function locateStarInZiwei(z, starName) {
    for (var i = 0; i < z.palaces.length; i++) {
      var p = z.palaces[i];
      var all = (p.majorStars || []).concat(p.minorStars || [], p.adjectiveStars || []);
      if (all.some(function (st) { return st.name === starName; })) return p;
    }
    return null;
  }

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", state.theme);
  }
  applyTheme();

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    if (attrs) {
      for (var k in attrs) {
        if (!Object.prototype.hasOwnProperty.call(attrs, k)) continue;
        var v = attrs[k];
        if (v === undefined || v === null || v === false) continue;
        if (k === "class") node.className = v;
        else if (k === "style" && typeof v === "object") {
          for (var sk in v) node.style[sk] = v[sk];
        } else if (k.slice(0, 2) === "on" && typeof v === "function") {
          node.addEventListener(k.slice(2).toLowerCase(), v);
        } else {
          node.setAttribute(k, String(v));
        }
      }
    }
    if (children !== undefined && children !== null) {
      var list = Array.isArray(children) ? children : [children];
      for (var i = 0; i < list.length; i++) {
        var c = list[i];
        if (c === undefined || c === null || c === false) continue;
        if (typeof c === "string" || typeof c === "number") node.appendChild(document.createTextNode(String(c)));
        else node.appendChild(c);
      }
    }
    return node;
  }

  function tag(text, cls) {
    return el("span", { class: "tag" + (cls ? " " + cls : "") }, text);
  }

  function segmented(items, activeVal, onChange, ariaLabel) {
    return el("div", { class: "segmented", role: "tablist", "aria-label": ariaLabel || "" }, items.map(function (it) {
      return el("button", {
        type: "button",
        class: "seg-btn",
        role: "tab",
        "aria-selected": String(it.value === activeVal),
        onClick: function () { onChange(it.value); }
      }, it.label);
    }));
  }

  function buildBaziPanel(cand) {
    var b = cand.bazi;
    if (!b) return el("div", { class: "card" }, "当前模式不包含八字命盘。");
    var frag = el("div", { style: { display: "flex", flexDirection: "column", gap: "14px" } });

    // 四柱 Bento
    var pillarGrid = el("div", { class: "bento-4" }, b.pillars.map(function (p) {
      var s = p.value.charAt(0), br = p.value.charAt(1);
      var sEl = STEM_EL[s] || "", bEl = BRANCH_EL[br] || "";
      var hiddenRow = el("div", { class: "chip-row" }, (p.hiddenStems || []).map(function (h) {
        return tag(h.stem + "·" + h.tenGod, "bg-" + (STEM_EL[h.stem] || ""));
      }));
      var badges = [
        p.nayin ? tag(p.nayin) : null,
        p.dayMasterStage ? tag("日主" + p.dayMasterStage) : null,
        p.selfSitStage ? tag("自坐" + p.selfSitStage) : null,
        p.inDayXunKong ? tag("日空", "tag-warn") : null,
        p.inYearXunKong ? tag("年空", "tag-warn") : null
      ];
      return el("div", { class: "pillar-card" }, [
        el("div", { class: "pillar-head" }, [
          el("span", {}, POS_LABEL[p.position] || p.position),
          tag(p.tenGod || "日主", p.position === "day" ? "tag-accent" : "")
        ]),
        el("div", { class: "pillar-gz" }, [
          el("span", { class: "el-" + sEl }, s),
          el("span", { class: "el-" + bEl }, br)
        ]),
        hiddenRow,
        el("div", { class: "chip-row" }, badges)
      ]);
    }));
    frag.appendChild(el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "四柱干支与纳音长生"),
        el("span", { class: "subtle" }, "日主 " + b.dayMaster + "（" + (STEM_EL[b.dayMaster] || "") + "） · " + (b.xunkong ? "日空 " + b.xunkong.dayBranches.join("") + " / 年空 " + b.xunkong.yearBranches.join("") : ""))
      ]),
      pillarGrid
    ]));

    // 季节、通根、天干关系、地支关系与神煞
    var leftCard = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "月令季节、通根与干支关系"),
        el("span", { class: "subtle" }, "仅展示确定性事实")
      ]),
      b.seasonContext ? el("div", { style: { marginBottom: "10px" } }, [
        el("div", { style: { fontSize: "13px", marginBottom: "6px" } },
          b.seasonContext.monthBranch + "月（" + b.seasonContext.season + "）：" + b.seasonContext.climateAxis + " · 日主" + b.seasonContext.dayMasterSeasonState
        ),
        el("div", { class: "chip-row" }, Object.keys(b.seasonContext.elementSeasonStates || {}).map(function (k) {
          return tag(k + "：" + b.seasonContext.elementSeasonStates[k], "bg-" + k);
        }))
      ]) : null,
      el("div", { class: "kv-list" }, [
        el("div", { class: "kv-k" }, "日主通根"),
        el("div", { class: "kv-v" }, (b.roots && b.roots.length)
          ? b.roots.map(function (r) {
              var cl = r.clashSources && r.clashSources.length ? "（受冲：" + r.clashSources.map(function (x) { return (POS_LABEL[x.position] || x.position) + x.branch; }).join("/") + "）" : "";
              return (POS_LABEL[r.position] || r.position) + r.branch + "藏" + r.hiddenStem + "(" + r.tenGod + ")" + cl;
            }).join("；")
          : "四柱藏干未见同五行显根"),
        el("div", { class: "kv-k" }, "天干关系"),
        el("div", { class: "kv-v" }, (b.stemRelations && b.stemRelations.length)
          ? b.stemRelations.map(function (r) {
              return r.kind + "：" + r.stems + "（" + r.positions.map(function (p) { return POS_LABEL[p] || p; }).join("-") + (r.adjacent ? "·相邻" : "·隔位") + (r.transformElement ? "·合化候选" + r.transformElement : "") + "）";
            }).join("；")
          : "无显式天干五合/四冲"),
        el("div", { class: "kv-k" }, "地支关系"),
        el("div", { class: "kv-v" }, (b.natalRelations && b.natalRelations.length)
          ? b.natalRelations.map(function (r) {
              return r.kind + "(" + r.branches + "@" + r.positions.map(function (p) { return POS_LABEL[p] || p; }).join("-") + ")";
            }).join("；")
          : "无显式地支合冲刑害"),
        el("div", { class: "kv-k" }, "经典神煞"),
        el("div", { class: "kv-v" }, el("div", { class: "chip-row" }, (b.classicalStars && b.classicalStars.length)
          ? b.classicalStars.map(function (s) {
              return tag(s.name + "[" + s.basis + "]：" + s.hitPositions.map(function (h) { return (POS_LABEL[h.position] || h.position) + h.branch; }).join("/"));
            })
          : [el("span", { class: "subtle" }, "无命中")]))
      ])
    ]);

    var rightCard = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "格局、论财与外格线索"),
        el("span", { class: "subtle" }, "仅列候选，不自动裁定成立")
      ]),
      el("div", { class: "kv-list" }, [
        el("div", { class: "kv-k" }, "论财入口"),
        el("div", { class: "kv-v" }, b.wealthReview ? ((WEALTH_STATUS_LABEL[b.wealthReview.status] || b.wealthReview.status) + (b.wealthReview.sealPlacement ? " · " + b.wealthReview.sealPlacement.conclusion : "")) : "未提供"),
        el("div", { class: "kv-k" }, "正格候选"),
        el("div", { class: "kv-v" }, (b.activePatterns && b.activePatterns.length)
          ? b.activePatterns.map(function (p) { return p.label + "（待审：" + (p.observedChecks ? p.observedChecks.length : 0) + "项）"; }).join("；")
          : "无命中候选"),
        el("div", { class: "kv-k" }, "外格前置"),
        el("div", { class: "kv-v" }, b.activeExternalPatterns
          ? (b.activeExternalPatterns.candidates && b.activeExternalPatterns.candidates.length
              ? b.activeExternalPatterns.candidates.map(function (k) { return k.label + "（" + (EXT_STATUS_LABEL[k.status] || k.status) + (k.blockers && k.blockers.length ? "；阻断：" + k.blockers.join("/") : "") + "）"; }).join("；")
              : "未观察到外格候选")
          : "未提供"),
        b.climateIndex ? el("div", { class: "kv-k" }, "调候索引") : null,
        b.climateIndex ? el("div", { class: "kv-v" }, [
          el("div", { style: { marginBottom: "5px" } }, [
            tag(b.climateIndex.scanVerified ? "1926扫描本核验" : "传统共识·未逐页核验", b.climateIndex.scanVerified ? "tag-accent" : ""),
            el("span", { style: { marginLeft: "6px" } }, b.climateIndex.seasonalFocus)
          ]),
          el("div", { class: "chip-row" }, (b.climateIndex.primaryCandidates || []).map(function (c) {
            var st = c.status === "visible" ? "透干" : c.status === "hidden-only" ? "仅藏" : "未见";
            return tag("主候 " + c.stem + "·" + c.tenGod + "(" + st + ")", c.status === "visible" ? "bg-" + c.element : "");
          }).concat((b.climateIndex.counterChecks || []).map(function (c) {
            var st = c.status === "visible" ? "透干" : c.status === "hidden-only" ? "仅藏" : "未见";
            return tag("反核 " + c.stem + "(" + st + ")", "tag-warn");
          })))
        ]) : null
      ])
    ]);
    frag.appendChild(el("div", { class: "bento-2" }, [leftCard, rightCard]));

    // 大运与流年交互区
    var decades = b.cycles.decades || [];
    var years = b.cycles.yearly || [];
    if (state.baziDecadeIdx >= decades.length) state.baziDecadeIdx = defaultDecadeIndexFor(cand);
    if (state.baziYearIdx >= years.length) state.baziYearIdx = 0;
    var activeDecade = decades[state.baziDecadeIdx];
    var activeYear = years[state.baziYearIdx];
    var requestedDecadeSet = new Set();
    years.forEach(function (y) {
      (y.decades || []).forEach(function (d) { requestedDecadeSet.add(d.index); });
    });

    var cycleCard = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "大运与流年交互盘"),
        el("span", { class: "subtle" }, "大运" + (DIR_LABEL[b.cycles.direction] || b.cycles.direction) + " · 起运：" + (b.cycles.startCivil || "").slice(0, 10) + "（立春年界）")
      ]),
      (b.cycles.uncertainty && b.cycles.uncertainty.status === "range" && b.cycles.uncertainty.startCivil)
        ? el("div", { class: "banner-warn", style: { marginBottom: "10px", fontSize: "12px", padding: "8px 10px" } },
            "起运时间范围提示：考虑出生时间与真太阳时不确定度后，首运起点落在 " +
            fmtUncertaintyRange(b.cycles.uncertainty.startCivil.earliest, b.cycles.uncertainty.startCivil.latest) +
            " 之间，不可将起运写成单一精确日。"
          )
        : null,
      el("div", { style: { fontSize: "12px", color: "var(--text-muted)", marginBottom: "6px" } }, "点击大运查看干支十神、藏干与长生（蓝框标记含所请求流年的当期大运）："),
      el("div", { class: "timeline-strip" }, decades.map(function (d, i) {
        var inReq = requestedDecadeSet.has(d.index);
        return el("button", {
          type: "button",
          class: "pill-btn" + (inReq ? " is-active-range" : ""),
          "aria-selected": String(i === state.baziDecadeIdx),
          onClick: function () { state.baziDecadeIdx = i; renderApp(); }
        }, [
          el("span", { style: { fontWeight: "650" } }, "第" + d.index + "运 " + d.pillar + (d.stemTenGod ? "·" + d.stemTenGod : "")),
          el("span", { class: "pill-sub" }, (d.startCivil || "").slice(0, 4) + "–" + (d.endExclusiveCivil || "").slice(0, 4) + (inReq ? " · 当期" : ""))
        ]);
      })),
      activeDecade ? el("div", { class: "claim-item", style: { marginBottom: "12px" } }, [
        el("div", { style: { fontWeight: "650", marginBottom: "4px" } },
          "第" + activeDecade.index + "运 " + activeDecade.pillar + "（" + (activeDecade.startCivil || "").slice(0, 10) + " 至 " + (activeDecade.endExclusiveCivil || "").slice(0, 10) + "，不含终点）"
        ),
        el("div", { class: "chip-row" }, [
          tag("天干十神：" + activeDecade.stemTenGod, "tag-accent"),
          activeDecade.dayMasterStage ? tag("日主长生：" + activeDecade.dayMasterStage) : null,
          activeDecade.inDayXunKong ? tag("落日柱旬空", "tag-warn") : null
        ].concat((activeDecade.hiddenStems || []).map(function (h) {
          return tag("藏" + h.stem + "·" + h.tenGod, "bg-" + (STEM_EL[h.stem] || ""));
        })))
      ]) : null,
      years.length ? el("div", {}, [
        el("div", { style: { fontSize: "12px", color: "var(--text-muted)", marginBottom: "6px" } }, "请求流年与岁运关系："),
        el("div", { class: "timeline-strip" }, years.map(function (y, i) {
          return el("button", {
            type: "button",
            class: "pill-btn",
            "aria-selected": String(i === state.baziYearIdx),
            onClick: function () { state.baziYearIdx = i; renderApp(); }
          }, [
            el("span", { style: { fontWeight: "650" } }, y.year + " " + y.pillar),
            el("span", { class: "pill-sub" }, y.stemTenGod || "立春界")
          ]);
        })),
        activeYear ? el("div", { class: "claim-item" }, [
          el("div", { style: { fontWeight: "650", marginBottom: "6px" } },
            activeYear.year + "年（" + activeYear.pillar + "，立春年界） · " + (DECADE_STATUS_LABEL[activeYear.decadeStatus] || activeYear.decadeStatus || "正常") +
            (activeYear.decades && activeYear.decades.length ? "（" + activeYear.decades.map(function (d) { return "第" + d.index + "运" + d.pillar; }).join(" / ") + "）" : "")
          ),
          el("div", { class: "chip-row", style: { marginBottom: "8px" } }, [
            activeYear.stemTenGod ? tag("天干：" + activeYear.stemTenGod, "tag-accent") : null,
            activeYear.dayMasterStage ? tag("日主长生：" + activeYear.dayMasterStage) : null,
            activeYear.inDayXunKong ? tag("日空", "tag-warn") : null
          ].concat((activeYear.hiddenStems || []).map(function (h) {
            return tag("藏" + h.stem + "·" + h.tenGod, "bg-" + (STEM_EL[h.stem] || ""));
          }))),
          el("div", { style: { fontSize: "12.5px", color: "var(--text-secondary)" } },
            (activeYear.relations && activeYear.relations.length)
              ? activeYear.relations.map(function (r) {
                  return r.layer + " " + r.kind + "（" + r.value + " · " + r.positions.map(fmtPosToken).join("—") + "）";
                }).join("；")
              : "本年无显式岁运合冲刑害伏反。"
          )
        ]) : null
      ]) : null
    ]);
    frag.appendChild(cycleCard);

    if (b.cycles.monthly && b.cycles.monthly.length) {
      var mRows = [];
      b.cycles.monthly.forEach(function (yr) {
        (yr.months || []).forEach(function (m) {
          mRows.push(el("tr", {}, [
            el("td", {}, yr.year + " · " + m.label),
            el("td", {}, m.pillar + (m.stemTenGod ? "（" + m.stemTenGod + "）" : "")),
            el("td", {}, m.startJie + " " + (m.startCivil || "").slice(0, 10) + " → " + (m.endExclusiveCivil || "").slice(0, 10)),
            el("td", {}, m.dayMasterStage || "")
          ]));
        });
      });
      frag.appendChild(el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [el("span", {}, "节气流月表"), el("span", { class: "subtle" }, "按节气交接精确切分")]),
        el("table", { class: "data-table" }, [
          el("thead", {}, el("tr", {}, [el("th", {}, "流月"), el("th", {}, "月柱与十神"), el("th", {}, "节气区间"), el("th", {}, "长生")])),
          el("tbody", {}, mRows)
        ])
      ]));
    }
    return frag;
  }

  function buildZiweiPanel(cand) {
    var z = cand.ziwei;
    if (!z) return el("div", { class: "card" }, "当前模式不包含紫微斗数盘。");

    var layerItems = [{ value: "origin", label: "本命" }];
    (z.decadalScopes || []).forEach(function (d, idx) {
      layerItems.push({ value: "decadal:" + idx, label: "大限 " + d.ageRange[0] + "–" + d.ageRange[1] + "岁" });
    });
    (z.yearly || []).forEach(function (y, idx) {
      layerItems.push({ value: "year:" + idx, label: y.year + " 流年" });
    });
    if (!layerItems.some(function (it) { return it.value === state.ziweiLayer; })) state.ziweiLayer = "origin";

    var activeSchoolMeta = schoolObj(state.ziweiSchool);
    var activeScopeNames = null;
    var activeScopeLabel = "本命";
    var activeLayerMutagens = {};
    var originByStar = {};
    var birthStem = z.base && z.base.birthStem;
    var originSchoolStars = birthStem ? schoolMutagens(state.ziweiSchool, birthStem) : null;
    var originRows = originSchoolStars
      ? MUTAGENS.map(function (mut, i) {
          var st = originSchoolStars[i];
          var hit = locateStarInZiwei(z, st);
          originByStar[st] = mut;
          return {
            mutagen: mut,
            stars: [st],
            targets: hit ? [{ star: st, palaceIndex: hit.index, natalPalace: hit.name, branch: hit.branch }] : [],
            status: hit ? "located" : "missing-star"
          };
        })
      : (Array.isArray(z.originTransforms) ? z.originTransforms : []);
    if (!originSchoolStars) {
      originRows.forEach(function (it) {
        (it.stars || []).forEach(function (sn) { originByStar[sn] = it.mutagen; });
      });
    }
    var activeLayerRows = originRows.map(function (it) {
      var hit = it.targets && it.targets[0];
      return {
        mutagen: it.mutagen,
        star: (it.stars && it.stars[0]) || "缺",
        natalPalace: hit ? hit.natalPalace : it.status,
        palaceIndex: hit ? hit.palaceIndex : null,
        scopePalace: null
      };
    });

    if (state.ziweiLayer.indexOf("decadal:") === 0) {
      var di = Number(state.ziweiLayer.split(":")[1]);
      var ds = z.decadalScopes[di];
      if (ds) {
        activeScopeNames = ds.palaceNames;
        activeScopeLabel = "大限(" + ds.stem + ds.branch + " " + ds.ageRange[0] + "–" + ds.ageRange[1] + "岁)";
        var dSchoolStars = schoolMutagens(state.ziweiSchool, ds.stem);
        if (dSchoolStars) {
          activeLayerRows = MUTAGENS.map(function (mut, i) {
            var st = dSchoolStars[i];
            activeLayerMutagens[st] = mut;
            var hit = locateStarInZiwei(z, st);
            return {
              mutagen: mut,
              star: st,
              natalPalace: hit ? hit.name : "missing-star",
              palaceIndex: hit ? hit.index : null,
              scopePalace: hit && ds.palaceNames ? ds.palaceNames[hit.index] : null
            };
          });
        } else {
          var dTrans = ds.transformations || [];
          dTrans.forEach(function (t) { if (t.star) activeLayerMutagens[t.star] = t.mutagen; });
          activeLayerRows = dTrans.map(function (t) {
            var hit = t.targets && t.targets[0];
            return {
              mutagen: t.mutagen,
              star: t.star || "缺",
              natalPalace: hit ? hit.natalPalace : t.status,
              palaceIndex: hit ? hit.palaceIndex : null,
              scopePalace: hit ? hit.scopePalace : null
            };
          });
        }
      }
    } else if (state.ziweiLayer.indexOf("year:") === 0) {
      var yi = Number(state.ziweiLayer.split(":")[1]);
      var yr = z.yearly[yi];
      if (yr) {
        activeScopeNames = yr.palaceNames;
        activeScopeLabel = yr.year + "流年(" + yr.stem + yr.branch + "·农历年界)";
        var ySchoolStars = schoolMutagens(state.ziweiSchool, yr.stem);
        if (ySchoolStars) {
          activeLayerRows = MUTAGENS.map(function (mut, i) {
            var st = ySchoolStars[i];
            activeLayerMutagens[st] = mut;
            var hit = locateStarInZiwei(z, st);
            return {
              mutagen: mut,
              star: st,
              natalPalace: hit ? hit.name : "missing-star",
              palaceIndex: hit ? hit.index : null,
              scopePalace: hit && yr.palaceNames ? yr.palaceNames[hit.index] : null
            };
          });
        }
      }
    }

    var lifePalace = z.palaces.find(function (p) { return p.name === "命宫"; }) || z.palaces[0];
    if (state.selectedPalaceIdx === null || !z.palaces.some(function (p) { return p.index === state.selectedPalaceIdx; })) {
      state.selectedPalaceIdx = lifePalace ? lifePalace.index : 0;
    }
    var selectedPalace = z.palaces.find(function (p) { return p.index === state.selectedPalaceIdx; }) || z.palaces[0];
    var oppIdx = selectedPalace ? (selectedPalace.index + 6) % 12 : -1;
    var trineSet = new Set(selectedPalace ? [
      (selectedPalace.index + 4) % 12,
      (selectedPalace.index + 8) % 12
    ] : []);

    var grid = el("div", { class: "zw-grid" });
    z.palaces.forEach(function (p) {
      var pos = BRANCH_GRID[p.branch] || [1, 1];
      var cls = "palace-cell";
      if (p.index === state.selectedPalaceIdx) cls += " is-selected";
      else if (p.index === oppIdx) cls += " is-opposite";
      else if (trineSet.has(p.index)) cls += " is-trine";

      var majorNodes = p.majorStars.length
        ? p.majorStars.map(function (s) {
            var line = el("div", { class: "star-major" }, s.name + (s.brightness ? " " + s.brightness : ""));
            var om = originByStar[s.name] || (!originSchoolStars ? s.mutagen : "");
            if (om) line.appendChild(el("span", { class: "mut-badge mut-" + om, title: "生年" + om }, om));
            var lm = activeLayerMutagens[s.name];
            if (lm) line.appendChild(el("span", { class: "mut-badge mut-" + lm, title: activeScopeLabel + lm }, "层" + lm));
            return line;
          })
        : [el("div", { class: "star-empty" }, "空宫（点击看借星）")];

      var minorText = p.minorStars.map(function (s) {
        var om = originByStar[s.name] || (!originSchoolStars ? s.mutagen : "");
        var lm = activeLayerMutagens[s.name];
        return s.name + (om ? "[" + om + "]" : "") + (lm ? "[层" + lm + "]" : "");
      }).join(" ");

      var scopeRole = activeScopeNames && activeScopeNames[p.index] ? activeScopeNames[p.index] : "";
      var cell = el("button", {
        type: "button",
        class: cls,
        style: { gridColumn: String(pos[0]), gridRow: String(pos[1]) },
        onClick: function () { state.selectedPalaceIdx = p.index; renderApp(); }
      }, [
        el("div", { class: "palace-top" }, [
          el("div", { class: "palace-stars" }, majorNodes.concat(minorText ? [el("div", { class: "star-minor" }, minorText)] : [])),
          p.decadalRange ? el("span", { class: "subtle", style: { fontSize: "10px" } }, p.decadalRange[0] + "–" + p.decadalRange[1]) : null
        ]),
        el("div", { class: "palace-foot" }, [
          el("span", {}, [
            el("span", { class: "palace-name" }, p.name + (p.isBodyPalace ? "·身" : "")),
            scopeRole ? el("span", { class: "palace-scope-role", style: { marginLeft: "4px" } }, scopeRole) : null
          ]),
          el("span", { class: "palace-gz" }, p.stem + p.branch)
        ])
      ]);
      grid.appendChild(cell);
    });

    // 中宫 2x2
    var originSummary = originRows.length
      ? originRows.map(function (t) {
          var hit = t.targets && t.targets[0] ? t.targets[0].natalPalace : t.status;
          var sn = (t.stars && t.stars[0]) || "缺";
          return t.mutagen + ":" + sn + "→" + hit;
        }).join("；")
      : "未提供";
    var layerSummary = state.ziweiLayer !== "origin" && activeLayerRows.length
      ? activeLayerRows.map(function (t) {
          return t.mutagen + ":" + t.star + "→" + t.natalPalace + (t.scopePalace ? "/" + t.scopePalace : "");
        }).join("；")
      : null;

    var centerBox = el("div", { class: "zw-center" }, [
      el("div", {}, [
        el("h3", {}, "紫微斗数十二宫方盘 · " + z.base.fiveElementsClass),
        el("div", { class: "subtle", style: { marginTop: "3px" } }, "农历：" + z.base.lunarDate + " · 命宫" + z.base.soulPalace + " / 身宫" + z.base.bodyPalace)
      ]),
      el("div", { class: "kv-list" }, [
        el("div", { class: "kv-k" }, "命主 / 身主"),
        el("div", { class: "kv-v" }, z.base.soul + " / " + z.base.body),
        el("div", { class: "kv-k" }, "当前时间层"),
        el("div", { class: "kv-v" }, activeScopeLabel),
        el("div", { class: "kv-k" }, "生年四化"),
        el("div", { class: "kv-v" }, originSummary),
        layerSummary ? el("div", { class: "kv-k" }, "当层四化") : null,
        layerSummary ? el("div", { class: "kv-v" }, layerSummary) : null
      ]),
      el("div", { class: "legend-row" }, [
        el("span", {}, [el("span", { class: "legend-dot", style: { background: "var(--accent)" } }), "当前选中"]),
        el("span", {}, [el("span", { class: "legend-dot", style: { background: "var(--opp-ring)" } }), "对宫"]),
        el("span", {}, [el("span", { class: "legend-dot", style: { background: "var(--trine-ring)" } }), "三合两宫"])
      ])
    ]);
    grid.appendChild(centerBox);

    // 4×4 方盘宫干飞化 SVG 矢量轨迹连线（基于选中宫干 + 当前所选流派）
    var selectedFlyStars = schoolMutagens(state.ziweiSchool, selectedPalace.stem) || [];
    var selectedFlights = MUTAGENS.map(function (mut, i) {
      var st = selectedFlyStars[i] || "";
      var targetPalace = st ? locateStarInZiwei(z, st) : null;
      return { mutagen: mut, star: st, target: targetPalace };
    });

    var gridWrap = el("div", { class: "zw-grid-wrap" }, [grid]);
    if (state.showFlyLines && typeof document.createElementNS === "function") {
      var svg = svgEl("svg", { class: "zw-fly-svg", viewBox: "0 0 400 400", preserveAspectRatio: "none", "aria-hidden": "true" });
      var defs = svgEl("defs");
      MUTAGENS.forEach(function (mut, mi) {
        var marker = svgEl("marker", {
          id: "arr-" + mi,
          viewBox: "0 0 10 10",
          refX: "8",
          refY: "5",
          markerWidth: "5",
          markerHeight: "5",
          orient: "auto-start-reverse"
        });
        marker.appendChild(svgEl("path", { d: "M 0 1.5 L 10 5 L 0 8.5 z", fill: MUT_COLOR[mut] }));
        defs.appendChild(marker);
      });
      svg.appendChild(defs);
      var sPos = BRANCH_GRID[selectedPalace.branch] || [1, 1];
      var sx = (sPos[0] - 0.5) * 100;
      var sy = (sPos[1] - 0.5) * 100;
      var pairCount = {};
      selectedFlights.forEach(function (fl, mi) {
        if (!fl.target) return;
        var tPos = BRANCH_GRID[fl.target.branch] || [1, 1];
        var tx = (tPos[0] - 0.5) * 100;
        var ty = (tPos[1] - 0.5) * 100;
        var color = MUT_COLOR[fl.mutagen];
        if (fl.target.index === selectedPalace.index) {
          // 离心自化：外沿小回环
          var rOff = 14 + mi * 4;
          var loop = svgEl("circle", {
            cx: sx + (sPos[0] <= 2 ? -24 : 24),
            cy: sy + (sPos[1] <= 2 ? -20 : 20),
            r: rOff * 0.45,
            fill: "none",
            stroke: color,
            "stroke-width": "1.6",
            "stroke-dasharray": "3 2",
            opacity: "0.9"
          });
          svg.appendChild(loop);
          return;
        }
        var key = fl.target.index;
        var seq = pairCount[key] || 0;
        pairCount[key] = seq + 1;
        var dx = tx - sx, dy = ty - sy;
        var dist = Math.sqrt(dx * dx + dy * dy) || 1;
        // 缩短起终点以免压文字
        var pad = 26;
        var x1 = sx + (dx / dist) * pad, y1 = sy + (dy / dist) * pad;
        var x2 = tx - (dx / dist) * pad, y2 = ty - (dy / dist) * pad;
        // 法向量弯曲，避免两条线重叠，并尽量绕过中宫文字
        var bend = (seq % 2 === 0 ? 1 : -1) * (18 + Math.floor(seq / 2) * 14 + (mi - 1.5) * 5);
        var cx = (x1 + x2) / 2 - (dy / dist) * bend;
        var cy = (y1 + y2) / 2 + (dx / dist) * bend;
        svg.appendChild(svgEl("path", {
          d: "M " + x1.toFixed(1) + " " + y1.toFixed(1) + " Q " + cx.toFixed(1) + " " + cy.toFixed(1) + " " + x2.toFixed(1) + " " + y2.toFixed(1),
          fill: "none",
          stroke: color,
          "stroke-width": "1.65",
          "stroke-linecap": "round",
          opacity: "0.78",
          "marker-end": "url(#arr-" + mi + ")"
        }));
      });
      gridWrap.appendChild(svg);
    }

    // 右侧宫位详情检视器
    var emptyInfo = (z.emptyPalaces || []).find(function (ep) { return ep.palaceIndex === selectedPalace.index; });
    var outSelf = (z.selfTransforms || []).filter(function (sf) { return sf.palaceIndex === selectedPalace.index; });
    var inSelf = (z.inwardSelfTransforms || []).filter(function (sf) { return sf.fromPalaceIndex === selectedPalace.index; });
    var flanks = (z.flankingClues || []).filter(function (fc) { return fc.palaceIndex === selectedPalace.index; });
    var sanfang = (z.sanfangClues || []).filter(function (sc) { return sc.anchorPalace === selectedPalace.name; });
    var surroundedNames = (selectedPalace.surroundedIndices || []).map(function (idx) {
      var sp = z.palaces.find(function (x) { return x.index === idx; });
      return sp ? sp.name + "(" + sp.branch + ")" : "";
    }).filter(Boolean);

    var inspector = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "宫位检视：" + selectedPalace.name + "（" + selectedPalace.stem + selectedPalace.branch + "）"),
        activeScopeNames && activeScopeNames[selectedPalace.index]
          ? tag("当前层：" + activeScopeNames[selectedPalace.index], "tag-accent")
          : null
      ]),
      el("div", { class: "kv-list" }, [
        el("div", { class: "kv-k" }, "主星"),
        el("div", { class: "kv-v" }, selectedPalace.majorStars.length
          ? selectedPalace.majorStars.map(function (s) { return s.name + (s.brightness ? "(" + s.brightness + ")" : "") + (s.mutagen ? "·生年" + s.mutagen : ""); }).join("、")
          : "本宫无主星"),
        emptyInfo ? el("div", { class: "kv-k" }, "空宫借星") : null,
        emptyInfo ? el("div", { class: "kv-v" }, "借对宫" + emptyInfo.oppositePalace + "(" + emptyInfo.oppositeBranch + ")：" + (emptyInfo.borrowedMajorStars || []).map(function (s) { return s.name + (s.brightness ? "(" + s.brightness + ")" : ""); }).join("、")) : null,
        el("div", { class: "kv-k" }, "辅星"),
        el("div", { class: "kv-v" }, selectedPalace.minorStars.length ? selectedPalace.minorStars.map(function (s) { return s.name; }).join("、") : "无"),
        el("div", { class: "kv-k" }, "杂曜"),
        el("div", { class: "kv-v" }, selectedPalace.adjectiveStars.length ? selectedPalace.adjectiveStars.map(function (s) { return s.name; }).join("、") : "无"),
        el("div", { class: "kv-k" }, "三方四正"),
        el("div", { class: "kv-v" }, surroundedNames.join(" · ")),
        el("div", { class: "kv-k" }, "本宫飞化"),
        el("div", { class: "kv-v" }, selectedFlights.map(function (fl) {
          var mark = fl.target && fl.target.index === selectedPalace.index ? "（自化）" : fl.target && fl.target.index === oppIdx ? "（向心）" : "";
          return "化" + fl.mutagen + ":" + fl.star + "→" + (fl.target ? fl.target.name + mark : "未定位");
        }).join("；")),
        el("div", { class: "kv-k" }, "自化线索"),
        el("div", { class: "kv-v" }, (outSelf.length || inSelf.length)
          ? outSelf.map(function (x) { return "离心自化" + x.mutagen + "(" + x.star + ")"; })
              .concat(inSelf.map(function (x) { return "向心化" + x.mutagen + "(" + x.star + ")→" + x.toPalace; }))
              .join("；")
          : "无离心/向心自化"),
        el("div", { class: "kv-k" }, "夹宫线索"),
        el("div", { class: "kv-v" }, flanks.length ? flanks.map(function (f) { return f.label + "（" + f.left.palace + f.left.star + " / " + f.right.palace + f.right.star + "）"; }).join("；") : "无"),
        el("div", { class: "kv-k" }, "结构线索"),
        el("div", { class: "kv-v" }, sanfang.length ? sanfang.map(function (s) { return s.label + "（" + s.evidence + "）"; }).join("；") : "无（均标未决，不直接断吉凶）")
      ])
    ]);

    var allCluesCard = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, "全盘夹宫与三方四正结构线索（v5）"),
        el("span", { class: "subtle" }, "全部标记 judgment=unresolved")
      ]),
      el("div", { class: "chip-row" },
        (z.flankingClues || []).map(function (f) { return tag(f.palace + "：" + f.label); })
          .concat((z.sanfangClues || []).map(function (s) { return tag(s.anchorPalace + "：" + s.label, "tag-accent"); }))
      )
    ]);

    var mutagenJumpCard = el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, (state.ziweiLayer === "origin" ? "生年四化" : "当层四化") + "落宫跳转"),
        el("span", { class: "subtle" }, "点击定位至对应宫位")
      ]),
      el("div", { style: { display: "flex", flexDirection: "column", gap: "6px" } }, activeLayerRows.map(function (row) {
        return el("button", {
          type: "button",
          class: "mut-jump",
          disabled: row.palaceIndex === null,
          onClick: function () {
            if (row.palaceIndex !== null) {
              state.selectedPalaceIdx = row.palaceIndex;
              renderApp();
            }
          }
        }, [
          el("span", {}, [
            el("span", { class: "mut-badge mut-" + row.mutagen, style: { marginLeft: "0", marginRight: "6px" } }, "化" + row.mutagen),
            el("strong", {}, row.star)
          ]),
          el("span", { class: "subtle" },
            "本命" + row.natalPalace + (row.scopePalace ? " · 当层" + row.scopePalace : "")
          )
        ]);
      }))
    ]);

    var sideCol = el("div", { class: "zw-side" }, [inspector, mutagenJumpCard]);

    var schoolItems = ((DATA.meta && DATA.meta.ziweiSchools) || []).map(function (s) {
      return { value: s.id, label: s.shortLabel };
    });
    var schoolDiffBanner = (z.mutagenSchoolDiff && !z.mutagenSchoolDiff.allActiveLayersIdentical)
      ? el("div", { class: "banner-warn", style: { fontSize: "12px", padding: "8px 11px" } }, [
          el("strong", {}, "四化流派敏感提示（当前：" + (activeSchoolMeta ? activeSchoolMeta.label : state.ziweiSchool) + "）："),
          "本盘在 " + z.mutagenSchoolDiff.divergentLayers.map(function (l) { return l.label; }).join("、") + " 落入分歧天干（戊/庚/壬），切换右侧流派可实时对照落宫与飞化差异。"
        ])
      : null;

    return el("div", { style: { display: "flex", flexDirection: "column", gap: "14px" } }, [
      el("div", { class: "zw-toolbar" }, [
        segmented(layerItems, state.ziweiLayer, function (v) { state.ziweiLayer = v; renderApp(); }, "紫微时间层切换"),
        el("div", { class: "zw-toolbar-right" }, [
          schoolItems.length ? segmented(schoolItems, state.ziweiSchool, function (s) { state.ziweiSchool = s; renderApp(); }, "紫微四化流派切换") : null,
          segmented([{ value: true, label: "飞化连线：开" }, { value: false, label: "关" }], state.showFlyLines, function (v) { state.showFlyLines = v; renderApp(); }, "宫干飞化连线开关")
        ])
      ]),
      schoolDiffBanner,
      el("div", { class: "zw-layout" }, [gridWrap, sideCol]),
      ((z.flankingClues && z.flankingClues.length) || (z.sanfangClues && z.sanfangClues.length)) ? allCluesCard : null
    ]);
  }

  function buildReportPanel(rep) {
    if (!rep) return el("div", { class: "card" }, "未附加报告 JSON；可使用 --report <report.json> 一并渲染已校验报告。");
    var frag = el("div", { class: "report-section" });
    frag.appendChild(el("div", { class: "card" }, [
      el("div", { class: "card-title" }, [
        el("span", {}, rep.title),
        tag("已通过 validateReport 校验", "tag-accent")
      ]),
      el("div", { style: { fontSize: "13px", color: "var(--text-secondary)" } }, rep.uncertainty),
      rep.timeReference ? el("div", { class: "subtle", style: { marginTop: "6px" } },
        "时间基准：" + rep.timeReference.asOfDate + "（" + rep.timeReference.timeZone + "）"
      ) : null
    ]));

    rep.sections.forEach(function (sec) {
      frag.appendChild(el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [el("span", {}, sec.title), el("span", { class: "subtle" }, sec.claims.length + " 条陈述")]),
        el("div", { style: { display: "flex", flexDirection: "column", gap: "8px" } }, sec.claims.map(function (c) {
          return el("div", { class: "claim-item" }, [
            el("div", {}, c.text),
            el("div", { class: "claim-boundary" }, [
              tag(STATUS_LABEL[c.premiseStatus] || c.premiseStatus, c.premiseStatus === "unresolved" ? "tag-warn" : "tag-accent"),
              tag("把握度：" + (CONF_LABEL[c.confidence] || c.confidence)),
              el("span", {}, "成立条件：" + c.conditions)
            ]),
            (c.factLabels && c.factLabels.length) ? el("div", { class: "claim-meta" }, c.factLabels.map(function (fl) {
              return tag("依据：" + fl);
            })) : null
          ]);
        }))
      ]));
    });

    if (rep.crossSystem && rep.crossSystem.length) {
      frag.appendChild(el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [el("span", {}, "八字与紫微对照")]),
        el("div", { style: { display: "flex", flexDirection: "column", gap: "8px" } }, rep.crossSystem.map(function (x) {
          return el("div", { class: "claim-item" }, [
            el("div", { class: "chip-row", style: { marginBottom: "5px" } }, [
              tag(x.targetTitle || "综合", "tag-accent"),
              tag(REL_LABEL[x.relationship] || x.relationship),
              tag(STATUS_LABEL[x.premiseStatus] || x.premiseStatus, x.premiseStatus === "unresolved" ? "tag-warn" : "")
            ]),
            el("div", {}, x.text)
          ]);
        }))
      ]));
    }

    var reasoningBlocks = [];
    (rep.baziReasoning || []).forEach(function (a) { reasoningBlocks.push({ sys: "八字", item: a }); });
    (rep.ziweiReasoning || []).forEach(function (a) { reasoningBlocks.push({ sys: "紫微", item: a }); });
    if (reasoningBlocks.length) {
      frag.appendChild(el("div", { class: "card" }, [
        el("div", { class: "card-title" }, [el("span", {}, "结构化论证与反证复核"), el("span", { class: "subtle" }, reasoningBlocks.length + " 项")]),
        el("div", { class: "bento-2" }, reasoningBlocks.map(function (b) {
          var a = b.item;
          return el("div", { class: "claim-item" }, [
            el("div", { style: { display: "flex", justifyContent: "space-between", marginBottom: "6px", fontWeight: "650" } }, [
              el("span", {}, b.sys + " · " + a.topicTitle + "（" + a.candidate + "）"),
              tag(STATUS_LABEL[a.status] || a.status, a.status === "unresolved" ? "tag-warn" : "tag-accent")
            ]),
            el("div", { class: "kv-list" }, [
              el("div", { class: "kv-k" }, "判断"), el("div", { class: "kv-v" }, a.conclusion),
              el("div", { class: "kv-k" }, "反证复核"), el("div", { class: "kv-v" }, a.counterReview),
              el("div", { class: "kv-k" }, "成立条件"), el("div", { class: "kv-v" }, a.conditions),
              el("div", { class: "kv-k" }, "替代读法"), el("div", { class: "kv-v" }, a.alternatives)
            ])
          ]);
        }))
      ]));
    }

    if (rep.usedFacts && rep.usedFacts.length) {
      frag.appendChild(el("details", { class: "fold" }, [
        el("summary", {}, "展开报告引用的计算事实附录（" + rep.usedFacts.length + " 条）"),
        el("div", { style: { display: "flex", flexDirection: "column", gap: "8px", marginTop: "10px" } }, rep.usedFacts.map(function (f) {
          return el("details", { class: "fold" }, [
            el("summary", {}, f.label + "（" + f.candidate + " · " + f.id + "）"),
            el("pre", { class: "json-box" }, JSON.stringify(f.value, null, 2))
          ]);
        }))
      ]));
    }
    return frag;
  }

  function renderApp() {
    var root = document.getElementById("app");
    if (!root) return;
    root.textContent = "";
    var cand = DATA.candidates[state.candidateIdx] || DATA.candidates[0];

    var viewItems = [];
    if (DATA.report) viewItems.push({ value: "report", label: "完整报告" });
    if (DATA.meta.mode === "combined") viewItems.push({ value: "overview", label: "总览" });
    if (DATA.meta.mode !== "ziwei") viewItems.push({ value: "bazi", label: "八字命盘" });
    if (DATA.meta.mode !== "bazi") viewItems.push({ value: "ziwei", label: "紫微斗数" });
    if (!viewItems.some(function (v) { return v.value === state.view; })) state.view = viewItems[0].value;

    var titlebar = el("header", { class: "titlebar" }, [
      el("div", { class: "titlebar-left" }, [
        el("div", { class: "traffic-lights", "aria-hidden": "true" }, [
          el("span", { class: "tl tl-red" }, "×"),
          el("span", { class: "tl tl-yellow" }, "−"),
          el("span", { class: "tl tl-green" }, "+")
        ]),
        el("div", { class: "title-meta" }, [
          el("h1", {}, DATA.report ? DATA.report.title : ("whoami 命盘检视器" + (DATA.meta.place ? " · " + DATA.meta.place : ""))),
          el("div", { class: "title-sub" }, [
            "口径 " + (TIME_MODE_LABEL[DATA.meta.timeMode] || DATA.meta.timeMode) + " · 年份 " + (DATA.meta.years || []).join(",") + " · ",
            el("span", { style: { whiteSpace: "nowrap" } }, "候选 " + DATA.candidates.length + " 个"),
            " · " + DATA.meta.evidenceSchema
          ])
        ])
      ]),
      el("div", { class: "titlebar-controls" }, [
        DATA.candidates.length > 1 ? segmented(DATA.candidates.map(function (c, i) {
          return { value: i, label: c.label };
        }), state.candidateIdx, function (i) {
          state.candidateIdx = i;
          state.baziDecadeIdx = defaultDecadeIndexFor(DATA.candidates[i]);
          state.selectedPalaceIdx = null;
          renderApp();
        }, "候选命盘切换") : null,
        segmented(viewItems, state.view, function (v) { state.view = v; renderApp(); }, "视图切换"),
        segmented([{ value: "light", label: "浅色" }, { value: "dark", label: "深色" }], state.theme, function (t) {
          state.theme = t; applyTheme(); renderApp();
        }, "外观主题")
      ])
    ]);

    var body = el("main", { class: "content" });

    // 多候选不确定性横幅与差异矩阵
    if (DATA.meta.status === "ambiguous" || DATA.candidates.length > 1) {
      var diffLines = [];
      if (DATA.candidateDiff && DATA.candidateDiff.bazi) {
        var bd = DATA.candidateDiff.bazi;
        diffLines.push("八字共同柱：" + (bd.sharedPillars.join("、") || "无") + "；差异柱：" + (bd.differingPillars.map(function (x) { return (POS_LABEL[x.position] || x.position) + "(" + x.values.join(" vs ") + ")"; }).join("；") || "无"));
      }
      if (DATA.candidateDiff && DATA.candidateDiff.ziwei) {
        var zd = DATA.candidateDiff.ziwei;
        diffLines.push("紫微命宫对照：" + zd.lifePalaceSummaries.join(" vs ") + "；五行局：" + zd.fiveElementsClasses.join(" vs "));
      }
      body.appendChild(el("div", { class: "banner-warn" }, [
        el("strong", {}, "多候选边界提示（ambiguous）："),
        "当前出生资料落入时辰/节气/真太阳时边界，存在 " + DATA.candidates.length + " 个候选盘，不可按唯一命盘解读。请切换顶部候选逐一对照。",
        diffLines.length ? el("div", { style: { marginTop: "6px" } }, diffLines.join(" ｜ ")) : null
      ]));
    }

    if (state.view === "report") {
      body.appendChild(buildReportPanel(DATA.report));
    } else if (state.view === "bazi") {
      body.appendChild(buildBaziPanel(cand));
    } else if (state.view === "ziwei") {
      body.appendChild(buildZiweiPanel(cand));
    } else {
      if (cand.bazi) body.appendChild(buildBaziPanel(cand));
      if (cand.ziwei) body.appendChild(buildZiweiPanel(cand));
    }

    var footer = el("footer", { class: "footer" }, [
      el("span", {}, "边界声明：本页为传统命理框架下的离线确定性排盘与条件性结构展示，不构成现实事件预测保证；不连接外部网络。"),
      el("span", { style: { fontVariantNumeric: "tabular-nums" } }, "chartId " + String(DATA.meta.chartId).slice(0, 12) + " · evidenceId " + String(DATA.meta.evidenceId).slice(0, 12))
    ]);

    root.appendChild(el("div", { class: "window" }, [titlebar, body, footer]));
  }

  renderApp();
})();
`;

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
    '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; script-src \'unsafe-inline\'; img-src data:;">',
    `<title>${escapeHtml(pageTitle)}</title>`,
    `<style>${CSS}</style>`,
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
    `<script>${CLIENT_JS}</script>`,
    "</body>",
    "</html>",
    "",
  ].join("\n");
}
