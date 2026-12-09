import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { buildChart } from "../src/chart.js";
import { buildEvidence } from "../src/evidence.js";
import { InputError } from "../src/input.js";
import { contextErrorOutcome } from "../src/outcome.js";

const EXPECTED_RUNTIME = { node: "24.22.1", tzdata: "2026e" } as const;
const packageRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const acceptanceRoot = join(packageRoot, "examples", "acceptance");
const cohortName = "node-24.22.1-tz-2026e";
const digestsPath = join(acceptanceRoot, cohortName, "canonical-digests.json");

type DigestRecord = { sha256: string; bytes: number };
type ContextEntry = {
  inputPath: string;
  schema: string;
  years: number[];
  granularity?: "month";
  current: DigestRecord & { chartId?: string; evidenceId?: string };
  legacy: DigestRecord & { chartId?: string; evidenceId?: string; compact?: true };
};
type ReportEntry = {
  contextPath: string;
  source: string;
  current: DigestRecord;
  legacy: DigestRecord;
};
type ResponseClaimsEntry = {
  reportPath: string;
  current: DigestRecord;
  legacy: DigestRecord;
};
type SuiteEntry = {
  legacyManifest: DigestRecord;
  currentManifest: DigestRecord;
  contexts: Record<string, ContextEntry>;
  reports?: Record<string, ReportEntry>;
  responseClaims?: Record<string, ResponseClaimsEntry>;
};
type Registry = {
  schema: "whoami.acceptance-cohort-digests.v1";
  currentRuntime: { node: string; tzdata: string };
  legacyRuntime: { node: string; tzdata: string };
  suites: Record<string, SuiteEntry>;
};

const digestOf = (raw: Buffer): DigestRecord => ({
  sha256: createHash("sha256").update(raw).digest("hex"),
  bytes: raw.byteLength,
});
const readJson = <T>(path: string) =>
  JSON.parse(readFileSync(path, "utf8")) as T;

const actualRuntime = { node: process.versions.node, tzdata: process.versions.tz };
if (
  actualRuntime.node !== EXPECTED_RUNTIME.node ||
  actualRuntime.tzdata !== EXPECTED_RUNTIME.tzdata
)
  throw new Error(
    `This cohort requires Node ${EXPECTED_RUNTIME.node} with tzdata ${EXPECTED_RUNTIME.tzdata}; received Node ${actualRuntime.node} with tzdata ${actualRuntime.tzdata ?? "unknown"}.`,
  );
if (!process.argv.includes("--write"))
  throw new Error("Refusing to rewrite acceptance evidence without --write.");

const registry = readJson<Registry>(digestsPath);
let manifests = 0;
let contexts = 0;
let reports = 0;
let responseClaims = 0;

for (const suite of Object.keys(registry.suites).sort()) {
  const entry = registry.suites[suite]!;
  const suiteDir = join(acceptanceRoot, suite);
  const legacyManifestRaw = readFileSync(join(suiteDir, "manifest.json"));
  const legacyManifestDigest = digestOf(legacyManifestRaw);
  if (
    legacyManifestDigest.sha256 !== entry.legacyManifest.sha256 ||
    legacyManifestDigest.bytes !== entry.legacyManifest.bytes
  )
    throw new Error(`${suite}: immutable legacy manifest changed.`);
  const legacyManifest = JSON.parse(legacyManifestRaw.toString("utf8")) as Record<
    string,
    any
  >;
  if (legacyManifest.runtime.receipt !== null)
    throw new Error(
      `${suite}: receipt must remain null; this tool does not create attestations.`,
    );

  for (const [contextPath, ctxEntry] of Object.entries(entry.contexts)) {
    const input = readJson<Record<string, unknown>>(
      join(suiteDir, ctxEntry.inputPath),
    );
    const granularity = ctxEntry.granularity === "month" ? "month" : "year";
    let currentContext: Record<string, unknown>;
    if (ctxEntry.schema === "whoami.error.v1") {
      let caught: unknown;
      try {
        buildChart(input, ctxEntry.years, granularity);
      } catch (error) {
        caught = error;
      }
      if (!(caught instanceof InputError))
        throw new Error(`${suite}/${contextPath}: error context unexpectedly became computable.`);
      currentContext = contextErrorOutcome(caught, ctxEntry.years) as unknown as Record<
        string,
        unknown
      >;
    } else {
      const chart = buildChart(input, ctxEntry.years, granularity);
      currentContext =
        ctxEntry.schema === "whoami.chart.v1"
          ? (chart as unknown as Record<string, unknown>)
          : (buildEvidence(
              chart,
              ctxEntry.schema as Parameters<typeof buildEvidence>[1],
            ) as unknown as Record<string, unknown>);
    }

    // Verify facts outside runtime binding match the frozen legacy digest byte-for-byte.
    const legacyCheck = structuredClone(currentContext);
    if (ctxEntry.legacy.chartId !== undefined)
      legacyCheck.chartId = ctxEntry.legacy.chartId;
    if (ctxEntry.legacy.evidenceId !== undefined)
      legacyCheck.evidenceId = ctxEntry.legacy.evidenceId;
    if (legacyCheck.engines && typeof legacyCheck.engines === "object") {
      const engines = legacyCheck.engines as Record<string, unknown>;
      engines.node = registry.legacyRuntime.node;
      engines.tzdata = registry.legacyRuntime.tzdata;
    }
    const legacySerialized = ctxEntry.legacy.compact
      ? `${JSON.stringify(legacyCheck)}\n`
      : `${JSON.stringify(legacyCheck, null, 2)}\n`;
    const legacyActual = digestOf(Buffer.from(legacySerialized, "utf8"));
    if (
      legacyActual.sha256 !== ctxEntry.legacy.sha256 ||
      legacyActual.bytes !== ctxEntry.legacy.bytes
    )
      throw new Error(`${suite}/${contextPath}: facts differ outside chartId/evidenceId.`);

    const currentRaw = Buffer.from(`${JSON.stringify(currentContext, null, 2)}\n`, "utf8");
    const nextCurrent: ContextEntry["current"] = digestOf(currentRaw);
    if (typeof currentContext.chartId === "string")
      nextCurrent.chartId = currentContext.chartId;
    if (typeof currentContext.evidenceId === "string")
      nextCurrent.evidenceId = currentContext.evidenceId;
    ctxEntry.current = nextCurrent;
    contexts += 1;
  }

  for (const [reportPath, repEntry] of Object.entries(entry.reports ?? {})) {
    const legacyRaw = readFileSync(join(acceptanceRoot, repEntry.source));
    const legacyActual = digestOf(legacyRaw);
    if (
      legacyActual.sha256 !== repEntry.legacy.sha256 ||
      legacyActual.bytes !== repEntry.legacy.bytes
    )
      throw new Error(`${suite}/${reportPath}: immutable legacy report changed.`);
    const ctxEntry = entry.contexts[repEntry.contextPath]!;
    const report = JSON.parse(legacyRaw.toString("utf8")) as Record<string, unknown>;
    report.chartId = ctxEntry.current.chartId;
    report.evidenceId = ctxEntry.current.evidenceId;
    repEntry.current = digestOf(Buffer.from(`${JSON.stringify(report, null, 2)}\n`, "utf8"));
    reports += 1;
  }

  for (const [claimsPath, clmEntry] of Object.entries(entry.responseClaims ?? {})) {
    const legacyRaw = readFileSync(join(suiteDir, claimsPath));
    const legacyActual = digestOf(legacyRaw);
    if (
      legacyActual.sha256 !== clmEntry.legacy.sha256 ||
      legacyActual.bytes !== clmEntry.legacy.bytes
    )
      throw new Error(`${suite}/${claimsPath}: immutable legacy responseClaims changed.`);
    const repEntry = entry.reports![clmEntry.reportPath]!;
    const claims = JSON.parse(legacyRaw.toString("utf8")) as Record<string, unknown>;
    claims.reportSha256 = repEntry.current.sha256;
    clmEntry.current = digestOf(Buffer.from(`${JSON.stringify(claims, null, 2)}\n`, "utf8"));
    responseClaims += 1;
  }

  const currentManifest = structuredClone(legacyManifest);
  for (const testCase of currentManifest.cases) {
    const ctxEntry = entry.contexts[testCase.context.path]!;
    testCase.context = {
      path: testCase.context.path,
      sha256: ctxEntry.current.sha256,
      bytes: ctxEntry.current.bytes,
    };
    if (testCase.report) {
      const repEntry = entry.reports![testCase.report.path]!;
      testCase.report = {
        path: testCase.report.path,
        sha256: repEntry.current.sha256,
        bytes: repEntry.current.bytes,
      };
    }
    if (testCase.responseClaims) {
      const clmEntry = entry.responseClaims![testCase.responseClaims.path]!;
      testCase.responseClaims = {
        path: testCase.responseClaims.path,
        sha256: clmEntry.current.sha256,
        bytes: clmEntry.current.bytes,
      };
    }
  }
  entry.currentManifest = digestOf(
    Buffer.from(`${JSON.stringify(currentManifest, null, 2)}\n`, "utf8"),
  );
  manifests += 1;
}

registry.currentRuntime = {
  node: actualRuntime.node,
  tzdata: actualRuntime.tzdata ?? "unknown",
};
writeFileSync(digestsPath, `${JSON.stringify(registry, null, 2)}\n`);
console.log(
  JSON.stringify({
    cohort: cohortName,
    runtime: actualRuntime,
    manifests,
    contexts,
    reports,
    responseClaims,
  }),
);
