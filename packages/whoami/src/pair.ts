import {
  buildChart,
  element,
  stemCombineElement,
  tenGod,
  type Chart,
} from "./chart.js";
import { buildEvidence } from "./evidence.js";
import { InputError } from "./input.js";
import {
  baziCycleTenGods,
  baziNatalStructure,
  isStemClash,
  naYinOf,
} from "./bazi-supplement.js";
import { cycleRelations, pairBranchRelations } from "./cycle-relations.js";
import {
  locateMutagensForSchool,
  lunarYearStem,
  ZIWEI_MUTAGEN_SCHOOLS,
  ZIWEI_SCHOOL_META,
  type ZiweiMutagenSchool,
} from "./ziwei-schools.js";

export type PairOptions = {
  aCandidate?: string;
  bCandidate?: string;
  labelA?: string;
  labelB?: string;
  ziweiSchool?: ZiweiMutagenSchool;
};

const POS_LABEL: Record<string, string> = {
  year: "年柱",
  month: "月柱",
  day: "日柱",
  hour: "时柱",
};
const RECIPROCAL_STAR_NAMES = new Set(["天乙贵人", "禄神", "驿马", "桃花（咸池）"]);
const PAIR_ZIWEI_PALACES = ["命宫", "夫妻", "官禄", "财帛", "迁移", "仆役"] as const;

type ReadyCandidate = Extract<Chart, { status: "ready" | "ambiguous" }>["candidates"][number];

function summarizeSide(chart: Chart, label: string) {
  return {
    label,
    chartId: chart.chartId,
    status: chart.status,
    place: chart.input.place,
    gender: chart.input.gender,
    calendar: chart.input.calendar,
    date: chart.input.date,
    time: chart.input.time,
    timeBasis: chart.input.timeBasis,
    provenanceVerified: Boolean(chart.input.provenance),
    warnings: chart.warnings,
    candidates: chart.candidates.map((c) => ({
      id: c.id,
      pillars: c.bazi.pillars.map((p) => p.value),
      dayMaster: c.bazi.dayMaster,
      soulPalace: c.ziwei.soulPalace,
      bodyPalace: c.ziwei.bodyPalace,
      fiveElementsClass: c.ziwei.fiveElementsClass,
      representativeTime: c.representativeTime,
    })),
  };
}

function crossFly(
  fromZiwei: ReadyCandidate["ziwei"],
  toZiwei: ReadyCandidate["ziwei"],
  school: ZiweiMutagenSchool,
  stem: string,
  sourceLabel: string,
) {
  const fromLoc = locateMutagensForSchool(fromZiwei, school, stem);
  const toLoc = locateMutagensForSchool(toZiwei, school, stem);
  return toLoc.map((t, i) => {
    const fHit = fromLoc[i]?.targets[0];
    const tHit = t.targets[0];
    return {
      source: sourceLabel,
      stem,
      mutagen: t.mutagen,
      star: t.star,
      status: t.status,
      fromNatalPalace: fHit?.natalPalace ?? null,
      toNatalPalace: tHit?.natalPalace ?? null,
      toPalaceIndex: tHit?.palaceIndex ?? null,
      toBranch: tHit?.branch ?? null,
    };
  });
}

function yearlyTopicSummary(ziwei: ReadyCandidate["ziwei"], school: ZiweiMutagenSchool, year: number) {
  const yr = ziwei.yearly.find((y) => y.year === year);
  if (!yr) return null;
  const rolePalace = (role: string) => {
    const idx = (yr.palaceNames as string[]).indexOf(role);
    const p = ziwei.palaces.find((x) => x.index === idx);
    return p ? `${p.name}(${p.branch})` : null;
  };
  const muts = locateMutagensForSchool(ziwei, school, yr.stem, yr.palaceNames).map((m) => ({
    mutagen: m.mutagen,
    star: m.star,
    natalPalace: m.targets[0]?.natalPalace ?? null,
    scopePalace: m.targets[0]?.scopePalace ?? null,
  }));
  return {
    stem: yr.stem,
    branch: yr.branch,
    boundary: yr.boundary,
    topics: {
      命宫: rolePalace("命宫"),
      夫妻: rolePalace("夫妻"),
      官禄: rolePalace("官禄"),
      财帛: rolePalace("财帛"),
    },
    transformations: muts,
  };
}

/**
 * 双人合盘与关系结构对照（whoami.pair.v1）。
 * 只输出可复算的八字四柱互动、互落神煞、紫微四化互飞与同流年同步对照；
 * 严格禁止合婚打分、缘分百分比或宿命吉凶断语，恒标 judgment="unresolved"。
 */
export function pairBirths(
  personA: unknown,
  personB: unknown,
  years?: number[],
  options: PairOptions = {},
) {
  const labelA = options.labelA?.trim() || "甲方";
  const labelB = options.labelB?.trim() || "乙方";
  const ziweiSchool: ZiweiMutagenSchool = options.ziweiSchool ?? "iztro";

  const chartA = buildChart(personA, years);
  const chartB = buildChart(personB, chartA.years);
  const base = {
    schema: "whoami.pair.v1" as const,
    years: chartA.years,
    ziweiSchool: ZIWEI_SCHOOL_META[ziweiSchool],
    a: summarizeSide(chartA, labelA),
    b: summarizeSide(chartB, labelB),
  };

  if (chartA.status === "needs-input" || chartB.status === "needs-input") {
    return {
      ...base,
      status: "needs-input" as const,
      questions: [
        ...(chartA.status === "needs-input" ? [{ side: "a" as const, label: labelA, questions: chartA.questions }] : []),
        ...(chartB.status === "needs-input" ? [{ side: "b" as const, label: labelB, questions: chartB.questions }] : []),
      ],
    };
  }

  const pick = (chart: Extract<Chart, { status: "ready" | "ambiguous" }>, id: string | undefined, side: string) => {
    if (id !== undefined && !chart.candidates.some((c) => c.id === id))
      throw new InputError("INVALID_CANDIDATE", `${side} 候选不存在；请使用该侧列出的完整候选 ID`);
    return id ?? (chart.candidates.length === 1 ? chart.candidates[0]!.id : undefined);
  };
  const aId = pick(chartA, options.aCandidate, labelA);
  const bId = pick(chartB, options.bCandidate, labelB);
  if (!aId || !bId) {
    return {
      ...base,
      status: "needs-selection" as const,
      questions: [
        ...(!aId ? [`${labelA}存在多个时辰/边界候选，请指定 --a-candidate；选择只用于结构对照，不代表确认出生时辰。`] : []),
        ...(!bId ? [`${labelB}存在多个时辰/边界候选，请指定 --b-candidate；选择只用于结构对照，不代表确认出生时辰。`] : []),
      ],
    };
  }

  const evA = buildEvidence(chartA);
  const evB = buildEvidence(chartB);
  const candA = chartA.candidates.find((c) => c.id === aId)!;
  const candB = chartB.candidates.find((c) => c.id === bId)!;

  // 1. 八字双盘互动
  const dmA = candA.bazi.dayMaster;
  const dmB = candB.bazi.dayMaster;
  const dayMasterPair = {
    stemA: dmA,
    elementA: element(dmA),
    stemB: dmB,
    elementB: element(dmB),
    aSeenByB: tenGod(dmB, dmA),
    bSeenByA: tenGod(dmA, dmB),
    stemCombineElement: stemCombineElement(dmA, dmB) ?? null,
    stemClash: isStemClash(dmA, dmB),
  };

  const crossStemRelations: {
    posA: string;
    posB: string;
    stems: string;
    kind: "五合" | "冲";
    transformElement?: string;
    isDayDay: boolean;
  }[] = [];
  const crossBranchRelations: {
    posA: string;
    posB: string;
    branches: string;
    kind: string;
    isDayDay: boolean;
  }[] = [];
  const crossPillarMirrors: {
    posA: string;
    posB: string;
    pillarA: string;
    pillarB: string;
    kind: "伏吟" | "反吟";
    isDayDay: boolean;
  }[] = [];

  for (const pA of candA.bazi.pillars) {
    for (const pB of candB.bazi.pillars) {
      const isDayDay = pA.position === "day" && pB.position === "day";
      const comb = stemCombineElement(pA.stem, pB.stem);
      if (comb) {
        crossStemRelations.push({
          posA: pA.position,
          posB: pB.position,
          stems: pA.stem + pB.stem,
          kind: "五合",
          transformElement: comb,
          isDayDay,
        });
      }
      const sClash = isStemClash(pA.stem, pB.stem);
      if (sClash) {
        crossStemRelations.push({
          posA: pA.position,
          posB: pB.position,
          stems: pA.stem + pB.stem,
          kind: "冲",
          isDayDay,
        });
      }
      const bRels = pairBranchRelations(
        { position: `a:${pA.position}`, branch: pA.branch },
        { position: `b:${pB.position}`, branch: pB.branch },
        true,
      );
      let bClash = false;
      for (const br of bRels) {
        if (br.kind === "冲") bClash = true;
        crossBranchRelations.push({
          posA: pA.position,
          posB: pB.position,
          branches: br.branches,
          kind: br.kind,
          isDayDay,
        });
      }
      if (pA.value === pB.value) {
        crossPillarMirrors.push({
          posA: pA.position,
          posB: pB.position,
          pillarA: pA.value,
          pillarB: pB.value,
          kind: "伏吟",
          isDayDay,
        });
      } else if (sClash && bClash) {
        crossPillarMirrors.push({
          posA: pA.position,
          posB: pB.position,
          pillarA: pA.value,
          pillarB: pB.value,
          kind: "反吟",
          isDayDay,
        });
      }
    }
  }

  const structA = baziNatalStructure(candA.bazi);
  const structB = baziNatalStructure(candB.bazi);
  const findReciprocalStars = (
    fromStruct: ReturnType<typeof baziNatalStructure>,
    targetPillars: ReadyCandidate["bazi"]["pillars"],
  ) =>
    fromStruct.classicalStars.flatMap((star) => {
      if (!RECIPROCAL_STAR_NAMES.has(star.name)) return [];
      const hits = targetPillars
        .filter((p) => star.targetBranches.includes(p.branch))
        .map((p) => ({ position: p.position, branch: p.branch }));
      if (!hits.length) return [];
      return [{ star: star.name, basis: star.basis, targetBranches: star.targetBranches, hits }];
    });

  const cycleTGA = baziCycleTenGods(candA.bazi);
  const cycleTGB = baziCycleTenGods(candB.bazi);
  const cycleRelA = cycleRelations(candA.bazi);
  const cycleRelB = cycleRelations(candB.bazi);

  const sharedBaziYearly = chartA.years.map((year) => {
    const yA = cycleTGA.yearly.find((x) => x.year === year);
    const yB = cycleTGB.yearly.find((x) => x.year === year);
    const rA = cycleRelA.find((x) => x.year === year);
    const rB = cycleRelB.find((x) => x.year === year);
    return {
      year,
      pillar: yA?.pillar ?? yB?.pillar ?? "",
      boundary: "lichun" as const,
      a: {
        stemTenGod: yA?.stemTenGod ?? "",
        dayMasterStage: yA?.dayMasterStage ?? "",
        decadeStatus: rA?.decadeStatus ?? "",
        decades: rA?.decades ?? [],
        relationCount: rA?.relations.length ?? 0,
      },
      b: {
        stemTenGod: yB?.stemTenGod ?? "",
        dayMasterStage: yB?.dayMasterStage ?? "",
        decadeStatus: rB?.decadeStatus ?? "",
        decades: rB?.decades ?? [],
        relationCount: rB?.relations.length ?? 0,
      },
    };
  });

  // 2. 紫微双盘互参
  const birthStemA = lunarYearStem(candA.ziwei.settings.birthLunarYear);
  const birthStemB = lunarYearStem(candB.ziwei.settings.birthLunarYear);
  const lifePalaceA = candA.ziwei.palaces.find((p) => p.name === "命宫")!;
  const lifePalaceB = candB.ziwei.palaces.find((p) => p.name === "命宫")!;

  const palaceComparison = PAIR_ZIWEI_PALACES.map((name) => {
    const pA = candA.ziwei.palaces.find((p) => p.name === name);
    const pB = candB.ziwei.palaces.find((p) => p.name === name);
    const summarizeP = (p: typeof pA) =>
      p
        ? {
            stem: p.stem,
            branch: p.branch,
            isBodyPalace: p.isBodyPalace,
            majorStars: p.majorStars.map((s) => `${s.name}${s.brightness ? `(${s.brightness})` : ""}`),
            minorStars: p.minorStars.map((s) => s.name),
            isEmpty: p.majorStars.length === 0,
          }
        : null;
    return { palace: name, a: summarizeP(pA), b: summarizeP(pB) };
  });

  const sharedZiweiYearly = chartA.years.map((year) => ({
    year,
    boundary: "lunar-new-year" as const,
    a: yearlyTopicSummary(candA.ziwei, ziweiSchool, year),
    b: yearlyTopicSummary(candB.ziwei, ziweiSchool, year),
  }));

  const DIVERGENT_STEMS = new Set(["戊", "庚", "壬"]);
  const activeCrossStems = [
    { label: `${labelA}生年(${birthStemA})`, stem: birthStemA },
    { label: `${labelB}生年(${birthStemB})`, stem: birthStemB },
    { label: `${labelA}命宫干(${lifePalaceA.stem})`, stem: lifePalaceA.stem },
    { label: `${labelB}命宫干(${lifePalaceB.stem})`, stem: lifePalaceB.stem },
  ];
  const divergentStems = activeCrossStems.filter((x) => DIVERGENT_STEMS.has(x.stem)).map((x) => x.label);
  const bySchool = Object.fromEntries(
    ZIWEI_MUTAGEN_SCHOOLS.map((sid) => [
      sid,
      {
        id: sid,
        label: ZIWEI_SCHOOL_META[sid].label,
        shortLabel:
          sid === "iztro" ? "iztro默认" : sid === "zhongzhou" ? "中州派" : sid === "beipai" ? "北派" : "全书异文",
        originCrossFlying: {
          aOriginIntoB: crossFly(candA.ziwei, candB.ziwei, sid, birthStemA, `${labelA}生年(${birthStemA})`),
          bOriginIntoA: crossFly(candB.ziwei, candA.ziwei, sid, birthStemB, `${labelB}生年(${birthStemB})`),
        },
        lifeStemCrossFlying: {
          aLifeIntoB: crossFly(candA.ziwei, candB.ziwei, sid, lifePalaceA.stem, `${labelA}命宫干(${lifePalaceA.stem})`),
          bLifeIntoA: crossFly(candB.ziwei, candA.ziwei, sid, lifePalaceB.stem, `${labelB}命宫干(${lifePalaceB.stem})`),
        },
      },
    ]),
  );

  return {
    ...base,
    status: "paired" as const,
    selected: { a: aId, b: bId },
    evidenceBinding: {
      schema: evA.schema,
      aEvidenceId: evA.evidenceId,
      bEvidenceId: evB.evidenceId,
    },
    pillars: {
      a: candA.bazi.pillars.map((p) => ({
        position: p.position,
        value: p.value,
        tenGod: p.tenGod,
        nayin: naYinOf(p.value),
        hiddenStems: p.hiddenStems,
      })),
      b: candB.bazi.pillars.map((p) => ({
        position: p.position,
        value: p.value,
        tenGod: p.tenGod,
        nayin: naYinOf(p.value),
        hiddenStems: p.hiddenStems,
      })),
    },
    baziCross: {
      dayMasterPair,
      crossStemRelations,
      crossBranchRelations,
      crossPillarMirrors,
      reciprocalStars: {
        aStarsInB: findReciprocalStars(structA, candB.bazi.pillars),
        bStarsInA: findReciprocalStars(structB, candA.bazi.pillars),
      },
      sharedYearly: sharedBaziYearly,
    },
    ziweiCross: {
      schoolSensitive: divergentStems.length > 0,
      divergentStems,
      originCrossFlying: {
        aOriginIntoB: crossFly(candA.ziwei, candB.ziwei, ziweiSchool, birthStemA, `${labelA}生年(${birthStemA})`),
        bOriginIntoA: crossFly(candB.ziwei, candA.ziwei, ziweiSchool, birthStemB, `${labelB}生年(${birthStemB})`),
      },
      lifeStemCrossFlying: {
        aLifeIntoB: crossFly(candA.ziwei, candB.ziwei, ziweiSchool, lifePalaceA.stem, `${labelA}命宫干(${lifePalaceA.stem})`),
        bLifeIntoA: crossFly(candB.ziwei, candA.ziwei, ziweiSchool, lifePalaceB.stem, `${labelB}命宫干(${lifePalaceB.stem})`),
      },
      bySchool,
      palaceComparison,
      sharedYearly: sharedZiweiYearly,
    },
    judgment: "unresolved" as const,
    limits: [
      "本对照仅列出可复算的双人八字干支互动、神煞互落、紫微四化互飞与同年运限节点，不计算合盘分数、配对百分比或缘分等级。",
      "合冲刑害与化禄/化忌互飞均为传统结构线索，冲不必散、合不必吉、忌入不必克；实际关系质量取决于现实沟通、价值共识与协作边界。",
      "多候选命盘须显式指定 --a-candidate / --b-candidate；紫微互飞默认采用 iztro 十干四化表，可通过 --ziwei-school 切换对照。",
    ],
  };
}

export type PairResult = ReturnType<typeof pairBirths>;

export function renderPairMarkdown(result: PairResult): string {
  if (result.status !== "paired")
    throw new InputError("PAIR_NOT_READY", `双人对照状态为 ${result.status}，无法渲染 Markdown`);

  const la = result.a.label;
  const lb = result.b.label;
  const dm = result.baziCross.dayMasterPair;
  const unverifiedSides = [
    !result.a.provenanceVerified ? la : null,
    !result.b.provenanceVerified ? lb : null,
  ].filter(Boolean);
  const lines: string[] = [
    `# whoami 双人结构对照（${la} × ${lb}）`,
    "",
    `- **绑定**：\`${la} evidenceId=${result.evidenceBinding.aEvidenceId}\` | \`${lb} evidenceId=${result.evidenceBinding.bEvidenceId}\` | \`schema=${result.evidenceBinding.schema}\``,
    `- **范围**：years=\`${result.years.join(",")}\` | 紫微四化流派=\`${result.ziweiSchool.label}\` | 裁定状态=\`unresolved（仅结构线索，不打分）\``,
    ...(unverifiedSides.length
      ? [`- **来源提示**：${unverifiedSides.join("、")} 的地点/经度/时区未附核验元数据（provenance），请向用户披露资料来源未核验。`]
      : []),
    "",
    "## 一、八字四柱与日主互映",
    "",
    `| 柱位 | ${la}（${result.a.gender === "male" ? "男" : "女"} · 日主${dm.stemA}${dm.elementA}） | ${lb}（${result.b.gender === "male" ? "男" : "女"} · 日主${dm.stemB}${dm.elementB}） |`,
    "|---|---|---|",
    ...(["year", "month", "day", "hour"] as const).map((pos, idx) => {
      const pA = result.pillars.a[idx]!;
      const pB = result.pillars.b[idx]!;
      return `| ${POS_LABEL[pos]} | **${pA.value}**（${pA.tenGod} · ${pA.nayin}） | **${pB.value}**（${pB.tenGod} · ${pB.nayin}） |`;
    }),
    "",
    `- **日主互映**：${lb}看${la}日主 ${dm.stemA} 为 **${dm.aSeenByB}**；${la}看${lb}日主 ${dm.stemB} 为 **${dm.bSeenByA}**` +
      `${dm.stemCombineElement ? `；双日主构成天干五合（合化候选${dm.stemCombineElement}）` : ""}` +
      `${dm.stemClash ? "；双日主构成天干四冲" : ""}。`,
    `- **跨盘天干五合/四冲**：${result.baziCross.crossStemRelations.length ? result.baziCross.crossStemRelations.map((r) => `${r.kind}(${r.stems}@${la}${POS_LABEL[r.posA]}-${lb}${POS_LABEL[r.posB]}${r.isDayDay ? ",日日" : ""}${r.transformElement ? `,合${r.transformElement}` : ""})`).join("；") : "无"}。`,
    `- **跨盘地支互动**：${result.baziCross.crossBranchRelations.length ? result.baziCross.crossBranchRelations.map((r) => `${r.kind}(${r.branches}@${la}${POS_LABEL[r.posA]}-${lb}${POS_LABEL[r.posB]}${r.isDayDay ? ",日支互见" : ""})`).join("；") : "无"}。`,
    ...(result.baziCross.crossPillarMirrors.length
      ? [`- **同柱伏吟/反吟**：${result.baziCross.crossPillarMirrors.map((m) => `${m.kind}(${m.pillarA}/${m.pillarB}@${la}${POS_LABEL[m.posA]}-${lb}${POS_LABEL[m.posB]})`).join("；")}。`]
      : []),
    `- **经典神煞互落（仅辅助背景）**：`,
    `  - ${la}神煞落${lb}盘：${result.baziCross.reciprocalStars.aStarsInB.length ? result.baziCross.reciprocalStars.aStarsInB.map((s) => `${s.star}[${s.basis}]→${lb}${s.hits.map((h) => `${POS_LABEL[h.position]}${h.branch}`).join("/")}`).join("；") : "无"}`,
    `  - ${lb}神煞落${la}盘：${result.baziCross.reciprocalStars.bStarsInA.length ? result.baziCross.reciprocalStars.bStarsInA.map((s) => `${s.star}[${s.basis}]→${la}${s.hits.map((h) => `${POS_LABEL[h.position]}${h.branch}`).join("/")}`).join("；") : "无"}`,
    "",
    "## 二、紫微双盘四化互飞与六宫对照",
    "",
    ...(result.ziweiCross.schoolSensitive
      ? [
          `- **流派敏感提示**：${result.ziweiCross.divergentStems.join("、")} 落入十干四化分歧干（戊/庚/壬），当前按 \`${result.ziweiSchool.label}\` 输出；不同流派（iztro / 中州派 / 北派庚同相 / 全书异文）交叉飞化落宫存在差异，解读时须注明所选口径。`,
        ]
      : []),
    `- **${la}生年四化入${lb}盘**：${result.ziweiCross.originCrossFlying.aOriginIntoB.map((x) => `化${x.mutagen}:${x.star}→${lb}${x.toNatalPalace ?? x.status}${x.toBranch ? `(${x.toBranch})` : ""}`).join("；")}`,
    `- **${lb}生年四化入${la}盘**：${result.ziweiCross.originCrossFlying.bOriginIntoA.map((x) => `化${x.mutagen}:${x.star}→${la}${x.toNatalPalace ?? x.status}${x.toBranch ? `(${x.toBranch})` : ""}`).join("；")}`,
    `- **${la}命宫干飞入${lb}盘**：${result.ziweiCross.lifeStemCrossFlying.aLifeIntoB.map((x) => `化${x.mutagen}:${x.star}→${lb}${x.toNatalPalace ?? x.status}`).join("；")}`,
    `- **${lb}命宫干飞入${la}盘**：${result.ziweiCross.lifeStemCrossFlying.bLifeIntoA.map((x) => `化${x.mutagen}:${x.star}→${la}${x.toNatalPalace ?? x.status}`).join("；")}`,
    "",
    `| 主题宫 | ${la} | ${lb} |`,
    "|---|---|---|",
    ...result.ziweiCross.palaceComparison.map((row) => {
      const fmt = (s: typeof row.a) =>
        s ? `${s.stem}${s.branch} · ${s.majorStars.join("/") || "空宫"}${s.minorStars.length ? `（${s.minorStars.join("、")}）` : ""}` : "—";
      return `| **${row.palace}** | ${fmt(row.a)} | ${fmt(row.b)} |`;
    }),
    "",
    "## 三、同流年双人运限同步对照",
    "",
    `| 年份 | 干支 | ${la}八字（大运/流年十神） | ${lb}八字（大运/流年十神） | ${la}紫微（命/夫/财/官 · 流年四化） | ${lb}紫微（命/夫/财/官 · 流年四化） |`,
    "|---|---|---|---|---|---|",
    ...result.baziCross.sharedYearly.map((yr, i) => {
      const zw = result.ziweiCross.sharedYearly[i];
      const fmtDec = (ds: { index: number; pillar: string }[]) => ds.map((d) => `第${d.index}运${d.pillar}`).join("/") || "—";
      const fmtZw = (side: NonNullable<typeof zw>["a"]) => {
        if (!side) return "—";
        const palaces = `${side.topics.命宫 ?? "—"} / ${side.topics.夫妻 ?? "—"} / ${side.topics.财帛 ?? "—"} / ${side.topics.官禄 ?? "—"}`;
        const muts = side.transformations
          .map((m) => `${m.mutagen}:${m.star}→${m.natalPalace ?? "?"}`)
          .join(" ");
        return `${palaces}（${muts}）`;
      };
      return `| ${yr.year} | ${yr.pillar} | ${fmtDec(yr.a.decades)} · ${yr.a.stemTenGod} | ${fmtDec(yr.b.decades)} · ${yr.b.stemTenGod} | ${fmtZw(zw?.a ?? null)} | ${fmtZw(zw?.b ?? null)} |`;
    }),
    "",
    "---",
    ...result.limits.map((l) => `> ${l}`),
    "",
  ];
  return lines.join("\n");
}
