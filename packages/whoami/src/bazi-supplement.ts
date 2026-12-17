import {
  BRANCHES,
  element,
  hiddenStemsOf,
  stemCombineElement,
  STEMS,
  tenGod,
  type Chart,
} from "./chart.js";
import type { monthlyCycles } from "./cycle-relations.js";

type Bazi = Chart["candidates"][number]["bazi"];

// 60 甲子顺序纳音（与 lunar-typescript 60/60 逐项一致）。
const NAYIN_30 = [
  "海中金", "炉中火", "大林木", "路旁土", "剑锋金",
  "山头火", "涧下水", "城头土", "白蜡金", "杨柳木",
  "泉中水", "屋上土", "霹雳火", "松柏木", "长流水",
  "沙中金", "山下火", "平地木", "壁上土", "金箔金",
  "覆灯火", "天河水", "大驿土", "钗钏金", "桑柘木",
  "大溪水", "沙中土", "天上火", "石榴木", "大海水",
] as const;

// 十二长生（阳干顺行、阴干逆行的传统十干口径，与 lunar-typescript EightChar.get*DiShi 一致）。
const LIFE_STAGES = [
  "长生", "沐浴", "冠带", "临官", "帝旺", "衰",
  "病", "死", "墓", "绝", "胎", "养",
] as const;
const STAGE_START_BRANCH: Record<string, number> = {
  甲: 11, 乙: 6, 丙: 2, 丁: 9, 戊: 2, 己: 9, 庚: 5, 辛: 0, 壬: 8, 癸: 3,
};

const SIXTY_JIAZI = Array.from(
  { length: 60 },
  (_, i) => STEMS[i % 10]! + BRANCHES[i % 12]!,
);

export function naYinOf(pillar: string): string {
  const index = SIXTY_JIAZI.indexOf(pillar);
  if (index < 0) return "";
  return NAYIN_30[Math.floor(index / 2)]!;
}

export function lifeStageOf(stem: string, branch: string): string {
  const sIdx = STEMS.indexOf(stem);
  const bIdx = BRANCHES.indexOf(branch);
  if (sIdx < 0 || bIdx < 0) return "";
  const dir = sIdx % 2 === 0 ? 1 : -1;
  const start = STAGE_START_BRANCH[stem]!;
  return LIFE_STAGES[((bIdx - start) * dir + 24) % 12]!;
}

export function xunKongOf(pillar: string): [string, string] {
  const sIdx = STEMS.indexOf(pillar[0]!);
  const bIdx = BRANCHES.indexOf(pillar[1]!);
  const xunStartBranch = (bIdx - sIdx + 12) % 12;
  return [
    BRANCHES[(xunStartBranch + 10) % 12]!,
    BRANCHES[(xunStartBranch + 11) % 12]!,
  ];
}

type SeasonMeta = {
  season: "春" | "夏" | "秋" | "冬";
  climateAxis: string;
  states: Record<"木" | "火" | "土" | "金" | "水", "旺" | "相" | "休" | "囚" | "死">;
};

// 传统月令四季五行旺相休囚死（辰戌丑未按四季月土旺口径；仅作季节背景，不直接等价身强弱）。
const SPRING_STATES: SeasonMeta["states"] = { 木: "旺", 火: "相", 水: "休", 金: "囚", 土: "死" };
const SUMMER_STATES: SeasonMeta["states"] = { 火: "旺", 土: "相", 木: "休", 水: "囚", 金: "死" };
const AUTUMN_STATES: SeasonMeta["states"] = { 金: "旺", 水: "相", 土: "休", 火: "囚", 木: "死" };
const WINTER_STATES: SeasonMeta["states"] = { 水: "旺", 木: "相", 金: "休", 土: "囚", 火: "死" };
const EARTH_STATES: SeasonMeta["states"] = { 土: "旺", 金: "相", 火: "休", 木: "囚", 水: "死" };

const MONTH_SEASON_META: Record<string, SeasonMeta> = {
  寅: { season: "春", climateAxis: "初春余寒尚存、木气初生", states: SPRING_STATES },
  卯: { season: "春", climateAxis: "仲春温和、木旺当令", states: SPRING_STATES },
  辰: { season: "春", climateAxis: "季春湿土、水库藏余气", states: EARTH_STATES },
  巳: { season: "夏", climateAxis: "初夏阳升、火势渐旺", states: SUMMER_STATES },
  午: { season: "夏", climateAxis: "仲夏炎燥、火旺当令", states: SUMMER_STATES },
  未: { season: "夏", climateAxis: "季夏燥土、余热未退", states: EARTH_STATES },
  申: { season: "秋", climateAxis: "初秋转凉、金水相生", states: AUTUMN_STATES },
  酉: { season: "秋", climateAxis: "仲秋清凉、金旺当令", states: AUTUMN_STATES },
  戌: { season: "秋", climateAxis: "季秋燥土、火库藏余气", states: EARTH_STATES },
  亥: { season: "冬", climateAxis: "初冬转寒、水气初旺", states: WINTER_STATES },
  子: { season: "冬", climateAxis: "仲冬严寒、水旺当令", states: WINTER_STATES },
  丑: { season: "冬", climateAxis: "季冬寒湿、金库湿土", states: EARTH_STATES },
};

const HIDDEN_ROLES = ["main", "middle", "residual"] as const;

/**
 * 本命八字补充事实（evidence v4）：纳音、十二长生、旬空、月令四季五行状态与十干透藏总表。
 * 全部为干支确定性派生事实；不计算旺衰总分、不裁定空亡吉凶、不冒充未核验调候古籍条目。
 */
export function baziNatalSupplement(bazi: Bazi) {
  const dayPillar = bazi.pillars.find((p) => p.position === "day")!;
  const yearPillar = bazi.pillars.find((p) => p.position === "year")!;
  const monthPillar = bazi.pillars.find((p) => p.position === "month")!;
  const dayXunKong = xunKongOf(dayPillar.value);
  const yearXunKong = xunKongOf(yearPillar.value);
  const visiblePillars = bazi.pillars.filter((p) => p.position !== "day");

  const pillarDetails = bazi.pillars.map((p) => ({
    position: p.position,
    pillar: p.value,
    nayin: naYinOf(p.value),
    dayMasterStage: lifeStageOf(bazi.dayMaster, p.branch),
    selfSitStage: lifeStageOf(p.stem, p.branch),
    inDayXunKong: dayXunKong.includes(p.branch),
    inYearXunKong: yearXunKong.includes(p.branch),
  }));

  const stemPresence = Object.fromEntries(
    STEMS.map((stem) => {
      const visibleAt = visiblePillars
        .filter((p) => p.stem === stem)
        .map((p) => p.position);
      const hiddenAt = bazi.pillars.flatMap((p) =>
        p.hiddenStems.flatMap((h, idx) =>
          h.stem === stem
            ? [{ position: p.position, branch: p.branch, role: HIDDEN_ROLES[idx] ?? "residual" }]
            : [],
        ),
      );
      return [
        stem,
        {
          element: element(stem),
          tenGod: stem === bazi.dayMaster ? "日主" : tenGod(bazi.dayMaster, stem),
          isDayMaster: stem === bazi.dayMaster,
          visibleAt,
          hiddenAt,
        },
      ];
    }),
  );

  const seasonMeta = MONTH_SEASON_META[monthPillar.branch]!;
  const isVerifiedBingShen = bazi.dayMaster === "丙" && monthPillar.branch === "申";

  return {
    pillars: pillarDetails,
    xunkong: {
      dayPillar: dayPillar.value,
      dayBranches: dayXunKong,
      dayHitPositions: bazi.pillars
        .filter((p) => dayXunKong.includes(p.branch))
        .map((p) => ({ position: p.position, branch: p.branch })),
      yearPillar: yearPillar.value,
      yearBranches: yearXunKong,
      yearHitPositions: bazi.pillars
        .filter((p) => yearXunKong.includes(p.branch))
        .map((p) => ({ position: p.position, branch: p.branch })),
    },
    seasonContext: {
      monthBranch: monthPillar.branch,
      season: seasonMeta.season,
      climateAxis: seasonMeta.climateAxis,
      dayMasterElement: element(bazi.dayMaster),
      dayMasterSeasonState: seasonMeta.states[element(bazi.dayMaster) as keyof SeasonMeta["states"]],
      elementSeasonStates: seasonMeta.states,
      verifiedClimateEntry: isVerifiedBingShen
        ? {
            status: "verified-entry" as const,
            entry: "七月丙火（1926 文明书局《穷通宝鉴》扫描本核验）",
            reference: "references/climate.md",
            candidateStem: "壬",
            counterCheckStem: "戊",
            candidatePresence: stemPresence["壬"],
            counterCheckPresence: stemPresence["戊"],
          }
        : {
            status: "no-scan-verified-entry" as const,
            note: "当前仅丙火申月完成1926扫描本调候条目核验；以下仅提供季节寒暖燥湿背景与十干透藏事实，不冒充已核验古籍条目。",
          },
    },
    stemPresence,
    conventions: {
      lifeStage: "阳干顺行、阴干逆行（传统十干十二长生表，与 lunar-typescript 一致）；他派若按五行同论须另注明",
      seasonStates: "辰戌丑未按四季月土旺金相口径；得令不自动等于身强，失令不自动等于身弱",
      xunkong: "仅列日柱与年柱旬空落位；是否因冲合、透干或岁运填实而解空须宿主结合全局论证，不直接断凶",
    },
  };
}

export function annotateCyclePillar(dayMaster: string, dayXunKong: [string, string], pillar: string) {
  const stem = pillar[0]!;
  const branch = pillar[1]!;
  return {
    stem,
    stemElement: element(stem),
    stemTenGod: tenGod(dayMaster, stem),
    branch,
    hiddenStems: hiddenStemsOf(branch).map((h) => ({
      stem: h,
      element: element(h),
      tenGod: tenGod(dayMaster, h),
    })),
    nayin: naYinOf(pillar),
    dayMasterStage: lifeStageOf(dayMaster, branch),
    inDayXunKong: dayXunKong.includes(branch),
  };
}

/**
 * 大运、流年的干支十神、藏干十神、纳音、日主十二长生与日柱空亡标注（evidence v4）。
 * 消除宿主心算岁运十神与藏干的误差；只提供结构标签，不生成吉凶分数。
 */
export function baziCycleTenGods(bazi: Bazi) {
  const dayPillar = bazi.pillars.find((p) => p.position === "day")!;
  const dayXunKong = xunKongOf(dayPillar.value);
  return {
    dayMaster: bazi.dayMaster,
    dayXunKong,
    decades: bazi.cycles.decades.map((d) => ({
      index: d.index,
      pillar: d.pillar,
      ...annotateCyclePillar(bazi.dayMaster, dayXunKong, d.pillar),
    })),
    yearly: bazi.cycles.yearly.map((y) => ({
      year: y.year,
      pillar: y.pillar,
      boundary: y.boundary,
      ...annotateCyclePillar(bazi.dayMaster, dayXunKong, y.pillar),
    })),
  };
}

/** v4 月度粒度下为 monthlyCycles 每月附加干支十神、藏干、纳音、十二长生与空亡（v2/v3 冻结口径不变）。 */
export function enrichMonthlyCycles(
  bazi: Bazi,
  monthly: ReturnType<typeof monthlyCycles>,
) {
  const dayPillar = bazi.pillars.find((p) => p.position === "day")!;
  const dayXunKong = xunKongOf(dayPillar.value);
  return monthly.map((y) => ({
    ...y,
    months: y.months.map((m) => ({
      ...m,
      ...annotateCyclePillar(bazi.dayMaster, dayXunKong, m.pillar),
    })),
  }));
}

const STEM_CLASH_PAIRS = ["甲庚", "乙辛", "丙壬", "丁癸"] as const;
export const isStemClash = (a: string, b: string) =>
  a !== b && STEM_CLASH_PAIRS.some((pair) => pair.includes(a) && pair.includes(b));

// 传统常见神煞查表（全部为干支确定性映射，不含打分或吉凶断言）。
const TIANYI_GUI: Record<string, string[]> = {
  甲: ["丑", "未"], 戊: ["丑", "未"], 庚: ["丑", "未"],
  乙: ["子", "申"], 己: ["子", "申"],
  丙: ["亥", "酉"], 丁: ["亥", "酉"],
  壬: ["卯", "巳"], 癸: ["卯", "巳"],
  辛: ["午", "寅"],
};
const LU_BRANCH: Record<string, string> = {
  甲: "寅", 乙: "卯", 丙: "巳", 丁: "午", 戊: "巳",
  己: "午", 庚: "申", 辛: "酉", 壬: "亥", 癸: "子",
};
const BLADE_BRANCH: Record<string, string> = {
  甲: "卯", 丙: "午", 戊: "午", 庚: "酉", 壬: "子",
};
const WENCHANG_BRANCH: Record<string, string> = {
  甲: "巳", 乙: "午", 丙: "申", 丁: "酉", 戊: "申",
  己: "酉", 庚: "亥", 辛: "子", 壬: "寅", 癸: "卯",
};
const TRINE_KEY = (branch: string): "water" | "wood" | "fire" | "metal" => {
  if ("申子辰".includes(branch)) return "water";
  if ("亥卯未".includes(branch)) return "wood";
  if ("寅午戌".includes(branch)) return "fire";
  return "metal";
};
const YIMA_BY_TRINE = { water: "寅", wood: "巳", fire: "申", metal: "亥" } as const;
const TAOHUA_BY_TRINE = { water: "酉", wood: "子", fire: "卯", metal: "午" } as const;
const HUAGAI_BY_TRINE = { water: "辰", wood: "未", fire: "戌", metal: "丑" } as const;

/**
 * 本命天干关系（五合、四冲）与常见经典神煞落位（evidence v5）。
 * 仅提供确定性干支线索：合是否化、冲是否成立与神煞是否发挥作用仍须宿主结合全局论证。
 */
export function baziNatalStructure(bazi: Bazi) {
  const pillars = bazi.pillars;
  const stemRelations: {
    kind: "五合" | "冲";
    positions: [string, string];
    stems: string;
    adjacent: boolean;
    involvesDayMaster: boolean;
    transformElement?: string;
  }[] = [];

  for (let i = 0; i < pillars.length; i += 1) {
    for (let j = i + 1; j < pillars.length; j += 1) {
      const a = pillars[i]!;
      const b = pillars[j]!;
      const adjacent = j - i === 1;
      const involvesDayMaster = a.position === "day" || b.position === "day";
      const comb = stemCombineElement(a.stem, b.stem);
      if (comb) {
        stemRelations.push({
          kind: "五合",
          positions: [a.position, b.position],
          stems: a.stem + b.stem,
          adjacent,
          involvesDayMaster,
          transformElement: comb,
        });
      }
      if (isStemClash(a.stem, b.stem)) {
        stemRelations.push({
          kind: "冲",
          positions: [a.position, b.position],
          stems: a.stem + b.stem,
          adjacent,
          involvesDayMaster,
        });
      }
    }
  }

  const day = pillars.find((p) => p.position === "day")!;
  const year = pillars.find((p) => p.position === "year")!;
  const hits = (targets: string[]) =>
    pillars
      .filter((p) => targets.includes(p.branch))
      .map((p) => ({ position: p.position, branch: p.branch }));

  const star = (name: string, basis: string, targets: string[]) => ({
    name,
    basis,
    targetBranches: targets,
    hitPositions: hits(targets),
  });

  const dayTrine = TRINE_KEY(day.branch);
  const yearTrine = TRINE_KEY(year.branch);
  const classicalStars = [
    star("天乙贵人", `日干${day.stem}`, TIANYI_GUI[day.stem]!),
    star("天乙贵人", `年干${year.stem}`, TIANYI_GUI[year.stem]!),
    star("禄神", `日干${day.stem}`, [LU_BRANCH[day.stem]!]),
    ...(BLADE_BRANCH[day.stem] ? [star("阳刃", `日干${day.stem}（五阳干口径）`, [BLADE_BRANCH[day.stem]!])] : []),
    star("文昌", `日干${day.stem}`, [WENCHANG_BRANCH[day.stem]!]),
    star("驿马", `日支${day.branch}`, [YIMA_BY_TRINE[dayTrine]]),
    star("驿马", `年支${year.branch}`, [YIMA_BY_TRINE[yearTrine]]),
    star("桃花（咸池）", `日支${day.branch}`, [TAOHUA_BY_TRINE[dayTrine]]),
    star("桃花（咸池）", `年支${year.branch}`, [TAOHUA_BY_TRINE[yearTrine]]),
    star("华盖", `日支${day.branch}`, [HUAGAI_BY_TRINE[dayTrine]]),
    star("华盖", `年支${year.branch}`, [HUAGAI_BY_TRINE[yearTrine]]),
  ];

  return {
    scope: "本命四柱天干五合/四冲与常见经典神煞落位（不判化合成败或神煞吉凶）",
    stemRelations,
    classicalStars,
    conventions: {
      stemRelations: "天干五合标注是否相邻及是否涉及日主（《子平真诠》称合日干不为合去）；天干四冲取甲庚、乙辛、丙壬、丁癸，戊己居中不论冲。",
      tianyi: "采用甲戊庚牛羊、乙己鼠猴乡、丙丁猪鸡位、壬癸兔蛇藏、六辛逢马虎口径；他派若采用甲戊兼牛羊/庚辛逢马虎变体须另注明。",
      classicalStars: "神煞仅作传统辅助背景线索，不替代月令、格局、旺衰与岁运联读，不得由单一神煞直接断言吉凶或事件。",
    },
  };
}
