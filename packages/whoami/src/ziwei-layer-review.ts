import type { ziweiTransforms } from "./ziwei-transforms.js";
import type { ziweiDecadalScopes } from "./ziwei-supplement.js";
import type { Evidence } from "./evidence.js";

type Transformations = ReturnType<typeof ziweiTransforms>;
type DecadalScopes = ReturnType<typeof ziweiDecadalScopes>;
type Entry = {
  layer: string;
  mutagen: string;
  natalPalace: string;
  decadalPalace?: string | null;
  yearlyPalace?: string | null;
};

// 只比较现有四化标签，不对权重、相消、吉凶或事件作判断。
export function ziweiLayerReview(t: Transformations, decadalScopes?: DecadalScopes) {
  return t.yearly.map(year => {
    const stars = new Map<string, Entry[]>();
    const gaps: { layer: string; star: string | null; mutagen: string; status: string }[] = [];
    const add = (star: string, entry: Entry) => stars.set(star, [...(stars.get(star) ?? []), entry]);
    for (const o of t.origin) {
      if (o.status !== "located") {
        gaps.push({ layer: "生年", star: o.stars.join("、") || null, mutagen: o.mutagen, status: o.status });
      } else {
        add(o.stars[0]!, { layer: "生年", mutagen: o.mutagen, natalPalace: o.targets[0]!.natalPalace });
      }
    }
    const decadalSource = decadalScopes
      ? decadalScopes.decadals
          .filter(d => year.year >= d.yearRangeInclusive[0]! && year.year <= d.yearRangeInclusive[1]!)
          .map(d => ({ label: `大限${d.yearRangeInclusive.join("—")}`, transforms: d.transformations, kind: "decadal" as const }))
      : t.decadals
          .filter(d => year.year >= d.yearRangeInclusive[0]! && year.year <= d.yearRangeInclusive[1]!)
          .map(d => ({ label: `大限${d.yearRangeInclusive.join("—")}`, transforms: d.transformations, kind: "decadal-legacy" as const }));
    const layers = [
      ...decadalSource,
      { label: `流年${year.year}`, transforms: year.transformations, kind: "yearly" as const },
    ];
    for (const layer of layers) for (const item of layer.transforms) {
      if (item.status !== "located") {
        gaps.push({ layer: layer.label, star: item.star, mutagen: item.mutagen, status: item.status });
      } else {
        const target = item.targets[0]!;
        if (layer.kind === "yearly" && target.scopePalace == null)
          gaps.push({ layer: layer.label, star: item.star, mutagen: item.mutagen, status: "missing-yearly-palace" });
        if (layer.kind === "decadal" && target.scopePalace == null)
          gaps.push({ layer: layer.label, star: item.star, mutagen: item.mutagen, status: "missing-decadal-palace" });
        add(item.star!, {
          layer: layer.label, mutagen: item.mutagen, natalPalace: target.natalPalace,
          ...(layer.kind === "decadal" ? { decadalPalace: target.scopePalace ?? null } : {}),
          ...(layer.kind === "yearly" ? { yearlyPalace: target.scopePalace ?? null } : {}),
        });
      }
    }
    return {
      year: year.year,
      contrasts: [...stars].filter(([, entries]) => new Set(entries.map(e => e.mutagen)).size > 1)
        .map(([star, entries]) => ({ star, entries })),
      gaps,
    };
  });
}

export function ziweiLayerFacts(e: Evidence) {
  return e.candidateIds.map(candidate => {
    const factId = `${candidate}.ziwei.transformations`;
    const value = e.facts.find(f => f.id === factId)!.value as Transformations;
    const decadalFact = e.facts.find(f => f.id === `${candidate}.ziwei.decadalScopes`);
    const decadalScopes = decadalFact?.value as DecadalScopes | undefined;
    return {
      candidate,
      factId,
      decadalFactId: decadalFact?.id,
      ruleId: `${candidate}.R-ziwei-transformations`,
      hasDecadalScope: Boolean(decadalScopes),
      years: ziweiLayerReview(value, decadalScopes),
    };
  });
}

export function describeLayerEntry(entry: Entry): string {
  const scopePart = "yearlyPalace" in entry
    ? `；流年宫职${entry.yearlyPalace ?? "未定位"}`
    : "decadalPalace" in entry
      ? `；大限宫职${entry.decadalPalace ?? "未定位"}`
      : "";
  return `${entry.layer}化${entry.mutagen}（本命${entry.natalPalace}${scopePart}）`;
}
