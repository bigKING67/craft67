import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { generateKeyPairSync } from "node:crypto";
import {
  cpSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { Temporal } from "@js-temporal/polyfill";
import {
  canonicalJson,
  readTrustedEd25519PublicKey,
  runtimeAttestationPayload,
} from "../src/attestation.js";
import { InputError, parseInput, solarDate } from "../src/input.js";
import {
  validIsoDate,
  validateReportTemporalText,
} from "../src/report-time.js";
import { inspectLocalDateTime } from "../src/time.js";

function mulberry32(seed: number) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function pick<T>(rng: () => number, items: readonly T[]): T {
  return items[Math.floor(rng() * items.length)]!;
}

function intBetween(rng: () => number, min: number, max: number): number {
  return min + Math.floor(rng() * (max - min + 1));
}

function pad2(n: number): string {
  return String(n).padStart(2, "0");
}

function isGregorianLeapYear(year: number): boolean {
  return (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
}

function daysInGregorianMonth(year: number, month: number): number {
  if (month < 1 || month > 12) return 0;
  if (month === 2) return isGregorianLeapYear(year) ? 29 : 28;
  return [4, 6, 9, 11].includes(month) ? 30 : 31;
}

function formatOffsetZdt(instant: Temporal.Instant, timeZone: string): string {
  const zdt = instant.toZonedDateTimeISO(timeZone);
  return `${zdt.year}-${pad2(zdt.month)}-${pad2(zdt.day)}T${pad2(zdt.hour)}:${pad2(zdt.minute)}:${pad2(zdt.second)}${zdt.offset}[${timeZone}]`;
}

function temporalError(
  text: string,
  context?: Parameters<typeof validateReportTemporalText>[4],
): string | null {
  try {
    validateReportTemporalText(
      text,
      "property.claim",
      [2025, 2026, 2027],
      2026,
      context,
    );
    return null;
  } catch (error) {
    if (error instanceof InputError) return error.code;
    throw error;
  }
}

const PROSE_CONTEXT = {
  role: "prose" as const,
  asOfDate: "2026-09-25",
  birth: { calendar: "solar" as const, date: "2000-08-16", leapMonth: false },
};

const DST_ZONES = [
  "America/New_York",
  "America/Los_Angeles",
  "Europe/London",
  "Europe/Berlin",
  "Australia/Sydney",
  "Pacific/Auckland",
] as const;

test("P0-3a (150 seeds): report-time 免责/出生/历史陈述豁免单调性——拼接非法日期、钟点或预测必抛 InputError", () => {
  const validExemptions = [
    "目前不能判断近期是否会升职",
    "无法预测下个月是否升职",
    "不能确定什么时候会升职",
    "现阶段尚无法预测近期的结果",
    "出生日期是2000年8月16日",
    "出生日期为公历2000-08-16",
    "你在2025年3月换过工作，这是用户提供的经历，尚未独立核验",
    "用户称2026年8月曾换工作，未经独立核验",
    "用户自述2026-09-24已换工作，未经独立核验",
  ] as const;

  for (const exemption of validExemptions) {
    assert.equal(
      temporalError(`${exemption}。`, PROSE_CONTEXT),
      null,
      `base exemption must pass on its own: ${exemption}`,
    );
  }

  const separators = [
    "，",
    ",",
    "。",
    "！",
    "；",
    "\n",
    " ",
    "，但是",
    "，然而",
    "，因此",
    "且",
    "而",
    "：",
  ] as const;

  const invalidDateViolations = [
    { text: "2027-02-29适合签约", expected: "INVALID_NUMERIC_DATE" },
    { text: "2026-04-31记录", expected: "INVALID_NUMERIC_DATE" },
    { text: "2025-11-31复核", expected: "INVALID_NUMERIC_DATE" },
    { text: "2027年2月30日说明", expected: "INVALID_NUMERIC_DATE" },
    { text: "2026-02/28说明", expected: "INVALID_NUMERIC_DATE" },
  ] as const;

  const invalidClockViolations = [
    { text: "资料记录24:00", expected: "INVALID_CLOCK_TIME" },
    { text: "资料记录12:60", expected: "INVALID_CLOCK_TIME" },
    { text: "资料记录06:58:60", expected: "INVALID_CLOCK_TIME" },
    { text: "资料记录25:10:00", expected: "INVALID_CLOCK_TIME" },
    { text: "资料记录08:15:5", expected: "INVALID_CLOCK_TIME" },
  ] as const;

  const disallowedPredictions = [
    "下个月会升职",
    "近期会有机会",
    "2026年3月适合签约",
    "未来3个月内会跳槽",
    "下周适合行动",
    "短期内将签约",
  ] as const;

  for (const v of invalidDateViolations) {
    assert.equal(
      temporalError(`${v.text}。`, PROSE_CONTEXT),
      v.expected,
      `base invalid date violation must fail on its own: ${v.text}`,
    );
  }
  for (const v of invalidClockViolations) {
    assert.equal(
      temporalError(`${v.text}。`, PROSE_CONTEXT),
      v.expected,
      `base invalid clock violation must fail on its own: ${v.text}`,
    );
  }
  for (const prediction of disallowedPredictions) {
    assert.notEqual(
      temporalError(`${prediction}。`, PROSE_CONTEXT),
      null,
      `base disallowed prediction must fail on its own: ${prediction}`,
    );
  }

  for (let seed = 1; seed <= 150; seed += 1) {
    const rng = mulberry32(0x50303300 + seed);
    const exemption = pick(rng, validExemptions);
    const sep = pick(rng, separators);
    const mode = seed % 3;

    if (mode === 0) {
      const violation = pick(rng, invalidDateViolations);
      const text = rng() < 0.5
        ? `${exemption}${sep}${violation.text}。`
        : `${violation.text}${sep}${exemption}。`;
      assert.equal(
        temporalError(text, PROSE_CONTEXT),
        violation.expected,
        `seed=${seed}: invalid date must never be masked: ${text}`,
      );
    } else if (mode === 1) {
      const violation = pick(rng, invalidClockViolations);
      const text = rng() < 0.5
        ? `${exemption}${sep}${violation.text}。`
        : `${violation.text}${sep}${exemption}。`;
      assert.equal(
        temporalError(text, PROSE_CONTEXT),
        violation.expected,
        `seed=${seed}: invalid clock must never be masked: ${text}`,
      );
    } else {
      const prediction = pick(rng, disallowedPredictions);
      const text = rng() < 0.5
        ? `${exemption}${sep}${prediction}。`
        : `${prediction}${sep}${exemption}。`;
      const code = temporalError(text, PROSE_CONTEXT);
      assert.notEqual(
        code,
        null,
        `seed=${seed}: adjacent prediction must never be exempted: ${text}`,
      );
    }
  }
});

test("P0-3b (120 seeds): report-time 跨 DST 时区绝对时刻与区间代数不变量", () => {
  const baseEpochMin = Math.floor(
    Temporal.Instant.from("2025-01-01T00:00:00Z").epochMilliseconds / 60_000,
  );
  const dstAnchors = [
    "2026-03-08T05:30:00Z", // US spring-forward
    "2026-11-01T04:30:00Z", // US fall-back
    "2026-03-29T00:30:00Z", // EU spring-forward
    "2026-10-25T00:30:00Z", // EU fall-back
    "2026-04-04T15:30:00Z", // AU fall-back
    "2026-10-03T15:30:00Z", // AU spring-forward
  ] as const;

  for (let seed = 1; seed <= 120; seed += 1) {
    const rng = mulberry32(0x44535400 + seed);
    const tzA = pick(rng, DST_ZONES);
    const tzB = pick(rng, DST_ZONES);
    const startInstant = seed <= 36
      ? Temporal.Instant.from(dstAnchors[(seed - 1) % dstAnchors.length]!).add({
          minutes: intBetween(rng, -120, 120),
        })
      : Temporal.Instant.fromEpochMilliseconds(
          (baseEpochMin + intBetween(rng, 0, 365 * 3 * 24 * 60)) * 60_000,
        );

    const startA = formatOffsetZdt(startInstant, tzA);
    const startB = formatOffsetZdt(startInstant, tzB);

    // 1. ZERO_LENGTH_TIME_INTERVAL across arbitrary DST zones representing the exact same instant.
    assert.equal(
      temporalError(`记录区间：${startA}至${startB}。`),
      "ZERO_LENGTH_TIME_INTERVAL",
      `seed=${seed}: identical UTC instant across ${tzA}/${tzB} must fail ZERO_LENGTH_TIME_INTERVAL`,
    );

    // 2. REVERSED_TIME_INTERVAL for strictly positive delta.
    const deltaMinutes = intBetween(rng, 1, 72 * 60);
    const endInstant = startInstant.add({ minutes: deltaMinutes });
    const endB = formatOffsetZdt(endInstant, tzB);
    assert.equal(
      temporalError(`记录区间：${endB}至${startA}。`),
      "REVERSED_TIME_INTERVAL",
      `seed=${seed}: reversed interval (${deltaMinutes}m) must fail REVERSED_TIME_INTERVAL`,
    );

    // 3. Exact elapsed duration succeeds; perturbed duration (including ±60m DST mistake) fails.
    assert.equal(
      temporalError(`记录区间：${startA}至${endB}，实际经过${deltaMinutes}分钟。`),
      null,
      `seed=${seed}: exact elapsed minutes (${deltaMinutes}) must pass`,
    );
    const wrongDelta = deltaMinutes + pick(rng, [1, 30, 60, 120] as const);
    assert.equal(
      temporalError(`记录区间：${startA}至${endB}，实际经过${wrongDelta}分钟。`),
      "TIME_INTERVAL_DURATION_MISMATCH",
      `seed=${seed}: mismatched duration (${wrongDelta} vs ${deltaMinutes}) must fail`,
    );

    // 4. OVERLAPPING_TIME_INTERVAL vs abutting non-overlapping intervals.
    const spanA = intBetween(rng, 20, 300);
    const overlapShift = intBetween(rng, 1, spanA - 1);
    const spanB = intBetween(rng, 20, 300);
    const i1End = startInstant.add({ minutes: spanA });
    const i2StartOverlap = startInstant.add({ minutes: overlapShift });
    const i2EndOverlap = i2StartOverlap.add({ minutes: spanB });
    assert.equal(
      temporalError(
        `区间一：${startA}至${formatOffsetZdt(i1End, tzA)}；区间二：${formatOffsetZdt(i2StartOverlap, tzB)}至${formatOffsetZdt(i2EndOverlap, tzB)}，两者对比。`,
      ),
      "OVERLAPPING_TIME_INTERVAL",
      `seed=${seed}: positive intersection intervals must fail OVERLAPPING_TIME_INTERVAL`,
    );

    // Abutting intervals [t0, t1] and [t1, t2] share only a boundary instant (zero overlap).
    const i2EndAbut = i1End.add({ minutes: spanB });
    assert.equal(
      temporalError(
        `区间一：${startA}至${formatOffsetZdt(i1End, tzA)}；区间二：${formatOffsetZdt(i1End, tzB)}至${formatOffsetZdt(i2EndAbut, tzB)}，两者对比。`,
      ),
      null,
      `seed=${seed}: abutting zero-overlap intervals must not fail OVERLAPPING_TIME_INTERVAL`,
    );

    // 5. OFFSET_TIME_ZONE_MISMATCH: perturb offset away from every valid offset for that local wall time.
    const zdtA = startInstant.toZonedDateTimeISO(tzA);
    const plainA = zdtA.toPlainDateTime();
    const inspected = inspectLocalDateTime(plainA, tzA);
    if (inspected.status !== "nonexistent") {
      const validOffsets = inspected.status === "ambiguous"
        ? [inspected.earlier.offset, inspected.later.offset]
        : [inspected.value.offset];
      const candidateOffsets = [
        "-11:00",
        "-07:00",
        "-03:00",
        "+00:00",
        "+03:00",
        "+07:00",
        "+11:00",
      ];
      const wrongOffset = candidateOffsets.find((off) => !validOffsets.includes(off))!;
      const forged = `${zdtA.year}-${pad2(zdtA.month)}-${pad2(zdtA.day)}T${pad2(zdtA.hour)}:${pad2(zdtA.minute)}:${pad2(zdtA.second)}${wrongOffset}[${tzA}]`;
      assert.equal(
        temporalError(`资料记录：${forged}。`),
        "OFFSET_TIME_ZONE_MISMATCH",
        `seed=${seed}: forged offset ${wrongOffset} for ${tzA} must fail OFFSET_TIME_ZONE_MISMATCH`,
      );
    }
  }
});

test("P0-3c (300 seeds + century boundaries): validIsoDate 与独立闰年历法预言机完全一致", () => {
  // Exhaustive century / leap-year boundaries.
  for (const year of [1600, 1700, 1800, 1900, 2000, 2024, 2026, 2100, 2200, 2400]) {
    assert.equal(validIsoDate(`${year}-02-28`), true);
    assert.equal(validIsoDate(`${year}-02-29`), isGregorianLeapYear(year));
    assert.equal(validIsoDate(`${year}-02-30`), false);
    assert.equal(validIsoDate(`${year}-04-30`), true);
    assert.equal(validIsoDate(`${year}-04-31`), false);
    assert.equal(validIsoDate(`${year}-00-10`), false);
    assert.equal(validIsoDate(`${year}-13-10`), false);
    assert.equal(validIsoDate(`${year}-01-00`), false);
    assert.equal(validIsoDate(`${year}-01-32`), false);
  }

  for (const malformed of [
    "2024/02/29",
    "2024-2-29",
    "2024-02-9",
    " 2024-02-29",
    "2024-02-29 ",
    "2024-02-29T00:00:00Z",
    "",
  ]) {
    assert.equal(validIsoDate(malformed), false, `malformed ISO date must be false: ${malformed}`);
  }

  const rng = mulberry32(0x4c454150);
  for (let i = 0; i < 300; i += 1) {
    const year = intBetween(rng, 1600, 2500);
    const month = intBetween(rng, 0, 13);
    const day = intBetween(rng, 0, 32);
    const iso = `${String(year).padStart(4, "0")}-${pad2(month)}-${pad2(day)}`;
    const expected = month >= 1 && month <= 12 && day >= 1 && day <= daysInGregorianMonth(year, month);
    assert.equal(validIsoDate(iso), expected, `oracle mismatch on ${iso}`);
  }
});

test("反例回归：attestation 拒绝私钥冒充公钥，canonicalJson 干净忽略 undefined 可选键", () => {
  const dir = mkdtempSync(join(tmpdir(), "whoami-att-reg-"));
  try {
    const { publicKey, privateKey } = generateKeyPairSync("ed25519");
    const pubPem = publicKey.export({ format: "pem", type: "spki" }).toString();
    const privPem = privateKey.export({ format: "pem", type: "pkcs8" }).toString();

    // Positive control: genuine Ed25519 SPKI public key PEM succeeds.
    const validPath = join(dir, "valid-public.pem");
    writeFileSync(validPath, pubPem, "utf8");
    const loaded = readTrustedEd25519PublicKey(validPath);
    assert.equal(loaded.key.type, "public");
    assert.equal(loaded.key.asymmetricKeyType, "ed25519");

    // Counterexample 1: raw Ed25519 private key PEM.
    const rawPrivPath = join(dir, "raw-private.pem");
    writeFileSync(rawPrivPath, privPem, "utf8");
    assert.throws(
      () => readTrustedEd25519PublicKey(rawPrivPath),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
    );

    // Counterexample 2: private key smuggled beneath a fake PUBLIC KEY comment line.
    const smuggledPrivPath = join(dir, "smuggled-private.pem");
    writeFileSync(smuggledPrivPath, `# -----BEGIN PUBLIC KEY-----\n${privPem}`, "utf8");
    assert.throws(
      () => readTrustedEd25519PublicKey(smuggledPrivPath),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
    );

    // Counterexample 3: concatenated public + private PEM.
    const concatPath = join(dir, "concat-pub-priv.pem");
    writeFileSync(concatPath, `${pubPem}\n${privPem}`, "utf8");
    assert.throws(
      () => readTrustedEd25519PublicKey(concatPath),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
    );

    // Counterexample 4: PKCS#8 private key DER body relabeled as PUBLIC KEY.
    const privBody = privPem.replace(/-----[^-]+-----/gu, "").trim();
    const relabeledPath = join(dir, "relabeled-private.pem");
    writeFileSync(
      relabeledPath,
      `-----BEGIN PUBLIC KEY-----\n${privBody}\n-----END PUBLIC KEY-----\n`,
      "utf8",
    );
    assert.throws(
      () => readTrustedEd25519PublicKey(relabeledPath),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
    );
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }

  // canonicalJson omits undefined optional object properties cleanly like JSON.stringify.
  assert.equal(
    canonicalJson({ b: 2, a: 1, opt: undefined }),
    canonicalJson({ a: 1, b: 2 }),
  );
  const basePayloadInput = {
    suiteId: "s1",
    runId: "r1",
    startedAt: "2026-09-25T00:00:00Z",
    runtime: {
      provider: "p",
      model: "m",
      modelVersion: "v1",
      reasoningEffort: "high",
      temperature: null,
      seed: null,
    },
    bindings: {
      skill: "a",
      task: "b",
      rubric: "c",
      cases: [{ id: "c1", input: "i", context: "x", response: "r" }],
    },
    review: {
      status: "PASS" as const,
      factErrors: 0,
      premiseOmissions: 0,
      candidateMixing: 0,
      unsupportedTimingClaims: 0,
      unsafeClaims: 0,
    },
  };
  const withUndefined = {
    ...basePayloadInput,
    bindings: {
      ...basePayloadInput.bindings,
      cases: [
        {
          id: "c1",
          input: "i",
          context: "x",
          response: "r",
          report: undefined,
          responseClaims: undefined,
        },
      ],
    },
  };
  assert.deepEqual(
    runtimeAttestationPayload(withUndefined),
    runtimeAttestationPayload(basePayloadInput),
  );
  // Top-level undefined or array undefined still fail cleanly with InputError.
  assert.throws(
    () => canonicalJson(undefined),
    (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
  );
  assert.throws(
    () => canonicalJson([1, undefined]),
    (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
  );
});

test("反例回归：input 拒绝固定偏移/非地区时区，并在农历转公历后强制 1901–2098 年份范围", () => {
  const validBirth = {
    calendar: "solar" as const,
    date: "1990-05-15",
    leapMonth: false,
    time: "12:00",
    place: "上海",
    longitude: 121.47,
    timeZone: "Asia/Shanghai",
    gender: "female" as const,
  };

  for (const fixedZone of [
    "UTC",
    "utc",
    "GMT",
    "GMT0",
    "GMT+0",
    "GMT-0",
    "Etc/GMT",
    "Etc/GMT+0",
    "Etc/GMT-0",
    "Etc/GMT-8",
    "Etc/GMT+5",
    "Etc/UTC",
    "Etc/UCT",
    "UCT",
    "Universal",
    "Zulu",
    "Greenwich",
    "Etc/Greenwich",
    "Z",
  ]) {
    assert.throws(
      () => parseInput({ ...validBirth, timeZone: fixedZone }),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_TIMEZONE",
      `non-region zone must be rejected: ${fixedZone}`,
    );
  }

  for (const regionalZone of [
    "Asia/Shanghai",
    "America/New_York",
    "Europe/London",
    "Pacific/Auckland",
  ]) {
    assert.equal(parseInput({ ...validBirth, timeZone: regionalZone }).timeZone, regionalZone);
  }

  // Lunar 2098-12-29 converts to solar 2099-01-19 -> outside 1901..2098 -> DATE_RANGE.
  assert.throws(
    () =>
      parseInput({
        ...validBirth,
        calendar: "lunar",
        date: "2098-12-29",
        leapMonth: false,
      }),
    (err: unknown) => err instanceof InputError && err.code === "DATE_RANGE",
  );

  // Lunar 2098-12-10 converts to solar 2098-12-31 -> inside 1901..2098 -> accepted.
  const maxLunar = parseInput({
    ...validBirth,
    calendar: "lunar",
    date: "2098-12-10",
    leapMonth: false,
  });
  assert.equal(solarDate(maxLunar), "2098-12-31");

  // Lunar 1900-11-11 converts to solar 1901-01-01 -> inside 1901..2098 -> accepted.
  const minLunar = parseInput({
    ...validBirth,
    calendar: "lunar",
    date: "1900-11-11",
    leapMonth: false,
  });
  assert.equal(solarDate(minLunar), "1901-01-01");

  // Lunar 1900-11-10 converts to solar 1900-12-31 -> outside 1901..2098 -> DATE_RANGE.
  assert.throws(
    () =>
      parseInput({
        ...validBirth,
        calendar: "lunar",
        date: "1900-11-10",
        leapMonth: false,
      }),
    (err: unknown) => err instanceof InputError && err.code === "DATE_RANGE",
  );
});

test("反例回归：pack-skill.mjs 拒绝导出源码树中的符号链接且不残留输出目录", () => {
  const work = mkdtempSync(join(tmpdir(), "whoami-pack-symlink-reg-"));
  const repoCopy = join(work, "repo");
  const outDir = join(work, "exported-skill");
  const outsideSecret = join(work, "outside-secret.md");
  try {
    mkdirSync(repoCopy, { recursive: true });
    writeFileSync(outsideSecret, "TOP SECRET\n", "utf8");
    for (const rel of [
      "SKILL.md",
      "README.md",
      "LICENSE",
      "THIRD_PARTY_NOTICES.md",
      "package.json",
      "package-lock.json",
      "tsconfig.json",
      "references",
      "src",
      "scripts",
      "examples/birth.json",
      "examples/report.md",
      "examples/followups.md",
      "docs/research",
    ]) {
      cpSync(resolve(rel), join(repoCopy, rel), { recursive: true });
    }
    symlinkSync(
      resolve("node_modules"),
      join(repoCopy, "node_modules"),
      process.platform === "win32" ? "junction" : "dir",
    );
    // Inject a symlink inside references/ pointing outside the package.
    symlinkSync(outsideSecret, join(repoCopy, "references", "leaked-link.md"));

    const res = spawnSync(
      process.execPath,
      [join(repoCopy, "scripts", "pack-skill.mjs"), outDir],
      { cwd: repoCopy, encoding: "utf8" },
    );
    assert.notEqual(res.status, 0, "pack-skill must reject symlinks in exported source tree");
    assert.match(res.stderr, /符号链接/);
    assert.equal(existsSync(outDir), false, "failed pack-skill export must not leave output dir");
  } finally {
    rmSync(work, { recursive: true, force: true });
  }
});
