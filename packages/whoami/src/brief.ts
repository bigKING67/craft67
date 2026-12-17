import type { Chart } from "./chart.js";
import type { Evidence } from "./evidence.js";
import { InputError } from "./input.js";
import type {
  baziCycleTenGods,
  baziNatalStructure,
  baziNatalSupplement,
} from "./bazi-supplement.js";
import type { cycleRelations } from "./cycle-relations.js";
import type { wealthReview } from "./wealth-review.js";
import type { patternReview } from "./pattern-review.js";
import type { externalPatternCandidates } from "./external-patterns.js";
import type { ziweiTransforms } from "./ziwei-transforms.js";
import type { ziweiFlyingTransforms } from "./ziwei-flying.js";
import type {
  ziweiDecadalScopes,
  ziweiPalaceAnalysis,
  ziweiStructuralClues,
} from "./ziwei-supplement.js";
import type { baziClimateIndex } from "./bazi-climate.js";
import type { ziweiMutagenSchoolDiff } from "./ziwei-schools.js";
import { describeLayerEntry, ziweiLayerReview } from "./ziwei-layer-review.js";

export type BriefMode = "combined" | "bazi" | "ziwei";

const POS: Record<string, string> = { year: "年", month: "月", day: "日", hour: "时" };
const CAT: Record<string, string> = { support: "支持", risk: "风险", rescue: "救应" };
const ROLE: Record<string, string> = { main: "本气", middle: "中气", residual: "余气" };

type MonthlyBaziEntry = ReturnType<typeof import("./bazi-supplement.js").enrichMonthlyCycles>[number];

function factVal<T>(e: Evidence, candidate: string, suffix: string): T | undefined {
  return e.facts.find((f) => f.id === `${candidate}.${suffix}`)?.value as T | undefined;
}

function fmtStar(s: { name: string; brightness?: string; mutagen?: string }) {
  const meta = [s.brightness, s.mutagen ? `生年${s.mutagen}` : ""].filter(Boolean).join("/");
  return meta ? `${s.name}(${meta})` : s.name;
}

function fmtTransforms(
  items: { mutagen: string; star: string | null; status: string; targets: { natalPalace: string; scopePalace?: string | null }[] }[],
  scopeLabel?: string,
) {
  return items
    .map((t) => {
      if (t.status !== "located" || !t.targets.length)
        return `${t.mutagen}:${t.star ?? "缺"}(${t.status})`;
      const hit = t.targets[0]!;
      const scope = scopeLabel && "scopePalace" in hit ? `/${scopeLabel}${hit.scopePalace ?? "未定位"}` : "";
      return `${t.mutagen}:${t.star}→本命${hit.natalPalace}${scope}`;
    })
    .join("；");
}

function fmtCycleRels(rels: { layer: string; scope: string; kind: string; positions: string[]; value: string }[]) {
  if (!rels.length) return "无显式合冲刑害伏反";
  return rels
    .map((r) => `${r.layer}:${r.kind}(${r.value}@${r.positions.join("-")})`)
    .join("；");
}

export function buildBriefData(chart: Chart, evidence: Evidence, mode: BriefMode = "combined") {
  if (chart.status === "needs-input")
    throw new InputError("MISSING_TIME", chart.questions[0]!);
  const candidates = chart.candidates.map((c, idx) => {
    const label = chart.candidates.length === 1 ? "当前命盘" : `候选 ${idx + 1}`;
    const id = c.id;
    const includeBazi = mode !== "ziwei";
    const includeZiwei = mode !== "bazi";

    let baziSection: Record<string, unknown> | undefined;
    if (includeBazi) {
      const supp = factVal<ReturnType<typeof baziNatalSupplement>>(evidence, id, "bazi.natalSupplement");
      const structure = factVal<ReturnType<typeof baziNatalStructure>>(evidence, id, "bazi.natalStructure");
      const climateIdx = factVal<ReturnType<typeof baziClimateIndex>>(evidence, id, "bazi.climateIndex");
      const cycleTG = factVal<ReturnType<typeof baziCycleTenGods>>(evidence, id, "bazi.cycleTenGods");
      const rels = factVal<{ kind: string; positions: string[]; branches: string }[]>(evidence, id, "bazi.relations") ?? [];
      const roots = factVal<{ position: string; branch: string; hiddenStem: string; tenGod: string; sameStemAsDayMaster: boolean; clashSources: { position: string; branch: string }[] }[]>(evidence, id, "bazi.rootDetails") ?? [];
      const wealth = factVal<ReturnType<typeof wealthReview>>(evidence, id, "bazi.wealthReview");
      const pattern = factVal<ReturnType<typeof patternReview>>(evidence, id, "bazi.patternReview");
      const external = factVal<ReturnType<typeof externalPatternCandidates>>(evidence, id, "bazi.externalPatterns");
      const cycleRels = factVal<ReturnType<typeof cycleRelations>>(evidence, id, "bazi.cycleRelations") ?? [];
      const monthly = factVal<MonthlyBaziEntry[]>(evidence, id, "bazi.monthlyCycles");

      const decadeTimeByIndex = new Map(
        c.bazi.cycles.decades.map((d) => [d.index, { startCivil: d.startCivil, endExclusiveCivil: d.endExclusiveCivil }]),
      );
      const activeDecadeIndices = new Set(
        cycleRels.flatMap((y) => y.decades.map((d) => d.index)),
      );
      const relevantDecades = (cycleTG?.decades ?? [])
        .filter(
          (d) =>
            activeDecadeIndices.has(d.index) ||
            activeDecadeIndices.has(d.index - 1) ||
            activeDecadeIndices.has(d.index + 1),
        )
        .map((d) => ({
          ...d,
          startCivil: decadeTimeByIndex.get(d.index)?.startCivil ?? "",
          endExclusiveCivil: decadeTimeByIndex.get(d.index)?.endExclusiveCivil ?? "",
        }));

      baziSection = {
        dayMaster: c.bazi.dayMaster,
        pillars: c.bazi.pillars.map((p, i) => ({
          position: p.position,
          value: p.value,
          tenGod: p.tenGod,
          hiddenStems: p.hiddenStems,
          ...(supp?.pillars[i]
            ? {
                nayin: supp.pillars[i]!.nayin,
                dayMasterStage: supp.pillars[i]!.dayMasterStage,
                selfSitStage: supp.pillars[i]!.selfSitStage,
                inDayXunKong: supp.pillars[i]!.inDayXunKong,
                inYearXunKong: supp.pillars[i]!.inYearXunKong,
              }
            : {}),
        })),
        xunkong: supp?.xunkong,
        seasonContext: supp?.seasonContext,
        climateIndex: climateIdx,
        stemPresence: supp?.stemPresence,
        roots,
        natalRelations: rels,
        stemRelations: structure?.stemRelations ?? [],
        classicalStars: (structure?.classicalStars ?? []).filter((s) => s.hitPositions.length > 0),
        wealthReview: wealth
          ? {
              status: wealth.status,
              candidates: wealth.candidates,
              sealPlacement: { status: wealth.sealPlacement.status, conclusion: wealth.sealPlacement.conclusion },
              officerBranch: { status: wealth.officerBranch.status, blockers: wealth.officerBranch.blockers, conclusion: wealth.officerBranch.conclusion },
              observedChecks: wealth.checks.filter((x) => x.prerequisite === "observed").map((x) => ({ id: x.id, label: x.label, pending: x.pending })),
            }
          : undefined,
        activePatterns: pattern
          ? [
              ...pattern.patterns
                .filter((p) => p.status === "candidate-only")
                .map((p) => ({
                  id: p.id,
                  label: p.label,
                  entry: p.entry,
                  competingExposed: p.competingExposed,
                  observedChecks: p.checks.filter((x) => x.prerequisite === "observed").map((x) => ({ id: x.id, category: x.category, label: x.label, quote: x.quote, pending: x.pending })),
                })),
              ...(pattern.extendedPatterns ?? [])
                .filter((p) => p.status === "candidate-only")
                .map((p) => ({
                  id: p.id,
                  label: p.label,
                  entry: p.entry,
                  useGodCandidates: p.useGodCandidates,
                  observedChecks: p.checks.filter((x) => x.prerequisite === "observed").map((x) => ({ id: x.id, category: x.category, label: x.label, quote: x.quote, pending: x.pending })),
                })),
            ]
          : [],
        activeExternalPatterns: external
          ? {
              gate: external.gate,
              candidates: external.candidates
                .filter((k) => k.status !== "not-observed")
                .map((k) => ({
                  id: k.id,
                  label: k.label,
                  status: k.status,
                  blockers: k.blockers.filter((b) => b.observed).map((b) => b.condition),
                  pending: k.pending,
                })),
            }
          : undefined,
        cycles: {
          direction: c.bazi.cycles.direction,
          startAge: c.bazi.cycles.startAge,
          startCivil: c.bazi.cycles.startCivil,
          uncertainty: c.bazi.cycles.uncertainty,
          relevantDecades: relevantDecades.length
            ? relevantDecades
            : (cycleTG?.decades ?? []).slice(0, 4).map((d) => ({
                ...d,
                startCivil: decadeTimeByIndex.get(d.index)?.startCivil ?? "",
                endExclusiveCivil: decadeTimeByIndex.get(d.index)?.endExclusiveCivil ?? "",
              })),
          yearly: cycleRels.map((yr) => {
            const tg = cycleTG?.yearly.find((x) => x.year === yr.year);
            return {
              ...yr,
              ...(tg
                ? {
                    stemTenGod: tg.stemTenGod,
                    hiddenStems: tg.hiddenStems,
                    dayMasterStage: tg.dayMasterStage,
                    inDayXunKong: tg.inDayXunKong,
                  }
                : {}),
            };
          }),
          ...(monthly ? { monthly } : {}),
        },
        refIndex: {
          strength: { facts: [`${id}.bazi.month`, `${id}.bazi.rootDetails`, `${id}.bazi.natalSupplement`, `${id}.bazi.natalStructure`, `${id}.bazi.dayMaster`], rules: [`${id}.R-bazi-structure`, `${id}.R-bazi-root-review`] },
          pattern: { facts: [`${id}.bazi.monthExposure`, `${id}.bazi.wealthReview`, `${id}.bazi.patternReview`, `${id}.bazi.externalPatterns`], rules: [`${id}.R-bazi-month-exposure`, `${id}.R-bazi-wealth-review`, `${id}.R-bazi-pattern-review`] },
          climate: { facts: [`${id}.bazi.month`, `${id}.bazi.dayMaster`, `${id}.bazi.natalSupplement`, `${id}.bazi.climateIndex`], rules: [`${id}.R-bazi-structure`] },
          balance: { facts: [`${id}.bazi.rootDetails`, `${id}.bazi.relations`, `${id}.bazi.natalSupplement`, `${id}.bazi.natalStructure`], rules: [`${id}.R-bazi-structure`, `${id}.R-bazi-root-review`] },
          selection: { facts: [`${id}.bazi.monthExposure`, `${id}.bazi.wealthReview`, `${id}.bazi.patternReview`, `${id}.bazi.rootDetails`, `${id}.bazi.natalSupplement`, `${id}.bazi.climateIndex`], rules: [`${id}.R-bazi-structure`, `${id}.R-bazi-pattern-review`, `${id}.R-bazi-wealth-review`] },
          "bazi-timing": {
            facts: [
              `${id}.bazi.cycles`,
              `${id}.bazi.cycleRelations`,
              `${id}.bazi.cycleTenGods`,
              `${id}.bazi.relations`,
              ...(monthly ? [`${id}.bazi.monthlyCycles`] : []),
            ],
            rules: [`${id}.R-bazi-timing`],
          },
        },
      };
    }

    let ziweiSection: Record<string, unknown> | undefined;
    if (includeZiwei) {
      const transforms = factVal<ReturnType<typeof ziweiTransforms>>(evidence, id, "ziwei.transformations")!;
      const flying = factVal<ReturnType<typeof ziweiFlyingTransforms>>(evidence, id, "ziwei.flyingTransforms");
      const decadalScopes = factVal<ReturnType<typeof ziweiDecadalScopes>>(evidence, id, "ziwei.decadalScopes");
      const palaceAnalysis = factVal<ReturnType<typeof ziweiPalaceAnalysis>>(evidence, id, "ziwei.palaceAnalysis");
      const structuralClues = factVal<ReturnType<typeof ziweiStructuralClues>>(evidence, id, "ziwei.structuralClues");
      const mutagenSchoolDiff = factVal<ReturnType<typeof ziweiMutagenSchoolDiff>>(evidence, id, "ziwei.mutagenSchoolDiff");
      const ziweiMonthly = factVal<NonNullable<Chart["candidates"][number]["ziwei"]["monthly"]>>(evidence, id, "ziwei.monthly");
      const layerReview = ziweiLayerReview(transforms, decadalScopes);

      const palaceIdByName = (name: string) => {
        const found = c.ziwei.palaces.find((p) => p.name === name);
        return found ? `${id}.ziwei.palace-${found.index}` : undefined;
      };

      ziweiSection = {
        base: {
          lunarDate: c.ziwei.lunarDate,
          birthLunarYear: c.ziwei.settings.birthLunarYear,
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
          surroundedIndices: p.surroundedIndices,
        })),
        emptyPalaces: palaceAnalysis?.emptyPalaces ?? [],
        selfTransforms: flying?.selfTransforms ?? [],
        inwardSelfTransforms: palaceAnalysis?.inwardSelfTransforms ?? [],
        flankingClues: structuralClues?.flankingClues ?? [],
        sanfangClues: structuralClues?.sanfangClues ?? [],
        mutagenSchoolDiff: mutagenSchoolDiff ?? null,
        originTransforms: transforms.origin,
        decadalScopes: decadalScopes?.decadals ?? [],
        yearlyTopicAnchors: palaceAnalysis?.yearlyTopicAnchors ?? [],
        yearlyTransforms: transforms.yearly,
        layerReview,
        ...(ziweiMonthly ? { monthly: ziweiMonthly } : {}),
        refIndex: {
          "ziwei-structure": { facts: [`${id}.ziwei.base`, palaceIdByName("命宫"), `${id}.ziwei.palaceAnalysis`, `${id}.ziwei.structuralClues`].filter(Boolean), rules: [`${id}.R-ziwei-事业`] },
          "ziwei-career": { facts: [palaceIdByName("官禄"), `${id}.ziwei.palaceAnalysis`, `${id}.ziwei.decadalScopes`, `${id}.ziwei.structuralClues`].filter(Boolean), rules: [`${id}.R-ziwei-事业`] },
          "ziwei-wealth": { facts: [palaceIdByName("财帛"), `${id}.ziwei.palaceAnalysis`, `${id}.ziwei.decadalScopes`, `${id}.ziwei.structuralClues`].filter(Boolean), rules: [`${id}.R-ziwei-财运`] },
          "ziwei-relationships": { facts: [palaceIdByName("夫妻"), `${id}.ziwei.palaceAnalysis`, `${id}.ziwei.decadalScopes`, `${id}.ziwei.structuralClues`].filter(Boolean), rules: [`${id}.R-ziwei-关系`] },
          "ziwei-timing": {
            facts: [
              `${id}.ziwei.cycles`,
              `${id}.ziwei.transformations`,
              `${id}.ziwei.decadalScopes`,
              `${id}.ziwei.flyingTransforms`,
              `${id}.ziwei.palaceAnalysis`,
              `${id}.ziwei.mutagenSchoolDiff`,
              ...(ziweiMonthly ? [`${id}.ziwei.monthly`] : []),
            ],
            rules: [`${id}.R-ziwei-transformations`],
          },
        },
      };
    }

    return {
      id,
      label,
      representativeTime: c.representativeTime,
      ...(baziSection ? { bazi: baziSection } : {}),
      ...(ziweiSection ? { ziwei: ziweiSection } : {}),
    };
  });

  const candidateDiff =
    candidates.length > 1
      ? (() => {
          const allBazi = candidates.every((c) => Boolean(c.bazi));
          const allZiwei = candidates.every((c) => Boolean(c.ziwei));
          const baziDiff = allBazi
            ? (() => {
                const posList = ["year", "month", "day", "hour"] as const;
                const sharedPillars: string[] = [];
                const differingPillars: { position: string; values: string[] }[] = [];
                for (let i = 0; i < posList.length; i += 1) {
                  const vals = candidates.map((c) => (c.bazi as any).pillars[i].value as string);
                  if (new Set(vals).size === 1) sharedPillars.push(`${POS[posList[i]!]}柱${vals[0]}`);
                  else differingPillars.push({ position: posList[i]!, values: vals });
                }
                const dayMasters = candidates.map((c) => (c.bazi as any).dayMaster as string);
                const wealthStatuses = candidates.map((c) => (c.bazi as any).wealthReview?.status as string);
                return {
                  sharedPillars,
                  differingPillars,
                  dayMasterSame: new Set(dayMasters).size === 1,
                  wealthEntryDiffers: new Set(wealthStatuses).size > 1,
                };
              })()
            : undefined;
          const ziweiDiff = allZiwei
            ? (() => {
                const souls = candidates.map((c) => (c.ziwei as any).base.soulPalace as string);
                const bodies = candidates.map((c) => (c.ziwei as any).base.bodyPalace as string);
                const classes = candidates.map((c) => (c.ziwei as any).base.fiveElementsClass as string);
                const lifeMajors = candidates.map((c) => {
                  const lp = (c.ziwei as any).palaces.find((p: any) => p.name === "命宫");
                  return lp ? `${lp.branch}:${lp.majorStars.map((s: any) => s.name).join("/") || "空"}` : "";
                });
                return {
                  soulPalaceSame: new Set(souls).size === 1,
                  soulPalaces: souls,
                  bodyPalaceSame: new Set(bodies).size === 1,
                  bodyPalaces: bodies,
                  fiveElementsClassSame: new Set(classes).size === 1,
                  fiveElementsClasses: classes,
                  lifePalaceSummaries: lifeMajors,
                };
              })()
            : undefined;
          return { ...(baziDiff ? { bazi: baziDiff } : {}), ...(ziweiDiff ? { ziwei: ziweiDiff } : {}) };
        })()
      : undefined;

  return {
    schema: "whoami.brief.v1" as const,
    evidenceSchema: evidence.schema,
    chartId: evidence.chartId,
    evidenceId: evidence.evidenceId,
    status: chart.status,
    mode,
    years: evidence.years,
    granularity: "granularity" in evidence && evidence.granularity === "month" ? ("month" as const) : ("year" as const),
    input: chart.input,
    time: chart.time,
    civilComparison: chart.civilComparison,
    warnings: chart.warnings,
    ...(candidateDiff ? { candidateDiff } : {}),
    candidates,
    limits: evidence.limits,
  };
}

export function renderBrief(chart: Chart, evidence: Evidence, mode: BriefMode = "combined"): string {
  const data = buildBriefData(chart, evidence, mode);
  const lines: string[] = [
    "# whoami 分析简报（确定性预联结视图）",
    "",
    `- **绑定**：\`chartId=${data.chartId}\` | \`evidenceId=${data.evidenceId}\` | \`schema=${data.evidenceSchema}\``,
    `- **范围**：status=\`${data.status}\` | mode=\`${mode}\` | years=\`${data.years.join(",")}\` | granularity=\`${data.granularity}\` | 候选数=${data.candidates.length}`,
    `- **资料**：${chart.input.calendar === "solar" ? "公历" : "农历"} ${chart.input.date}${chart.input.leapMonth ? "（闰月）" : ""} ${chart.input.time}（±${chart.input.uncertaintyMinutes}分）| ${chart.input.gender === "male" ? "男" : "女"} | ${chart.input.place}（${chart.input.longitude}° / ${chart.input.timeZone}）`,
    `- **口径**：${chart.input.timeBasis === "true-solar" ? "真太阳时" : "当地法定时间"} / ${chart.input.dayBoundary === "zi" ? "23:00子初换日" : "00:00午夜换日"}` +
      (data.time
        ? ` | 校正=${data.time.totalCorrectionMinutes >= 0 ? "+" : ""}${data.time.totalCorrectionMinutes.toFixed(1)}分（法定${data.civilComparison?.changed ? "≠真太阳四柱" : "=真太阳四柱"}）`
        : ""),
    `- **来源**：地点=${chart.input.provenance?.placeSource ?? "未核验"}；经度=${chart.input.provenance?.longitudeSource ?? "未核验"}；时区=${chart.input.provenance?.timeZoneSource ?? "未核验"}`,
  ];
  for (const w of chart.warnings) lines.push(`> 注意：${w}`);

  if (data.candidateDiff) {
    lines.push("", "## 多候选共同点与差异速览（不替用户选盘）", "");
    const bd = data.candidateDiff.bazi;
    if (bd) {
      lines.push(
        `- **八字共同柱**：${bd.sharedPillars.join("、") || "无"}`,
        `- **八字分歧柱**：${bd.differingPillars.length ? bd.differingPillars.map((d) => `${POS[d.position]}柱(${d.values.map((v, i) => `候选${i + 1}:${v}`).join(" / ")})`).join("；") : "四柱相同（仅起运或紫微边界差异）"}`,
        `- **日主一致**：${bd.dayMasterSame ? "是" : "否（跨日界，十神体系不同）"}；**财格入口分叉**：${bd.wealthEntryDiffers ? "是" : "否"}`,
      );
    }
    const zd = data.candidateDiff.ziwei;
    if (zd) {
      lines.push(
        `- **紫微命宫**：${zd.soulPalaceSame ? `一致（${zd.soulPalaces[0]}）` : zd.lifePalaceSummaries.map((s, i) => `候选${i + 1}:${s}`).join(" / ")}`,
        `- **紫微身宫**：${zd.bodyPalaceSame ? `一致（${zd.bodyPalaces[0]}）` : zd.bodyPalaces.map((s, i) => `候选${i + 1}:${s}`).join(" / ")}；**五行局**：${zd.fiveElementsClassSame ? zd.fiveElementsClasses[0] : zd.fiveElementsClasses.map((s, i) => `候选${i + 1}:${s}`).join(" / ")}`,
      );
    }
  }

  for (const cand of data.candidates) {
    lines.push("", `## ${cand.label}（\`${cand.id}\`）`);
    if (cand.bazi) {
      const b = cand.bazi as any;
      lines.push(
        "",
        "### 八字本命速览",
        "",
        "| 柱位 | 干支 | 天干十神 | 藏干（十神） | 纳音 | 日主十二长生 | 自坐 | 空亡 |",
        "|---|---|---|---|---|---|---|---|",
        ...b.pillars.map((p: any) => {
          const hid = p.hiddenStems.map((h: any) => `${h.stem}(${h.tenGod})`).join("、");
          const xk = [p.inDayXunKong ? "日空" : "", p.inYearXunKong ? "年空" : ""].filter(Boolean).join("/") || "—";
          return `| ${POS[p.position]}柱 | **${p.value}** | ${p.tenGod} | ${hid} | ${p.nayin ?? "—"} | ${p.dayMasterStage ?? "—"} | ${p.selfSitStage ?? "—"} | ${xk} |`;
        }),
      );
      if (b.xunkong) {
        lines.push(
          "",
          `- **旬空**：日柱${b.xunkong.dayPillar}空\`${b.xunkong.dayBranches.join("")}\`（本命落位：${b.xunkong.dayHitPositions.map((x: any) => `${POS[x.position]}支${x.branch}`).join("、") || "无"}）；年柱${b.xunkong.yearPillar}空\`${b.xunkong.yearBranches.join("")}\`（本命落位：${b.xunkong.yearHitPositions.map((x: any) => `${POS[x.position]}支${x.branch}`).join("、") || "无"}）。`,
        );
      }
      if (b.seasonContext) {
        const sc = b.seasonContext;
        const states = Object.entries(sc.elementSeasonStates).map(([k, v]) => `${k}${v}`).join(" ");
        const climateNote =
          sc.verifiedClimateEntry.status === "verified-entry"
            ? `已核验条目：${sc.verifiedClimateEntry.entry}（候选${sc.verifiedClimateEntry.candidateStem}：透=${sc.verifiedClimateEntry.candidatePresence.visibleAt.map((p: string) => POS[p]).join("、") || "未透"}，藏=${sc.verifiedClimateEntry.candidatePresence.hiddenAt.map((h: any) => `${POS[h.position]}支${h.branch}`).join("、") || "无"}；反核${sc.verifiedClimateEntry.counterCheckStem}：透=${sc.verifiedClimateEntry.counterCheckPresence.visibleAt.map((p: string) => POS[p]).join("、") || "未透"}，藏=${sc.verifiedClimateEntry.counterCheckPresence.hiddenAt.map((h: any) => `${POS[h.position]}支${h.branch}`).join("、") || "无"}）`
            : "无扫描本核验调候条目（仅季节背景，不冒充古籍条目）";
        lines.push(
          `- **月令与气候**：${sc.monthBranch}月（${sc.season}·${sc.climateAxis}）；日主${b.dayMaster}（${sc.dayMasterElement}，月令${sc.dayMasterSeasonState}）；五行状态：${states}；调候：${climateNote}。`,
        );
      }
      if (b.climateIndex) {
        const ci = b.climateIndex;
        const fmtStemList = (arr: any[]) =>
          arr.map((x: any) => `${x.stem}(${x.tenGod}:${x.status === "visible" ? `透${x.visibleAt.map((p: string) => POS[p]).join("")}` : x.status === "hidden-only" ? `仅藏${x.hiddenAt.map((h: any) => `${POS[h.position]}${h.branch}`).join("")}` : "原局未见"})`).join("、");
        const tierLabel = ci.scanVerified ? "1926扫描本核验" : "传统共识索引·未逐页扫描核验";
        lines.push(
          `- **120 组调候索引（${tierLabel}，未裁定最终用神）**：${ci.seasonalFocus} | 主候=${fmtStemList(ci.primaryCandidates)}${ci.secondaryCandidates.length ? ` | 辅候=${fmtStemList(ci.secondaryCandidates)}` : ""}${ci.counterChecks.length ? ` | 反核=${fmtStemList(ci.counterChecks)}` : ""}。`,
        );
      }
      if (b.stemPresence) {
        const present = Object.entries(b.stemPresence)
          .filter(([, v]: [string, any]) => v.visibleAt.length || v.hiddenAt.length)
          .map(([stem, v]: [string, any]) => {
            const vis = v.visibleAt.length ? `透${v.visibleAt.map((p: string) => POS[p]).join("")}` : "";
            const hid = v.hiddenAt.length ? `藏${v.hiddenAt.map((h: any) => `${POS[h.position]}${h.branch}`).join("")}` : "";
            return `${stem}(${v.tenGod}:${[vis, hid].filter(Boolean).join("/")})`;
          })
          .join("、");
        const absent = Object.entries(b.stemPresence)
          .filter(([, v]: [string, any]) => !v.visibleAt.length && !v.hiddenAt.length && !v.isDayMaster)
          .map(([stem, v]: [string, any]) => `${stem}(${v.tenGod})`)
          .join("、");
        lines.push(`- **十干透藏**：已见 ${present || "无"}；未见 ${absent || "无"}。`);
      }
      lines.push(
        `- **日主通根**：${b.roots.length ? b.roots.map((r: any) => `${POS[r.position]}支${r.branch}藏${r.hiddenStem}(${r.tenGod}${r.sameStemAsDayMaster ? ",同干" : ""}${r.clashSources.length ? `,受${r.clashSources.map((x: any) => `${POS[x.position]}${x.branch}`).join("/")}冲` : ",无直接六冲"})`).join("；") : "地支无同五行藏干"}。`,
        `- **本命天干关系**：${b.stemRelations?.length ? b.stemRelations.map((r: any) => `${r.kind}(${r.stems}@${r.positions.map((p: string) => POS[p]).join("-")}${r.adjacent ? ",相邻" : ",隔柱"}${r.transformElement ? `,合化${r.transformElement}` : ""})`).join("；") : "无"}。`,
        `- **本命地支关系**：${b.natalRelations.length ? b.natalRelations.map((r: any) => `${r.kind}(${r.branches}@${r.positions.map((p: string) => POS[p]).join("-")})`).join("；") : "无"}。`,
        ...(b.classicalStars?.length
          ? [`- **经典神煞落位（仅辅助参考）**：${b.classicalStars.map((s: any) => `${s.name}[${s.basis}]→${s.hitPositions.map((h: any) => `${POS[h.position]}支${h.branch}`).join("/")}`).join("；")}。`]
          : []),
      );

      lines.push("", "### 八字格局与外格活跃线索（均未裁定成败）", "");
      if (b.wealthReview) {
        const w = b.wealthReview;
        lines.push(
          `- **财格**：入口=\`${w.status}\` | 财印位置=\`${w.sealPlacement.status}\` | 财官分支=\`${w.officerBranch.status}\`${w.officerBranch.blockers.length ? `（阻断：${w.officerBranch.blockers.join("、")}）` : ""}` +
            (w.observedChecks.length ? ` | 已见显干：${w.observedChecks.map((x: any) => `${x.label}${x.pending ? `（待核：${x.pending}）` : ""}`).join("、")}` : ""),
        );
      }
      for (const p of b.activePatterns) {
        const entryDesc = p.entry
          .map((e: any) =>
            "stem" in e
              ? `${e.stem}(${e.tenGod}/${ROLE[e.role]}${e.exposedAt.length ? `,透${e.exposedAt.map((x: string) => POS[x]).join("")}` : ",未透"})`
              : `${e.kind}(${e.branch})`,
          )
          .join("、");
        const obs = p.observedChecks
          .map((x: any) => `${CAT[x.category]}·${x.label}${x.pending ? `（待核：${x.pending}）` : ""}`)
          .join("、");
        lines.push(`- **${p.label}**：入口=${entryDesc}${p.competingExposed?.length ? ` | 竞争透干=${p.competingExposed.map((x: any) => `${x.stem}(${x.tenGod})`).join("、")}` : ""}${obs ? ` | 已见=${obs}` : " | 已见显干=无"}`);
      }
      if (b.activeExternalPatterns) {
        const gateOk = b.activeExternalPatterns.gate[0]?.observed ? "通过（干头无官煞）" : "未通过（干头透官煞）";
        const extList = b.activeExternalPatterns.candidates.length
          ? b.activeExternalPatterns.candidates
              .map((k: any) => `${k.label}[\`${k.status}\`${k.blockers.length ? `:${k.blockers.join("/")}` : ""}]`)
              .join("、")
          : "无齐全入口";
        lines.push(`- **外格候选（须先证正格不成立）**：通则=${gateOk} | 候选=${extList}`);
      }

      const cyc = b.cycles;
      const startRange =
        cyc.uncertainty.status === "range"
          ? `${cyc.uncertainty.startCivil.earliest} 至 ${cyc.uncertainty.startCivil.latest}（${cyc.uncertainty.sampleCount}样本/${cyc.uncertainty.distinctStartCount}不同起运）`
          : `${cyc.startCivil}（单点样本）`;
      lines.push(
        "",
        "### 八字起运、大运与请求流年",
        "",
        `- **起运**：${cyc.direction === "forward" ? "顺行" : "逆行"}，${cyc.startAge.years}年${cyc.startAge.months}月${cyc.startAge.days}天${cyc.startAge.hours}时；民用起运：${startRange}。`,
        "",
        "| 大运 | 干支 | 天干十神 | 藏干（十神） | 十二长生 | 日空 | 起止（民用） |",
        "|---|---|---|---|---|---|---|",
        ...cyc.relevantDecades.map((d: any) =>
          `| 第${d.index}运 | **${d.pillar}** | ${d.stemTenGod} | ${d.hiddenStems.map((h: any) => `${h.stem}(${h.tenGod})`).join("、")} | ${d.dayMasterStage} | ${d.inDayXunKong ? "是" : "否"} | ${d.startCivil.slice(0, 10)} ~ ${d.endExclusiveCivil.slice(0, 10)} |`,
        ),
        "",
        "| 流年 | 干支 | 天干十神 | 藏干（十神） | 长生/空亡 | 当期大运（状态） | 岁运干支关系 |",
        "|---|---|---|---|---|---|---|",
        ...cyc.yearly.map((y: any) => {
          const dec = y.decades.map((d: any) => `第${d.index}运${d.pillar}(${d.coverage})`).join(" / ") || "无";
          return `| ${y.year} | **${y.pillar}** | ${y.stemTenGod ?? "—"} | ${(y.hiddenStems ?? []).map((h: any) => `${h.stem}(${h.tenGod})`).join("、") || "—"} | ${y.dayMasterStage ?? "—"}/${y.inDayXunKong ? "日空" : "—"} | ${dec} [${y.decadeStatus}] | ${fmtCycleRels(y.relations)} |`;
        }),
      );
      if (cyc.monthly?.length) {
        lines.push("", "#### 八字节气流月", "");
        for (const ym of cyc.monthly) {
          lines.push(
            `**${ym.year}年（${ym.yearPillar}）**`,
            "",
            "| 流月 | 节气起止 | 十神/藏干 | 长生/空亡 | 关键关系 |",
            "|---|---|---|---|---|",
            ...ym.months.map((m: any) =>
              `| **${m.pillar}** | ${m.startJie}至${m.endJie} (${m.start.slice(5, 10)}~${m.endExclusive.slice(5, 10)}) | ${m.stemTenGod ?? "—"} / ${(m.hiddenStems ?? []).map((h: any) => `${h.stem}(${h.tenGod})`).join("、")} | ${m.dayMasterStage ?? "—"}/${m.inDayXunKong ? "日空" : "—"} | ${fmtCycleRels(m.relations)} |`,
            ),
            "",
          );
        }
      }
      lines.push(
        "",
        "**八字 Fact/Rule ID 速查**：",
        ...Object.entries(b.refIndex).map(
          ([topic, refs]: [string, any]) =>
            `- \`${topic}\`：facts=\`${refs.facts.join(", ")}\` | rules=\`${refs.rules.join(", ")}\``,
        ),
      );
    }

    if (cand.ziwei) {
      const z = cand.ziwei as any;
      const emptyMap = new Map<number, any>(z.emptyPalaces.map((e: any) => [e.palaceIndex, e]));
      const selfMap = new Map<number, string[]>();
      for (const s of z.selfTransforms)
        selfMap.set(s.palaceIndex, [...(selfMap.get(s.palaceIndex) ?? []), `自化${s.mutagen}(${s.star})`]);
      const inwardMap = new Map<number, string[]>();
      for (const s of z.inwardSelfTransforms)
        inwardMap.set(s.toPalaceIndex, [...(inwardMap.get(s.toPalaceIndex) ?? []), `对宫${s.fromPalace}化${s.mutagen}(${s.star})`]);

      lines.push(
        "",
        "### 紫微本命十二宫速览",
        "",
        `- **基准**：农历 ${z.base.lunarDate}（生年${z.base.birthLunarYear}）| 命宫=${z.base.soulPalace} | 身宫=${z.base.bodyPalace} | 命主=${z.base.soul} | 身主=${z.base.body} | ${z.base.fiveElementsClass}`,
        `- **生年四化**：${z.originTransforms.map((o: any) => `${o.mutagen}:${o.stars.join("/") || "缺"}→本命${o.targets[0]?.natalPalace ?? "未定位"}`).join("；")}`,
        "",
        "| 索引 | 宫位（干支） | 主星（亮度/生年四化） | 辅星 | 空宫借对宫参考 | 离心/向心自化 |",
        "|---|---|---|---|---|---|",
        ...z.palaces.map((p: any) => {
          const emp = emptyMap.get(p.index);
          const major = p.majorStars.length ? p.majorStars.map(fmtStar).join("、") : "（空宫）";
          const minor = p.minorStars.map(fmtStar).join("、") || "—";
          const borrow = emp ? `借对宫${emp.oppositePalace}(${emp.oppositeBranch}): ${emp.borrowedMajorStars.map((s: any) => s.name).join("、") || "无"}` : "—";
          const sf = [...(selfMap.get(p.index) ?? []), ...(inwardMap.get(p.index) ?? [])].join("；") || "—";
          return `| ${p.index} | **${p.name}**${p.isBodyPalace ? "[身]" : ""}（${p.stem}${p.branch}） | ${major} | ${minor} | ${borrow} | ${sf} |`;
        }),
      );

      if (z.flankingClues?.length || z.sanfangClues?.length) {
        lines.push("", "### 紫微夹宫与结构组合线索（均未裁定吉凶）", "");
        if (z.flankingClues?.length) {
          lines.push(
            `- **夹宫线索**：${z.flankingClues.map((c: any) => `${c.palace}(${c.branch})见${c.label}[${c.left.palace}${c.left.star}/${c.right.palace}${c.right.star}]`).join("；")}。`,
          );
        }
        for (const sc of z.sanfangClues ?? []) {
          lines.push(`- **${sc.anchorPalace}(${sc.anchorBranch})·${sc.label}**：${sc.evidence}（待核：${sc.pending}）。`);
        }
      }
      if (z.mutagenSchoolDiff) {
        const md = z.mutagenSchoolDiff;
        if (md.allActiveLayersIdentical) {
          lines.push("", "- **紫微四化流派敏感度**：生年、当期大限与请求流年均未落入分歧天干（戊/庚/壬），四流派结果完全一致。");
        } else {
          lines.push("", "### 紫微四化流派差异（默认 iztro，以下层落入戊/庚/壬分歧干）", "");
          for (const layer of md.divergentLayers) {
            const slotStr = layer.divergentSlots
              .map((sl: any) =>
                `化${sl.mutagen}[` +
                Object.entries(sl.bySchool)
                  .map(([sc, v]: [string, any]) => `${sc}:${v.star}→${v.natalPalace ?? v.status}${v.scopePalace ? `/${v.scopePalace}` : ""}`)
                  .join(" | ") +
                "]",
              )
              .join("；");
            lines.push(`- **${layer.label}**：${slotStr}`);
          }
        }
      }

      if (z.decadalScopes.length) {
        lines.push("", "### 紫微当期大限（含双宫职与大限流曜）", "");
        for (const d of z.decadalScopes) {
          const topics = (["命宫", "官禄", "财帛", "夫妻"] as const)
            .map((role) => {
              const tp = d.topicPalaces[role];
              if (!tp) return `${role}:未定位`;
              const tri = tp.surroundedPalaces.map((sp: any) => `${sp.natalPalace}(${sp.branch})`).join("/");
              return `大限${role}→本命${tp.natalPalace}(${tp.branch})[三方四正:${tri}]`;
            })
            .join("；");
          const dStars = d.decadalStars.map((s: any) => `${s.name}@本命${s.natalPalace}/大限${s.scopePalace}`).join("、");
          lines.push(
            `- **${d.yearRangeInclusive[0]}—${d.yearRangeInclusive[1]}**（虚岁 ${d.ageRange[0]}—${d.ageRange[1]}，干支${d.stem}${d.branch}，大限命宫落本命${d.decadalLifePalace}）：`,
            `  - 主题三方四正：${topics}`,
            `  - 大限四化：${fmtTransforms(d.transformations, "大限")}`,
            ...(dStars ? [`  - 大限流曜：${dStars}`] : []),
          );
        }
      }

      if (z.yearlyTopicAnchors.length) {
        lines.push("", "### 紫微流年主题三方四正与跨层四化", "");
        for (const ya of z.yearlyTopicAnchors) {
          const yt = z.yearlyTransforms.find((x: any) => x.year === ya.year);
          const lr = z.layerReview.find((x: any) => x.year === ya.year);
          lines.push(`- **${ya.year}年（${ya.stem}${ya.branch}，农历年界）**：`);
          for (const role of ["命宫", "官禄", "财帛", "夫妻"] as const) {
            const tp = ya.topics[role];
            if (!tp) continue;
            const tri = tp.surroundedPalaces
              .map((sp: any) => `${sp.natalPalace}(${sp.branch}:${sp.majorStars.map((s: any) => s.name).join("/") || "空"})`)
              .join(" + ");
            lines.push(`  - 流年${role}落本命${tp.natalPalace}（${tp.branch}）${tp.isEmpty ? "[空宫]" : ""} → 三方四正：${tri}`);
          }
          if (yt) lines.push(`  - 流年四化：${fmtTransforms(yt.transformations, "流年")}`);
          if (lr?.contrasts.length)
            lines.push(`  - 跨层同星异化：${lr.contrasts.map((c: any) => `${c.star}（${c.entries.map(describeLayerEntry).join("；")}）`).join(" | ")}`);
          if (lr?.gaps.length)
            lines.push(`  - 定位缺口：${lr.gaps.map((g: any) => `${g.layer}化${g.mutagen}:${g.star ?? "缺"}(${g.status})`).join("；")}`);
        }
      }

      if (z.monthly?.length) {
        lines.push("", "#### 紫微农历流月", "", "| 年 | 农历月 | 干支 | 公历区间 | 命/官/财/夫落本命宫 | 流月四化（双宫职） |", "|---|---|---|---|---|---|");
        for (const m of z.monthly) {
          const roleAt = (role: string) => {
            const idx = m.palaceNames.indexOf(role);
            const p = z.palaces.find((x: any) => x.index === idx);
            return p ? `${p.name}(${p.branch})` : "—";
          };
          const roles = `命:${roleAt("命宫")} 官:${roleAt("官禄")} 财:${roleAt("财帛")} 夫:${roleAt("夫妻")}`;
          lines.push(
            `| ${m.year} | ${m.label} | **${m.stem}${m.branch}** | ${m.solarStart}~${m.solarEndExclusive} | ${roles} | ${fmtTransforms(m.transformations, "流月")} |`,
          );
        }
      }

      lines.push(
        "",
        "**紫微 Fact/Rule ID 速查**：",
        ...Object.entries(z.refIndex).map(
          ([topic, refs]: [string, any]) =>
            `- \`${topic}\`：facts=\`${refs.facts.join(", ")}\` | rules=\`${refs.rules.join(", ")}\``,
        ),
      );
    }
  }

  lines.push(
    "",
    "---",
    "注：本简报由同一 `context` 确定性派生，便于核对事实与精确引用 ID；不代替完整传统论证，不构成吉凶评分或现实事件预测。",
    "",
  );
  return lines.join("\n");
}
