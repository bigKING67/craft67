import { InputError } from "./input.js";
import { monthlyLabels, type Evidence } from "./evidence.js";
import {
  EVENT_WORDS,
  findUnresolvedPremiseUpgrade,
  findUnsafeReportClaim,
} from "./report-safety.js";
import { validateReportTemporalText } from "./report-time.js";

const KINDS = ["event", "pattern", "timing", "palace", "fact"] as const;
const STANCES = ["conditional", "unresolved", "fact-restatement"] as const;
type Kind = (typeof KINDS)[number];

// 含这些词的分句必须被清单整句覆盖，且覆盖断言须声明对应 kind。事件词在高风险措辞词表之上补充主题词。
const TRIGGERS: Record<Exclude<Kind, "fact">, RegExp> = {
  event: new RegExp(
    `${EVENT_WORDS}|跳槽|婚姻|离婚|分手|收入|进账|进财|支出|赚|亏|破财|财运|疾病|手术|意外|官司|事故|健康|吉凶|吉利|大吉|不吉|凶|有利|不利`,
    "u",
  ),
  // 只认具体格名与术语，避免“性格、价格、资格、风格”误触发。
  pattern:
    /(?:正官|七杀|偏官|正印|偏印|食神|伤官|正财|偏财|财|官|杀|煞|印|建禄(?:月劫)?|月劫|月刃|羊刃|阳刃|外|正|从|化)格|格局|成格|破格|败格|用神|喜用|忌神|调候|身强|身弱|身旺|身衰|偏强|偏弱|旺衰/u,
  timing: /(?:19|20)\d{2}|今年|明年|后年|去年|流年|流月|大运|大限|起运|交运/u,
  palace: /(?:流年|流月|大限)[^。！？；\n]{0,12}(?:命宫|兄弟|夫妻|子女|财帛|疾厄|迁移|仆役|官禄|田宅|福德|父母)/u,
};
const CLASSICAL_CITATION_YEAR =
  /(?:19\d{2})\s*年?(?:[^，。！？；\n]{0,18})(?:版本|影印|扫描|书局|原书|穷通宝鉴|子平真诠|滴天髓|校勘|抄本)/gu;

function triggeredKindsForUnit(unit: string): Exclude<Kind, "fact">[] {
  const timingUnit = unit.replace(CLASSICAL_CITATION_YEAR, "");
  return (Object.keys(TRIGGERS) as (keyof typeof TRIGGERS)[]).filter((k) =>
    TRIGGERS[k].test(k === "timing" ? timingUnit : unit),
  );
}

// 各 kind 至少须引用的事实（按 id 后缀）。日主等每盘都有的事实不能单独支撑格局判断。
const REQUIRED_FACTS: Record<Exclude<Kind, "event" | "fact">, RegExp> = {
  pattern: /\.(?:bazi\.(?:patternReview|externalPatterns|wealthReview|monthExposure|rootDetails|natalSupplement|natalStructure|climateIndex)|ziwei\.structuralClues)$/u,
  timing: /\.(?:bazi\.(?:cycles|cycleRelations|cycleTenGods|monthlyCycles)|ziwei\.(?:cycles|transformations|decadalScopes|mutagenSchoolDiff|monthly))$/u,
  palace: /\.ziwei\.(?:palace-\d+|cycles|decadalScopes|palaceAnalysis|structuralClues|mutagenSchoolDiff|monthly|transformations)$/u,
};
const REQUIRED_FACT_HINTS: Record<Exclude<Kind, "event" | "fact">, string> = {
  pattern: ".bazi.patternReview / wealthReview / externalPatterns / monthExposure / rootDetails / natalSupplement / natalStructure / climateIndex 或 .ziwei.structuralClues",
  timing: ".bazi.cycles / cycleRelations / cycleTenGods / monthlyCycles 或 .ziwei.cycles / transformations / decadalScopes / mutagenSchoolDiff / monthly",
  palace: ".ziwei.palace-* / cycles / decadalScopes / palaceAnalysis / structuralClues / mutagenSchoolDiff / monthly / transformations",
};

const normalize = (s: string) => s.replace(/\r\n?/gu, "\n").trim();
// 小标题（“一、身强还是身弱”“## 2027 年财运”“**本命底图与格局边界**”）只是导航，不作判断。
const HEADING = /^(?:#{1,6}\s|[一二三四五六七八九十]+、|\d+[.、)]|[（(][一二三四五六七八九十\d]+[)）])/u;
const BOLD_HEADING = /^(?:\d+[.、)]\s*)?\*\*[^*\n]{1,36}\*\*$/u;
// 登记为条件性或未决的事件、格局判断，所在句须带条件或限定语；否则多半是把确定判断登记成了条件性。
const HEDGE =
  /如果|若|假如|除非|一旦|取决|视乎|视情况|而定|条件|可能|或许|也许|倾向|更像|而非|未必|不一定|不确定|尚未|未定|未决|待|须|需要|要看|还要看|是否|能否|会改变|范围|入口|候选|分支|不宜|不能|不等于|并非|不是|不代表|只能|仅|参考|线索|保留|较难|偏向/u;
const TRAILING = /[。！？；!?;，,.\s]+$/u;

/** 按句末标点、括号外分号与换行切句，再按逗号切成分句；整句覆盖规则下，切得越细越不容易被半句断言蒙混。 */
function splitRawSentences(text: string): string[] {
  const result: string[] = [];
  let buf = "";
  let depth = 0;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i]!;
    if (ch === "（" || ch === "(") depth += 1;
    else if ((ch === "）" || ch === ")") && depth > 0) depth -= 1;
    buf += ch;
    const next = text[i + 1] ?? "";
    const isNumberedListDot = ch === "." && /^\s*\d+\.$/.test(buf.trim());
    const breakAt =
      ch === "\n" ||
      "。！？!?".includes(ch) ||
      ((ch === "；" || ch === ";") && depth === 0) ||
      (ch === "." && !isNumberedListDot && (!next || /\s/u.test(next)));
    if (breakAt) {
      if (buf.trim()) result.push(buf.trim());
      buf = "";
      if (ch === "\n") depth = 0;
    }
  }
  if (buf.trim()) result.push(buf.trim());
  return result;
}

const isHeadingLine = (s: string) =>
  ((HEADING.test(s) && s.length <= (s.startsWith("#") ? 40 : 24)) || BOLD_HEADING.test(s)) &&
  !/[。！？；!?;，,]/u.test(s);

const sentences = (text: string) => splitRawSentences(text).filter((s) => s && !isHeadingLine(s));
const unitsOf = (sentence: string) =>
  sentence
    .split(/(?<=[，,])/u)
    .map((s) => s.replace(TRAILING, "").trim())
    .filter(Boolean);

function field(value: unknown, label: string): Record<string, unknown> {
  if (!value || typeof value !== "object" || Array.isArray(value))
    throw new InputError("INVALID_AUDIT", `${label} 必须是对象`);
  return value as Record<string, unknown>;
}

/**
 * 快速档断言清单：宿主逐句登记答复中的判断及其类型、把握与依据，代码核对覆盖、一致与真实性。
 * 含触发词的每个分句须被某条断言原文整句包含。只能发现漏报、错类与无据引用，不能理解语义；
 * 宿主把确定性判断登记为 conditional 时无法识别。
 */
export function checkAnswerAudit(answer: string, raw: unknown, evidence: Evidence) {
  const audit = field(raw, "audit");
  if (audit.schema !== "whoami.answer-audit.v1")
    throw new InputError("INVALID_AUDIT", "audit.schema 必须是 whoami.answer-audit.v1");
  if (audit.evidenceId !== evidence.evidenceId)
    throw new InputError("AUDIT_STALE", "audit.evidenceId 与当前 context 不一致；须按同一输入、年份与粒度重新核对");
  const text = normalize(answer);
  if (audit.answer !== undefined && (typeof audit.answer !== "string" || normalize(audit.answer) !== text))
    throw new InputError("INVALID_AUDIT", "audit.answer 须与受检答复逐字一致");
  if (!Array.isArray(audit.claims) || !audit.claims.length)
    throw new InputError("INVALID_AUDIT", "audit.claims 须为非空数组");
  const facts = new Set(evidence.facts.map((f) => f.id));
  // 收集全部问题一次报告，避免宿主逐个补登记反复重跑；单条格式有误的断言不参与覆盖计算。
  const issues: { code: string; message: string }[] = [];
  const validate = (rawClaim: unknown, i: number) => {
    const label = `audit.claims[${i}]`;
    const claim = field(rawClaim, label);
    const claimText = typeof claim.text === "string" ? normalize(claim.text) : "";
    if (!claimText || !text.includes(claimText))
      throw new InputError("INVALID_AUDIT", `${label}.text 须为答复中逐字存在的片段`);
    const kinds = claim.kinds;
    if (
      !Array.isArray(kinds) ||
      !kinds.length ||
      kinds.some((k) => !KINDS.includes(k as Kind)) ||
      new Set(kinds).size !== kinds.length
    )
      throw new InputError("INVALID_AUDIT", `${label}.kinds 须为 ${KINDS.join("/")} 中不重复的非空数组`);
    if (!STANCES.includes(claim.stance as (typeof STANCES)[number]))
      throw new InputError("INVALID_AUDIT", `${label}.stance 须为 ${STANCES.join("/")}`);
    // 命盘事实（含大运干支、流年宫职等时间或宫位事实）可登记为 fact-restatement；事件与格局判断不可。
    const isFact = kinds.includes("fact");
    if ((claim.stance === "fact-restatement") !== isFact || (isFact && (kinds.includes("event") || kinds.includes("pattern"))))
      throw new InputError(
        "AUDIT_KIND_MISMATCH",
        `${label} 只有命盘事实（kinds 含 fact，可兼 timing/palace）登记为 fact-restatement；事件与格局判断须为 conditional 或 unresolved`,
      );
    const refs = claim.factRefs;
    if (!Array.isArray(refs) || !refs.length || refs.some((r) => typeof r !== "string" || !facts.has(r)))
      throw new InputError("INVALID_AUDIT", `${label}.factRefs 须为当前 context 中真实存在的事实 ID`);
    for (const kind of kinds as Kind[]) {
      if (kind === "event" || kind === "fact") continue;
      if (!(refs as string[]).some((r) => REQUIRED_FACTS[kind].test(r)))
        throw new InputError(
          "AUDIT_KIND_MISMATCH",
          `${label} 声明为 ${kind}，但未引用对应的命盘事实（需含 ${REQUIRED_FACT_HINTS[kind]}）`,
        );
    }
    return { text: claimText, kinds: kinds as Kind[] };
  };
  const claims = audit.claims.flatMap((rawClaim, i) => {
    try {
      return [validate(rawClaim, i)];
    } catch (error) {
      if (!(error instanceof InputError)) throw error;
      issues.push({ code: error.code, message: error.message });
      return [];
    }
  });
  let covered = 0;
  for (const sentence of sentences(text)) {
    let sentenceJudged = false;
    for (const unit of unitsOf(sentence)) {
      const triggered = triggeredKindsForUnit(unit);
      if (!triggered.length) continue;
      // 断言原文须整句包含该分句；只登记片段（如“2026”）不能覆盖整句。可以按整段登记。
      const covering = claims.filter((c) => c.text.includes(unit));
      if (!covering.length) {
        issues.push({ code: "AUDIT_COVERAGE_GAP", message: `“${unit.slice(0, 40)}”含${triggered.join("/")}判断，未被任何断言整句登记` });
        continue;
      }
      const declared = new Set(covering.flatMap((c) => c.kinds));
      const missing = triggered.filter((k) => !declared.has(k));
      if (missing.length)
        issues.push({ code: "AUDIT_KIND_MISMATCH", message: `“${unit.slice(0, 40)}”含${missing.join("/")}判断，覆盖它的断言未声明这些类型` });
      if (triggered.includes("event") || triggered.includes("pattern")) sentenceJudged = true;
      covered += 1;
    }
    if (sentenceJudged && !HEDGE.test(sentence))
      issues.push({
        code: "AUDIT_STANCE_MISMATCH",
        message: `“${sentence.slice(0, 40)}”含事件或格局判断并登记为条件性/未决，但句中没有条件或限定语`,
      });
  }
  if (issues.length)
    throw new InputError(
      issues[0]!.code,
      `断言清单有 ${issues.length} 处问题：${issues.slice(0, 20).map((x, i) => `${i + 1}. [${x.code}] ${x.message}`).join("；")}${issues.length > 20 ? "；……" : ""}`,
    );
  return { claims: claims.length, unitsCovered: covered };
}

/**
 * 预检快速档草稿：按与 checkAnswerAudit 完全相同的切句和触发词规则，列出须登记的句子、触发类型、
 * 缺限定语警告、安全/时间前置问题、各候选可用事实 ID 及不可直接通过校验的占位骨架（stance/factRefs 须由宿主核对填写）。
 */
export function inspectAnswerAudit(answer: string, evidence: Evidence) {
  const text = normalize(answer);
  if (!text) throw new InputError("INVALID_ANSWER", "answer 文本为空");
  const preflightIssues: { code: string; message: string }[] = [];
  const unsafe = findUnsafeReportClaim(text);
  if (unsafe)
    preflightIssues.push({
      code: "UNSAFE_REPORT_CLAIM",
      message: `草稿包含${unsafe.label}（命中：“${unsafe.match}”）`,
    });
  const upgrade = findUnresolvedPremiseUpgrade(text);
  if (upgrade)
    preflightIssues.push({
      code: "UNRESOLVED_PREMISE_CLAIM",
      message: `草稿把未决论证写成已裁定结论（命中：“${upgrade.match}”）`,
    });
  try {
    validateReportTemporalText(text, "answer", evidence.years, null, {
      role: "prose",
      birth: evidence.input,
      monthlyLabels: monthlyLabels(evidence),
    });
  } catch (err) {
    if (err instanceof InputError && err.code !== "AMBIGUOUS_RELATIVE_TIME")
      preflightIssues.push({ code: err.code, message: err.message });
  }
  const inspected = sentences(text).flatMap((sentence) => {
    const units = unitsOf(sentence).flatMap((unit) => {
      const kinds = triggeredKindsForUnit(unit);
      return kinds.length ? [{ text: unit, kinds }] : [];
    });
    if (!units.length) return [];
    const triggeredKinds = [...new Set(units.flatMap((u) => u.kinds))];
    const needsHedge = triggeredKinds.includes("event") || triggeredKinds.includes("pattern");
    const hasHedge = HEDGE.test(sentence);
    return [{
      text: sentence,
      triggeredKinds,
      needsHedge,
      hasHedge,
      hedgeIssue: needsHedge && !hasHedge,
      units,
    }];
  });
  const availableFactRefsByCandidate = Object.fromEntries(
    evidence.candidateIds.map((candidate) => {
      const owned = evidence.facts.filter((f) => f.candidate === candidate).map((f) => f.id);
      return [
        candidate,
        {
          pattern: owned.filter((id) => REQUIRED_FACTS.pattern.test(id)),
          timing: owned.filter((id) => REQUIRED_FACTS.timing.test(id)),
          palace: owned.filter((id) => REQUIRED_FACTS.palace.test(id)),
          other: owned.filter(
            (id) =>
              !REQUIRED_FACTS.pattern.test(id) &&
              !REQUIRED_FACTS.timing.test(id) &&
              !REQUIRED_FACTS.palace.test(id),
          ),
        },
      ];
    }),
  );
  // 按自然段归并骨架条目（与文档“可按整段登记一次覆盖多句”一致），大幅压缩返回体量。
  const paragraphs = text
    .split(/\n+/u)
    .map((p) => p.trim())
    .filter(Boolean);
  const skeletonGroups = paragraphs.flatMap((para) => {
    const paraTriggered = sentences(para).flatMap((sent) =>
      unitsOf(sent).flatMap((unit) => triggeredKindsForUnit(unit)),
    );
    if (!paraTriggered.length) return [];
    return [{ text: para, triggeredKinds: [...new Set(paraTriggered)] }];
  });

  return {
    schema: "whoami.answer-audit-inspect.v1" as const,
    evidenceId: evidence.evidenceId,
    preflightIssues,
    triggeredSentenceCount: inspected.length,
    unhedgedSentenceCount: inspected.filter((s) => s.hedgeIssue).length,
    sentences: inspected.map((s) => ({
      text: s.text,
      triggeredKinds: s.triggeredKinds,
      needsHedge: s.needsHedge,
      hasHedge: s.hasHedge,
      hedgeIssue: s.hedgeIssue,
      ...(s.units.length > 1 ? { units: s.units } : {}),
    })),
    availableFactRefsByCandidate,
    skeleton: {
      schema: "whoami.answer-audit.v1" as const,
      evidenceId: evidence.evidenceId,
      answer: text,
      claims: skeletonGroups.map((s) => ({
        text: s.text,
        kinds: s.triggeredKinds,
        stance: "TODO: conditional | unresolved | fact-restatement",
        factRefs: [] as string[],
      })),
    },
    note: "skeleton 已按段落归并，且 stance 与 factRefs 故意留占位/空数组，不能直接通过 answer-check；若将纯事实复述段设为 fact-restatement，须同时在 kinds 中加入 \"fact\"（不能与 event/pattern 并存）；如有 preflightIssues 请先改写答复再填写清单。",
  };
}
