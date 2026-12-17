import { isDeepStrictEqual } from "node:util";
import { InputError, object } from "./input.js";
import { monthlyLabels, type Evidence } from "./evidence.js";
import {
  assertNoUnresolvedPremiseUpgrade,
  assertSafeReportText,
  requiredReasoningTopics,
} from "./report-safety.js";
import {
  referencedRelativeYears,
  validIsoDate,
  validateReportTemporalText,
} from "./report-time.js";
import {
  assertZiweiPalaceScope,
  scopeForText,
  ziweiScopes,
} from "./ziwei-palace-scope.js";
import {
  BAZI_TITLES,
  BAZI_TOPICS,
  BAZI_TOPIC_RULE_SUFFIXES,
  REASONING_NARRATIVE_FIELDS,
  referencedEvidenceYears,
  SECTION_IDS,
  validateReport,
  ZIWEI_SECTION_TOPIC,
  ZIWEI_TITLES,
  ZIWEI_TOPICS,
  ZIWEI_TOPIC_RULE_SUFFIXES,
  type BaziReasoning,
  type ReasoningRef,
  type Report,
  type ZiweiReasoning,
} from "./report.js";

function nonEmptyString(v: unknown, label: string): string {
  if (typeof v !== "string" || !v.trim())
    throw new InputError("INVALID_REPORT", `${label} 需要非空文字`);
  return v;
}

function checkedReportText(v: unknown, label: string): string {
  const value = nonEmptyString(v, label);
  assertSafeReportText(value, label);
  return value;
}

export type ReportDiagnosticIssue = {
  location: string;
  code: string;
  message: string;
};

/**
 * 一次性收集报告中的多项校验问题（供 `report-check --all-errors` 使用）。
 * 数学保证：status==="valid" 当且仅当 validateReport(raw, evidence) 通过；
 * 不会漏掉 validateReport 拒绝的任何错误。
 */
export function diagnoseReport(
  raw: unknown,
  evidence: Evidence,
):
  | { status: "valid"; issues: [] }
  | { status: "invalid"; errorCount: number; issues: ReportDiagnosticIssue[] } {
  try {
    validateReport(raw, evidence);
    return { status: "valid", issues: [] };
  } catch (firstError) {
    const issues: ReportDiagnosticIssue[] = [];
    const seen = new Set<string>();
    const push = (location: string, err: unknown) => {
      const code = err instanceof InputError ? err.code : "COMPUTATION_ERROR";
      const message = err instanceof Error ? err.message : String(err);
      const key = `${location}|${code}|${message}`;
      if (!seen.has(key)) {
        seen.add(key);
        issues.push({ location, code, message });
      }
    };
    const capture = (location: string, fn: () => void) => {
      try {
        fn();
      } catch (err) {
        push(location, err);
      }
    };

    if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
      push("report", firstError);
      return { status: "invalid", errorCount: issues.length, issues };
    }
    const r = raw as Record<string, unknown>;
    const factMap = new Map(evidence.facts.map((f) => [f.id, f]));
    const ruleMap = new Map(evidence.rules.map((x) => [x.id, x]));

    // 1. 顶层结构与时间基准
    if (!["bazi", "ziwei", "combined"].includes(String(r.mode)))
      push("mode", new InputError("INVALID_REPORT", "mode 无效"));
    if (r.chartId !== evidence.chartId || r.evidenceId !== evidence.evidenceId)
      push("binding", new InputError("STALE_REPORT", "报告绑定的出生资料、计算版本或流年范围已变，必须重新分析"));
    let asOfDate: string | undefined;
    let referenceYear: number | null = null;
    if (r.schema === "whoami.report.v6") {
      capture("timeReference", () => {
        const ref = object(r.timeReference, "timeReference");
        const date = nonEmptyString(ref.asOfDate, "timeReference.asOfDate");
        const tz = nonEmptyString(ref.timeZone, "timeReference.timeZone");
        if (!validIsoDate(date))
          throw new InputError("INVALID_REPORT", "timeReference.asOfDate 必须是有效的 YYYY-MM-DD 日期");
        try {
          new Intl.DateTimeFormat("en-US", { timeZone: tz }).format(0);
        } catch {
          throw new InputError("INVALID_REPORT", "timeReference.timeZone 必须是有效的 IANA 时区");
        }
        asOfDate = date;
        referenceYear = Number(date.slice(0, 4));
      });
    }

    const monthly = monthlyLabels(evidence);
    const checkText = (location: string, value: unknown, role: "prose" | "title" | "reality-source" = "prose") =>
      capture(location, () => {
        validateReportTemporalText(checkedReportText(value, location), location, evidence.years, referenceYear, {
          role,
          asOfDate,
          birth: evidence.input,
          monthlyLabels: monthly,
        });
      });
    checkText("title", r.title, "title");
    checkText("uncertainty", r.uncertainty);

    const scopes = r.schema === "whoami.report.v6" ? ziweiScopes(evidence) : null;
    const checkScope = (location: string, text: unknown, hints: string[]) => {
      if (!scopes || typeof text !== "string") return;
      const scope = scopeForText(scopes, hints);
      if (scope) capture(location, () => assertZiweiPalaceScope(text, scope, location));
    };

    const checkRefList = (location: string, val: unknown, map: Map<string, unknown>, label: string) => {
      if (!Array.isArray(val)) {
        push(location, new InputError("INVALID_REPORT", `${label} 需要数组`));
        return [] as string[];
      }
      const validIds: string[] = [];
      for (const x of val) {
        if (typeof x !== "string" || !map.has(x))
          push(location, new InputError("INVALID_REFERENCE", `${label} 引用了不存在的依据：${String(x)}`));
        else validIds.push(x);
      }
      return validIds;
    };

    const reasoningStatuses = new Map<string, "conditional" | "unresolved">();

    // 2. 逐条检查 baziReasoning
    if (Array.isArray(r.baziReasoning)) {
      const seenBazi = new Set<string>();
      r.baziReasoning.forEach((item, idx) => {
        const loc = `baziReasoning[${idx}]`;
        if (!item || typeof item !== "object" || Array.isArray(item)) {
          push(loc, new InputError("INVALID_REPORT", "八字论证必须是对象"));
          return;
        }
        const a = item as Record<string, unknown>;
        const candidate = typeof a.candidate === "string" ? a.candidate : "";
        const topic = typeof a.topic === "string" ? a.topic : "";
        const key = `${candidate}:${topic}`;
        if (!evidence.candidateIds.includes(candidate) || !BAZI_TOPICS.includes(topic as BaziReasoning["topic"]) || seenBazi.has(key))
          push(loc, new InputError("INVALID_REPORT", `八字论证候选/主题未知或重复（${key}）`));
        else seenBazi.add(key);
        if (a.status === "conditional" || a.status === "unresolved")
          reasoningStatuses.set(key, a.status);
        else push(loc, new InputError("INVALID_REPORT", "八字论证必须注明条件性判断或未决"));
        for (const f of REASONING_NARRATIVE_FIELDS) {
          checkText(`${loc}.${f}`, a[f]);
          if (candidate) checkScope(`${loc}.${f}`, a[f], [candidate]);
        }
        const sup = checkRefList(`${loc}.supportRefs`, a.supportRefs, factMap, "supportRefs");
        const cnt = checkRefList(`${loc}.counterRefs`, a.counterRefs, factMap, "counterRefs");
        if (!sup.length) push(loc, new InputError("UNSUPPORTED_CLAIM", "八字论证须有盘面依据"));
        const all = [...sup, ...cnt];
        const rls = checkRefList(`${loc}.ruleRefs`, a.ruleRefs, ruleMap, "ruleRefs");
        if (!rls.length) push(loc, new InputError("UNSUPPORTED_CLAIM", "八字论证须引用至少一条规则"));
        if (BAZI_TOPICS.includes(topic as BaziReasoning["topic"])) {
          const typed = topic as BaziReasoning["topic"];
          if (rls.length && !rls.some((id) => BAZI_TOPIC_RULE_SUFFIXES[typed].some((s) => id.endsWith(s))))
            push(loc, new InputError("MISSING_TOPIC_RULE", `${topic} 必须引用当前候选对应的八字主题规则`));
          const hasFact = (s: string) => all.some((id) => id.endsWith(s));
          const hasEvidence = {
            strength: hasFact(".bazi.month") && hasFact(".bazi.rootDetails"),
            pattern: hasFact(".bazi.monthExposure") || hasFact(".bazi.patternReview") || hasFact(".bazi.externalPatterns"),
            climate: hasFact(".bazi.month"),
            balance: hasFact(".bazi.rootDetails") || hasFact(".bazi.relations"),
            selection: hasFact(".bazi.monthExposure") || hasFact(".bazi.wealthReview") || hasFact(".bazi.patternReview") || hasFact(".bazi.externalPatterns") || hasFact(".bazi.rootDetails"),
            "bazi-timing": hasFact(".bazi.cycles"),
          }[typed];
          if (!hasEvidence) push(loc, new InputError("MISSING_TOPIC_EVIDENCE", `${topic} 缺少当前八字主题要求的结构化事实锚点`));
        }
        if (topic === "bazi-timing" && a.timingChain && typeof a.timingChain === "object") {
          const chain = a.timingChain as Record<string, unknown>;
          checkText(`${loc}.timingChain.crossLayerReview`, chain.crossLayerReview);
          checkText(`${loc}.timingChain.withdrawalConditions`, chain.withdrawalConditions);
          if (Array.isArray(chain.annualReviews))
            chain.annualReviews.forEach((ar, j) => {
              if (ar && typeof ar === "object") checkText(`${loc}.timingChain.annualReviews[${j}].review`, (ar as Record<string, unknown>).review);
            });
          if (Array.isArray(chain.missingLinks))
            chain.missingLinks.forEach((m, j) => checkText(`${loc}.timingChain.missingLinks[${j}]`, m));
          if (chain.realityBasis && typeof chain.realityBasis === "object") {
            const rb = chain.realityBasis as Record<string, unknown>;
            checkText(`${loc}.timingChain.realityBasis.summary`, rb.summary);
            if (rb.status === "provided") checkText(`${loc}.timingChain.realityBasis.source`, rb.source, "reality-source");
            if (rb.status === "not-provided" && a.status !== "unresolved")
              push(loc, new InputError("PREMISE_STATUS_MISMATCH", "现实触发资料未绑定时 bazi-timing 必须保持 unresolved"));
          }
        }
      });
    }

    // 3. 逐条检查 ziweiReasoning
    if (Array.isArray(r.ziweiReasoning)) {
      const seenZiwei = new Set<string>();
      r.ziweiReasoning.forEach((item, idx) => {
        const loc = `ziweiReasoning[${idx}]`;
        if (!item || typeof item !== "object" || Array.isArray(item)) {
          push(loc, new InputError("INVALID_REPORT", "紫微论证必须是对象"));
          return;
        }
        const a = item as Record<string, unknown>;
        const candidate = typeof a.candidate === "string" ? a.candidate : "";
        const topic = typeof a.topic === "string" ? a.topic : "";
        const key = `${candidate}:${topic}`;
        if (!evidence.candidateIds.includes(candidate) || !ZIWEI_TOPICS.includes(topic as ZiweiReasoning["topic"]) || seenZiwei.has(key))
          push(loc, new InputError("INVALID_REPORT", `紫微论证候选/主题未知或重复（${key}）`));
        else seenZiwei.add(key);
        if (a.status === "conditional" || a.status === "unresolved")
          reasoningStatuses.set(key, a.status);
        else push(loc, new InputError("INVALID_REPORT", "紫微论证必须注明条件性判断或未决"));
        for (const f of REASONING_NARRATIVE_FIELDS) {
          checkText(`${loc}.${f}`, a[f]);
          if (candidate) checkScope(`${loc}.${f}`, a[f], [candidate]);
        }
        const sup = checkRefList(`${loc}.supportRefs`, a.supportRefs, factMap, "supportRefs");
        checkRefList(`${loc}.counterRefs`, a.counterRefs, factMap, "counterRefs");
        if (!sup.length) push(loc, new InputError("UNSUPPORTED_CLAIM", "紫微论证须有盘面依据"));
        const rls = checkRefList(`${loc}.ruleRefs`, a.ruleRefs, ruleMap, "ruleRefs");
        if (!rls.length) push(loc, new InputError("UNSUPPORTED_CLAIM", "紫微论证须引用至少一条规则"));
        if (ZIWEI_TOPICS.includes(topic as ZiweiReasoning["topic"])) {
          const typed = topic as ZiweiReasoning["topic"];
          if (rls.length && !rls.some((id) => ZIWEI_TOPIC_RULE_SUFFIXES[typed].some((s) => id.endsWith(s))))
            push(loc, new InputError("MISSING_TOPIC_RULE", `${topic} 必须引用当前候选对应的紫微主题规则`));
        }
        if (topic === "ziwei-timing" && a.timingChain && typeof a.timingChain === "object") {
          const chain = a.timingChain as Record<string, unknown>;
          checkText(`${loc}.timingChain.crossLayerReview`, chain.crossLayerReview);
          checkText(`${loc}.timingChain.withdrawalConditions`, chain.withdrawalConditions);
          if (Array.isArray(chain.missingLinks))
            chain.missingLinks.forEach((m, j) => checkText(`${loc}.timingChain.missingLinks[${j}]`, m));
          if (chain.realityBasis && typeof chain.realityBasis === "object") {
            const rb = chain.realityBasis as Record<string, unknown>;
            checkText(`${loc}.timingChain.realityBasis.summary`, rb.summary);
            if (rb.status === "provided") checkText(`${loc}.timingChain.realityBasis.source`, rb.source, "reality-source");
            if (rb.status === "not-provided" && a.status !== "unresolved")
              push(loc, new InputError("PREMISE_STATUS_MISMATCH", "现实触发资料未绑定时 ziwei-timing 必须保持 unresolved"));
          }
        }
      });
    }

    const diagnoseReasoningLinks = (
      loc: string,
      combinedText: string,
      fr: string[],
      links: ReasoningRef[],
      requiredZiweiTopic?: (typeof ZIWEI_TOPICS)[number],
    ) => {
      const baziCands = new Set(
        fr.map((id) => factMap.get(id)).filter((f) => f?.system === "bazi").map((f) => f!.candidate),
      );
      const ziweiCands = new Set(
        fr.map((id) => factMap.get(id)).filter((f) => f?.system === "ziwei").map((f) => f!.candidate),
      );
      for (const candidate of baziCands) {
        if (!links.some((l) => l && l.candidate === candidate && BAZI_TOPICS.includes(l.topic as BaziReasoning["topic"])))
          push(loc, new InputError("MISSING_REASONING_LINK", `${loc} 引用了八字事实，但未绑定候选 ${candidate} 的八字论证`));
        for (const topic of requiredReasoningTopics(combinedText))
          if (!links.some((l) => l && l.candidate === candidate && l.topic === topic))
            push(loc, new InputError("MISSING_REASONING_LINK", `${loc} 提到${BAZI_TITLES[topic]}，但未绑定候选 ${candidate} 的 ${topic} 论证`));
        if (r.schema === "whoami.report.v6") {
          const citesCycles = fr.some((id) => {
            const f = factMap.get(id);
            return f?.candidate === candidate && /\.bazi\.(?:cycles|cycleRelations|cycleTenGods|monthlyCycles)$/u.test(id);
          });
          if (citesCycles && !links.some((l) => l && l.candidate === candidate && l.topic === "bazi-timing"))
            push(loc, new InputError("MISSING_REASONING_LINK", `${loc} 引用了八字运年事实，但未绑定候选 ${candidate} 的 bazi-timing 论证`));
        }
      }
      for (const candidate of ziweiCands) {
        if (!links.some((l) => l && l.candidate === candidate && ZIWEI_TOPICS.includes(l.topic as ZiweiReasoning["topic"])))
          push(loc, new InputError("MISSING_REASONING_LINK", `${loc} 引用了紫微事实，但未绑定候选 ${candidate} 的紫微论证`));
        if (requiredZiweiTopic && !links.some((l) => l && l.candidate === candidate && l.topic === requiredZiweiTopic))
          push(loc, new InputError("MISSING_REASONING_LINK", `${loc} 属于${ZIWEI_TITLES[requiredZiweiTopic]}主题，但未绑定候选 ${candidate} 的 ${requiredZiweiTopic} 论证`));
        if (fr.includes(`${candidate}.ziwei.monthly`) && !links.some((l) => l && l.candidate === candidate && l.topic === "ziwei-timing"))
          push(loc, new InputError("MISSING_REASONING_LINK", `${loc} 引用了紫微流月事实，但未绑定候选 ${candidate} 的 ziwei-timing 论证`));
      }
      const mentionedYears = [...new Set([
        ...referencedEvidenceYears(combinedText, evidence.years),
        ...referencedRelativeYears(combinedText, referenceYear),
      ])];
      if (mentionedYears.length) {
        if (r.schema === "whoami.report.v6")
          for (const candidate of baziCands)
            if (!links.some((l) => l && l.candidate === candidate && l.topic === "bazi-timing"))
              push(loc, new InputError("MISSING_REASONING_LINK", `${loc} 提到证据年份(${mentionedYears.join(",")})，但未绑定候选 ${candidate} 的 bazi-timing 论证`));
        for (const candidate of ziweiCands)
          if (!links.some((l) => l && l.candidate === candidate && l.topic === "ziwei-timing"))
            push(loc, new InputError("MISSING_REASONING_LINK", `${loc} 提到证据年份(${mentionedYears.join(",")})，但未绑定候选 ${candidate} 的 ziwei-timing 论证`));
      }
    };

    // 4. 逐节逐条检查 sections & claims
    if (Array.isArray(r.sections)) {
      const seenSec = new Set<string>();
      r.sections.forEach((s0, si) => {
        if (!s0 || typeof s0 !== "object" || Array.isArray(s0)) {
          push(`sections[${si}]`, new InputError("INVALID_REPORT", "章节必须是对象"));
          return;
        }
        const s = s0 as Record<string, unknown>;
        const sid = typeof s.id === "string" ? s.id : `sections[${si}]`;
        seenSec.add(sid);
        if (!Array.isArray(s.claims) || !s.claims.length) {
          push(`section.${sid}`, new InputError("INVALID_REPORT", "章节不能没有解读"));
          return;
        }
        s.claims.forEach((c0, ci) => {
          const loc = `section.${sid}.claims[${ci}]`;
          if (!c0 || typeof c0 !== "object" || Array.isArray(c0)) {
            push(loc, new InputError("INVALID_REPORT", "claim 必须是对象"));
            return;
          }
          const c = c0 as Record<string, unknown>;
          checkText(`${loc}.text`, c.text);
          checkText(`${loc}.conditions`, c.conditions);
          const fr = checkRefList(`${loc}.factRefs`, c.factRefs, factMap, "factRefs");
          const rr = checkRefList(`${loc}.ruleRefs`, c.ruleRefs, ruleMap, "ruleRefs");
          if (!fr.length || !rr.length)
            push(loc, new InputError("UNSUPPORTED_CLAIM", "每项解读/建议必须引用事实和规则"));
          const links = Array.isArray(c.reasoningRefs) ? (c.reasoningRefs as ReasoningRef[]) : [];
          const combinedText = `${typeof c.text === "string" ? c.text : ""}\n${typeof c.conditions === "string" ? c.conditions : ""}`;
          diagnoseReasoningLinks(
            loc,
            combinedText,
            fr,
            links,
            ZIWEI_SECTION_TOPIC[sid as (typeof SECTION_IDS)[number]],
          );
          if (c.premiseStatus === "unresolved" && typeof c.text === "string")
            capture(loc, () => assertNoUnresolvedPremiseUpgrade(combinedText, loc));
          const hints = [
            ...fr.map((id) => factMap.get(id)).filter((f) => f?.system === "ziwei").map((f) => f!.candidate),
            ...links.filter((l) => l && typeof l.candidate === "string" && ZIWEI_TOPICS.includes(l.topic as ZiweiReasoning["topic"])).map((l) => l.candidate),
          ];
          checkScope(`${loc}.text`, c.text, hints);
          checkScope(`${loc}.conditions`, c.conditions, hints);
          if (links.length) {
            const expected = links.some((l) => reasoningStatuses.get(`${l.candidate}:${l.topic}`) === "unresolved") ? "unresolved" : "conditional";
            if (c.premiseStatus !== expected)
              push(loc, new InputError("PREMISE_STATUS_MISMATCH", `${loc}.premiseStatus 应为 ${expected}`));
          }
        });
      });
      for (const req of SECTION_IDS)
        if (!seenSec.has(req))
          push(`section.${req}`, new InputError("INVALID_REPORT", `缺少必填章节 ${req}`));
    }

    // 5. crossSystem & assertions
    if (Array.isArray(r.crossSystem)) {
      r.crossSystem.forEach((x0, xi) => {
        const loc = `crossSystem[${xi}]`;
        if (!x0 || typeof x0 !== "object" || Array.isArray(x0)) {
          push(loc, new InputError("INVALID_REPORT", "crossSystem 项必须是对象"));
          return;
        }
        const x = x0 as Record<string, unknown>;
        checkText(`${loc}.text`, x.text);
        const fr = checkRefList(`${loc}.factRefs`, x.factRefs, factMap, "crossSystem.factRefs");
        const links = Array.isArray(x.reasoningRefs) ? (x.reasoningRefs as ReasoningRef[]) : [];
        if (typeof x.text === "string")
          diagnoseReasoningLinks(loc, x.text, fr, links);
        if (x.premiseStatus === "unresolved" && typeof x.text === "string")
          capture(loc, () => assertNoUnresolvedPremiseUpgrade(x.text as string, loc));
      });
    }
    if (Array.isArray(r.assertions)) {
      r.assertions.forEach((a0, ai) => {
        const loc = `assertions[${ai}]`;
        if (!a0 || typeof a0 !== "object" || Array.isArray(a0)) {
          push(loc, new InputError("INVALID_REPORT", "assertion 必须是对象"));
          return;
        }
        const a = a0 as Record<string, unknown>;
        const f = typeof a.factRef === "string" ? factMap.get(a.factRef) : undefined;
        if (!f || !isDeepStrictEqual(a.value, f.value))
          push(loc, new InputError("FACT_MISMATCH", `${loc} 的事实断言与计算结果不一致`));
      });
    }

    // 兜底：确保 validateReport 抛出的首个错误一定出现在问题清单中（保证完备性）。
    const firstCode = firstError instanceof InputError ? firstError.code : "COMPUTATION_ERROR";
    if (!issues.some((i) => i.code === firstCode))
      push("report", firstError);

    return { status: "invalid", errorCount: issues.length, issues };
  }
}

export function reportTemplate(
  e: Evidence,
  mode: Report["mode"] = "combined",
  options: { prefill?: boolean } = {},
) {
  const prefill = options.prefill === true;
  const hasFact = (id: string) => e.facts.some((f) => f.id === id);
  const hasRule = (id: string) => e.rules.some((r) => r.id === id);
  const existingFacts = (ids: string[]) => ids.filter(hasFact);
  const existingRules = (ids: string[]) => ids.filter(hasRule);
  const palaceId = (candidate: string, name: string) =>
    e.facts.find(
      (f) =>
        f.candidate === candidate &&
        /\.ziwei\.palace-\d+$/u.test(f.id) &&
        typeof f.value === "object" &&
        f.value !== null &&
        (f.value as { name?: unknown }).name === name,
    )?.id;
  const monthly = "granularity" in e && e.granularity === "month";

  const baziAnchorRefs = (candidate: string, topic: (typeof BAZI_TOPICS)[number]) => {
    if (!prefill) return { supportRefs: [] as string[], ruleRefs: [] as string[] };
    const map: Record<(typeof BAZI_TOPICS)[number], { facts: string[]; rules: string[] }> = {
      strength: {
        facts: [`${candidate}.bazi.month`, `${candidate}.bazi.rootDetails`, `${candidate}.bazi.natalSupplement`, `${candidate}.bazi.natalStructure`, `${candidate}.bazi.dayMaster`],
        rules: [`${candidate}.R-bazi-structure`, `${candidate}.R-bazi-root-review`],
      },
      pattern: {
        facts: [`${candidate}.bazi.monthExposure`, `${candidate}.bazi.wealthReview`, `${candidate}.bazi.patternReview`, `${candidate}.bazi.externalPatterns`],
        rules: [`${candidate}.R-bazi-month-exposure`, `${candidate}.R-bazi-wealth-review`, `${candidate}.R-bazi-pattern-review`],
      },
      climate: {
        facts: [`${candidate}.bazi.month`, `${candidate}.bazi.dayMaster`, `${candidate}.bazi.natalSupplement`, `${candidate}.bazi.climateIndex`],
        rules: [`${candidate}.R-bazi-structure`],
      },
      balance: {
        facts: [`${candidate}.bazi.rootDetails`, `${candidate}.bazi.relations`, `${candidate}.bazi.natalSupplement`, `${candidate}.bazi.natalStructure`],
        rules: [`${candidate}.R-bazi-structure`, `${candidate}.R-bazi-root-review`],
      },
      selection: {
        facts: [`${candidate}.bazi.monthExposure`, `${candidate}.bazi.wealthReview`, `${candidate}.bazi.patternReview`, `${candidate}.bazi.rootDetails`, `${candidate}.bazi.natalSupplement`, `${candidate}.bazi.climateIndex`],
        rules: [`${candidate}.R-bazi-structure`, `${candidate}.R-bazi-wealth-review`, `${candidate}.R-bazi-pattern-review`],
      },
      "bazi-timing": {
        facts: [
          `${candidate}.bazi.cycles`,
          `${candidate}.bazi.relations`,
          `${candidate}.bazi.cycleRelations`,
          `${candidate}.bazi.cycleTenGods`,
          ...(monthly ? [`${candidate}.bazi.monthlyCycles`] : []),
        ],
        rules: [`${candidate}.R-bazi-timing`],
      },
    };
    return {
      supportRefs: existingFacts(map[topic].facts),
      ruleRefs: existingRules(map[topic].rules),
    };
  };

  const ziweiAnchorRefs = (candidate: string, topic: (typeof ZIWEI_TOPICS)[number]) => {
    if (!prefill) return { supportRefs: [] as string[], ruleRefs: [] as string[], palaceRefs: [] as string[] };
    const life = palaceId(candidate, "命宫");
    const career = palaceId(candidate, "官禄");
    const wealth = palaceId(candidate, "财帛");
    const rel = palaceId(candidate, "夫妻");
    const map: Record<(typeof ZIWEI_TOPICS)[number], { facts: (string | undefined)[]; rules: string[]; palaceRefs?: (string | undefined)[] }> = {
      "ziwei-structure": {
        facts: [`${candidate}.ziwei.base`, life, `${candidate}.ziwei.palaceAnalysis`, `${candidate}.ziwei.structuralClues`],
        rules: [`${candidate}.R-ziwei-事业`],
      },
      "ziwei-career": {
        facts: [career, `${candidate}.ziwei.palaceAnalysis`, `${candidate}.ziwei.structuralClues`],
        rules: [`${candidate}.R-ziwei-事业`],
      },
      "ziwei-wealth": {
        facts: [wealth, `${candidate}.ziwei.palaceAnalysis`, `${candidate}.ziwei.structuralClues`],
        rules: [`${candidate}.R-ziwei-财运`],
      },
      "ziwei-relationships": {
        facts: [rel, `${candidate}.ziwei.palaceAnalysis`, `${candidate}.ziwei.structuralClues`],
        rules: [`${candidate}.R-ziwei-关系`],
      },
      "ziwei-timing": {
        facts: [
          `${candidate}.ziwei.cycles`,
          `${candidate}.ziwei.transformations`,
          `${candidate}.ziwei.decadalScopes`,
          `${candidate}.ziwei.flyingTransforms`,
          `${candidate}.ziwei.palaceAnalysis`,
          `${candidate}.ziwei.mutagenSchoolDiff`,
          ...(monthly ? [`${candidate}.ziwei.monthly`] : []),
          life,
          career,
        ],
        rules: [`${candidate}.R-ziwei-transformations`],
        palaceRefs: [life, career],
      },
    };
    const entry = map[topic];
    return {
      supportRefs: existingFacts(entry.facts.filter((x): x is string => Boolean(x))),
      ruleRefs: existingRules(entry.rules),
      palaceRefs: existingFacts((entry.palaceRefs ?? []).filter((x): x is string => Boolean(x))),
    };
  };

  return {
    schema: "whoami.report.v6",
    chartId: e.chartId,
    evidenceId: e.evidenceId,
    mode,
    timeReference: { asOfDate: "", timeZone: "" },
    title: "whoami 命理解读",
    uncertainty: "",
    sections: SECTION_IDS.map((id) => ({ id, claims: [] })),
    baziReasoning: mode === "ziwei" ? [] : e.candidateIds.flatMap(candidate =>
      BAZI_TOPICS.map(topic => {
        const anchors = baziAnchorRefs(candidate, topic);
        return {
          candidate,
          topic,
          status: "unresolved",
          conclusion: "",
          supportRefs: anchors.supportRefs,
          counterRefs: [],
          counterReview: "",
          conditions: "",
          alternatives: "",
          ruleRefs: anchors.ruleRefs,
          ...(topic === "bazi-timing" ? {
            years: [...e.years],
            timingChain: {
              target: "general",
              cycleRefs: prefill ? existingFacts([`${candidate}.bazi.cycles`]) : [],
              annualReviews: e.years.map(year => {
                const cycle = e.facts.find(fact =>
                  fact.candidate === candidate && fact.id.endsWith(".bazi.cycles")
                );
                const yearly = cycle?.value && typeof cycle.value === "object"
                  ? (cycle.value as { yearly?: { year: number; pillar: string; boundary: "lichun" }[] }).yearly
                  : undefined;
                const annual = yearly?.find(item => item.year === year);
                return {
                  year,
                  pillar: annual?.pillar ?? "",
                  boundary: annual?.boundary ?? "lichun",
                  natalRefs: prefill ? existingFacts([`${candidate}.bazi.relations`]) : [],
                  review: "",
                };
              }),
              crossLayerReview: "",
              missingLinks: [],
              realityBasis: { status: "not-provided", summary: "", source: null },
              withdrawalConditions: "",
            },
          } : {}),
        };
      })),
    ziweiReasoning: mode === "bazi" ? [] : e.candidateIds.flatMap(candidate =>
      ZIWEI_TOPICS.map(topic => {
        const anchors = ziweiAnchorRefs(candidate, topic);
        return {
          candidate,
          topic,
          status: "unresolved",
          conclusion: "",
          supportRefs: anchors.supportRefs,
          counterRefs: [],
          counterReview: "",
          conditions: "",
          alternatives: "",
          ruleRefs: anchors.ruleRefs,
          ...(topic === "ziwei-timing" ? {
            timingChain: {
              target: "general",
              years: [...e.years],
              transformationRefs: prefill ? existingFacts([`${candidate}.ziwei.transformations`]) : [],
              cycleRefs: prefill ? existingFacts([`${candidate}.ziwei.cycles`]) : [],
              palaceRefs: anchors.palaceRefs,
              crossLayerReview: "",
              missingLinks: [],
              realityBasis: { status: "not-provided", summary: "", source: null },
              withdrawalConditions: "",
            },
          } : {}),
        };
      })),
    crossSystem: [],
    assertions: [],
  };
}
