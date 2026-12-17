import { Temporal } from "@js-temporal/polyfill";
import iztro from "iztro";
import type { BirthInput } from "./input.js";
import type { Chart } from "./chart.js";
import { starLocator } from "./ziwei-transforms.js";
import type { ziweiFlyingTransforms } from "./ziwei-flying.js";

type Ziwei = Chart["candidates"][number]["ziwei"];
type Flying = ReturnType<typeof ziweiFlyingTransforms>;

const MUTAGENS = ["禄", "权", "科", "忌"] as const;
const TOPIC_ROLES = ["命宫", "官禄", "财帛", "夫妻"] as const;

function palaceStars(p: Ziwei["palaces"][number]) {
  return {
    majorStars: p.majorStars.map((s) => ({
      name: s.name,
      brightness: s.brightness,
      mutagen: s.mutagen,
    })),
    minorStars: p.minorStars.map((s) => ({
      name: s.name,
      brightness: s.brightness,
      mutagen: s.mutagen,
    })),
  };
}

/**
 * 大限十二宫职、大限主题宫三方四正、大限四化双宫职落宫与大限流曜（evidence v4）。
 * 直接使用与 ziweiAt 相同的 iztro 配置与 chartClock，不改动冻结的 chart.v1 结构。
 */
export function ziweiDecadalScopes(
  chartClock: string,
  input: BirthInput,
  ziwei: Ziwei,
) {
  const clock = Temporal.PlainDateTime.from(chartClock);
  iztro.astro.config({
    yearDivide: ziwei.settings.yearDivide,
    ageDivide: ziwei.settings.ageDivide,
    horoscopeDivide: ziwei.settings.horoscopeDivide,
    dayDivide: ziwei.settings.dayDivide,
    algorithm: ziwei.settings.algorithm,
  });
  const timeIndex = Math.floor((clock.hour + 1) / 2);
  const ast = iztro.astro.bySolar(
    clock.toPlainDate().toString(),
    timeIndex,
    input.gender === "male" ? "男" : "女",
    ziwei.settings.fixLeap,
    ziwei.settings.language,
  );
  const { locate } = starLocator(ziwei.palaces);
  const byIndex = new Map(ziwei.palaces.map((p) => [p.index, p]));

  const decadals = ast
    .decadalList()
    .filter((d) =>
      ziwei.yearly.some(
        (y) => y.year >= d.yearRange[0]! && y.year <= d.yearRange[1]!,
      ),
    )
    .map((d) => {
      const topicPalaces = Object.fromEntries(
        TOPIC_ROLES.map((role) => {
          const anchor = ziwei.palaces.find((p) => d.palaceNames[p.index] === role);
          return [
            role,
            anchor
              ? {
                  anchorIndex: anchor.index,
                  natalPalace: anchor.name,
                  branch: anchor.branch,
                  isEmpty: anchor.majorStars.length === 0,
                  surroundedIndices: anchor.surroundedIndices,
                  surroundedPalaces: anchor.surroundedIndices.map((idx) => {
                    const sp = byIndex.get(idx)!;
                    return {
                      palaceIndex: sp.index,
                      natalPalace: sp.name,
                      decadalPalace: d.palaceNames[sp.index] ?? null,
                      branch: sp.branch,
                    };
                  }),
                }
              : null,
          ];
        }),
      );
      return {
        scope: "decadal" as const,
        decadalLifePalaceIndex: d.index,
        decadalLifePalace: d.palaceName,
        ageRange: d.ageRange,
        yearRangeInclusive: d.yearRange,
        boundary: "lunar-new-year" as const,
        stem: d.heavenlyStem,
        branch: d.earthlyBranch,
        palaceNames: d.palaceNames,
        topicPalaces,
        transformations: MUTAGENS.map((mutagen, i) => ({
          mutagen,
          ...locate(d.mutagen[i], d.palaceNames),
        })),
        decadalStars: (d.stars ?? []).flatMap((list, palaceIndex) => {
          const natal = byIndex.get(palaceIndex);
          return list.map((st) => ({
            name: st.name,
            palaceIndex,
            natalPalace: natal?.name ?? null,
            scopePalace: d.palaceNames[palaceIndex] ?? null,
          }));
        }),
      };
    });

  return {
    scope: "与请求流年相交的大限十二宫职、主题三方四正、双宫职四化及大限流曜",
    decadals,
    limits: [
      "大限宫职与大限流曜由 iztro@2.6.1 确定性生成；虚岁与农历年边界口径同 ziwei.cycles。",
      "大限四化 targets 同时给出本命物理宫（natalPalace）与大限宫职（scopePalace），不可与生年、流年或流月四化混为一层。",
      "本表只提供结构落宫与三方四正定位，不判断吉凶或现实事件。",
    ],
  };
}

/**
 * 紫微盘面结构辅助（evidence v4）：空宫借对宫主星对照、向心自化汇总、逐年主题宫三方四正预联结。
 * 空宫借星单列不覆写原宫 majorStars，向心/离心自化保留流派说明。
 */
export function ziweiPalaceAnalysis(ziwei: Ziwei, flying: Flying) {
  const byIndex = new Map(ziwei.palaces.map((p) => [p.index, p]));

  const emptyPalaces = ziwei.palaces
    .filter((p) => p.majorStars.length === 0)
    .map((p) => {
      const oppIdx = (p.index + 6) % 12;
      const opp = byIndex.get(oppIdx)!;
      return {
        palaceIndex: p.index,
        palace: p.name,
        branch: p.branch,
        oppositeIndex: opp.index,
        oppositePalace: opp.name,
        oppositeBranch: opp.branch,
        borrowedMajorStars: opp.majorStars.map((s) => ({
          name: s.name,
          brightness: s.brightness,
          mutagen: s.mutagen,
        })),
        note: "本宫无主星；所列为对宫主星（借星仅作传统参考，正文须注明“本宫无主星”及来自哪个对宫，不得当作本宫实有主星）。",
      };
    });

  const inwardSelfTransforms = flying.palaces.flatMap((p) =>
    p.flights
      .filter((f) => f.targets.some((t) => t.kind === "opposite"))
      .map((f) => {
        const target = f.targets.find((t) => t.kind === "opposite")!;
        return {
          fromPalaceIndex: p.palaceIndex,
          fromPalace: p.palace,
          fromStem: p.stem,
          toPalaceIndex: target.palaceIndex,
          toPalace: target.palace,
          mutagen: f.mutagen,
          star: f.star,
        };
      }),
  );

  const yearlyTopicAnchors = ziwei.yearly.map((y) => ({
    year: y.year,
    stem: y.stem,
    branch: y.branch,
    boundary: y.boundary,
    topics: Object.fromEntries(
      TOPIC_ROLES.map((role) => {
        const anchor = ziwei.palaces.find((p) => y.palaceNames[p.index] === role);
        if (!anchor) return [role, null];
        const opp = byIndex.get((anchor.index + 6) % 12)!;
        return [
          role,
          {
            anchorIndex: anchor.index,
            natalPalace: anchor.name,
            branch: anchor.branch,
            isEmpty: anchor.majorStars.length === 0,
            ...(anchor.majorStars.length === 0
              ? {
                  borrowedFrom: {
                    palaceIndex: opp.index,
                    natalPalace: opp.name,
                    branch: opp.branch,
                    majorStars: opp.majorStars.map((s) => s.name),
                  },
                }
              : {}),
            surroundedPalaces: anchor.surroundedIndices.map((idx) => {
              const sp = byIndex.get(idx)!;
              return {
                palaceIndex: sp.index,
                natalPalace: sp.name,
                yearlyPalace: y.palaceNames[sp.index] ?? null,
                branch: sp.branch,
                ...palaceStars(sp),
              };
            }),
          },
        ];
      }),
    ),
  }));

  return {
    scope: "空宫借对宫主星对照、向心自化（化入对宫）汇总与逐年命/官/财/夫三方四正锚点",
    emptyPalaces,
    inwardSelfTransforms,
    yearlyTopicAnchors,
    limits: [
      "空宫借星不改变原盘 majorStars 为空的事实；须区分本宫实星与借入星。",
      "向心自化（化入对宫）与离心自化（自化本宫）象意各派不一，沿用 iztro 十干四化表口径，不直接断吉凶。",
      "逐年主题宫锚点只列出该年对应宫职落入的本命物理宫及其三方四正，便于核对宫位集合；解读仍须结合大限与四化分层。",
    ],
  };
}

const FLANKING_PAIRS: readonly {
  id: string;
  label: string;
  starA: string;
  starB: string;
}[] = [
  { id: "yang-tuo", label: "羊陀夹", starA: "擎羊", starB: "陀罗" },
  { id: "huo-ling", label: "火铃夹", starA: "火星", starB: "铃星" },
  { id: "kong-jie", label: "空劫夹", starA: "地空", starB: "地劫" },
  { id: "zuo-you", label: "左右夹", starA: "左辅", starB: "右弼" },
  { id: "chang-qu", label: "昌曲夹", starA: "文昌", starB: "文曲" },
  { id: "kui-yue", label: "魁钺夹", starA: "天魁", starB: "天钺" },
];

const BRIGHT_LEVELS = new Set(["庙", "旺"]);

/**
 * 紫微本命夹宫与三方四正结构线索（evidence v5）。
 * 只检测可由星名、邻宫与三方四正确定性复算的传统组合，恒标 judgment="unresolved"，不判富贵吉凶。
 */
export function ziweiStructuralClues(ziwei: Ziwei) {
  const byIndex = new Map(ziwei.palaces.map((p) => [p.index, p]));
  const allStarsOf = (p: Ziwei["palaces"][number]) => [
    ...p.majorStars,
    ...p.minorStars,
    ...p.adjectiveStars,
  ];
  const hasStar = (p: Ziwei["palaces"][number], name: string) =>
    allStarsOf(p).some((s) => s.name === name);
  const hasOriginMutagen = (p: Ziwei["palaces"][number], mutagen: string) =>
    allStarsOf(p).some((s) => s.mutagen === mutagen);

  const flankingClues: {
    palaceIndex: number;
    palace: string;
    branch: string;
    kind: string;
    label: string;
    left: { palace: string; branch: string; star: string };
    right: { palace: string; branch: string; star: string };
  }[] = [];

  for (const p of ziwei.palaces) {
    const prev = byIndex.get((p.index + 11) % 12)!;
    const next = byIndex.get((p.index + 1) % 12)!;
    for (const pair of FLANKING_PAIRS) {
      if (hasStar(prev, pair.starA) && hasStar(next, pair.starB)) {
        flankingClues.push({
          palaceIndex: p.index,
          palace: p.name,
          branch: p.branch,
          kind: pair.id,
          label: pair.label,
          left: { palace: prev.name, branch: prev.branch, star: pair.starA },
          right: { palace: next.name, branch: next.branch, star: pair.starB },
        });
      } else if (hasStar(prev, pair.starB) && hasStar(next, pair.starA)) {
        flankingClues.push({
          palaceIndex: p.index,
          palace: p.name,
          branch: p.branch,
          kind: pair.id,
          label: pair.label,
          left: { palace: prev.name, branch: prev.branch, star: pair.starB },
          right: { palace: next.name, branch: next.branch, star: pair.starA },
        });
      }
    }
    // 双禄夹：一邻宫见禄存、另一邻宫见生年化禄星。
    const prevLuStar = allStarsOf(prev).find((s) => s.mutagen === "禄");
    const nextLuStar = allStarsOf(next).find((s) => s.mutagen === "禄");
    if (hasStar(prev, "禄存") && nextLuStar) {
      flankingClues.push({
        palaceIndex: p.index,
        palace: p.name,
        branch: p.branch,
        kind: "double-lu",
        label: "双禄夹（禄存＋生年化禄）",
        left: { palace: prev.name, branch: prev.branch, star: "禄存" },
        right: { palace: next.name, branch: next.branch, star: `${nextLuStar.name}(生年禄)` },
      });
    } else if (hasStar(next, "禄存") && prevLuStar) {
      flankingClues.push({
        palaceIndex: p.index,
        palace: p.name,
        branch: p.branch,
        kind: "double-lu",
        label: "双禄夹（禄存＋生年化禄）",
        left: { palace: prev.name, branch: prev.branch, star: `${prevLuStar.name}(生年禄)` },
        right: { palace: next.name, branch: next.branch, star: "禄存" },
      });
    }
  }

  const sanfangClues: {
    anchorPalace: string;
    anchorBranch: string;
    id: string;
    label: string;
    status: "observed";
    evidence: string;
    pending: string;
  }[] = [];

  for (const role of TOPIC_ROLES) {
    const anchor = ziwei.palaces.find((p) => p.name === role);
    if (!anchor) continue;
    const group = anchor.surroundedIndices.map((idx) => byIndex.get(idx)!);
    const groupStars = group.flatMap((gp) =>
      allStarsOf(gp).map((s) => ({ ...s, palace: gp.name, branch: gp.branch })),
    );

    const originLu = groupStars.filter((s) => s.mutagen === "禄");
    const originQuan = groupStars.filter((s) => s.mutagen === "权");
    const originKe = groupStars.filter((s) => s.mutagen === "科");
    const originJi = groupStars.filter((s) => s.mutagen === "忌");
    const lucun = groupStars.filter((s) => s.name === "禄存");
    const kongJie = groupStars.filter((s) => s.name === "地空" || s.name === "地劫");

    if (originLu.length && originQuan.length && originKe.length) {
      sanfangClues.push({
        anchorPalace: anchor.name,
        anchorBranch: anchor.branch,
        id: "san-qi-jia-hui",
        label: "三奇嘉会线索（生年禄权科同会三方四正）",
        status: "observed",
        evidence: [originLu[0]!, originQuan[0]!, originKe[0]!]
          .map((s) => `${s.name}(生年${s.mutagen})@${s.palace}${s.branch}`)
          .join("、"),
        pending: "须结合主星亮度、是否见煞忌及大限流年论证，不直接断富贵",
      });
    }
    if (lucun.length && originLu.length) {
      sanfangClues.push({
        anchorPalace: anchor.name,
        anchorBranch: anchor.branch,
        id: "double-lu-meet",
        label: "双禄交流线索（禄存与生年化禄同会三方四正）",
        status: "observed",
        evidence: `禄存@${lucun[0]!.palace}${lucun[0]!.branch}、${originLu[0]!.name}(生年禄)@${originLu[0]!.palace}${originLu[0]!.branch}`,
        pending: "是否受化忌、空劫或羊陀干扰须结合同宫与邻宫复核",
      });
    }
    if ((lucun.length || originLu.length) && (originJi.length || kongJie.length)) {
      const luDesc = [
        ...lucun.map((s) => `禄存@${s.palace}${s.branch}`),
        ...originLu.map((s) => `${s.name}(生年禄)@${s.palace}${s.branch}`),
      ].join("、");
      const breakDesc = [
        ...originJi.map((s) => `${s.name}(生年忌)@${s.palace}${s.branch}`),
        ...kongJie.map((s) => `${s.name}@${s.palace}${s.branch}`),
      ].join("、");
      sanfangClues.push({
        anchorPalace: anchor.name,
        anchorBranch: anchor.branch,
        id: "lu-meets-disruptor",
        label: "禄逢煞忌/空劫同会线索",
        status: "observed",
        evidence: `${luDesc} 同会 ${breakDesc}`,
        pending: "仅说明生年禄/禄存与化忌或空劫同在三方四正，是否“禄逢冲破”须看同宫、对冲与制化条件",
      });
    }

    // 以下主星体系线索仅按本命命宫三方四正登记，避免在官/财/夫重复计数。
    if (role === "命宫") {
      const majorNames = new Set(group.flatMap((gp) => gp.majorStars.map((s) => s.name)));
      const triPalaces = anchor.surroundedIndices.slice(0, 3).map((idx) => byIndex.get(idx)!);
      const triMajors = new Set(triPalaces.flatMap((gp) => gp.majorStars.map((s) => s.name)));

      if (["七杀", "破军", "贪狼"].every((s) => triMajors.has(s))) {
        sanfangClues.push({
          anchorPalace: anchor.name,
          anchorBranch: anchor.branch,
          id: "sha-po-lang",
          label: "杀破狼三合结构",
          status: "observed",
          evidence: triPalaces
            .map((gp) => `${gp.name}${gp.branch}(${gp.majorStars.map((s) => s.name).join("/") || "空"})`)
            .join("、"),
          pending: "仅标记命/财/官三合为杀破狼体系，须结合主星亮度、四化与辅煞论证",
        });
      }
      if (["天机", "太阴", "天同", "天梁"].every((s) => majorNames.has(s))) {
        sanfangClues.push({
          anchorPalace: anchor.name,
          anchorBranch: anchor.branch,
          id: "ji-yue-tong-liang",
          label: "机月同梁会照结构",
          status: "observed",
          evidence: group
            .map((gp) => `${gp.name}${gp.branch}(${gp.majorStars.map((s) => s.name).join("/") || "空"})`)
            .join("、"),
          pending: "仅标记四星同在命宫三方四正，是否成格及取向须看亮度与四化煞星",
        });
      }
      if (majorNames.has("紫微") && majorNames.has("天府")) {
        const samePalace = group.some(
          (gp) => gp.majorStars.some((s) => s.name === "紫微") && gp.majorStars.some((s) => s.name === "天府"),
        );
        sanfangClues.push({
          anchorPalace: anchor.name,
          anchorBranch: anchor.branch,
          id: samePalace ? "zi-fu-same-palace" : "zi-fu-sanfang",
          label: samePalace ? "紫府同宫结构" : "紫府三方会照结构",
          status: "observed",
          evidence: group
            .filter((gp) => gp.majorStars.some((s) => s.name === "紫微" || s.name === "天府"))
            .map((gp) => `${gp.name}${gp.branch}(${gp.majorStars.map((s) => s.name).join("/")})`)
            .join("、"),
          pending: "仅标记紫微与天府位置关系，须结合辅弼、煞忌与运限论证",
        });
      }
      const sun = groupStars.find((s) => s.name === "太阳");
      const moon = groupStars.find((s) => s.name === "太阴");
      if (sun && moon && BRIGHT_LEVELS.has(sun.brightness) && BRIGHT_LEVELS.has(moon.brightness)) {
        sanfangClues.push({
          anchorPalace: anchor.name,
          anchorBranch: anchor.branch,
          id: "sun-moon-bright",
          label: "日月同会且均居庙旺线索",
          status: "observed",
          evidence: `太阳(${sun.brightness})@${sun.palace}${sun.branch}、太阴(${moon.brightness})@${moon.palace}${moon.branch}`,
          pending: "亮度取 iztro 口径；是否合“日月并明”等传统条件仍须宿主按宫位与煞忌复核",
        });
      }
    }
  }

  // 确认生年四化所在宫位是否有自化叠加（纯结构提醒）。
  const originMutagenPalaces = ziwei.palaces
    .filter((p) => ["禄", "权", "科", "忌"].some((m) => hasOriginMutagen(p, m)))
    .map((p) => ({
      palaceIndex: p.index,
      palace: p.name,
      branch: p.branch,
      mutagens: allStarsOf(p)
        .filter((s) => Boolean(s.mutagen))
        .map((s) => `${s.name}(生年${s.mutagen})`),
    }));

  return {
    scope: "本命十二宫夹宫线索（羊陀/火铃/空劫/左右/昌曲/魁钺/双禄夹）与命/官/财/夫三方四正结构组合",
    flankingClues,
    sanfangClues,
    originMutagenPalaces,
    judgment: "unresolved" as const,
    limits: [
      "所列夹宫与结构组合仅是盘面确定性观察，不等于成格、富贵或凶灾裁定。",
      "未列出的组合不代表不存在其他流派格局；亮度与四化星均沿用 iztro@2.6.1 口径。",
    ],
  };
}
