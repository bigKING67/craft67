#!/usr/bin/env node
/**
 * Targeted mutation gate for browser67 security, tab-ownership, multi-instance,
 * auth-origin, and redaction invariants.
 *
 * Mutates an isolated temporary copy of the package, verifies every targeted
 * test/contract passes on unmutated code first, and confirms each security
 * mutation is killed. Never mutates the working tree or user ~/.browser67 state.
 */

import { spawn } from "node:child_process";
import {
  cpSync,
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const PACKAGE_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const EXCLUDED_TOP_LEVEL = new Set(["node_modules", "runtime", ".git", ".DS_Store"]);
const SETUP_ERROR_MARKERS = [
  "ERR_MODULE_NOT_FOUND",
  "ERR_INVALID_MODULE_SPECIFIER",
  "Cannot find package",
  "Cannot find module",
  "SyntaxError:",
];
const NODE_TESTS_RE = /^(?:#|ℹ)\s+tests\s+(\d+)$/m;
const NODE_PASS_RE = /^(?:#|ℹ)\s+pass\s+(\d+)$/m;
const NODE_FAIL_RE = /^(?:#|ℹ)\s+fail\s+(\d+)$/m;
const ANSI_ESCAPE_RE = /\u001b\[[0-9;]*m/g;
const DEFAULT_CONCURRENCY = 4;
const DEFAULT_TIMEOUT_MS = 60_000;

/**
 * @typedef {{
 *   id: string;
 *   path: string;
 *   target: string;
 *   replacement: string;
 *   command: string[];
 *   reason: string;
 * }} Mutant
 */

/** @type {readonly Mutant[]} */
const MUTANTS = Object.freeze([
  {
    id: "presentation_allow_current_window_without_adoption",
    path: "src/tab-workspace/presentation.mjs",
    target: '  if (requestedWindowPolicy === "current" && !explicitRemoteCdp && resolvedToTmwd) {\n',
    replacement: "  if (false) {\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^presentation rejects current window policy without explicit adoption$",
      "test/security-invariants.test.mjs",
    ],
    reason: "window_policy=current must fail closed and require explicit tab adoption",
  },
  {
    id: "presentation_allow_unconfirmed_foreground",
    path: "src/tab-workspace/presentation.mjs",
    target: '  if (focusPolicy === "foreground" && args.confirm_foreground !== true) {\n',
    replacement: "  if (false) {\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^presentation rejects foreground policy without confirm_foreground$",
      "test/security-invariants.test.mjs",
    ],
    reason: "focus_policy=foreground must require confirm_foreground=true",
  },
  {
    id: "presentation_allow_active_in_background_only",
    path: "src/tab-workspace/presentation.mjs",
    target: '  if (focusPolicy === "background_only" && args.active === true) {\n',
    replacement: "  if (false) {\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^presentation rejects active=true under background_only focus policy$",
      "test/security-invariants.test.mjs",
    ],
    reason: "active=true must fail closed under focus_policy=background_only",
  },
  {
    id: "reuse_allow_reusing_adopted_user_tab",
    path: "src/tab-workspace/reuse.mjs",
    target: '  if (record.ownership_origin === "user_adopted") return false;\n',
    replacement: "  if (false) return false;\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^reuse never selects a user_adopted tab as a normal managed tab$",
      "test/security-invariants.test.mjs",
    ],
    reason: "adopted user tabs must never be silently reused as agent-created tabs",
  },
  {
    id: "reuse_allow_reusing_user_window_when_dedicated",
    path: "src/tab-workspace/reuse.mjs",
    target: '    if (record.window_ownership !== "browser67_agent") return false;\n',
    replacement: "    if (false) return false;\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^reuse under dedicated policy never selects a tab outside browser67_agent window$",
      "test/security-invariants.test.mjs",
    ],
    reason: "dedicated window policy must not reuse tabs outside the browser67_agent window",
  },
  {
    id: "adoption_allow_unconfirmed_adopt",
    path: "src/tab-workspace/adoption.mjs",
    target: "  if (args.confirm_adopt !== true) {\n",
    replacement: "  if (false) {\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^adoptExisting rejects calls without confirm_adopt=true$",
      "test/security-invariants.test.mjs",
    ],
    reason: "adopt_existing must fail closed without confirm_adopt=true",
  },
  {
    id: "adoption_allow_unconfirmed_close_adopted",
    path: "src/tab-workspace/adoption.mjs",
    target: "  if (args.close_adopted !== true || args.confirm_close_adopted !== true) {\n",
    replacement: "  if (false) {\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^closeAdopted requires both close_adopted and confirm_close_adopted$",
      "test/security-invariants.test.mjs",
    ],
    reason: "close_adopted must require both close_adopted=true and confirm_close_adopted=true",
  },
  {
    id: "adoption_skip_token_target_mismatch",
    path: "src/tab-workspace/adoption.mjs",
    target: [
      "  if (",
      "    (requestedBrowserInstanceId && requestedBrowserInstanceId !== token.browser_instance_id)",
      "    || (requestedTabId && requestedTabId !== token.tab_id)",
      "  ) {",
      "",
    ].join("\n"),
    replacement: "  if (false) {\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^adoption token rejects mismatched browser_instance_id or tab_id without consuming token$",
      "test/security-invariants.test.mjs",
    ],
    reason: "adoption/close tokens must fail closed when browser_instance_id or tab_id drifts",
  },
  {
    id: "nav_guard_skip_out_of_band_suspend",
    path: "src/tab-workspace/navigation-guard.mjs",
    target: '    if (!authorized) {\n      return suspend("out_of_band_navigation", {\n',
    replacement: '    if (false) {\n      return suspend("out_of_band_navigation", {\n',
    command: ["node", "contracts/browser-content-core-contract.mjs"],
    reason: "out-of-band navigation on an adopted tab must suspend adoption",
  },
  {
    id: "nav_guard_skip_lease_or_ownership_change_suspend",
    path: "src/tab-workspace/navigation-guard.mjs",
    target: [
      "  if (",
      '    policy.ownership_generation !== String(record.ownership_generation ?? "")',
      '    || policy.lease_id !== String(record.lease_id ?? "")',
      "  ) {",
      "",
    ].join("\n"),
    replacement: "  if (false) {\n",
    command: ["node", "contracts/browser-content-core-contract.mjs"],
    reason: "ownership or lease generation drift must suspend an adopted tab",
  },
  {
    id: "hub_pick_ambiguous_multi_instance",
    path: "src/tmwd-hub/sessions.mjs",
    target: '  if (active.length > 1) {\n    throw browserInstanceError(\n      "AMBIGUOUS_TARGET",\n',
    replacement: '  if (active.length > 1) return active[0];\n  if (false) {\n    throw browserInstanceError(\n      "AMBIGUOUS_TARGET",\n',
    command: ["node", "contracts/browser67-hub-relay-contract.mjs"],
    reason: "multi-instance resolution without explicit browser_instance_id must fail closed",
  },
  {
    id: "hub_skip_unavailable_explicit_instance",
    path: "src/tmwd-hub/sessions.mjs",
    target: '    if (!active.includes(requested)) {\n      throw browserInstanceError(\n        "BROWSER_INSTANCE_UNAVAILABLE",\n',
    replacement: '    if (false) {\n      throw browserInstanceError(\n        "BROWSER_INSTANCE_UNAVAILABLE",\n',
    command: ["node", "contracts/browser67-hub-relay-contract.mjs"],
    reason: "explicit unavailable browser_instance_id must fail closed",
  },
  {
    id: "hub_skip_extension_instance_spoof_check",
    path: "src/tmwd-hub/relay.mjs",
    target: [
      "  if (socketInstanceId !== pending.browserInstanceId) return;",
      '  if (String(message.browser_instance_id ?? "").trim() !== pending.browserInstanceId) return;',
      "",
    ].join("\n"),
    replacement: "  if (false) return;\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^hub relay ignores cross-instance spoofed extension results$",
      "test/security-invariants.test.mjs",
    ],
    reason: "hub relay must ignore cross-instance spoofed extension results",
  },
  {
    id: "hub_allow_legacy_protocol_rev1_handshake",
    path: "src/tmwd-hub/extension-identity.mjs",
    target: "    || identity.protocol_revision < 2\n",
    replacement: "    || false\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^extension handshake rejects legacy protocol_revision below 2$",
      "test/security-invariants.test.mjs",
    ],
    reason: "extension handshake must reject protocol_revision < 2",
  },
  {
    id: "auth_allow_profile_dir_inside_repo",
    path: "src/auth/profile-store/paths.mjs",
    target: '  if (unsafeRoot) {\n    throw createToolError("INVALID_ARGUMENT", "login profile directory must be outside the repository", {\n',
    replacement: '  if (false) {\n    throw createToolError("INVALID_ARGUMENT", "login profile directory must be outside the repository", {\n',
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^auth profile dir rejects paths inside the repository$",
      "test/security-invariants.test.mjs",
    ],
    reason: "login profile storage must never be allowed inside the repository",
  },
  {
    id: "auth_allow_wildcard_origin",
    path: "src/auth/profile-store/validation.mjs",
    target: '  if (value.includes("*")) {\n    return { ok: false, origin: "", reason: "wildcard_origin_not_allowed" };\n  }\n',
    replacement: '  if (false) {\n    return { ok: false, origin: "", reason: "wildcard_origin_not_allowed" };\n  }\n',
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^auth origin validation rejects wildcard origins$",
      "test/security-invariants.test.mjs",
    ],
    reason: "auth profiles must reject wildcard origins",
  },
  {
    id: "auth_allow_non_http_origin",
    path: "src/auth/profile-store/validation.mjs",
    target: '  if (!["http:", "https:"].includes(url.protocol)) {\n    return { ok: false, origin: "", reason: "origin_protocol_not_allowed" };\n  }\n',
    replacement: '  if (false) {\n    return { ok: false, origin: "", reason: "origin_protocol_not_allowed" };\n  }\n',
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^auth origin validation rejects non-HTTP\\(S\\) schemes$",
      "test/security-invariants.test.mjs",
    ],
    reason: "auth profiles must reject non-HTTP(S) origins",
  },
  {
    id: "auth_allow_profile_id_traversal",
    path: "src/auth/profile-store/validation.mjs",
    target: '  if (value === "." || value === ".." || !/^[a-zA-Z0-9._-]+$/.test(value)) {\n',
    replacement: "  if (false) {\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^auth sanitizeProfileId rejects traversal and invalid characters$",
      "test/security-invariants.test.mjs",
    ],
    reason: "sanitizeProfileId must reject traversal or unsafe profile IDs",
  },
  {
    id: "auth_allow_cross_origin_explicit_profile",
    path: "src/auth/profile-store/resolution.mjs",
    target: '  if (!profile.allowed_origins.includes(normalizedOrigin)) {\n    return {\n      profile,\n      blocked_reason: "origin_not_allowed_for_profile",\n',
    replacement: '  if (false) {\n    return {\n      profile,\n      blocked_reason: "origin_not_allowed_for_profile",\n',
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^auth resolveProfileForOrigin blocks explicit profile on unallowed origin$",
      "test/security-invariants.test.mjs",
    ],
    reason: "explicit profile_id must still enforce exact-origin allowlist",
  },
  {
    id: "redaction_skip_url_query_scrub",
    path: "src/runtime/redaction.mjs",
    target: '    if (url.search.length > 1) {\n      for (const key of [...url.searchParams.keys()]) {\n        url.searchParams.set(key, "[REDACTED]");\n      }\n    }\n',
    replacement: "    if (false) {\n      void url;\n    }\n",
    command: ["node", "contracts/browser-content-core-contract.mjs"],
    reason: "redactUrl must redact URL query parameter values",
  },
  {
    id: "redaction_skip_bearer_scrub",
    path: "src/runtime/redaction.mjs",
    target: '  if (redacted.includes("B") || redacted.includes("b")) {\n    redacted = redacted.replace(BEARER_PATTERN, "[REDACTED]");\n  }\n',
    replacement: "  if (false) {\n    void BEARER_PATTERN;\n  }\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^redaction scrubs Bearer tokens inside plain non-sensitive fields$",
      "test/security-invariants.test.mjs",
    ],
    reason: "redactString must scrub Bearer tokens",
  },
  {
    id: "redaction_skip_sensitive_key_scrub",
    path: "src/runtime/redaction.mjs",
    target: "      if (!safeSensitiveMetadata) {\n        result[key] = redactedValue(item, rule.sensitiveReason);\n        continue;\n      }\n",
    replacement: "      if (false) {\n        result[key] = redactedValue(item, rule.sensitiveReason);\n        continue;\n      }\n",
    command: ["node", "contracts/browser-content-core-contract.mjs"],
    reason: "redactBrowserValue must redact sensitive keys such as password, cookie, and token",
  },
  {
    id: "redaction_leak_url_credentials",
    path: "src/runtime/redaction.mjs",
    target: '    if (url.username || url.password) {\n      if (url.username) {\n        url.username = "[REDACTED]";\n      }\n      if (url.password) {\n        url.password = "[REDACTED]";\n      }\n    }\n',
    replacement: "    if (false) {\n      void url;\n    }\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^property: redactUrl never leaks embedded URL credentials across randomized URLs$",
      "test/security-invariants.test.mjs",
    ],
    reason: "redactUrl must redact embedded Basic Auth username and password credentials",
  },
  {
    id: "nav_guard_accept_expired_authorization",
    path: "src/tab-workspace/navigation-guard.mjs",
    target: "    if (isAuthorizationExpired(record.navigation_authorized_until, now)) {\n",
    replacement: "    if (false) {\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^property: reconcileAdoptedNavigation enforces TTL expiry across randomized timestamps$",
      "test/security-invariants.test.mjs",
    ],
    reason: "reconcileAdoptedNavigation must fail closed when navigation_authorized_until has expired",
  },
  {
    id: "nav_guard_unsuspend_already_suspended",
    path: "src/tab-workspace/navigation-guard.mjs",
    target: "    if (record.suspended === true) {\n",
    replacement: "    if (false) {\n",
    command: [
      "node",
      "--test",
      "--test-name-pattern",
      "^reconcileAdoptedNavigation never unsuspends an already-suspended adopted tab$",
      "test/security-invariants.test.mjs",
    ],
    reason: "reconcileAdoptedNavigation must never silently clear suspended=true on an already-suspended adopted tab",
  },
]);

function copyPackageToSandbox(packageRoot, sandboxDir) {
  cpSync(packageRoot, sandboxDir, {
    recursive: true,
    filter: (sourcePath) => {
      const relative = path.relative(packageRoot, sourcePath);
      if (!relative) return true;
      const topSegment = relative.split(path.sep)[0];
      return !EXCLUDED_TOP_LEVEL.has(topSegment);
    },
  });
  const sourceNodeModules = path.join(packageRoot, "node_modules");
  const targetNodeModules = path.join(sandboxDir, "node_modules");
  if (existsSync(sourceNodeModules) && !existsSync(targetNodeModules)) {
    symlinkSync(
      sourceNodeModules,
      targetNodeModules,
      process.platform === "win32" ? "junction" : "dir",
    );
  }
}

function runCommand(command, cwd, env, timeoutMs = DEFAULT_TIMEOUT_MS) {
  return new Promise((resolve) => {
    const [bin, ...args] = command;
    const executable = bin === "node" ? process.execPath : bin;
    const child = spawn(executable, args, {
      cwd,
      env,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let stdout = "";
    let stderr = "";
    let timedOut = false;
    const timer = setTimeout(() => {
      timedOut = true;
      child.kill("SIGKILL");
    }, timeoutMs);
    child.stdout.on("data", (chunk) => {
      stdout += String(chunk);
    });
    child.stderr.on("data", (chunk) => {
      stderr += String(chunk);
    });
    child.on("close", (code) => {
      clearTimeout(timer);
      resolve({
        returncode: timedOut ? 124 : (code ?? 1),
        timedOut,
        stdout,
        stderr,
      });
    });
    child.on("error", (error) => {
      clearTimeout(timer);
      resolve({
        returncode: 1,
        timedOut: false,
        stdout,
        stderr: `${stderr}\n${error.message}`,
      });
    });
  });
}

function isNodeTestCommand(command) {
  return command.includes("--test");
}

function cleanNodeTestOutput(output) {
  return output.replace(ANSI_ESCAPE_RE, "").replaceAll("\r\n", "\n");
}

function parseNodeTestsRun(output) {
  const match = NODE_TESTS_RE.exec(cleanNodeTestOutput(output));
  return match ? Number(match[1]) : 0;
}

function parseNodeTestsPassed(output) {
  const match = NODE_PASS_RE.exec(cleanNodeTestOutput(output));
  return match ? Number(match[1]) : 0;
}

function parseNodeTestsFailed(output) {
  const match = NODE_FAIL_RE.exec(cleanNodeTestOutput(output));
  return match ? Number(match[1]) : 0;
}

function sandboxEnv(homeDir) {
  return {
    ...process.env,
    BROWSER67_HOME: homeDir,
    TMWD_BROWSER_MCP_HOME: homeDir,
  };
}

async function verifyBaseline(packageRoot, uniqueCommands) {
  const tmpBase = mkdtempSync(path.join(os.tmpdir(), "b67-mut-baseline-"));
  const sandboxDir = path.join(tmpBase, "pkg");
  const homeDir = path.join(tmpBase, "home");
  mkdirSync(homeDir, { recursive: true });
  try {
    copyPackageToSandbox(packageRoot, sandboxDir);
    const failures = [];
    let commandsPassed = 0;
    for (const command of uniqueCommands) {
      const outcome = await runCommand(command, sandboxDir, sandboxEnv(homeDir));
      const combined = `${outcome.stdout}\n${outcome.stderr}`;
      const nodeTest = isNodeTestCommand(command);
      const testsRun = nodeTest ? parseNodeTestsRun(combined) : 1;
      const testsPassed = nodeTest ? parseNodeTestsPassed(combined) : 1;
      const ok = !outcome.timedOut && outcome.returncode === 0 && (!nodeTest || (testsRun >= 1 && testsPassed >= 1));
      if (!ok) {
        failures.push({
          command: command.join(" "),
          returncode: outcome.returncode,
          timed_out: outcome.timedOut,
          tests_run: testsRun,
          output_tail: combined.trim().slice(-500),
        });
      } else {
        commandsPassed += 1;
      }
    }
    return {
      ok: failures.length === 0,
      commands_expected: uniqueCommands.length,
      commands_passed: commandsPassed,
      failures,
    };
  } finally {
    rmSync(tmpBase, { recursive: true, force: true });
  }
}

async function runMutant(packageRoot, mutant) {
  const started = performance.now();
  const tmpBase = mkdtempSync(path.join(os.tmpdir(), `b67-mut-${mutant.id.slice(0, 20)}-`));
  const sandboxDir = path.join(tmpBase, "pkg");
  const homeDir = path.join(tmpBase, "home");
  mkdirSync(homeDir, { recursive: true });
  try {
    copyPackageToSandbox(packageRoot, sandboxDir);
    const targetFile = path.join(sandboxDir, mutant.path);
    if (!existsSync(targetFile)) {
      return {
        id: mutant.id,
        path: mutant.path,
        command: mutant.command.join(" "),
        status: "invalid",
        error: `target file missing: ${mutant.path}`,
      };
    }
    const source = readFileSync(targetFile, "utf8").replaceAll("\r\n", "\n");
    const occurrences = source.split(mutant.target).length - 1;
    if (occurrences !== 1) {
      return {
        id: mutant.id,
        path: mutant.path,
        command: mutant.command.join(" "),
        status: "invalid",
        error: `expected exactly 1 occurrence of target snippet, found ${occurrences}`,
      };
    }
    writeFileSync(targetFile, source.replace(mutant.target, mutant.replacement), "utf8");
    const outcome = await runCommand(mutant.command, sandboxDir, sandboxEnv(homeDir));
    const combined = `${outcome.stdout}\n${outcome.stderr}`;
    const durationSeconds = Number(((performance.now() - started) / 1000).toFixed(3));
    const nodeTest = isNodeTestCommand(mutant.command);
    const testsRun = nodeTest ? parseNodeTestsRun(combined) : 1;
    const testsFailed = nodeTest ? parseNodeTestsFailed(combined) : (outcome.returncode === 0 ? 0 : 1);
    const hasSetupError = SETUP_ERROR_MARKERS.some((marker) => combined.includes(marker));
    if (outcome.timedOut || hasSetupError || (nodeTest && testsRun < 1)) {
      return {
        id: mutant.id,
        path: mutant.path,
        command: mutant.command.join(" "),
        status: "invalid",
        returncode: outcome.returncode,
        tests_run: testsRun,
        duration_seconds: durationSeconds,
        error: outcome.timedOut ? "test timed out" : "test harness failed to execute mutant cleanly",
        output_tail: combined.trim().slice(-400),
      };
    }
    if (outcome.returncode !== 0 && (!nodeTest || testsFailed >= 1)) {
      return {
        id: mutant.id,
        path: mutant.path,
        command: mutant.command.join(" "),
        status: "killed",
        returncode: outcome.returncode,
        tests_run: testsRun,
        duration_seconds: durationSeconds,
      };
    }
    return {
      id: mutant.id,
      path: mutant.path,
      command: mutant.command.join(" "),
      status: "survived",
      returncode: outcome.returncode,
      tests_run: testsRun,
      duration_seconds: durationSeconds,
      reason: mutant.reason,
    };
  } finally {
    rmSync(tmpBase, { recursive: true, force: true });
  }
}

async function runWithConcurrency(items, concurrency, worker) {
  const results = new Array(items.length);
  let nextIndex = 0;
  async function loop() {
    while (nextIndex < items.length) {
      const current = nextIndex;
      nextIndex += 1;
      results[current] = await worker(items[current]);
    }
  }
  const count = Math.max(1, Math.min(concurrency, items.length));
  await Promise.all(Array.from({ length: count }, () => loop()));
  return results;
}

async function evaluateMutants(options = {}) {
  const packageRoot = options.packageRoot ?? PACKAGE_ROOT;
  const selectedIds = options.selectedIds ?? null;
  const concurrency = options.concurrency ?? DEFAULT_CONCURRENCY;
  const started = performance.now();
  const mutants = selectedIds && selectedIds.length > 0
    ? MUTANTS.filter((mutant) => selectedIds.includes(mutant.id))
    : [...MUTANTS];
  const commandMap = new Map();
  for (const mutant of mutants) {
    commandMap.set(mutant.command.join("\0"), mutant.command);
  }
  const uniqueCommands = [...commandMap.values()];
  const baseline = await verifyBaseline(packageRoot, uniqueCommands);
  if (!baseline.ok) {
    return {
      schema: "browser67.mutation-check.v1",
      ok: false,
      error: "baseline tests failed on unmutated code",
      baseline,
      total: mutants.length,
      killed: 0,
      survived: [],
      invalid: mutants.map((mutant) => mutant.id),
      kill_rate: 0,
      duration_seconds: Number(((performance.now() - started) / 1000).toFixed(3)),
      results: [],
    };
  }
  const results = await runWithConcurrency(
    mutants,
    concurrency,
    (mutant) => runMutant(packageRoot, mutant),
  );
  const killed = results.filter((item) => item.status === "killed");
  const survived = results.filter((item) => item.status === "survived").map((item) => item.id);
  const invalid = results.filter((item) => item.status === "invalid").map((item) => item.id);
  const total = results.length;
  return {
    schema: "browser67.mutation-check.v1",
    ok: total > 0 && survived.length === 0 && invalid.length === 0,
    baseline_commands_passed: baseline.commands_passed,
    total,
    killed: killed.length,
    survived,
    invalid,
    kill_rate: total ? Number((killed.length / total).toFixed(4)) : 0,
    duration_seconds: Number(((performance.now() - started) / 1000).toFixed(3)),
    results,
  };
}

function parseCliArgs(argv) {
  const selectedIds = [];
  let listOnly = false;
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === "--list") {
      listOnly = true;
    } else if (arg === "--mutant" && index + 1 < argv.length) {
      selectedIds.push(argv[index + 1]);
      index += 1;
    }
  }
  return { listOnly, selectedIds };
}

async function main() {
  const { listOnly, selectedIds } = parseCliArgs(process.argv.slice(2));
  if (listOnly) {
    process.stdout.write(`${JSON.stringify(
      MUTANTS.map((mutant) => ({
        id: mutant.id,
        path: mutant.path,
        command: mutant.command.join(" "),
        reason: mutant.reason,
      })),
      null,
      2,
    )}\n`);
    return 0;
  }
  const report = await evaluateMutants({ selectedIds });
  process.stdout.write(`${JSON.stringify(report, null, 2)}\n`);
  return report.ok ? 0 : 1;
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  main().then((code) => {
    process.exitCode = code;
  }).catch((error) => {
    process.stderr.write(`mutation-check failed: ${error instanceof Error ? error.stack : String(error)}\n`);
    process.exitCode = 1;
  });
}

export {
  MUTANTS,
  evaluateMutants,
};
