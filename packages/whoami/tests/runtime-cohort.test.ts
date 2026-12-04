import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { checkAcceptanceManifest } from "../src/acceptance.js";
import { contextFor } from "../src/evidence.js";
import { validateReport } from "../src/report.js";

const acceptanceRoot = join(process.cwd(), "examples", "acceptance");
const cohort = "node-24.22.1-tz-2026e";
const cohortRoot = join(acceptanceRoot, cohort);
const readJson = (path: string) => JSON.parse(readFileSync(path, "utf8"));
const withoutRuntimeBinding = (context: Record<string, unknown>) => {
  const copy = structuredClone(context);
  delete copy.chartId;
  delete copy.evidenceId;
  if (copy.engines && typeof copy.engines === "object") {
    const engines = copy.engines as Record<string, unknown>;
    delete engines.node;
    delete engines.tzdata;
  }
  return copy;
};

test("Node 24.22.1/tzdata 2026e cohort 逐份重算，并仅迁移运行时绑定字段", () => {
  assert.equal(process.versions.node, "24.22.1");
  assert.equal(process.versions.tz, "2026e");
  const suites = readdirSync(cohortRoot)
    .filter((name) => name.startsWith("semantic-forward-"))
    .sort();
  assert.equal(suites.length, 24);

  const comparedContexts = new Set<string>();
  let reports = 0;
  let responseClaims = 0;
  for (const suite of suites) {
    const manifestPath = join(cohortRoot, suite, "manifest.json");
    const manifest = readJson(manifestPath);
    assert.equal(manifest.runtime.receipt, null, `${suite} must not fabricate an attestation`);
    const result = checkAcceptanceManifest(manifest, manifestPath);
    assert.equal(result.reviewStatus, manifest.review.status, suite);
    for (const testCase of manifest.cases) {
      const legacy = readJson(join(acceptanceRoot, suite, testCase.context.path));
      const current = readJson(join(cohortRoot, suite, testCase.context.path));
      assert.deepEqual(
        withoutRuntimeBinding(current),
        withoutRuntimeBinding(legacy),
        `${suite}/${testCase.id} changed facts outside runtime identity`,
      );
      comparedContexts.add(`${suite}/${testCase.context.path}`);
      if (testCase.response)
        assert.deepEqual(
          readFileSync(join(cohortRoot, suite, testCase.response.path)),
          readFileSync(join(acceptanceRoot, suite, testCase.response.path)),
          `${suite}/${testCase.id} changed response prose`,
        );
      if (testCase.report) {
        const legacyReport = readJson(join(acceptanceRoot, suite, testCase.report.path));
        const currentReport = readJson(join(cohortRoot, suite, testCase.report.path));
        delete legacyReport.chartId;
        delete legacyReport.evidenceId;
        delete currentReport.chartId;
        delete currentReport.evidenceId;
        assert.deepEqual(currentReport, legacyReport, `${suite}/${testCase.id} changed report body`);
        reports += 1;
      }
      if (testCase.responseClaims) {
        const legacyClaims = readJson(join(acceptanceRoot, suite, testCase.responseClaims.path));
        const currentClaims = readJson(join(cohortRoot, suite, testCase.responseClaims.path));
        delete legacyClaims.reportSha256;
        delete currentClaims.reportSha256;
        assert.deepEqual(currentClaims, legacyClaims, `${suite}/${testCase.id} changed response claims`);
        responseClaims += 1;
      }
    }
  }
  assert.equal(comparedContexts.size, 29);
  assert.equal(reports, 21);
  assert.equal(responseClaims, 21);
});

test("历史 cohort 在当前运行时仍被拒绝，报告不能绕过 STALE_REPORT 门禁", () => {
  const suite = "semantic-forward-007";
  const manifestPath = join(acceptanceRoot, suite, "manifest.json");
  const manifest = readJson(manifestPath);
  assert.throws(
    () => checkAcceptanceManifest(manifest, manifestPath),
    { code: "ACCEPTANCE_CONTEXT_MISMATCH" },
  );
  const testCase = manifest.cases[0];
  const input = readJson(join(acceptanceRoot, suite, testCase.input.path));
  const legacyContext = readJson(join(acceptanceRoot, suite, testCase.context.path));
  const report = readJson(join(acceptanceRoot, suite, testCase.report.path));
  const current = contextFor(
    input,
    legacyContext.years,
    legacyContext.schema,
    legacyContext.granularity,
  );
  assert.throws(() => validateReport(report, current), { code: "STALE_REPORT" });
});
