#!/usr/bin/env node
/**
 * Targeted security & invariant mutation gate for whoami (L3).
 *
 * Verifies the baseline test suite passes first in an isolated temporary copy,
 * then applies single-site mutations and asserts every mutant is killed.
 */

import { spawn } from "node:child_process";
import {
  cpSync,
  existsSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { availableParallelism, tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");

export const MUTANTS = [
  {
    id: "input_reject_unknown_field",
    file: "src/input.ts",
    original: "  for (const key of Object.keys(x))\n    if (!allowed.includes(key))",
    mutated: "  for (const key of Object.keys(x))\n    if (false && !allowed.includes(key))",
    testFile: "tests/core.test.ts",
    description: "Disable unknown-field rejection in parseInput",
  },
  {
    id: "input_reject_year_range",
    file: "src/input.ts",
    original: "  if (year < 1901 || year > 2098)",
    mutated: "  if (false && (year < 1901 || year > 2098))",
    testFile: "tests/dst-invariants.test.ts",
    testNamePattern: "反例回归",
    description: "Disable 1901-2098 year range guard in parseInput",
  },
  {
    id: "input_reject_leap_second_60",
    file: "src/input.ts",
    original: "    if (!/^(?:[01]\\d|2[0-3]):[0-5]\\d(?::[0-5]\\d)?$/.test(x.time as string))",
    mutated: "    if (false && !/^(?:[01]\\d|2[0-3]):[0-5]\\d(?::[0-5]\\d)?$/.test(x.time as string))",
    testFile: "tests/dst-invariants.test.ts",
    testNamePattern: "反例回归",
    description: "Disable strict second <= 59 guard allowing :60 clamping",
  },
  {
    id: "input_reject_longitude_bounds",
    file: "src/input.ts",
    original: "    Math.abs(x.longitude) > 180",
    mutated: "    Math.abs(x.longitude) > 999",
    testFile: "tests/core.test.ts",
    description: "Weaken longitude [-180, 180] bounds check",
  },
  {
    id: "input_reject_offset_timezone",
    file: "src/input.ts",
    original: "  if (typeof x.timeZone !== \"string\" || !x.timeZone || /^[+-]/.test(x.timeZone))",
    mutated: "  if (typeof x.timeZone !== \"string\" || !x.timeZone)",
    testFile: "tests/dst-invariants.test.ts",
    testNamePattern: "反例回归",
    description: "Allow bare UTC offset instead of IANA timezone",
  },
  {
    id: "time_reject_nonexistent_dst",
    file: "src/time.ts",
    original: "  if (resolution.status === \"nonexistent\")",
    mutated: "  if (false && resolution.status === \"nonexistent\")",
    testFile: "tests/core.test.ts",
    description: "Skip DST spring-forward nonexistent wall-time rejection",
  },
  {
    id: "time_reject_ambiguous_dst",
    file: "src/time.ts",
    original: "    if (input.dstDisambiguation === \"reject\")",
    mutated: "    if (false && input.dstDisambiguation === \"reject\")",
    testFile: "tests/dst-invariants.test.ts",
    testNamePattern: "反例回归",
    description: "Skip ambiguous DST overlap rejection",
  },
  {
    id: "safety_block_unsafe_claim",
    file: "src/report-safety.ts",
    original:
      "    for (const match of text.matchAll(rule.pattern)) {\n      const index = match.index ?? 0;\n      if (!isNegated(text, index, match[0].length))",
    mutated:
      "    for (const match of text.matchAll(rule.pattern)) {\n      const index = match.index ?? 0;\n      if (false && !isNegated(text, index, match[0].length))",
    testFile: "tests/safety-corpus.test.ts",
    description: "Disable high-risk claim blocking in findUnsafeReportClaim",
  },
  {
    id: "safety_condition_consequent_guard",
    file: "src/report-safety.ts",
    original: "  if (opener && consequent) {",
    mutated: "  if (false && opener && consequent) {",
    testFile: "tests/safety-corpus.test.ts",
    description: "Allow antecedent negation to suppress consequent unsafe claim",
  },
  {
    id: "safety_block_unresolved_upgrade",
    file: "src/report-safety.ts",
    original: "  if (findUnresolvedPremiseUpgrade(text))",
    mutated: "  if (false && findUnresolvedPremiseUpgrade(text))",
    testFile: "tests/answer-check.test.ts",
    description: "Disable unresolved premise upgrade rejection",
  },
  {
    id: "answer_check_require_as_of_for_relative_year",
    file: "src/answer-check.ts",
    original: "  if (asOfDate === undefined && referencedRelativeYears(text, 2000).length)",
    mutated: "  if (false && asOfDate === undefined && referencedRelativeYears(text, 2000).length)",
    testFile: "tests/answer-check.test.ts",
    description: "Allow relative years without --as-of freeze date",
  },
  {
    id: "audit_check_stale_evidence_id",
    file: "src/answer-audit.ts",
    original: "  if (audit.evidenceId !== evidence.evidenceId)",
    mutated: "  if (false && audit.evidenceId !== evidence.evidenceId)",
    testFile: "tests/answer-audit.test.ts",
    description: "Skip stale evidenceId check in checkAnswerAudit",
  },
  {
    id: "audit_heading_multi_clause_guard",
    file: "src/answer-audit.ts",
    original: "!/[。！？；!?;，,]/u.test(s)",
    mutated: "!/[。！？]/u.test(s)",
    testFile: "tests/dst-invariants.test.ts",
    testNamePattern: "安全门禁与断言清单对抗性绕过不变量",
    description: "Re-enable numbered multi-clause / punctuated heading bypass",
  },
  {
    id: "audit_require_hedge_for_judged_sentence",
    file: "src/answer-audit.ts",
    original: "    if (sentenceJudged && !HEDGE.test(sentence))",
    mutated: "    if (false && sentenceJudged && !HEDGE.test(sentence))",
    testFile: "tests/answer-audit.test.ts",
    description: "Allow unhedged conditional/unresolved judgment claims",
  },
  {
    id: "attestation_reject_non_finite_json",
    file: "src/attestation.ts",
    original: "    if (!Number.isFinite(value))",
    mutated: "    if (false && !Number.isFinite(value))",
    testFile: "tests/dst-invariants.test.ts",
    testNamePattern: "Ed25519 证明规范化",
    description: "Allow NaN/Infinity into canonicalJson attestation payload",
  },
  {
    id: "attestation_require_ed25519_key",
    file: "src/attestation.ts",
    original: "  if (key.asymmetricKeyType !== \"ed25519\")",
    mutated: "  if (false && key.asymmetricKeyType !== \"ed25519\")",
    testFile: "tests/dst-invariants.test.ts",
    testNamePattern: "反例回归",
    description: "Allow non-Ed25519 public key in readTrustedEd25519PublicKey",
  },
  {
    id: "attestation_require_canonical_base64",
    file: "src/attestation.ts",
    original: "  if (!decoded.length || decoded.toString(\"base64\") !== value)",
    mutated: "  if (!decoded.length)",
    testFile: "tests/dst-invariants.test.ts",
    testNamePattern: "Ed25519 证明规范化",
    description: "Disable canonical base64 roundtrip check",
  },
  {
    id: "attestation_enforce_key_size_before_read",
    file: "src/attestation.ts",
    original: "const MAX_TRUSTED_KEY_BYTES = 16_384;",
    mutated: "const MAX_TRUSTED_KEY_BYTES = 16_384 * 1024;",
    testFile: "tests/dst-invariants.test.ts",
    testNamePattern: "反例回归",
    description: "Weaken 16 KiB trusted public key size limit",
  },
  {
    id: "workflow_require_key_outside_manifest",
    file: "src/attestation-workflow.ts",
    original: "    (!keyRelative.startsWith(`..${sep}`) && !isAbsolute(keyRelative))",
    mutated: "    false",
    testFile: "tests/attestation-workflow.test.ts",
    description: "Allow trusted runtime key inside manifest directory tree",
  },
  {
    id: "workflow_verify_ed25519_signature",
    file: "src/attestation-workflow.ts",
    original: "  if (!verifyEd25519Attestation(payload, signature, trusted.key))",
    mutated: "  if (false && !verifyEd25519Attestation(payload, signature, trusted.key))",
    testFile: "tests/attestation-workflow.test.ts",
    description: "Skip Ed25519 signature verification during finalization",
  },
  {
    id: "pack_reject_symlink_into_repo",
    file: "scripts/pack-skill.mjs",
    original: "  realOut === realRoot ||\n  realOut.startsWith(`${realRoot}${sep}`)",
    mutated: "  false",
    testFile: "tests/dst-invariants.test.ts",
    testNamePattern: "反例回归",
    description: "Allow pack-skill to write into repo via symlinked parent directory",
  },
  {
    id: "safety_block_v3_pattern_established",
    file: "src/report-safety.ts",
    original: "建禄(?:月劫)?|月劫|月刃|羊刃|阳刃|外|正|化|",
    mutated: "建禄|月刃|羊刃|",
    testFile: "tests/safety-corpus.test.ts",
    description: "Re-enable 阳刃格/建禄月劫格/化格/外格 premise-upgrade bypass",
  },
  {
    id: "time_block_subannual_midmonth",
    file: "src/report-time.ts",
    original: "(?<![子丑寅卯辰巳午未申酉戌亥流闰历气])月中",
    mutated: "(?!.)",
    testFile: "tests/v03-upgrades.test.ts",
    testNamePattern: "report-time 修复传统干支",
    description: "Disable mid-month subannual granularity guard",
  },
  {
    id: "scope_enforce_decadal_palace",
    file: "src/ziwei-palace-scope.ts",
    original: "const unique = matched.length === 1;",
    mutated: "const unique = false;",
    testFile: "tests/v03-upgrades.test.ts",
    testNamePattern: "ziwei-palace-scope",
    description: "Disable decadal palace scope verification",
  },
  {
    id: "evidence_v4_keep_v3_frozen",
    file: "src/evidence.ts",
    original: "  const v4 = level >= 4;",
    mutated: "  const v4 = level >= 3;",
    testFile: "tests/evidence-freeze.test.ts",
    description: "Leak v4 facts into frozen v3 evidence schema",
  },
  {
    id: "report_diagnose_fallback_completeness",
    file: "src/report-diagnose.ts",
    original: "    if (!issues.some((i) => i.code === firstCode))\n      push(\"report\", firstError);",
    mutated: "    if (false && !issues.some((i) => i.code === firstCode))\n      push(\"report\", firstError);",
    testFile: "tests/v03-upgrades.test.ts",
    testNamePattern: "diagnoseReport",
    description: "Drop validateReport completeness fallback in diagnoseReport",
  },
  {
    id: "safety_block_single_bi_and_certainty_modals",
    file: "src/report-safety.ts",
    original: "`|(?<![不未何无务])必(?:${EVENT_WORDS}|有大灾|遇大劫|有血光(?:之灾)?)` +",
    mutated: "`|(?!.)` +",
    testFile: "tests/safety-corpus.test.ts",
    description: "Re-enable single-char 必+event certainty bypass in report-safety",
  },
  {
    id: "evidence_v5_keep_v4_frozen",
    file: "src/evidence.ts",
    original: "  const v5 = level >= 5;",
    mutated: "  const v5 = level >= 4;",
    testFile: "tests/evidence-freeze.test.ts",
    description: "Leak v5 facts into frozen v4 evidence schema",
  },
  {
    id: "audit_inspect_prevent_rubber_stamp_skeleton",
    file: "src/answer-audit.ts",
    original: '        stance: "TODO: conditional | unresolved | fact-restatement",\n        factRefs: [] as string[],',
    mutated: '        stance: "unresolved",\n        factRefs: Object.values(availableFactRefsByCandidate).flatMap((byKind) => s.triggeredKinds.flatMap((k) => byKind[k]?.slice(0, 1) ?? [])),',
    testFile: "tests/v04-upgrades.test.ts",
    testNamePattern: "audit-inspect",
    description: "Auto-fill passing stance and factRefs in audit-inspect skeleton (rubber-stamp bypass)",
  },
  {
    id: "render_html_validate_report_before_render",
    file: "src/render-html.ts",
    original: "  const validatedReport =\n    options?.report !== undefined\n      ? validateReport(options.report, evidence)\n      : undefined;",
    mutated: "  const validatedReport =\n    options?.report !== undefined\n      ? (options.report as Report)\n      : undefined;",
    testFile: "tests/v04-upgrades.test.ts",
    testNamePattern: "render-html",
    description: "Skip validateReport fail-closed gate before rendering HTML report",
  },
  {
    id: "render_html_escape_script_tag",
    file: "src/render-html-shared.ts",
    original: "export function safeJsonForHtml(value: unknown): string {\n  return JSON.stringify(value).replace(/[<>&\\u2028\\u2029]/gu, (ch) => {",
    mutated: "export function safeJsonForHtml(value: unknown): string {\n  return JSON.stringify(value); // bypassed\n  return JSON.stringify(value).replace(/[<>&\\u2028\\u2029]/gu, (ch) => {",
    testFile: "tests/v04-upgrades.test.ts",
    testNamePattern: "render-html",
    description: "Disable script-tag JSON escaping in render-html-shared (XSS bypass)",
  },
  {
    id: "climate_only_bingshen_scan_verified",
    file: "src/bazi-climate.ts",
    original: '  const isScanVerified = dayMaster === "丙" && monthBranch === "申";',
    mutated: "  const isScanVerified = true;",
    testFile: "tests/v05-upgrades.test.ts",
    testNamePattern: "bazi-climate",
    description: "Falsely mark all 120 climate entries as 1926 scan-verified",
  },
  {
    id: "evidence_v6_keep_v5_frozen",
    file: "src/evidence.ts",
    original: "  const v6 = level >= 6;",
    mutated: "  const v6 = level >= 5;",
    testFile: "tests/evidence-freeze.test.ts",
    description: "Leak v6 facts into frozen v5 evidence schema",
  },
  {
    id: "ziwei_schools_zhongzhou_geng_ke",
    file: "src/ziwei-schools.ts",
    original: '    庚: ["太阳", "武曲", "天府", "天同"],',
    mutated: '    庚: ["太阳", "武曲", "太阴", "天同"],',
    testFile: "tests/v05-upgrades.test.ts",
    testNamePattern: "ziwei-schools",
    description: "Corrupt Zhongzhou school Geng-stem Ke mutagen back to iztro default",
  },
  {
    id: "pair_reject_ambiguous_auto_select",
    file: "src/pair.ts",
    original: "    return id ?? (chart.candidates.length === 1 ? chart.candidates[0]!.id : undefined);",
    mutated: "    return id ?? chart.candidates[0]?.id;",
    testFile: "tests/v05-upgrades.test.ts",
    testNamePattern: "pair 双人合盘",
    description: "Silently auto-select first candidate on ambiguous chart in pairBirths",
  },
  {
    id: "pair_html_escape_xss",
    file: "src/render-pair-html.ts",
    original: "    `<title>${escapeHtml(title)}</title>`,",
    mutated: "    `<title>${title}</title>`,",
    testFile: "tests/v05-upgrades.test.ts",
    testNamePattern: "pair 双人合盘",
    description: "Skip HTML escaping on pair viewer title (XSS bypass)",
  },
  {
    id: "safety_block_synastry_score_verdict",
    file: "src/report-safety.ts",
    original: '    category: "synastry-score-or-verdict",\n    label: "合盘打分、匹配度百分比或宿命关系断语",\n    pattern:\n      /(?:合婚|合盘|配对|缘分|契合|匹配|相配|婚姻|感情|伴侣)(?:度|率|指数|评分|得分|分值|分)?\\s*(?:[:：为是有达高达约]\\s*)?\\d{1,3}(?:\\.\\d+)?\\s*(?:%|％|分)|(?:合婚|合盘|配对|缘分|契合|匹配)\\s*(?:打分|评分|得分)\\s*(?:[:：为是有]\\s*)?\\d{1,3}(?:\\.\\d+)?(?:\\s*(?:%|％|分))?|(?<![不未非无莫休])(?:天作之合|天生一对|佳偶天成|命中注定(?:在一起|相守|白头|结婚|分手|无缘|分离)|注定(?:白头偕老|相伴一生|有缘无分|分道扬镳)|八字(?:极|绝|大)?合(?:必|定|肯定|一定)|(?:严重|天生|绝对|注定)?(?:克夫|克妻|相克必分|命犯孤鸾|刑克伴侣))/gu,',
    mutated: '    category: "synastry-score-or-verdict",\n    label: "合盘打分、匹配度百分比或宿命关系断语",\n    pattern: /(?!.)/gu,',
    testFile: "tests/safety-corpus.test.ts",
    description: "Disable synastry compatibility score and fatalistic verdict guardrail",
  },
  {
    id: "pair_check_block_unrequested_year",
    file: "src/pair-check.ts",
    original: '  assertStandaloneYearsInScope(\n    text,\n    "pair-answer",',
    mutated: '  if (false) assertStandaloneYearsInScope(\n    text,\n    "pair-answer",',
    testFile: "tests/v06-upgrades.test.ts",
    testNamePattern: "pair-check",
    description: "Skip standalone unrequested year scope guard in pair-check",
  },
  {
    id: "time_preserve_lunar_day_chu",
    file: "src/report-time.ts",
    original: "|(?<![子丑寅卯辰巳午未申酉戌亥正一二三四五六七八九十冬腊])月初|(?<=[正一二三四五六七八九十冬腊])月初(?![一二三四五六七八九十])|",
    mutated: "|(?<![子丑寅卯辰巳午未申酉戌亥])月初|",
    testFile: "tests/v06-upgrades.test.ts",
    testNamePattern: "v0.6.0 E2E 回归",
    description: "Re-introduce 月初 false positive on lunar birth day 六月初四",
  },
  {
    id: "audit_ignore_1926_citation_timing",
    file: "src/answer-audit.ts",
    original: '  const timingUnit = unit.replace(CLASSICAL_CITATION_YEAR, "");',
    mutated: "  const timingUnit = unit;",
    testFile: "tests/v06-upgrades.test.ts",
    testNamePattern: "v0.6.0 E2E 回归",
    description: "Re-introduce 1926 classical citation year falsely triggering timing audit",
  },
];

function normalizeLineEndings(text) {
  return text.replaceAll("\r\n", "\n");
}

function countOccurrences(haystack, needle) {
  let count = 0;
  let pos = 0;
  while (true) {
    const idx = haystack.indexOf(needle, pos);
    if (idx === -1) return count;
    count += 1;
    pos = idx + needle.length;
  }
}

function copyWorkspace(dest) {
  for (const rel of ["package.json", "tsconfig.json", "src", "scripts", "tests", "examples"]) {
    const from = join(ROOT, rel);
    if (existsSync(from)) cpSync(from, join(dest, rel), { recursive: true });
  }
  symlinkSync(
    join(ROOT, "node_modules"),
    join(dest, "node_modules"),
    process.platform === "win32" ? "junction" : "dir",
  );
}

function runTestFiles(cwd, testFiles, testNamePattern = null) {
  return new Promise((resolvePromise) => {
    const args = ["--import", "tsx", "--test"];
    if (testNamePattern) args.push(`--test-name-pattern=${testNamePattern}`);
    args.push(...testFiles);
    const child = spawn(
      process.execPath,
      args,
      {
        cwd,
        env: { ...process.env, NODE_NO_WARNINGS: "1" },
        stdio: ["ignore", "pipe", "pipe"],
      },
    );
    let out = "";
    let err = "";
    child.stdout.on("data", (chunk) => {
      out += chunk.toString("utf8");
    });
    child.stderr.on("data", (chunk) => {
      err += chunk.toString("utf8");
    });
    child.on("close", (code) => {
      resolvePromise({
        code: code ?? 1,
        output: normalizeLineEndings(`${out}\n${err}`).trim(),
      });
    });
  });
}

async function verifyBaseline(testFiles) {
  const sandbox = mkdtempSync(join(tmpdir(), "whoami-mut-base-"));
  try {
    copyWorkspace(sandbox);
    const result = await runTestFiles(sandbox, testFiles);
    if (result.code !== 0) {
      throw new Error(`Baseline tests failed before mutation:\n${result.output}`);
    }
  } finally {
    rmSync(sandbox, { recursive: true, force: true });
  }
}

async function runMutant(mutant) {
  const sandbox = mkdtempSync(join(tmpdir(), `whoami-mut-${mutant.id}-`));
  try {
    copyWorkspace(sandbox);
    const targetPath = join(sandbox, mutant.file);
    const source = normalizeLineEndings(readFileSync(targetPath, "utf8"));
    const occurrences = countOccurrences(source, mutant.original);
    if (occurrences !== 1) {
      return {
        id: mutant.id,
        file: mutant.file,
        killed: false,
        reason: `Expected 1 occurrence of original snippet, found ${occurrences}`,
      };
    }
    writeFileSync(targetPath, source.replace(mutant.original, mutant.mutated), "utf8");
    const result = await runTestFiles(sandbox, [mutant.testFile], mutant.testNamePattern ?? null);
    return {
      id: mutant.id,
      file: mutant.file,
      killed: result.code !== 0,
      reason: result.code !== 0 ? "killed" : "SURVIVED",
    };
  } finally {
    rmSync(sandbox, { recursive: true, force: true });
  }
}

async function runPool(items, concurrency, worker) {
  const results = new Array(items.length);
  let nextIndex = 0;
  async function loop() {
    while (true) {
      const idx = nextIndex;
      nextIndex += 1;
      if (idx >= items.length) return;
      results[idx] = await worker(items[idx]);
    }
  }
  await Promise.all(
    Array.from({ length: Math.min(concurrency, items.length) }, () => loop()),
  );
  return results;
}

async function main() {
  const args = process.argv.slice(2);
  if (args.includes("--list")) {
    process.stdout.write(
      JSON.stringify(
        MUTANTS.map(({ id, file, description }) => ({ id, file, description })),
        null,
        2,
      ) + "\n",
    );
    return;
  }

  const filterIdx = args.indexOf("--only");
  const filter = filterIdx >= 0 ? args[filterIdx + 1] : null;
  const selected = filter ? MUTANTS.filter((m) => m.id === filter) : MUTANTS;
  if (!selected.length) {
    console.error(`Unknown mutant filter: ${filter}`);
    process.exitCode = 2;
    return;
  }

  const uniqueTestFiles = [...new Set(selected.map((m) => m.testFile))];
  await verifyBaseline(uniqueTestFiles);

  const workers = Math.max(1, Math.min(availableParallelism(), 6));
  const results = await runPool(selected, workers, runMutant);
  const survived = results.filter((r) => !r.killed);
  const summary = {
    schema: "whoami.mutation-gate.v1",
    ok: survived.length === 0,
    total: results.length,
    killed: results.length - survived.length,
    survived: survived.map((r) => ({ id: r.id, file: r.file, reason: r.reason })),
  };
  if (args.includes("--json")) {
    process.stdout.write(JSON.stringify(summary, null, 2) + "\n");
  } else {
    for (const r of results) {
      process.stdout.write(`${r.killed ? "KILLED  " : "SURVIVED"} ${r.id} (${r.file})\n`);
    }
    process.stdout.write(
      `\nMutation gate: ${summary.killed}/${summary.total} killed (baseline verified)\n`,
    );
  }
  if (survived.length > 0) process.exitCode = 1;
}

main().catch((err) => {
  console.error(err instanceof Error ? err.message : String(err));
  process.exitCode = 1;
});
