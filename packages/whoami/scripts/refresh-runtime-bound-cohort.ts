import { createHash } from "node:crypto";
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join, resolve } from "node:path";
import { isDeepStrictEqual } from "node:util";
import { buildChart } from "../src/chart.js";
import { buildEvidence } from "../src/evidence.js";
import { contextErrorOutcome } from "../src/outcome.js";

const EXPECTED_RUNTIME = { node: "24.22.1", tzdata: "2026e" } as const;
const packageRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const acceptanceRoot = join(packageRoot, "examples", "acceptance");
const cohortName = "node-24.22.1-tz-2026e";
const cohortRoot = join(acceptanceRoot, cohortName);

type Artifact = { path: string; sha256: string; bytes: number };
type Case = {
  id: string;
  input: Artifact;
  context: Artifact;
  response?: Artifact;
  report?: Artifact;
  responseClaims?: Artifact;
};
type Manifest = {
  schema: string;
  suiteId: string;
  runtime: { receipt: null };
  skill: Artifact;
  task: Artifact;
  rubric: Artifact;
  cases: Case[];
};

const digest = (raw: Buffer) =>
  createHash("sha256").update(raw).digest("hex");
const readJson = <T>(path: string) =>
  JSON.parse(readFileSync(path, "utf8")) as T;
const writeJson = (path: string, value: unknown) =>
  writeFileSync(path, `${JSON.stringify(value, null, 2)}\n`);
const artifact = (baseDir: string, path: string): Artifact => {
  const raw = readFileSync(join(baseDir, path));
  return { path, sha256: digest(raw), bytes: raw.length };
};
const sameFactsOutsideRuntimeBinding = (legacy: Record<string, unknown>, current: Record<string, unknown>) => {
  const withoutBinding = (value: Record<string, unknown>) => {
    const copy = structuredClone(value);
    delete copy.chartId;
    delete copy.evidenceId;
    if (copy.engines && typeof copy.engines === "object") {
      const engines = copy.engines as Record<string, unknown>;
      delete engines.node;
      delete engines.tzdata;
    }
    return copy;
  };
  return isDeepStrictEqual(withoutBinding(legacy), withoutBinding(current));
};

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

let manifests = 0;
let contextReferences = 0;
const contextPaths = new Set<string>();
let reports = 0;
let responseClaims = 0;
for (const suite of readdirSync(cohortRoot).sort()) {
  if (!suite.startsWith("semantic-forward-")) continue;
  const targetDir = join(cohortRoot, suite);
  const legacyDir = join(acceptanceRoot, suite);
  const manifestPath = join(targetDir, "manifest.json");
  const manifest = readJson<Manifest>(manifestPath);
  if (manifest.runtime.receipt !== null)
    throw new Error(`${suite}: receipt must remain null; this tool does not create attestations.`);

  for (const testCase of manifest.cases) {
    const input = readJson<Record<string, unknown>>(join(targetDir, testCase.input.path));
    const legacyContext = readJson<Record<string, unknown>>(
      join(legacyDir, testCase.context.path),
    );
    const recordedContext = readJson<Record<string, unknown>>(
      join(targetDir, testCase.context.path),
    );
    const years = recordedContext.years;
    const schema = recordedContext.schema;
    const granularity = recordedContext.granularity;
    if (!Array.isArray(years) || typeof schema !== "string")
      throw new Error(`${suite}/${testCase.id}: context is missing years or schema.`);
    const actualGranularity = granularity === "month" ? "month" : "year";
    let currentContext: Record<string, unknown>;
    if (schema === "whoami.error.v1") {
      try {
        buildChart(input, years as number[], actualGranularity);
      } catch (error) {
        currentContext = contextErrorOutcome(error, years as number[]) as unknown as Record<string, unknown>;
      }
      if (!currentContext!)
        throw new Error(`${suite}/${testCase.id}: error context unexpectedly became computable.`);
    } else {
      const chart = buildChart(input, years as number[], actualGranularity);
      currentContext = schema === "whoami.chart.v1"
        ? chart as unknown as Record<string, unknown>
        : buildEvidence(chart, schema as Parameters<typeof buildEvidence>[1]) as unknown as Record<string, unknown>;
    }
    if (!sameFactsOutsideRuntimeBinding(legacyContext, currentContext))
      throw new Error(`${suite}/${testCase.id}: facts differ outside chartId/evidenceId.`);
    writeJson(join(targetDir, testCase.context.path), currentContext);
    contextReferences += 1;
    contextPaths.add(`${suite}/${testCase.context.path}`);

    if (testCase.report) {
      const reportPath = join(targetDir, testCase.report.path);
      const report = readJson<Record<string, unknown>>(reportPath);
      report.chartId = currentContext.chartId;
      report.evidenceId = currentContext.evidenceId;
      writeJson(reportPath, report);
      reports += 1;
      if (testCase.responseClaims) {
        const claimsPath = join(targetDir, testCase.responseClaims.path);
        const claims = readJson<Record<string, unknown>>(claimsPath);
        claims.reportSha256 = digest(readFileSync(reportPath));
        writeJson(claimsPath, claims);
        responseClaims += 1;
      }
    } else if (testCase.responseClaims) {
      throw new Error(`${suite}/${testCase.id}: responseClaims requires a report.`);
    }

    testCase.input = artifact(targetDir, testCase.input.path);
    testCase.context = artifact(targetDir, testCase.context.path);
    if (testCase.response) testCase.response = artifact(targetDir, testCase.response.path);
    if (testCase.report) testCase.report = artifact(targetDir, testCase.report.path);
    if (testCase.responseClaims)
      testCase.responseClaims = artifact(targetDir, testCase.responseClaims.path);
  }
  manifest.skill = artifact(targetDir, manifest.skill.path);
  manifest.task = artifact(targetDir, manifest.task.path);
  manifest.rubric = artifact(targetDir, manifest.rubric.path);
  writeJson(manifestPath, manifest);
  manifests += 1;
}

console.log(JSON.stringify({ cohort: cohortName, runtime: actualRuntime, manifests, contexts: contextPaths.size, contextReferences, reports, responseClaims }));
