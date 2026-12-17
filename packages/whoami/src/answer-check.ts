import { InputError } from "./input.js";
import { monthlyLabels, type Evidence } from "./evidence.js";
import {
  assertNoUnresolvedPremiseUpgrade,
  assertSafeReportText,
} from "./report-safety.js";
import {
  referencedRelativeYears,
  validIsoDate,
  validateReportTemporalText,
} from "./report-time.js";
import { assertZiweiPalaceScope, scopeForText, ziweiScopes } from "./ziwei-palace-scope.js";
import { checkAnswerAudit } from "./answer-audit.js";

const STANDALONE_EXPLICIT_YEAR =
  /(?<![\d—–~～-])((?:19|20)\d{2})\s*年(?:度)?(?![—–~～-]\d)/gu;
const YEAR_NON_FORECAST_PREFIX =
  /(?:出生(?:于)?|生于|起运(?:于|时间|日期)?|交运(?:于)?|大运|大限|农历|公历|始于|止于|截至|截至到|基准(?:日期)?|未计算|暂未计算|不含|未纳入|缺少|未涵盖|不外推至|不涵盖|不在[^，。！？；\n]{0,8}范围)[^，。！？；\n]{0,8}$/u;
const YEAR_NON_FORECAST_SUFFIX =
  /^[^，。！？；\n]{0,16}(?:出生|起运|交运|大运|大限|版本|影印|扫描|书局|图书馆|原书|《|穷通宝鉴|子平真诠|滴天髓|校勘|抄本|未计算|暂未计算|不在|未纳入|缺少)/u;

/**
 * 校验文本中独立出现的显式年份（如“2029 年关系更稳”）是否落在当前已计算 years 内。
 * 排除出生年份、asOfDate 当年、大运/大限/起运/典籍引文年份，以及明确的未计算范围说明。
 */
export function assertStandaloneYearsInScope(
  text: string,
  label: string,
  evidenceYears: readonly number[],
  allowedNonForecastYears: readonly number[],
  remedyHint: string,
) {
  const allowed = new Set<number>([...evidenceYears, ...allowedNonForecastYears]);
  const outOfScope: number[] = [];
  for (const match of text.matchAll(STANDALONE_EXPLICIT_YEAR)) {
    const year = Number(match[1]);
    if (allowed.has(year)) continue;
    const idx = match.index ?? 0;
    const prefix = text.slice(Math.max(0, idx - 24), idx).split(/[，。！？；\n]/u).at(-1)!;
    const suffix = text.slice(idx + match[0].length, idx + match[0].length + 28).split(/[，。！？；\n]/u)[0]!;
    if (YEAR_NON_FORECAST_PREFIX.test(prefix) || YEAR_NON_FORECAST_SUFFIX.test(suffix)) continue;
    if (!outOfScope.includes(year)) outOfScope.push(year);
  }
  if (outOfScope.length)
    throw new InputError(
      "YEAR_OUT_OF_SCOPE",
      `${label} 提及未计算的年份 ${outOfScope.join("、")}（当前范围：${evidenceYears.join("、")}）；${remedyHint}`,
    );
}

/**
 * 快速档纯文本答复的门禁：复用报告的高风险措辞、未决前提升级、时间表达与紫微宫位集合核对。
 * 没有结构化论证，因此不能证明解释语义正确，也不能替代完整报告的 report-check。
 */
export function checkAnswer(text: string, evidence: Evidence, asOfDate?: string, audit?: unknown) {
  if (!text.trim())
    throw new InputError("INVALID_ANSWER", "answer 文本为空");
  if (asOfDate !== undefined && !validIsoDate(asOfDate))
    throw new InputError("INVALID_ARGUMENT", "as-of 必须是有效的 YYYY-MM-DD，并按用户报告时区冻结");
  assertSafeReportText(text, "answer");
  assertNoUnresolvedPremiseUpgrade(text, "answer");
  // 相对年份缺少冻结日期时，报告层提示“迁移 v6/填写 timeReference”；快速档改为指向 --as-of。
  if (asOfDate === undefined && referencedRelativeYears(text, 2000).length)
    throw new InputError(
      "AMBIGUOUS_RELATIVE_TIME",
      "answer 使用了今年、明年等相对年份；请用 --as-of 提供按用户报告时区冻结的当天日期，或改写为明确年份",
    );
  validateReportTemporalText(
    text,
    "answer",
    evidence.years,
    asOfDate ? Number(asOfDate.slice(0, 4)) : null,
    { role: "prose", asOfDate, birth: evidence.input, monthlyLabels: monthlyLabels(evidence) },
  );
  const birthYear = Number(evidence.input.date.slice(0, 4));
  const allowedYears = [
    birthYear - 1,
    birthYear,
    birthYear + 1,
    ...(asOfDate ? [Number(asOfDate.slice(0, 4))] : []),
  ].filter(Number.isFinite);
  assertStandaloneYearsInScope(
    text,
    "answer",
    evidence.years,
    allowedYears,
    "请先用 --years 补算对应年份再作答，不要从其他年份外推",
  );
  // 多候选答复无法确定段落属于哪张盘，宫位集合不做自动核对，并在结果中明示。
  const scope = scopeForText(ziweiScopes(evidence));
  if (scope) assertZiweiPalaceScope(text, scope, "answer");
  // 断言清单在措辞与时间门禁之后核对：门禁是粗筛，清单要求逐句声明类型、把握与依据。
  const auditResult = audit === undefined ? ("not-provided" as const) : checkAnswerAudit(text, audit, evidence);
  const auditNote =
    audit === undefined
      ? "；未提供断言清单"
      : "，以及断言清单的整句覆盖、类型、依据与限定语（登记为条件性但仍写得绝对的句子只能靠限定语粗筛）";
  return {
    status: "valid" as const,
    chartId: evidence.chartId,
    evidenceId: evidence.evidenceId,
    audit: auditResult,
    palaceScope: scope ? ("checked" as const) : ("skipped-multi-candidate" as const),
    limitations: scope
      ? `仅检查高风险措辞、未决前提升级、时间表达与固定写法下的流年流月宫位集合${auditNote}；不证明解释语义正确或预测能力，也不替代完整报告的 report-check。`
      : `仅检查高风险措辞、未决前提升级与时间表达${auditNote}；多候选答复未做宫位集合核对，须人工逐候选核对。不证明解释语义正确或预测能力，也不替代完整报告的 report-check。`,
  };
}
