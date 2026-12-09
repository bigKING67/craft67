import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import {
  copyFileSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { buildChart } from "../../src/chart.js";
import { buildEvidence } from "../../src/evidence.js";
import { InputError } from "../../src/input.js";
import { contextErrorOutcome } from "../../src/outcome.js";

export const COHORT_NAME = "node-24.22.1-tz-2026e";
export const ACCEPTANCE_ROOT = join(process.cwd(), "examples", "acceptance");
export const COHORT_DIGESTS_PATH = join(
  ACCEPTANCE_ROOT,
  COHORT_NAME,
  "canonical-digests.json",
);

export type DigestRecord = {
  sha256: string;
  bytes: number;
};

export type ContextDigestEntry = {
  inputPath: string;
  schema: string;
  years: number[];
  granularity?: "month";
  current: DigestRecord & { chartId?: string; evidenceId?: string };
  legacy: DigestRecord & {
    chartId?: string;
    evidenceId?: string;
    compact?: true;
  };
};

export type ReportDigestEntry = {
  contextPath: string;
  source: string;
  current: DigestRecord;
  legacy: DigestRecord;
};

export type ResponseClaimsDigestEntry = {
  reportPath: string;
  current: DigestRecord;
  legacy: DigestRecord;
};

export type SuiteDigestEntry = {
  legacyManifest: DigestRecord;
  currentManifest: DigestRecord;
  contexts: Record<string, ContextDigestEntry>;
  reports?: Record<string, ReportDigestEntry>;
  responseClaims?: Record<string, ResponseClaimsDigestEntry>;
};

export type CohortDigestsRegistry = {
  schema: "whoami.acceptance-cohort-digests.v1";
  currentRuntime: { node: string; tzdata: string };
  legacyRuntime: { node: string; tzdata: string };
  suites: Record<string, SuiteDigestEntry>;
};

export type MaterializedSuite = {
  dir: string;
  manifestPath: string;
  manifest: Record<string, any>;
  cleanup: () => void;
};

const sha256 = (data: Buffer | string) =>
  createHash("sha256").update(data).digest("hex");

function assertDigest(raw: Buffer, expected: DigestRecord, label: string) {
  assert.equal(raw.byteLength, expected.bytes, `${label} byte length drift`);
  assert.equal(sha256(raw), expected.sha256, `${label} SHA-256 drift`);
}

let cachedRegistry: CohortDigestsRegistry | null = null;

export function loadCohortRegistry(): CohortDigestsRegistry {
  if (!cachedRegistry) {
    cachedRegistry = JSON.parse(
      readFileSync(COHORT_DIGESTS_PATH, "utf8"),
    ) as CohortDigestsRegistry;
    assert.equal(cachedRegistry.schema, "whoami.acceptance-cohort-digests.v1");
  }
  return cachedRegistry;
}

export function computeContextValue(
  input: unknown,
  entry: ContextDigestEntry,
): Record<string, unknown> {
  const granularity = entry.granularity === "month" ? "month" : "year";
  if (entry.schema === "whoami.error.v1") {
    let caught: unknown;
    try {
      buildChart(input, entry.years, granularity);
    } catch (error) {
      caught = error;
    }
    assert.ok(
      caught instanceof InputError,
      `Expected deterministic InputError for ${entry.inputPath}`,
    );
    return contextErrorOutcome(caught, entry.years) as unknown as Record<
      string,
      unknown
    >;
  }
  const chart = buildChart(input, entry.years, granularity);
  if (entry.schema === "whoami.chart.v1") {
    return chart as unknown as Record<string, unknown>;
  }
  return buildEvidence(
    chart,
    entry.schema as Parameters<typeof buildEvidence>[1],
  ) as unknown as Record<string, unknown>;
}

function patchLegacyContext(
  current: Record<string, unknown>,
  entry: ContextDigestEntry,
  legacyRuntime: { node: string; tzdata: string },
): Record<string, unknown> {
  const copy = structuredClone(current);
  if (entry.legacy.chartId !== undefined) copy.chartId = entry.legacy.chartId;
  if (entry.legacy.evidenceId !== undefined)
    copy.evidenceId = entry.legacy.evidenceId;
  if (copy.engines && typeof copy.engines === "object") {
    const engines = copy.engines as Record<string, unknown>;
    engines.node = legacyRuntime.node;
    engines.tzdata = legacyRuntime.tzdata;
  }
  return copy;
}

export function materializeCohortSuite(
  suite: string,
  variant: "current" | "legacy" = "current",
): MaterializedSuite {
  const registry = loadCohortRegistry();
  const suiteEntry = registry.suites[suite];
  assert.ok(suiteEntry, `Unknown acceptance suite: ${suite}`);
  const suiteSrc = join(ACCEPTANCE_ROOT, suite);
  const legacyManifestRaw = readFileSync(join(suiteSrc, "manifest.json"));
  assertDigest(
    legacyManifestRaw,
    suiteEntry.legacyManifest,
    `${suite}/manifest.json (legacy)`,
  );
  const legacyManifest = JSON.parse(legacyManifestRaw.toString("utf8")) as Record<
    string,
    any
  >;

  const dir = mkdtempSync(join(tmpdir(), `whoami-cohort-${variant}-${suite}-`));
  try {
    const copied = new Set<string>();
    const copyStatic = (relPath: string) => {
      if (copied.has(relPath)) return;
      copyFileSync(join(suiteSrc, relPath), join(dir, relPath));
      copied.add(relPath);
    };

    copyStatic(legacyManifest.skill.path);
    copyStatic(legacyManifest.task.path);
    copyStatic(legacyManifest.rubric.path);
    for (const testCase of legacyManifest.cases) {
      copyStatic(testCase.input.path);
      if (testCase.response) copyStatic(testCase.response.path);
    }

    // Materialize deterministic contexts from live engine + pin verification.
    for (const [contextPath, entry] of Object.entries(suiteEntry.contexts)) {
      const input = JSON.parse(readFileSync(join(dir, entry.inputPath), "utf8"));
      const computed = computeContextValue(input, entry);
      if (variant === "current") {
        if (entry.current.chartId !== undefined)
          assert.equal(
            computed.chartId,
            entry.current.chartId,
            `${suite}/${contextPath} chartId drift`,
          );
        if (entry.current.evidenceId !== undefined)
          assert.equal(
            computed.evidenceId,
            entry.current.evidenceId,
            `${suite}/${contextPath} evidenceId drift`,
          );
        const raw = Buffer.from(`${JSON.stringify(computed, null, 2)}\n`, "utf8");
        assertDigest(raw, entry.current, `${suite}/${contextPath} (current)`);
        writeFileSync(join(dir, contextPath), raw);
      } else {
        const patched = patchLegacyContext(
          computed,
          entry,
          registry.legacyRuntime,
        );
        const serialized = entry.legacy.compact
          ? `${JSON.stringify(patched)}\n`
          : `${JSON.stringify(patched, null, 2)}\n`;
        const raw = Buffer.from(serialized, "utf8");
        assertDigest(raw, entry.legacy, `${suite}/${contextPath} (legacy)`);
        writeFileSync(join(dir, contextPath), raw);
      }
    }

    // Materialize deduplicated reports with exact hash pinning.
    for (const [reportPath, entry] of Object.entries(suiteEntry.reports ?? {})) {
      const legacyReportRaw = readFileSync(join(ACCEPTANCE_ROOT, entry.source));
      assertDigest(
        legacyReportRaw,
        entry.legacy,
        `${suite}/${reportPath} (legacy source ${entry.source})`,
      );
      if (variant === "legacy") {
        writeFileSync(join(dir, reportPath), legacyReportRaw);
      } else {
        const ctxEntry = suiteEntry.contexts[entry.contextPath];
        assert.ok(ctxEntry, `${suite}: missing context ${entry.contextPath}`);
        const report = JSON.parse(legacyReportRaw.toString("utf8")) as Record<
          string,
          unknown
        >;
        report.chartId = ctxEntry.current.chartId;
        report.evidenceId = ctxEntry.current.evidenceId;
        const raw = Buffer.from(`${JSON.stringify(report, null, 2)}\n`, "utf8");
        assertDigest(raw, entry.current, `${suite}/${reportPath} (current)`);
        writeFileSync(join(dir, reportPath), raw);
      }
    }

    // Materialize response-claims sidecars with exact hash pinning.
    for (const [claimsPath, entry] of Object.entries(
      suiteEntry.responseClaims ?? {},
    )) {
      const legacyClaimsRaw = readFileSync(join(suiteSrc, claimsPath));
      assertDigest(
        legacyClaimsRaw,
        entry.legacy,
        `${suite}/${claimsPath} (legacy)`,
      );
      if (variant === "legacy") {
        writeFileSync(join(dir, claimsPath), legacyClaimsRaw);
      } else {
        const reportEntry = suiteEntry.reports?.[entry.reportPath];
        assert.ok(reportEntry, `${suite}: missing report ${entry.reportPath}`);
        const claims = JSON.parse(legacyClaimsRaw.toString("utf8")) as Record<
          string,
          unknown
        >;
        claims.reportSha256 = reportEntry.current.sha256;
        const raw = Buffer.from(`${JSON.stringify(claims, null, 2)}\n`, "utf8");
        assertDigest(raw, entry.current, `${suite}/${claimsPath} (current)`);
        writeFileSync(join(dir, claimsPath), raw);
      }
    }

    // Materialize manifest.json with exact hash pinning.
    let manifest: Record<string, any>;
    const manifestPath = join(dir, "manifest.json");
    if (variant === "legacy") {
      writeFileSync(manifestPath, legacyManifestRaw);
      manifest = legacyManifest;
    } else {
      manifest = structuredClone(legacyManifest);
      for (const testCase of manifest.cases) {
        const ctxEntry = suiteEntry.contexts[testCase.context.path];
        assert.ok(ctxEntry);
        testCase.context = {
          path: testCase.context.path,
          sha256: ctxEntry.current.sha256,
          bytes: ctxEntry.current.bytes,
        };
        if (testCase.report) {
          const repEntry = suiteEntry.reports?.[testCase.report.path];
          assert.ok(repEntry);
          testCase.report = {
            path: testCase.report.path,
            sha256: repEntry.current.sha256,
            bytes: repEntry.current.bytes,
          };
        }
        if (testCase.responseClaims) {
          const clmEntry =
            suiteEntry.responseClaims?.[testCase.responseClaims.path];
          assert.ok(clmEntry);
          testCase.responseClaims = {
            path: testCase.responseClaims.path,
            sha256: clmEntry.current.sha256,
            bytes: clmEntry.current.bytes,
          };
        }
      }
      const raw = Buffer.from(`${JSON.stringify(manifest, null, 2)}\n`, "utf8");
      assertDigest(
        raw,
        suiteEntry.currentManifest,
        `${suite}/manifest.json (current)`,
      );
      writeFileSync(manifestPath, raw);
    }

    return {
      dir,
      manifestPath,
      manifest,
      cleanup: () => rmSync(dir, { recursive: true, force: true }),
    };
  } catch (error) {
    rmSync(dir, { recursive: true, force: true });
    throw error;
  }
}

export function withCohortSuite<T>(
  suite: string,
  variant: "current" | "legacy",
  fn: (materialized: MaterializedSuite) => T,
): T {
  const materialized = materializeCohortSuite(suite, variant);
  try {
    return fn(materialized);
  } finally {
    materialized.cleanup();
  }
}
