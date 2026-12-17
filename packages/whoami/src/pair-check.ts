import { InputError } from "./input.js";
import type { PairResult } from "./pair.js";
import {
  assertNoUnresolvedPremiseUpgrade,
  assertSafeReportText,
} from "./report-safety.js";
import { assertStandaloneYearsInScope } from "./answer-check.js";
import {
  referencedRelativeYears,
  validIsoDate,
  validateReportTemporalText,
} from "./report-time.js";

/**
 * 双人合盘对照答复文本的确定性安全与时间门禁。
 * 复用 report-safety（含合盘打分/百分比/宿命断语拦截）、未决前提升级拦截与年度时间粒度校验。
 * 不替代宿主对八字/紫微跨盘事实的逐项核对，也不证明传统合盘语义或现实关系结果。
 */
export function checkPairAnswer(
  text: string,
  pairResult: PairResult,
  asOfDate?: string,
) {
  if (pairResult.status !== "paired")
    throw new InputError(
      "PAIR_NOT_READY",
      `双人对照状态为 ${pairResult.status}，须先补齐时辰或显式选定候选后再校验答复`,
    );
  if (!text.trim())
    throw new InputError("INVALID_ANSWER", "pair-answer 文本为空");
  if (asOfDate !== undefined && !validIsoDate(asOfDate))
    throw new InputError(
      "INVALID_ARGUMENT",
      "as-of 必须是有效的 YYYY-MM-DD，并按用户报告时区冻结",
    );

  assertSafeReportText(text, "pair-answer");
  assertNoUnresolvedPremiseUpgrade(text, "pair-answer");

  if (asOfDate === undefined && referencedRelativeYears(text, 2000).length)
    throw new InputError(
      "AMBIGUOUS_RELATIVE_TIME",
      "pair-answer 使用了今年、明年等相对年份；请用 --as-of 提供按用户报告时区冻结的当天日期，或改写为明确年份",
    );

  try {
    validateReportTemporalText(
      text,
      "pair-answer",
      pairResult.years,
      asOfDate ? Number(asOfDate.slice(0, 4)) : null,
      { role: "prose", asOfDate },
    );
  } catch (err) {
    if (err instanceof InputError && err.code === "TIME_RANGE_OUT_OF_SCOPE") {
      throw new InputError(
        "TIME_RANGE_OUT_OF_SCOPE",
        err.message.replace(
          "须按同一 input 补算完整年份后再生成报告",
          "须用 --years 补齐完整年份后重新运行 pair 再解读",
        ),
      );
    }
    throw err;
  }

  const birthYearA = Number(pairResult.a.date.slice(0, 4));
  const birthYearB = Number(pairResult.b.date.slice(0, 4));
  const allowedYears = [
    birthYearA - 1,
    birthYearA,
    birthYearA + 1,
    birthYearB - 1,
    birthYearB,
    birthYearB + 1,
    ...(asOfDate ? [Number(asOfDate.slice(0, 4))] : []),
  ].filter(Number.isFinite);
  assertStandaloneYearsInScope(
    text,
    "pair-answer",
    pairResult.years,
    allowedYears,
    "请先用 --years 补齐对应年份重新运行 pair，不要从其他年份外推",
  );

  return {
    status: "valid" as const,
    pairSchema: pairResult.schema,
    aEvidenceId: pairResult.evidenceBinding.aEvidenceId,
    bEvidenceId: pairResult.evidenceBinding.bEvidenceId,
    years: pairResult.years,
    ziweiSchool: pairResult.ziweiSchool.id,
    limitations:
      "仅检查合盘打分/百分比/宿命断语、高风险现实断言、未决前提升级与年份/粒度边界；不证明跨盘解释语义正确或现实关系走势。",
  };
}
