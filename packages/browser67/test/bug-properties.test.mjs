import assert from "node:assert/strict";
import { mkdir, mkdtemp, readFile, rm, stat, symlink, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import test from "node:test";

import { planMcpRegistry } from "../scripts/setup-extension/registry.mjs";
import {
  DEFAULT_MAX_SCREENSHOT_PIXELS,
  HARD_MAX_SCREENSHOT_PIXELS,
  assertBitmapPixelBudget,
  normalizeClip,
  normalizeMaxPixels,
} from "../src/browser-screenshot/clip.mjs";
import { semanticDiffSnapshots } from "../src/browser/content/semantic-diff.mjs";
import {
  appendEvidence,
  handleRestoreSessionState,
  resolveConfinedSessionStatePath,
  safePathSegment,
  writeSessionStateFile,
} from "../src/js-reverse-server/artifacts.mjs";
import { createBrowserToolRegistry, dispatchRegisteredTool } from "../src/mcp/browser/tool-registry.mjs";
import { createDownloadSessionStore } from "../src/runtime/downloads/store.mjs";
import { createJobStore } from "../src/runtime/jobs/store.mjs";
import { resolvePageContext } from "../src/runtime/page-context.mjs";
import { redactBrowserValue, redactString, redactUrl } from "../src/runtime/redaction.mjs";
import { safeSegment } from "../src/runtime/runs/model.mjs";
import { createRunStore } from "../src/runtime/runs/store.mjs";
import { createSessionRegistry } from "../src/runtime/sessions/registry.mjs";
import { createToolError, shouldFallbackAcrossTmwdTransports } from "../src/runtime/tool-errors.mjs";
import { WAIT_TRANSPORT_HEADROOM_MS, handleBrowserWait, resolveWaitTimeouts } from "../src/server/browser-core/wait.mjs";
import { createTmwdTransportHealthStore } from "../src/tmwd-runtime/health.mjs";

function mulberry32(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function pick(rng, items) {
  return items[Math.floor(rng() * items.length)];
}

function intBetween(rng, min, max) {
  return min + Math.floor(rng() * (max - min + 1));
}

function randAlphaNum(rng, length) {
  const alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-";
  let out = "";
  for (let i = 0; i < length; i += 1) {
    out += alphabet[Math.floor(rng() * alphabet.length)];
  }
  return out;
}

const DIFF_FIELDS = [
  "text",
  "value",
  "visible",
  "enabled",
  "checked",
  "selected",
  "rect",
  "role",
  "accessible_name",
];

function isStableLocatorType(type) {
  return type === "marker" || type === "id" || type === "testid" || type === "name";
}

function oracleStableSet(node) {
  const set = new Set();
  for (const item of node.locator_candidates ?? []) {
    if (isStableLocatorType(item?.type)) {
      set.add(`${item.type}:${item.value}`);
    }
  }
  return set;
}

function oracleSemanticKey(node) {
  const prefix = Array.isArray(node.frame_path) && node.frame_path.length > 0
    ? node.frame_path.join("/")
    : "";
  return `${prefix}|${node.tag}|${node.role}|${node.accessible_name}`;
}

function naiveSemanticDiffOracle(before, after) {
  const beforeNodes = before.nodes ?? [];
  const afterNodes = after.nodes ?? [];
  const usedAfter = new Set();
  const afterStableSets = afterNodes.map(oracleStableSet);
  const afterSemanticKeys = afterNodes.map(oracleSemanticKey);
  const removedNodes = [];
  const changedNodes = [];

  for (let b = 0; b < beforeNodes.length; b += 1) {
    const beforeNode = beforeNodes[b];
    const beforeStable = oracleStableSet(beforeNode);
    let matchedIndex = -1;
    let confidence = "none";

    if (beforeStable.size > 0) {
      for (let a = 0; a < afterNodes.length; a += 1) {
        if (usedAfter.has(a)) continue;
        let shares = false;
        for (const key of beforeStable) {
          if (afterStableSets[a].has(key)) {
            shares = true;
            break;
          }
        }
        if (shares) {
          matchedIndex = a;
          confidence = "high";
          break;
        }
      }
    }

    if (matchedIndex < 0) {
      const targetSemantic = oracleSemanticKey(beforeNode);
      const candidates = [];
      for (let a = 0; a < afterNodes.length; a += 1) {
        if (!usedAfter.has(a) && afterSemanticKeys[a] === targetSemantic) {
          candidates.push(a);
        }
      }
      if (candidates.length === 1) {
        matchedIndex = candidates[0];
        confidence = "medium";
      }
    }

    if (matchedIndex < 0) {
      removedNodes.push(beforeNode);
      continue;
    }

    usedAfter.add(matchedIndex);
    const afterNode = afterNodes[matchedIndex];
    const changes = {};
    let hasChanges = false;
    for (const field of DIFF_FIELDS) {
      const left = beforeNode[field];
      const right = afterNode[field];
      if (JSON.stringify(left) !== JSON.stringify(right)) {
        changes[field] = { before: left, after: right };
        hasChanges = true;
      }
    }
    if (hasChanges) {
      changedNodes.push({
        node_id: afterNode.node_id,
        before_node_id: beforeNode.node_id,
        confidence,
        changes,
      });
    }
  }

  const addedNodes = afterNodes.filter((_node, idx) => !usedAfter.has(idx));
  const beforeTransients = before.transients ?? [];
  const afterTransients = after.transients ?? [];
  const transientChanged = JSON.stringify(beforeTransients) !== JSON.stringify(afterTransients);
  const documentChanged = before.document_id !== after.document_id;
  return {
    schema: "browser67.semantic-diff.v2",
    before_snapshot_id: before.snapshot_id,
    after_snapshot_id: after.snapshot_id,
    page_state_changed: documentChanged
      || addedNodes.length > 0
      || removedNodes.length > 0
      || changedNodes.length > 0
      || transientChanged,
    document_changed: documentChanged,
    added_nodes: addedNodes,
    removed_nodes: removedNodes,
    changed_nodes: changedNodes,
    transient_changes: {
      before: beforeTransients,
      after: afterTransients,
      changed: transientChanged,
    },
    summary: {
      added_count: addedNodes.length,
      removed_count: removedNodes.length,
      changed_count: changedNodes.length,
      before_node_count: beforeNodes.length,
      after_node_count: afterNodes.length,
    },
  };
}

function randomFieldValue(rng, kind) {
  if (kind === "rect") {
    const r = rng();
    if (r < 0.6) {
      return {
        x: intBetween(rng, 0, 400),
        y: intBetween(rng, 0, 400),
        width: intBetween(rng, 10, 200),
        height: intBetween(rng, 10, 200),
      };
    }
    if (r < 0.75) {
      return { x: Number.NaN, y: 10, width: 20, height: 30 };
    }
    if (r < 0.88) {
      return { x: Number.POSITIVE_INFINITY, y: 10, width: 20, height: 30 };
    }
    return null;
  }
  if (kind === "value") {
    const r = rng();
    if (r < 0.35) return pick(rng, ["", "alpha", "beta", "gamma"]);
    if (r < 0.65) {
      return {
        present: rng() < 0.5,
        length: rng() < 0.8 ? intBetween(rng, 0, 16) : Number.NaN,
        redacted: true,
        reason: pick(rng, ["sensitive_key:password", "sensitive_key:token"]),
      };
    }
    if (r < 0.82) return pick(rng, [Number.NaN, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY, null, 0, 42]);
    return [pick(rng, ["a", "b"]), intBetween(rng, 0, 2)];
  }
  if (kind === "bool") {
    return pick(rng, [true, false, undefined]);
  }
  return pick(rng, ["Submit", "Cancel", "Save", "Next", ""]);
}

function randomNode(rng, prefix, index, locatorPool, framePool) {
  const locCount = intBetween(rng, 0, 3);
  const locators = [];
  for (let i = 0; i < locCount; i += 1) {
    locators.push({
      type: pick(rng, ["marker", "id", "testid", "name", "css", "text"]),
      value: pick(rng, locatorPool),
    });
  }
  return {
    node_id: `${prefix}-${index}`,
    tag: pick(rng, ["button", "input", "a"]),
    role: pick(rng, ["button", "textbox", "link"]),
    accessible_name: pick(rng, ["Submit", "Cancel", "Email"]),
    text: randomFieldValue(rng, "text"),
    value: randomFieldValue(rng, "value"),
    visible: randomFieldValue(rng, "bool"),
    enabled: randomFieldValue(rng, "bool"),
    checked: randomFieldValue(rng, "bool"),
    selected: randomFieldValue(rng, "bool"),
    rect: randomFieldValue(rng, "rect"),
    frame_path: pick(rng, framePool),
    locator_candidates: locators,
  };
}

test("P0-1 (150 seeds): semanticDiffSnapshots matches O(N^2) + JSON.stringify oracle and conservation invariants", () => {
  const locatorPool = ["k0", "k1", "k2", "k3", "k4", "k5"];
  const framePool = [[], ["f1"], ["f1", "f2"], ["f2"]];

  for (let seed = 1; seed <= 150; seed += 1) {
    const rng = mulberry32(0x53444900 + seed);
    const beforeCount = intBetween(rng, 0, 14);
    const afterCount = intBetween(rng, 0, 14);
    const beforeNodes = Array.from({ length: beforeCount }, (_, i) => (
      randomNode(rng, "b", i, locatorPool, framePool)
    ));
    const afterNodes = Array.from({ length: afterCount }, (_, i) => (
      randomNode(rng, "a", i, locatorPool, framePool)
    ));
    const docBefore = rng() < 0.8 ? "doc-1" : "doc-2";
    const docAfter = rng() < 0.8 ? "doc-1" : "doc-2";
    const transientChoices = [[], [{ type: "toast", text: "ok" }], [{ type: "toast", text: "err" }]];
    const beforeSnap = {
      snapshot_id: `before-${seed}`,
      document_id: docBefore,
      nodes: beforeNodes,
      transients: pick(rng, transientChoices),
    };
    const afterSnap = {
      snapshot_id: `after-${seed}`,
      document_id: docAfter,
      nodes: afterNodes,
      transients: pick(rng, transientChoices),
    };

    const actual = semanticDiffSnapshots(beforeSnap, afterSnap);
    const expected = naiveSemanticDiffOracle(beforeSnap, afterSnap);

    assert.equal(
      JSON.stringify(actual),
      JSON.stringify(expected),
      `seed=${seed}: semanticDiffSnapshots diverged from O(N^2) oracle`,
    );

    // Conservation invariants
    const matchedFromBefore = beforeNodes.length - actual.removed_nodes.length;
    const matchedFromAfter = afterNodes.length - actual.added_nodes.length;
    assert.equal(matchedFromBefore, matchedFromAfter, `seed=${seed}: bijection mismatch`);
    assert.equal(actual.changed_nodes.length <= matchedFromBefore, true, `seed=${seed}: changed > matched`);
    assert.equal(actual.summary.added_count, actual.added_nodes.length);
    assert.equal(actual.summary.removed_count, actual.removed_nodes.length);
    assert.equal(actual.summary.changed_count, actual.changed_nodes.length);
    assert.equal(actual.summary.before_node_count, beforeNodes.length);
    assert.equal(actual.summary.after_node_count, afterNodes.length);

    const seenAfterIds = new Set(actual.added_nodes.map((n) => n.node_id));
    for (const changed of actual.changed_nodes) {
      assert.equal(seenAfterIds.has(changed.node_id), false, `seed=${seed}: duplicate after node ${changed.node_id}`);
      seenAfterIds.add(changed.node_id);
    }
  }
});

test("P0-2 (120 seeds): planMcpRegistry TOML idempotency, non-destructive preservation, and canonical legacy upgrade", () => {
  const repoRoot = path.resolve(os.tmpdir(), "b67-prop-nonexistent-repo-root");
  const missingOldRoot = path.resolve(os.tmpdir(), "b67-prop-missing-legacy-checkout");
  const canonicalBrowser = path.resolve(repoRoot, "src/mcp/browser/server.mjs");
  const canonicalReverse = path.resolve(repoRoot, "src/mcp/js-reverse/server.mjs");
  const defaultEnvLines = [
    'BROWSER_STRUCTURED_TMWD_MODE = "tmwd"',
    'BROWSER_STRUCTURED_TMWD_TRANSPORT = "auto"',
    'BROWSER_STRUCTURED_TMWD_WS_ENDPOINT = "ws://127.0.0.1:18765"',
    'BROWSER_STRUCTURED_TMWD_LINK_ENDPOINT = "http://127.0.0.1:18766/link"',
  ];

  const quote = (rng, value) => (rng() < 0.7 ? JSON.stringify(value) : `'${value}'`);

  const customBlock = (seed) => [
    `# Custom MCP server ${seed}`,
    "[[servers]]",
    `name = "custom_tool_${seed}"`,
    'command = "/usr/local/bin/custom-mcp"',
    `args = ["--flag", "val-${seed}"]`,
    "enabled = true",
    "",
    "[servers.env]",
    `CUSTOM_ENV = "keep-${seed}"`,
    "",
  ].join("\n");

  for (let seed = 1; seed <= 120; seed += 1) {
    const rng = mulberry32(0x544f4d00 + seed);
    const variant = seed % 6;
    const commentLine = `# preserved-comment-seed-${seed}`;
    const thirdParty = rng() < 0.6 ? customBlock(seed) : "";
    let input = "";

    if (variant === 0) {
      // Empty / comment-only + optional third-party server
      input = `${commentLine}\n${thirdParty}`;
    } else if (variant === 1) {
      // Clean legacy pair eligible for canonical upgrade
      const rootChoice = rng() < 0.5 ? repoRoot : missingOldRoot;
      const legacyBrowserPath = rng() < 0.5
        ? path.resolve(rootChoice, "src/server.mjs")
        : path.resolve(rootChoice, "src/mcp/browser/server.mjs");
      const legacyReversePath = rng() < 0.5
        ? path.resolve(rootChoice, "src/js-reverse-server.mjs")
        : path.resolve(rootChoice, "src/mcp/js-reverse/server.mjs");
      const browserName = rng() < 0.7 ? "tmwd-browser-mcp" : "tmwd_browser";
      const envSlice = defaultEnvLines.slice(0, intBetween(rng, 1, defaultEnvLines.length));
      input = [
        commentLine,
        thirdParty,
        "[[servers]]",
        `name = ${quote(rng, browserName)}`,
        'command = "node"',
        `args = [${quote(rng, legacyBrowserPath)}]`,
        "enabled = true",
        "",
        "[servers.env]",
        ...envSlice,
        "",
        `# reverse comment ${seed}`,
        "[[servers]]",
        `name = ${quote(rng, "js-reverse")}`,
        'command = "node"',
        `args = [${quote(rng, legacyReversePath)}]`,
        "enabled = true",
        "",
        "[servers.env]",
        ...envSlice,
        "",
      ].join("\n");
    } else if (variant === 2) {
      // Customized legacy pair must remain untouched byte-for-byte
      const customLine = pick(rng, [
        'command = "/opt/node/bin/node"',
        'custom_opt = "preserve-me"',
        'BROWSER_STRUCTURED_TMWD_MODE = "auto"',
      ]);
      const isEnvCustom = customLine.startsWith("BROWSER_");
      input = [
        commentLine,
        "[[servers]]",
        'name = "tmwd-browser-mcp"',
        isEnvCustom ? 'command = "node"' : (customLine.startsWith("command") ? customLine : 'command = "node"'),
        ...(customLine.startsWith("custom_opt") ? [customLine] : []),
        `args = [${JSON.stringify(path.resolve(missingOldRoot, "src/server.mjs"))}]`,
        "enabled = true",
        "",
        "[servers.env]",
        isEnvCustom ? customLine : 'BROWSER_STRUCTURED_TMWD_MODE = "tmwd"',
        "",
        "[[servers]]",
        'name = "js-reverse"',
        'command = "node"',
        `args = [${JSON.stringify(path.resolve(missingOldRoot, "src/js-reverse-server.mjs"))}]`,
        "enabled = true",
        "",
      ].join("\n");
    } else if (variant === 3) {
      // Multiline TOML string must be preserved byte-for-byte
      const delim = rng() < 0.5 ? '"""' : "'''";
      input = [
        commentLine,
        "[[servers]]",
        'name = "tmwd-browser-mcp"',
        `notes = ${delim}\n[[servers]]\nname = "decoy"\n${delim}`,
        'command = "node"',
        `args = [${JSON.stringify(path.resolve(missingOldRoot, "src/server.mjs"))}]`,
        "",
      ].join("\n");
    } else if (variant === 4) {
      // Top-level non-comment preamble must be preserved byte-for-byte
      input = `${commentLine}\nschema_version = 1\n${thirdParty}`;
    } else {
      // Incomplete single-server registry
      input = [
        commentLine,
        thirdParty,
        "[[servers]]",
        'name = "tmwd_browser"',
        'command = "node"',
        `args = [${JSON.stringify(canonicalBrowser)}]`,
        "enabled = true",
        "",
      ].join("\n");
    }

    const plan1 = planMcpRegistry(input, repoRoot);
    const plan2 = planMcpRegistry(plan1.text, repoRoot);

    // Universal idempotency invariant
    assert.equal(plan2.text, plan1.text, `seed=${seed} variant=${variant}: planMcpRegistry must be idempotent`);
    assert.equal(plan2.migrated, false, `seed=${seed} variant=${variant}: second pass must never report migrated=true`);

    // Non-destructive preservation of comments & unrelated custom blocks
    assert.equal(plan1.text.includes(commentLine), true, `seed=${seed}: comment must be preserved`);
    if (thirdParty && input.includes(thirdParty)) {
      assert.equal(plan1.text.includes(thirdParty), true, `seed=${seed}: custom server block must be preserved`);
    }

    if (variant === 2 || variant === 3 || variant === 4) {
      assert.equal(plan1.text, input, `seed=${seed} variant=${variant}: unsupported/customized TOML must stay byte-identical`);
      assert.equal(plan1.migrated, false);
      assert.equal(plan1.warnings.length > 0, true);
    }

    if (variant === 1) {
      assert.equal(plan1.warnings.length, 0, `seed=${seed}: clean legacy pair should upgrade cleanly`);
      assert.match(plan1.text, /name\s*=\s*(?:"tmwd_browser"|'tmwd_browser')/);
      assert.equal(plan1.text.includes("tmwd-browser-mcp"), false);
      assert.equal(
        plan1.text.includes(JSON.stringify(canonicalBrowser)) || plan1.text.includes(`'${canonicalBrowser}'`),
        true,
      );
      assert.equal(
        plan1.text.includes(JSON.stringify(canonicalReverse)) || plan1.text.includes(`'${canonicalReverse}'`),
        true,
      );
    }
  }
});

test("P1-13a (150 seeds): clip DPR pixel-budget ceiling and monotonicity invariants", () => {
  for (const nonFinite of [undefined, null, Number.NaN, Number.POSITIVE_INFINITY, Number.NEGATIVE_INFINITY, "nope"]) {
    assert.equal(normalizeMaxPixels(nonFinite), DEFAULT_MAX_SCREENSHOT_PIXELS);
  }
  assert.equal(normalizeMaxPixels(HARD_MAX_SCREENSHOT_PIXELS * 10), HARD_MAX_SCREENSHOT_PIXELS);
  assert.equal(normalizeMaxPixels(-500), 1);

  for (let seed = 1; seed <= 150; seed += 1) {
    const rng = mulberry32(0x434c4900 + seed);
    const maxPixels = intBetween(rng, 10_000, HARD_MAX_SCREENSHOT_PIXELS);
    const width = Math.round((1 + rng() * 6_000) * 100) / 100;
    const height = Math.round((1 + rng() * 6_000) * 100) / 100;
    const dpr = pick(rng, [1, 1.25, 1.5, 2, 2.5, 3, 4]);
    const scale = pick(rng, [0.5, 1, 1.5, 2, 3, 4]);
    const x = Math.round(rng() * 500 * 100) / 100;
    const y = Math.round(rng() * 500 * 100) / 100;

    const expectedBitmapArea = Math.ceil(width * dpr * scale) * Math.ceil(height * dpr * scale);
    const normalizedMax = normalizeMaxPixels(maxPixels);

    if (expectedBitmapArea <= normalizedMax) {
      const normalized = normalizeClip({ x, y, width, height, scale }, { dpr, maxPixels });
      assert.equal(normalized.area_bitmap_pixels, expectedBitmapArea);
      assert.equal(normalized.area_bitmap_pixels <= normalized.max_pixels, true);
      assert.equal(normalized.max_pixels <= HARD_MAX_SCREENSHOT_PIXELS, true);

      // Monotonicity downward: shrinking width/height/dpr/scale must still succeed with <= bitmap area.
      const smaller = assertBitmapPixelBudget(
        Math.max(1, width * 0.5),
        Math.max(1, height * 0.5),
        normalizedMax,
        { dpr: Math.max(0.5, dpr * 0.5), scale: Math.max(0.25, scale * 0.5) },
      );
      assert.equal(smaller.area_bitmap_pixels <= normalized.area_bitmap_pixels, true);
    } else {
      assert.throws(
        () => normalizeClip({ x, y, width, height, scale }, { dpr, maxPixels }),
        (error) => error?.errorCode === "INVALID_ARGUMENT",
        `seed=${seed}: bitmap area ${expectedBitmapArea} > ${normalizedMax} must throw INVALID_ARGUMENT`,
      );
      // Monotonicity upward: increasing DPR or dimensions must still fail.
      assert.throws(
        () => assertBitmapPixelBudget(width * 1.1, height * 1.1, normalizedMax, { dpr: dpr + 0.5, scale }),
        (error) => error?.errorCode === "INVALID_ARGUMENT",
      );
    }
  }
});

test("P1-13b (150 seeds): executionMayHaveStarted=true NEVER replays across TMWD transports", () => {
  const retryableCodes = ["NO_EXTENSION", "NO_SESSION", "TIMEOUT", "TRANSPORT_UNAVAILABLE"];
  const nonRetryableCodes = ["CSP_BLOCKED", "CDP_DENIED", "EXECUTION_ERROR", "INVALID_ARGUMENT"];
  const retryableMessages = [
    "tmwd ws closed",
    "ETIMEDOUT waiting for response",
    "ECONNREFUSED 127.0.0.1:18765",
    "tab not found",
    "no active extension websocket",
  ];
  const transports = [undefined, "auto", "ws", "link"];

  for (let seed = 1; seed <= 150; seed += 1) {
    const rng = mulberry32(0x54455200 + seed);
    const transport = pick(rng, transports);
    const code = pick(rng, retryableCodes);
    const message = pick(rng, retryableMessages);
    const startedError = Object.assign(
      createToolError(code, message, { retryable: true }),
      { executionMayHaveStarted: true },
    );

    // Core safety invariant: executionMayHaveStarted === true NEVER falls back across transports.
    assert.equal(
      shouldFallbackAcrossTmwdTransports({ tmwd_transport: transport }, startedError),
      false,
      `seed=${seed}: executionMayHaveStarted=true must never replay (transport=${String(transport)}, code=${code})`,
    );

    // Link transport never falls back even when execution has not started.
    const preStartError = createToolError(code, message, { retryable: true });
    assert.equal(
      shouldFallbackAcrossTmwdTransports({ tmwd_transport: "link" }, preStartError),
      false,
    );

    // Non-retryable errors never fall back.
    const nonRetryable = createToolError(pick(rng, nonRetryableCodes), "hard error", { retryable: false });
    assert.equal(
      shouldFallbackAcrossTmwdTransports({ tmwd_transport: transport }, nonRetryable),
      false,
    );

    // Positive control: pre-start retryable errors on auto/ws allow transport fallback.
    if (transport !== "link") {
      assert.equal(
        shouldFallbackAcrossTmwdTransports({ tmwd_transport: transport }, preStartError),
        true,
      );
    }
  }
});

test("regression: RunStore and js-reverse block '..' / '.' path traversal and confine session state with 0o600", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "b67-path-confine-"));
  const runRoot = path.join(root, "runs");
  const jsRevRoot = path.join(root, "js-reverse");
  const outsideFile = path.join(root, "outside-secret.json");
  await writeFile(outsideFile, JSON.stringify({ localStorage: { secret: "nope" } }), "utf8");

  try {
    for (const bad of ["..", ".", "...", "   ", "", "../escape", "../../etc/passwd"]) {
      const segRun = safeSegment(bad);
      const segArt = safePathSegment(bad);
      assert.notEqual(segRun, ".");
      assert.notEqual(segRun, "..");
      assert.equal(segRun.includes("/") || segRun.includes("\\"), false);
      assert.notEqual(segArt, ".");
      assert.notEqual(segArt, "..");
      assert.equal(segArt.includes("/") || segArt.includes("\\"), false);
    }

    const store = createRunStore({ root: runRoot });
    // Direct lookup with traversal run_id fails closed.
    assert.throws(() => store.runDir({ workspace_key: "..", run_id: ".." }), /run_id is required/);
    assert.throws(() => store.runDir({ workspace_key: ".", run_id: "." }), /run_id is required/);

    // prepare with traversal inputs stays strictly inside runRoot.
    const prepared = await store.prepare({ workspace_key: "..", run_id: ".." });
    const relRun = path.relative(runRoot, prepared.run.run_dir);
    assert.equal(Boolean(relRun) && !relRun.startsWith("..") && !path.isAbsolute(relRun), true);
    assert.equal(prepared.run.group, "default");
    await store.dispose();

    // js-reverse appendEvidence with traversal inputs stays strictly inside evidence root.
    const ev = await appendEvidence(
      { workspace_key: "..", task_id: "..", channel: "..", data: { probe: true } },
      { root: jsRevRoot },
    );
    const evidenceRoot = path.join(jsRevRoot, "evidence");
    const relEv = path.relative(evidenceRoot, ev.path);
    assert.equal(Boolean(relEv) && !relEv.startsWith("..") && !path.isAbsolute(relEv), true);

    // Session state file is written with 0o600 permissions inside session-state/ root.
    const savedPath = await writeSessionStateFile(
      { workspace_path: safePathSegment(".."), task_path: safePathSegment("..") },
      { localStorage: { token: "ok" }, sessionStorage: {} },
      { root: jsRevRoot },
    );
    const sessionRoot = path.join(jsRevRoot, "session-state");
    const relSaved = path.relative(sessionRoot, savedPath);
    assert.equal(Boolean(relSaved) && !relSaved.startsWith("..") && !path.isAbsolute(relSaved), true);
    if (process.platform !== "win32") {
      assert.equal((await stat(sessionRoot)).mode & 0o777, 0o700);
      assert.equal((await stat(savedPath)).mode & 0o777, 0o600);
    }

    // Valid confined file resolves cleanly.
    const resolved = await resolveConfinedSessionStatePath(savedPath, { root: jsRevRoot });
    assert.equal(JSON.parse(await readFile(resolved, "utf8")).localStorage.token, "ok");

    // Outside paths and relative escapes are rejected.
    await assert.rejects(() => resolveConfinedSessionStatePath(outsideFile, { root: jsRevRoot }), /escapes/);
    await assert.rejects(() => resolveConfinedSessionStatePath("../outside-secret.json", { root: jsRevRoot }), /escapes/);
    await assert.rejects(() => handleRestoreSessionState({ path: outsideFile }), /escapes/);
    await assert.rejects(() => handleRestoreSessionState({ path: "../../package.json" }), /escapes/);

    // Direct symlink and symlinked subdirectory inside session-state/ are rejected.
    const directLink = path.join(sessionRoot, "direct-link.json");
    await symlink(outsideFile, directLink);
    await assert.rejects(
      () => resolveConfinedSessionStatePath(directLink, { root: jsRevRoot }),
      /regular file/,
    );
    const subDirLink = path.join(sessionRoot, "sub-link");
    await symlink(root, subDirLink, process.platform === "win32" ? "junction" : "dir");
    await assert.rejects(
      () => resolveConfinedSessionStatePath(path.join(subDirLink, "outside-secret.json"), { root: jsRevRoot }),
      /escapes/,
    );
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

test("regression (100 seeds): redaction scrubs relative URLs, path JWTs/API keys, and Base64 Bearer == padding", () => {
  // Exact confirmed counterexamples.
  assert.equal(redactString("Authorization: Bearer dG9rZW4=="), "Authorization: [REDACTED]");
  assert.equal(redactString("Bearer YWJjZA= trailing"), "[REDACTED] trailing");
  assert.equal(
    redactUrl("/oauth/cb?access_token=SECRET_TOKEN_VALUE&state=xyz"),
    "/oauth/cb?access_token=[REDACTED]&state=[REDACTED]",
  );
  const sampleJwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.sig1234567890";
  const pathJwtRedacted = redactUrl(`https://api.example.test/v1/auth/${sampleJwt}`);
  assert.equal(pathJwtRedacted.includes(sampleJwt), false);
  assert.equal(pathJwtRedacted.includes("[REDACTED]"), true);

  const sampleKey = "sk-live1234567890abcdef";
  const pathKeyRedacted = redactUrl(`https://api.example.test/v1/keys/${sampleKey}/info`);
  assert.equal(pathKeyRedacted.includes(sampleKey), false);
  assert.equal(pathKeyRedacted.includes("[REDACTED]"), true);

  const pathBearerRedacted = redactUrl("https://api.example.test/v1/Bearer%20dG9rZW4==");
  assert.equal(pathBearerRedacted.includes("dG9rZW4"), false);
  assert.equal(pathBearerRedacted.includes("=="), false);

  assert.equal(redactUrl("https://clean.example/path/only"), "https://clean.example/path/only");

  // 100-seed randomized property across relative URLs, path tokens, and padded Bearer headers.
  for (let seed = 1; seed <= 100; seed += 1) {
    const rng = mulberry32(0x52454400 + seed);
    const jwt = `eyJ${randAlphaNum(rng, 12)}.${randAlphaNum(rng, 14)}.${randAlphaNum(rng, 14)}`;
    const apiKey = `${pick(rng, ["sk", "pk", "rk"])}-${randAlphaNum(rng, 18)}`;
    const rawB64 = Buffer.from(`secret-${seed}-${randAlphaNum(rng, 4)}`).toString("base64");
    const paddedBearer = rawB64.endsWith("=") ? rawB64 : `${rawB64}==`;
    const querySecret = `sec_${randAlphaNum(rng, 12)}`;

    const bearerOut = redactString(`Header Bearer ${paddedBearer} done`);
    assert.equal(bearerOut.includes(paddedBearer), false);
    assert.equal(bearerOut.includes("="), false, `seed=${seed}: trailing '=' padding leaked: ${bearerOut}`);
    assert.equal(bearerOut, "Header [REDACTED] done");

    const relUrl = `/oauth/cb/${jwt}?access_token=${querySecret}&k=${apiKey}#id_token=${querySecret}`;
    const relOut = redactUrl(relUrl);
    assert.equal(relOut.includes(jwt), false, `seed=${seed}: JWT leaked in relative URL`);
    assert.equal(relOut.includes(apiKey), false, `seed=${seed}: API key leaked in relative URL`);
    assert.equal(relOut.includes(querySecret), false, `seed=${seed}: query/hash secret leaked in relative URL`);

    const absOut = redactBrowserValue({
      url: `https://svc-${seed}.example/v1/${jwt}/${apiKey}`,
      target_href: `/relative/${apiKey}?token=${querySecret}`,
      note: `Bearer ${paddedBearer}`,
    });
    assert.equal(absOut.url.includes(jwt), false);
    assert.equal(absOut.url.includes(apiKey), false);
    assert.equal(absOut.target_href.includes(apiKey), false);
    assert.equal(absOut.target_href.includes(querySecret), false);
    assert.equal(absOut.note, "[REDACTED]");
  }
});

test("regression: NaN/Infinity bounds, JobStore rebuild lock serialization, and terminal run monotonicity", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "b67-store-reg-"));
  const prevEnv = process.env.BROWSER67_RUN_CHECKPOINT_INTERVAL_MS;
  try {
    process.env.BROWSER67_RUN_CHECKPOINT_INTERVAL_MS = "NaN";
    const envStore = createRunStore({
      root: path.join(root, "runs-env"),
      max_cached_runs: Number.NaN,
    });
    assert.equal(Number.isFinite(envStore.checkpointIntervalMs), true);
    assert.equal(Number.isFinite(envStore.maxCachedRuns), true);
    assert.equal(envStore.maxCachedRuns >= 1, true);
    await envStore.dispose();

    const infStore = createRunStore({
      root: path.join(root, "runs-inf"),
      checkpoint_interval_ms: Number.POSITIVE_INFINITY,
      max_cached_runs: Number.POSITIVE_INFINITY,
    });
    assert.equal(Number.isFinite(infStore.checkpointIntervalMs), true);
    assert.equal(Number.isFinite(infStore.maxCachedRuns), true);
    await infStore.dispose();

    const dlStore = createDownloadSessionStore({
      ttl_ms: Number.NaN,
      max_sessions: Number.NaN,
    });
    assert.equal(Number.isFinite(dlStore.stats().ttl_ms), true);
    assert.equal(Number.isFinite(dlStore.stats().max_sessions), true);
    await dlStore.dispose();

    const dlInfStore = createDownloadSessionStore({
      ttl_ms: Number.POSITIVE_INFINITY,
      max_sessions: Number.POSITIVE_INFINITY,
    });
    assert.equal(Number.isFinite(dlInfStore.stats().ttl_ms), true);
    assert.equal(Number.isFinite(dlInfStore.stats().max_sessions), true);
    await dlInfStore.dispose();

    // Terminal run status monotonicity across all terminal statuses.
    const monoStore = createRunStore({ root: path.join(root, "runs-mono"), checkpoint_interval_ms: 0 });
    const terminalStatuses = [
      "success",
      "failed",
      "cancelled",
      "interrupted",
      "completed",
      "pass",
      "passed",
      "completed_partial",
    ];
    for (const termStatus of terminalStatuses) {
      const runId = `run-${termStatus}`;
      await monoStore.prepare({ workspace_key: "mono", run_id: runId });
      const finished = await monoStore.finish({
        workspace_key: "mono",
        run_id: runId,
        status: termStatus,
      });
      assert.equal(finished.ok, true);
      const beforeCount = finished.run.event_count;
      for (const downgrade of ["running", "RUNNING", "pending"]) {
        const denied = await monoStore.recordEvent({
          workspace_key: "mono",
          run_id: runId,
          event: "illegal_reopen",
          status: downgrade,
        });
        assert.equal(denied.ok, false, `terminal ${termStatus} must refuse transition to ${downgrade}`);
        assert.equal(denied.reason, "terminal_run_status_immutable");
        assert.equal(denied.run.status, termStatus);
        assert.equal(denied.run.event_count, beforeCount);
      }
      const onDisk = JSON.parse(await readFile(path.join(finished.run.run_dir, "run.json"), "utf8"));
      assert.equal(onDisk.status, termStatus);
    }
    await monoStore.dispose();

    // JobStore concurrent rebuild() + index() serialized under catalog lock without race/deadlock.
    const jobRunRoot = path.join(root, "runs-jobs");
    const jobsDir = path.join(jobRunRoot, "ws", "run-1", "jobs");
    await mkdir(jobsDir, { recursive: true });
    const jobA = {
      job_id: "job_a",
      status: "running",
      updated_at: "2026-09-01T00:00:01.000Z",
      workspace_key: "ws",
      task_id: "t1",
      run_id: "run-1",
    };
    const jobB = {
      job_id: "job_b",
      status: "completed",
      updated_at: "2026-09-01T00:00:02.000Z",
      workspace_key: "ws",
      task_id: "t1",
      run_id: "run-1",
    };
    const pathA = path.join(jobsDir, "job_a.json");
    const pathB = path.join(jobsDir, "job_b.json");
    await writeFile(pathA, `${JSON.stringify(jobA)}\n`, "utf8");
    await writeFile(pathB, `${JSON.stringify(jobB)}\n`, "utf8");

    const jobStore = createJobStore({ run_root: jobRunRoot });
    const results = await Promise.all([
      jobStore.rebuild(),
      jobStore.index(jobA, pathA),
      jobStore.index(jobB, pathB),
      jobStore.rebuild(),
    ]);
    assert.equal(results[3].indexed_count, 2);
    assert.equal(results[3].active_count, 1);
    const inspected = await jobStore.inspect();
    assert.equal(inspected.catalog_ready, true);
    assert.equal(inspected.active_count, 1);
    assert.equal((await jobStore.findReference("job_a"))?.job_id, "job_a");
    assert.equal((await jobStore.findReference("job_b"))?.status, "completed");
    await jobStore.dispose();
  } finally {
    if (prevEnv === undefined) {
      delete process.env.BROWSER67_RUN_CHECKPOINT_INTERVAL_MS;
    } else {
      process.env.BROWSER67_RUN_CHECKPOINT_INTERVAL_MS = prevEnv;
    }
    await rm(root, { recursive: true, force: true });
  }
});

test("property: browser_wait timeout headroom and output_mode=compact preserve structured wait outcomes", async (t) => {
  // The transport subtracts elapsed time. Keep this zero-latency fixture on one tick.
  const now = Date.now();
  t.mock.method(Date, "now", () => now);
  const rng = mulberry32(0x20261209);
  const boundaryInputs = [
    undefined,
    null,
    Number.NaN,
    -500,
    0,
    99,
    100,
    101,
    1_000,
    5_000,
    20_000,
    120_000 - WAIT_TRANSPORT_HEADROOM_MS - 1,
    120_000 - WAIT_TRANSPORT_HEADROOM_MS,
    120_000 - WAIT_TRANSPORT_HEADROOM_MS + 1,
    119_999,
    120_000,
    250_000,
  ];
  for (let i = 0; i < 100; i += 1) {
    boundaryInputs.push(intBetween(rng, -1_000, 180_000));
  }
  for (const raw of boundaryInputs) {
    const { requestedTimeoutMs, inPageTimeoutMs, transportTimeoutMs } = resolveWaitTimeouts(raw);
    assert.ok(requestedTimeoutMs >= 100 && requestedTimeoutMs <= 120_000);
    assert.ok(inPageTimeoutMs >= 100 && inPageTimeoutMs <= requestedTimeoutMs);
    assert.ok(transportTimeoutMs >= 100 && transportTimeoutMs <= 120_000);
    assert.equal(
      transportTimeoutMs - inPageTimeoutMs,
      WAIT_TRANSPORT_HEADROOM_MS,
      `transport must retain ${WAIT_TRANSPORT_HEADROOM_MS}ms headroom over in-page wait for raw=${String(raw)}`,
    );
    if (requestedTimeoutMs <= 120_000 - WAIT_TRANSPORT_HEADROOM_MS) {
      assert.equal(inPageTimeoutMs, requestedTimeoutMs);
    }
  }

  const targets = [
    {
      id: "inst-wait:42",
      tab_id: "42",
      browser_instance_id: "inst-wait",
      title: "Example Domain",
      url: "https://example.com/",
    },
  ];
  const sessionStore = createSessionRegistry();
  sessionStore.sync(targets);
  let nextReply = null;
  let lastSend = null;
  const runtime = {
    runtime_id: "wait-property-test",
    sessionStore,
    transportHealth: createTmwdTransportHealthStore(),
    tmwdWsRuntime: {
      listSessionsWithMeta: async () => ({ tabs: targets, cache: { connection_generation: 1 } }),
      send: async (_args, payload, timeoutMs) => {
        lastSend = { payload, timeoutMs };
        return nextReply;
      },
    },
    runForTab: async (_key, callback) => callback(),
    toolJournal: { record: async () => {} },
  };
  const getManagedTab = async () => ({ ownership_origin: "agent_created", owner: "tmwd" });
  const registry = createBrowserToolRegistry({
    handlers: {
      browser_wait: (args) => handleBrowserWait(args, { runtime, get_managed_tab: getManagedTab }),
    },
  });
  const tools = {
    ...registry,
    browser_wait: {
      ...registry.browser_wait,
      pagePolicy: (name, args, data) => resolvePageContext(name, args, data, {
        runtime,
        get_managed_tab: getManagedTab,
      }),
    },
  };

  const cases = [
    { type: "selector", extra: { selector: "a[href*='iana.org']", visible: false }, detail: { tag: "A", text: "Learn more" } },
    { type: "text", extra: { text: "Learn more", visible: false }, detail: { text: "Learn more" } },
    { type: "function", extra: { predicate: "() => true" }, detail: { value: true } },
    { type: "dom_stable", extra: { stable_ms: 100 }, detail: { stable_ms: 100, relevant_mutations: 0 } },
    { type: "resource_quiet", extra: { stable_ms: 100 }, detail: { resource_count: 1, stable_ms: 100 } },
  ];
  for (const mode of ["compact", "full"]) {
    for (const status of ["passed", "timeout"]) {
      for (const spec of cases) {
        const requestedTimeout = spec.type === "resource_quiet" ? 120_000 : 5_000;
        const expectedTimeouts = resolveWaitTimeouts(requestedTimeout);
        nextReply = {
          success: true,
          result: {
            status,
            elapsed_ms: status === "passed" ? 12 : expectedTimeouts.inPageTimeoutMs,
            type: spec.type,
            detail: spec.detail,
          },
          newTabs: [],
        };
        const response = await dispatchRegisteredTool(
          "browser_wait",
          {
            tmwd_mode: "tmwd",
            tmwd_transport: "ws",
            browser_instance_id: "inst-wait",
            tab_id: "42",
            type: spec.type,
            timeout_ms: requestedTimeout,
            output_mode: mode,
            ...spec.extra,
          },
          { registry: tools, runtime },
        );
        const outcome = JSON.parse(response.content[0].text);
        assert.equal(outcome.ok, true, `${spec.type}/${mode}/${status} envelope should complete`);
        assert.equal(outcome.meta.output_mode, mode);
        assert.equal(outcome.data.status, status);
        assert.equal(outcome.data.ok, status === "passed");
        assert.equal(outcome.data.wait_type, spec.type, `${spec.type}/${mode} must never degrade wait_type to "object"`);
        assert.deepEqual(outcome.data.detail, spec.detail);
        assert.equal(lastSend.timeoutMs, expectedTimeouts.transportTimeoutMs);
        assert.ok(
          String(lastSend.payload.code).includes(`"timeout_ms":${expectedTimeouts.inPageTimeoutMs}`),
          `injected wait script must embed inPageTimeoutMs=${expectedTimeouts.inPageTimeoutMs}`,
        );
        if (mode === "compact") {
          const wsAttempt = outcome.data.transport_attempts.find((item) => item?.health);
          assert.equal(wsAttempt?.health?.endpoint, undefined, "compact mode still strips verbose transport endpoint");
        }
      }
    }
  }
});
