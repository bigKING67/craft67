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
