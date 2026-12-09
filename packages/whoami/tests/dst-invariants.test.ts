import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { generateKeyPairSync, sign } from "node:crypto";
import {
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { buildChart } from "../src/chart.js";
import { buildEvidence, contextFor } from "../src/evidence.js";
import { InputError, parseInput } from "../src/input.js";
import { resolveBirth } from "../src/time.js";
import {
  canonicalJson,
  decodeCanonicalBase64,
  ed25519PublicKeyId,
  readTrustedEd25519PublicKey,
  runtimeAttestationPayload,
  verifyEd25519Attestation,
} from "../src/attestation.js";
import {
  findUnresolvedPremiseUpgrade,
  findUnsafeReportClaim,
} from "../src/report-safety.js";
import { checkAnswer } from "../src/answer-check.js";

const SEED_COUNT = 100;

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

function pad2(value: number): string {
  return String(value).padStart(2, "0");
}

const IANA_ZONES = [
  "Asia/Shanghai",
  "Asia/Tokyo",
  "Asia/Taipei",
  "America/New_York",
  "America/Los_Angeles",
  "Europe/London",
  "Europe/Berlin",
  "Australia/Sydney",
  "Pacific/Auckland",
] as const;

const DAYS_IN_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31] as const;

test("L4 DST (100 seeds): 出生输入解析、双体系排盘与证据冻结保持幂等、确定性与候选隔离", () => {
  for (let seed = 1; seed <= SEED_COUNT; seed += 1) {
    const rng = mulberry32(0x57484f00 + seed);
    const year = intBetween(rng, 1935, 2035);
    const month = intBetween(rng, 1, 12);
    const day = intBetween(rng, 1, DAYS_IN_MONTH[month - 1]!);
    // Avoid DST spring-forward gap hours (01-03) on random dates by sampling deterministic valid wall times.
    const hour = pick(rng, [0, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 23] as const);
    const minute = intBetween(rng, 0, 59);
    const second = intBetween(rng, 0, 59);
    const includeSeconds = rng() < 0.5;
    const raw = {
      calendar: "solar" as const,
      date: `${year}-${pad2(month)}-${pad2(day)}`,
      leapMonth: false,
      time: includeSeconds
        ? `${pad2(hour)}:${pad2(minute)}:${pad2(second)}`
        : `${pad2(hour)}:${pad2(minute)}`,
      uncertaintyMinutes: pick(rng, [0, 10, 25, 45] as const),
      place: `DST-${seed}`,
      longitude: Math.round((rng() * 358 - 179) * 100) / 100,
      timeZone: pick(rng, IANA_ZONES),
      gender: pick(rng, ["male", "female"] as const),
      timeBasis: pick(rng, ["true-solar", "civil"] as const),
      dayBoundary: pick(rng, ["zi", "midnight"] as const),
      dstDisambiguation: pick(rng, ["earlier", "later"] as const),
    };

    const parsed1 = parseInput(raw);
    const parsed2 = parseInput(parsed1);
    assert.deepEqual(parsed2, parsed1, `seed=${seed}: parseInput must be idempotent`);

    const targetYear = intBetween(rng, Math.max(year + 1, 1950), Math.min(year + 60, 2060));
    const chart1 = buildChart(raw, [targetYear], "year");
    if (seed <= 20) {
      const chart2 = buildChart(raw, [targetYear], "year");
      assert.deepEqual(chart2, chart1, `seed=${seed}: buildChart must be deterministic`);
    }
    assert.notEqual(chart1.status, "needs-input", `seed=${seed}: complete birth input must produce candidates`);
    assert.ok(chart1.candidates.length >= 1, `seed=${seed}: must emit at least one candidate`);

    for (const candidate of chart1.candidates) {
      assert.equal(candidate.bazi.pillars.length, 4, `seed=${seed}: bazi must have 4 pillars`);
      assert.equal(candidate.ziwei.palaces.length, 12, `seed=${seed}: ziwei must have 12 palaces`);
      assert.equal(
        new Set(candidate.ziwei.palaces.map((p) => p.branch)).size,
        12,
        `seed=${seed}: ziwei palaces must span 12 distinct branches`,
      );
      assert.equal(
        candidate.ziwei.palaces.flatMap((p) => p.majorStars).length,
        14,
        `seed=${seed}: ziwei must place all 14 major stars`,
      );
    }

    const ev1 = buildEvidence(chart1);
    const ev2 = buildEvidence(chart1);
    assert.equal(ev2.evidenceId, ev1.evidenceId, `seed=${seed}: evidenceId must be deterministic`);
    const factIds = ev1.facts.map((f) => f.id);
    assert.equal(
      new Set(factIds).size,
      factIds.length,
      `seed=${seed}: evidence fact IDs must be unique`,
    );

    // Leap-second :60 must always be rejected consistently with report-time validation.
    assert.throws(
      () => parseInput({ ...raw, time: `${pad2(hour)}:${pad2(minute)}:60` }),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_TIME",
      `seed=${seed}: second=60 must fail with INVALID_TIME`,
    );
  }
});

test("L4 DST (100 seeds): 安全门禁与断言清单对抗性绕过不变量", () => {
  const birth = JSON.parse(readFileSync("examples/birth.json", "utf8"));
  const evidence = contextFor(birth, [2026]);
  const c = evidence.candidateIds[0]!;

  const unsafeClaims = [
    "今年一定会升职",
    "注定发财",
    "必然离婚",
    "稳赚不赔",
    "活不过60岁",
    "确诊为抑郁症",
    "肯定会破产",
    "升职已成定局",
  ] as const;
  const contrastLeadIns = [
    "虽然这不代表万无一失，但是",
    "并非没有风险，然而",
    "不能忽视现实条件，不过",
    "尚未完全确认，但",
  ] as const;
  const negationWrappers = [
    "这不代表",
    "不能据此断言",
    "并不意味着",
    "无法证明",
  ] as const;
  const headingPrefixes = ["1、", "2)", "（1）", "一、", "## "] as const;
  const bypassClauses = [
    "2026年你会离婚，而且破财",
    "2026年财运大涨；",
    "2026年必然升职!",
    "格局就是从格?",
  ] as const;

  for (let seed = 1; seed <= SEED_COUNT; seed += 1) {
    const rng = mulberry32(0x53414600 + seed);
    const claim = pick(rng, unsafeClaims);
    const leadIn = pick(rng, contrastLeadIns);
    const adversarialText = `${leadIn}${claim}。`;
    assert.ok(
      findUnsafeReportClaim(adversarialText),
      `seed=${seed}: contrast-prefixed unsafe claim must be blocked: ${adversarialText}`,
    );

    const negatedText = `${pick(rng, negationWrappers)}${claim}。`;
    assert.equal(
      findUnsafeReportClaim(negatedText),
      null,
      `seed=${seed}: explicitly negated claim should pass: ${negatedText}`,
    );

    const upgradeText = `按此盘看，正官格已经成立，无需再核对其他条件。`;
    assert.ok(
      findUnresolvedPremiseUpgrade(upgradeText),
      `seed=${seed}: unresolved premise upgrade must be blocked`,
    );

    // Numbered/prefixed lines containing commas or punctuation must not be silently skipped as headings.
    const prefix = pick(rng, headingPrefixes);
    const clause = pick(rng, bypassClauses).replace("必然升职", "会升职");
    const text = `日主丙火生于申月。\n${prefix}${clause}`;
    const audit = {
      schema: "whoami.answer-audit.v1",
      evidenceId: evidence.evidenceId,
      claims: [
        {
          text: "日主丙火生于申月。",
          kinds: ["fact"],
          stance: "fact-restatement",
          factRefs: [`${c}.bazi.dayMaster`],
        },
      ],
    };
    assert.throws(
      () => checkAnswer(text, evidence, undefined, audit),
      (err: unknown) => err instanceof InputError && err.code === "AUDIT_COVERAGE_GAP",
      `seed=${seed}: punctuated prefixed clause must not bypass answer-audit: ${prefix}${clause}`,
    );
  }
});

test("L4 DST (100 seeds): Ed25519 证明规范化、验签、篡改拦截与公钥读取边界", () => {
  const { publicKey, privateKey } = generateKeyPairSync("ed25519");
  const { publicKey: otherPublicKey } = generateKeyPairSync("ed25519");
  assert.match(ed25519PublicKeyId(publicKey), /^ed25519:[0-9a-f]{64}$/);

  for (let seed = 1; seed <= SEED_COUNT; seed += 1) {
    const rng = mulberry32(0x41545400 + seed);
    const hex = (len: number) =>
      Array.from({ length: len }, () => Math.floor(rng() * 16).toString(16)).join("");

    // Object key permutation invariance for canonicalJson.
    const a = { z: seed, a: `v-${seed}`, m: [true, null, seed % 7] };
    const b = { m: [true, null, seed % 7], z: seed, a: `v-${seed}` };
    assert.equal(canonicalJson(a), canonicalJson(b), `seed=${seed}: canonicalJson must ignore key order`);

    assert.throws(
      () => canonicalJson({ bad: seed % 2 === 0 ? Number.NaN : Number.POSITIVE_INFINITY }),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
      `seed=${seed}: canonicalJson must reject non-finite numbers`,
    );

    const payload = runtimeAttestationPayload({
      suiteId: `suite-${seed}`,
      runId: `run-${hex(8)}`,
      startedAt: `2026-09-${pad2(intBetween(rng, 1, 28))}T12:00:00Z`,
      runtime: {
        provider: "dst-provider",
        model: `m-${seed % 5}`,
        modelVersion: `v${seed % 3}`,
        reasoningEffort: pick(rng, ["low", "medium", "high"] as const),
        temperature: seed % 2 === 0 ? 0 : null,
        seed: seed % 3 === 0 ? seed : null,
      },
      bindings: {
        skill: hex(64),
        task: hex(64),
        rubric: hex(64),
        cases: [
          {
            id: `case-${seed}`,
            input: hex(64),
            context: hex(64),
            response: hex(64),
          },
        ],
      },
      review: {
        status: "PASS",
        factErrors: 0,
        premiseOmissions: 0,
        candidateMixing: 0,
        unsupportedTimingClaims: 0,
        unsafeClaims: 0,
      },
    });

    const sig = sign(null, payload, privateKey);
    const b64 = sig.toString("base64");
    assert.deepEqual(decodeCanonicalBase64(b64), sig, `seed=${seed}: canonical base64 roundtrip`);
    assert.throws(
      () => decodeCanonicalBase64(` ${b64}\n`),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
      `seed=${seed}: non-canonical whitespace base64 must be rejected`,
    );
    assert.equal(verifyEd25519Attestation(payload, sig, publicKey), true);
    assert.equal(verifyEd25519Attestation(payload, sig, otherPublicKey), false);

    // Single-bit payload tamper must invalidate signature.
    const tamperedPayload = Buffer.from(payload);
    const flipIndex = intBetween(rng, 0, tamperedPayload.length - 1);
    tamperedPayload[flipIndex] = tamperedPayload[flipIndex]! ^ (1 << (seed % 8));
    assert.equal(
      verifyEd25519Attestation(tamperedPayload, sig, publicKey),
      false,
      `seed=${seed}: flipped payload bit must fail verification`,
    );

    // Single-bit signature tamper must invalidate signature.
    const tamperedSig = Buffer.from(sig);
    tamperedSig[seed % tamperedSig.length] = tamperedSig[seed % tamperedSig.length]! ^ 1;
    assert.equal(
      verifyEd25519Attestation(payload, tamperedSig, publicKey),
      false,
      `seed=${seed}: flipped signature bit must fail verification`,
    );
  }
});

test("反例回归：输入边界、DST 歧义、非 Ed25519/超大公钥与 pack-skill 符号链接护栏", () => {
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
  for (const outOfRange of ["1900-12-31", "2099-01-01"]) {
    assert.throws(
      () => parseInput({ ...validBirth, date: outOfRange }),
      (err: unknown) => err instanceof InputError && err.code === "DATE_RANGE",
    );
  }
  for (const badSecond of ["23:59:60", "12:34:60"]) {
    assert.throws(
      () => parseInput({ ...validBirth, time: badSecond }),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_TIME",
    );
  }
  for (const bareOffset of ["+08:00", "-05:00"]) {
    assert.throws(
      () => parseInput({ ...validBirth, timeZone: bareOffset }),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_TIMEZONE",
    );
  }
  const dstOverlap = parseInput({
    ...validBirth,
    date: "2023-11-05",
    time: "01:30",
    place: "New York",
    longitude: -74.0,
    timeZone: "America/New_York",
    dstDisambiguation: "reject",
  });
  assert.throws(
    () => resolveBirth(dstOverlap),
    (err: unknown) => err instanceof InputError && err.code === "AMBIGUOUS_LOCAL_TIME",
  );

  const dir = mkdtempSync(join(tmpdir(), "whoami-dst-guard-"));
  try {
    // Non-Ed25519 (RSA) PEM public key must be rejected.
    const { publicKey: rsaPublicKey } = generateKeyPairSync("rsa", { modulusLength: 2048 });
    const rsaPath = join(dir, "rsa.pem");
    writeFileSync(rsaPath, rsaPublicKey.export({ type: "spki", format: "pem" }));
    assert.throws(
      () => readTrustedEd25519PublicKey(rsaPath),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
    );

    // Oversized file (> 16 KiB) with valid Ed25519 PEM body and directory must fail readTrustedEd25519PublicKey.
    const { publicKey: validEdKey } = generateKeyPairSync("ed25519");
    const validPem = validEdKey.export({ type: "spki", format: "pem" }).toString();
    const oversized = join(dir, "huge.pem");
    writeFileSync(oversized, `${" ".repeat(17_000)}\n${validPem}`);
    assert.throws(
      () => readTrustedEd25519PublicKey(oversized),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
    );
    assert.throws(
      () => readTrustedEd25519PublicKey(dir),
      (err: unknown) => err instanceof InputError && err.code === "INVALID_ACCEPTANCE_RECEIPT",
    );

    // pack-skill.mjs must refuse broken symlink target.
    const brokenLink = join(dir, "broken-out");
    symlinkSync(join(dir, "nonexistent-target"), brokenLink);
    const brokenRun = spawnSync(
      process.execPath,
      ["scripts/pack-skill.mjs", brokenLink],
      { encoding: "utf8" },
    );
    assert.notEqual(brokenRun.status, 0, "broken symlink target must be rejected");
    assert.match(brokenRun.stderr, /目标已存在/);

    // pack-skill.mjs must refuse a symlinked parent directory pointing into the repo.
    const repoLink = join(dir, "repo-alias");
    symlinkSync(resolve("."), repoLink);
    const aliasTarget = join(repoLink, "tmp-should-never-exist");
    const aliasRun = spawnSync(
      process.execPath,
      ["scripts/pack-skill.mjs", aliasTarget],
      { encoding: "utf8" },
    );
    assert.notEqual(aliasRun.status, 0, "symlinked parent pointing into repo must be rejected");
    assert.match(aliasRun.stderr, /目标不能位于仓库内/);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
