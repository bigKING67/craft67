import { STEMS, type Chart } from "./chart.js";
import { InputError } from "./input.js";
import { starLocator } from "./ziwei-transforms.js";

type Ziwei = Chart["candidates"][number]["ziwei"];
const MUTAGENS = ["禄", "权", "科", "忌"] as const;

export const ZIWEI_MUTAGEN_SCHOOLS = [
  "iztro",
  "zhongzhou",
  "beipai",
  "quanshu",
] as const;

export type ZiweiMutagenSchool = (typeof ZIWEI_MUTAGEN_SCHOOLS)[number];

export type ZiweiSchoolMeta = {
  id: ZiweiMutagenSchool;
  label: string;
  description: string;
  divergentStemsFromIztro: readonly string[];
};

const BASE_TABLE: Record<string, readonly [string, string, string, string]> = {
  甲: ["廉贞", "破军", "武曲", "太阳"],
  乙: ["天机", "天梁", "紫微", "太阴"],
  丙: ["天同", "天机", "文昌", "廉贞"],
  丁: ["太阴", "天同", "天机", "巨门"],
  戊: ["贪狼", "太阴", "右弼", "天机"],
  己: ["武曲", "贪狼", "天梁", "文曲"],
  庚: ["太阳", "武曲", "太阴", "天同"],
  辛: ["巨门", "太阳", "文曲", "文昌"],
  壬: ["天梁", "紫微", "左辅", "武曲"],
  癸: ["破军", "巨门", "太阴", "贪狼"],
};

const SCHOOL_OVERRIDES: Record<
  ZiweiMutagenSchool,
  Partial<Record<string, readonly [string, string, string, string]>>
> = {
  iztro: {},
  zhongzhou: {
    庚: ["太阳", "武曲", "天府", "天同"],
    壬: ["天梁", "紫微", "天府", "武曲"],
  },
  beipai: {
    庚: ["太阳", "武曲", "天同", "天相"],
  },
  quanshu: {
    戊: ["贪狼", "太阴", "太阳", "天机"],
    庚: ["太阳", "武曲", "天同", "天相"],
    壬: ["天梁", "紫微", "天府", "武曲"],
  },
};

export const ZIWEI_SCHOOL_META: Record<ZiweiMutagenSchool, ZiweiSchoolMeta> = {
  iztro: {
    id: "iztro",
    label: "iztro 默认（通行表）",
    description: "iztro@2.6.1 内置十干四化：戊贪阴弼机、庚阳武阴同、壬梁紫辅武、癸破巨阴贪",
    divergentStemsFromIztro: [],
  },
  zhongzhou: {
    id: "zhongzhou",
    label: "中州派（陆斌兆／王亭之）",
    description: "庚干化科取天府（阳武府同）、壬干化科取天府（梁紫府武）",
    divergentStemsFromIztro: ["庚", "壬"],
  },
  beipai: {
    id: "beipai",
    label: "北派／庚同相口径",
    description: "庚干化科取天同、化忌取天相（阳武同相），其余九干同通行表",
    divergentStemsFromIztro: ["庚"],
  },
  quanshu: {
    id: "quanshu",
    label: "全书异文口径",
    description: "戊干化科取太阳（贪阴阳机）、庚干阳武同相、壬干梁紫府武",
    divergentStemsFromIztro: ["戊", "庚", "壬"],
  },
};

export const DIVERGENT_MUTAGEN_STEMS = new Set(["戊", "庚", "壬"]);

export function parseZiweiSchool(raw: string | undefined): ZiweiMutagenSchool {
  const val = raw ?? "iztro";
  if (!(ZIWEI_MUTAGEN_SCHOOLS as readonly string[]).includes(val))
    throw new InputError(
      "INVALID_ARGUMENT",
      `ziwei-school 必须是 ${ZIWEI_MUTAGEN_SCHOOLS.join(" / ")}`,
    );
  return val as ZiweiMutagenSchool;
}

export function mutagensForSchool(
  school: ZiweiMutagenSchool,
  stem: string,
): readonly [string, string, string, string] {
  const hit = SCHOOL_OVERRIDES[school][stem] ?? BASE_TABLE[stem];
  if (!hit) throw new InputError("INVALID_INPUT", `未知天干 ${stem}`);
  return hit;
}

export function lunarYearStem(lunarYear: number): string {
  return STEMS[((lunarYear - 4) % 10 + 10) % 10]!;
}

/**
 * 计算某一指定流派在某天干下的四化落宫列表（用于多流派对照与交互切换）。
 */
export function locateMutagensForSchool(
  ziwei: Ziwei,
  school: ZiweiMutagenSchool,
  stem: string,
  scopePalaceNames?: string[],
) {
  const { locate } = starLocator(ziwei.palaces);
  const stars = mutagensForSchool(school, stem);
  return MUTAGENS.map((mutagen, i) => ({
    mutagen,
    ...locate(stars[i], scopePalaceNames),
  }));
}

/**
 * 紫微十干四化多流派敏感度对照（evidence v6）。
 * 核对本命生年干、当期大限干、请求流年干是否落入流派分歧天干（戊/庚/壬）；
 * 仅在有真实差异的槽位列出各流派落宫变化，不替用户裁定哪派更准。
 */
export function ziweiMutagenSchoolDiff(ziwei: Ziwei) {
  const { locate } = starLocator(ziwei.palaces);
  const birthStem = lunarYearStem(ziwei.settings.birthLunarYear);
  const activeDecadals = ziwei.decadals.filter((d) =>
    ziwei.yearly.some((y) => y.year >= d.yearRange[0]! && y.year <= d.yearRange[1]!),
  );

  type LayerSpec = {
    layer: "origin" | "decadal" | "yearly";
    label: string;
    stem: string;
    scopePalaceNames?: string[];
  };
  const layers: LayerSpec[] = [
    {
      layer: "origin",
      label: `生年（农历${ziwei.settings.birthLunarYear}·${birthStem}干）`,
      stem: birthStem,
    },
    ...activeDecadals.map((d) => ({
      layer: "decadal" as const,
      label: `大限（${d.yearRange[0]}—${d.yearRange[1]}·${d.stem}干）`,
      stem: d.stem,
    })),
    ...ziwei.yearly.map((y) => ({
      layer: "yearly" as const,
      label: `${y.year}流年（${y.stem}干）`,
      stem: y.stem,
      scopePalaceNames: y.palaceNames,
    })),
  ];

  const divergentLayers = layers.flatMap((spec) => {
    if (!DIVERGENT_MUTAGEN_STEMS.has(spec.stem)) return [];
    const iztroStars = mutagensForSchool("iztro", spec.stem);
    const slots = MUTAGENS.flatMap((mutagen, i) => {
      const bySchool = Object.fromEntries(
        ZIWEI_MUTAGEN_SCHOOLS.map((school) => {
          const star = mutagensForSchool(school, spec.stem)[i]!;
          const loc = locate(star, spec.scopePalaceNames);
          const hit = loc.targets[0];
          return [
            school,
            {
              star,
              status: loc.status,
              natalPalace: hit?.natalPalace ?? null,
              palaceIndex: hit?.palaceIndex ?? null,
              ...(spec.scopePalaceNames ? { scopePalace: hit?.scopePalace ?? null } : {}),
            },
          ];
        }),
      );
      const uniqueStars = new Set(
        ZIWEI_MUTAGEN_SCHOOLS.map((school) => mutagensForSchool(school, spec.stem)[i]!),
      );
      if (uniqueStars.size <= 1) return [];
      return [
        {
          mutagen,
          iztroStar: iztroStars[i]!,
          bySchool,
        },
      ];
    });
    if (!slots.length) return [];
    return [
      {
        layer: spec.layer,
        label: spec.label,
        stem: spec.stem,
        divergentSlots: slots,
      },
    ];
  });

  return {
    scope: "生年、当期大限与请求流年的紫微十干四化流派差异核对（iztro / 中州派 / 北派庚同相 / 全书异文）",
    defaultSchool: "iztro" as const,
    schools: ZIWEI_MUTAGEN_SCHOOLS.map((id) => ZIWEI_SCHOOL_META[id]),
    allActiveLayersIdentical: divergentLayers.length === 0,
    divergentLayers,
    limits: [
      "仅核对甲—癸十干四化星差异（分歧集中在戊、庚、壬三干）；未改变原盘星曜位置或 iztro 默认 evidenceId 绑定。",
      "各流派异文并列展示，不自动裁定某一流派更有效；正文采用非 iztro 默认口径时须显式注明流派与落宫差异。",
    ],
  };
}
