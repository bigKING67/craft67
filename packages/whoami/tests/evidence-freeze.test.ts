import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { contextFor } from "../src/evidence.js";

// 已发布的 evidence 版本冻结：v1 为历史样例口径，v2 随 2026-09-28 合并发布。
// FROZEN 是 Node 24.18.0/tzdata 2026b 发布时的历史身份；不能用当前运行时覆盖。
const example = JSON.parse(readFileSync("examples/birth.json", "utf8"));
const boundary = JSON.parse(readFileSync("examples/acceptance/boundary/birth.json", "utf8"));

const FROZEN = [
  { input: example, years: [2026], schema: "whoami.evidence.v1", granularity: "year", id: "821d437569b9eaf0d0cdddd3fbd029f9c9bdb441d93dbf6f87082cce7f3f74eb" },
  { input: example, years: [2026], schema: "whoami.evidence.v2", granularity: "year", id: "41906430ea0e0d77b133f6d50166d0676b5cb93af2a0caa5b5b2cf59d6675a18" },
  { input: example, years: [2025], schema: "whoami.evidence.v2", granularity: "month", id: "e0173ace68b52c459e9e92a473876b444b2335d7e9dd696ce9b2d7dd23a6da09" },
  { input: boundary, years: [2026, 2027, 2028], schema: "whoami.evidence.v1", granularity: "year", id: "fc3486c375cc98e4f15087813ba851a03b1af3b26625790f3fa01f6d517acd3f" },
  { input: boundary, years: [2026, 2027, 2028], schema: "whoami.evidence.v2", granularity: "year", id: "62a5b05981632d94e34a7e8570ac4040ada41b41c5b1eb8b587b4c720ae1d016" },
] as const;

const CURRENT = [
  { input: example, years: [2026], schema: "whoami.evidence.v1", granularity: "year", id: "d83ff1ca61577205964201f13623efab25b7151ac317908c1bd31e830d54fdb1" },
  { input: example, years: [2026], schema: "whoami.evidence.v2", granularity: "year", id: "fc96f7694db12352b7e38cd5d763b15ef28a73c1839ff6ae8a58808d0492843a" },
  { input: example, years: [2025], schema: "whoami.evidence.v2", granularity: "month", id: "4126db7804f80e3465e20c3add977bbacf4f3b767e8e6488fd7449e2bdc646f2" },
  { input: boundary, years: [2026, 2027, 2028], schema: "whoami.evidence.v1", granularity: "year", id: "c12afe3db61c9c6d150c1c0f8b258c7f92c0a4fcb85610131a3fb4db0d8ddb95" },
  { input: boundary, years: [2026, 2027, 2028], schema: "whoami.evidence.v2", granularity: "year", id: "1e33d67174c8c5223c19f75f1bf62805c236641b7990b1a40634b586fc72b151" },
  { input: example, years: [2026], schema: "whoami.evidence.v3", granularity: "year", id: "9fb343dbd5555730499f056a8b8f6349a382fd358633cf0ac88be81e5438da1d" },
  { input: example, years: [2025], schema: "whoami.evidence.v3", granularity: "month", id: "9118b8959905b0006eb9f17c9b528e662c1dc70b951308d2456ea7414f9a438d" },
  { input: boundary, years: [2026, 2027, 2028], schema: "whoami.evidence.v3", granularity: "year", id: "feaf80a4f15eda74b3050a3c29a99b9734690e7420b03cb584d57ca85505ec29" },
  { input: example, years: [2026], schema: "whoami.evidence.v4", granularity: "year", id: "72c508c8935cd995ae095f3a292eab0a9889b67c4a5654b5604d5ea9e9c5ef42" },
  { input: example, years: [2025], schema: "whoami.evidence.v4", granularity: "month", id: "412611a649ef50799283641b7600d1a26a6689e90ca7b41b42e9b19accecdb6e" },
  { input: boundary, years: [2026, 2027, 2028], schema: "whoami.evidence.v4", granularity: "year", id: "bc8d9214a22ea47d2983f8a4cdf683e153fec0e8f4a024168e93f72de1765b5b" },
  { input: example, years: [2026], schema: "whoami.evidence.v5", granularity: "year", id: "7346210eeaa1670c7b70275e15b8d05642851b73df64683b4dc53516ea975cf4" },
  { input: example, years: [2025], schema: "whoami.evidence.v5", granularity: "month", id: "625c6cf5ab1dca2e63c825e8277e866dbf75cf8d44be80febe6e58ae67f0d71b" },
  { input: boundary, years: [2026, 2027, 2028], schema: "whoami.evidence.v5", granularity: "year", id: "277be5bd125400966164b560b4be5159a7883f71c82aefaf4462a9686b2af414" },
] as const;

test("历史 evidence 身份保留，当前 Node 24.22.1/tzdata 2026e 身份另行冻结", () => {
  assert.equal(process.versions.node, "24.22.1");
  assert.equal(process.versions.tz, "2026e");
  for (const f of FROZEN)
    assert.notEqual(
      contextFor(f.input, [...f.years], f.schema, f.granularity).evidenceId,
      f.id,
      `${f.schema} ${f.granularity} ${f.years.join(",")} historical identity must not authenticate cross-runtime`,
    );
  for (const f of CURRENT)
    assert.equal(
      contextFor(f.input, [...f.years], f.schema, f.granularity).evidenceId,
      f.id,
      `${f.schema} ${f.granularity} ${f.years.join(",")}`,
    );
});

test("当前运行时的 evidence v1/v2 输出保持冻结", () => {
  for (const f of CURRENT)
    assert.equal(
      contextFor(f.input, [...f.years], f.schema, f.granularity).evidenceId,
      f.id,
      `${f.schema} ${f.granularity} ${f.years.join(",")}`,
    );
});
