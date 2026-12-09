#!/usr/bin/env node

import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { availableParallelism, tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { resolveTier, tiers } from "./verification/manifest.mjs";

const DEFAULT_MAX_WORKERS = 4;

function defaultWorkers() {
  const cpuCount = typeof availableParallelism === "function" ? availableParallelism() : 4;
  return Math.max(1, Math.min(DEFAULT_MAX_WORKERS, cpuCount));
}

function parseArgs(argv = []) {
  const args = { tier: "fast", changed: false, list: false, json: false, workers: defaultWorkers() };
  for (let index = 0; index < argv.length; index += 1) {
    const token = String(argv[index] ?? "");
    if (token === "--tier") {
      args.tier = String(argv[index + 1] ?? "").trim();
      if (!args.tier) throw new Error("--tier requires a value");
      index += 1;
      continue;
    }
    if (token === "--workers") {
      const raw = Number(argv[index + 1]);
      if (!Number.isInteger(raw) || raw < 1 || raw > 16) {
        throw new Error("--workers requires an integer between 1 and 16");
      }
      args.workers = raw;
      index += 1;
      continue;
    }
    if (token === "--changed") {
      args.changed = true;
      continue;
    }
    if (token === "--list" || token === "--dry-run") {
      args.list = true;
      continue;
    }
    if (token === "--json") {
      args.json = true;
      continue;
    }
    if (token === "--help" || token === "-h") {
      args.help = true;
      continue;
    }
    if (token) throw new Error(`unknown argument: ${token}`);
  }
  return args;
}

function usage() {
  return [
    "Usage: node scripts/run-verification.mjs --tier <tier> [--workers <1-16>] [--changed] [--list] [--json]",
    "",
    `Tiers: ${Object.keys(tiers).join(", ")}`,
  ].join("\n");
}

function changedPaths() {
  const result = spawnSync("git", ["-c", "status.relativePaths=true", "status", "--short", "--untracked-files=all", "--", "."], {
    cwd: process.cwd(),
    encoding: "utf8",
  });
  if (result.status !== 0) throw new Error(String(result.stderr || result.stdout || "git status failed"));
  return String(result.stdout ?? "")
    .split("\n")
    .filter(Boolean)
    .map((line) => line.slice(3).trim())
    .map((file) => file.includes(" -> ") ? file.split(" -> ").at(-1) : file)
    .filter(Boolean);
}

function globRegex(pattern) {
  const tokens = String(pattern).split("**");
  const source = tokens.map((token) => token
    .replace(/[.+?^${}()|[\]\\]/g, "\\$&")
    .replace(/\*/g, "[^/]*"))
    .join(".*");
  return new RegExp(`^${source}$`);
}

function entryMatchesPaths(entry, paths) {
  const patterns = entry.changed_paths ?? [];
  return paths.some((file) => patterns.some((pattern) => globRegex(pattern).test(file)));
}

function commandWithPlaceholders(entry, context) {
  return entry.command.map((part) => String(part).replaceAll("{managed_baseline}", context.managed_baseline));
}

function resolveSpawnInvocation(command, args = [], options = {}) {
  const platform = String(options.platform ?? process.platform);
  const env = options.env ?? process.env;
  const execPath = String(options.exec_path ?? process.execPath);
  if (platform !== "win32" || command !== "npm") {
    return { command, args, strategy: "direct" };
  }
  const npmExecPath = String(env.npm_execpath ?? "").trim();
  if (npmExecPath) {
    return {
      command: execPath,
      args: [npmExecPath, ...args],
      strategy: "npm_execpath",
    };
  }
  const commandShell = String(env.ComSpec ?? env.COMSPEC ?? "").trim() || "cmd.exe";
  return {
    command: commandShell,
    args: ["/d", "/s", "/c", "npm.cmd", ...args],
    strategy: "windows_command_shell",
  };
}

function spawnResultExitCode(result = {}) {
  if (result.error || result.signal) return 1;
  if (result.status === 0) return 0;
  if (Number.isInteger(result.status) && result.status > 0) return result.status;
  return 1;
}

function spawnFailureDetails(result = {}, invocation = {}) {
  const details = [
    `strategy=${String(invocation.strategy ?? "unknown")}`,
    `status=${result.status === null || result.status === undefined ? "null" : String(result.status)}`,
  ];
  if (result.signal) details.push(`signal=${String(result.signal)}`);
  if (result.error) {
    const errorCode = String(result.error.code ?? result.error.name ?? "spawn_error");
    details.push(`spawn_error=${errorCode}:${String(result.error.message ?? result.error)}`);
  }
  return details.join(" ");
}

function verificationPlan(options = {}) {
  let selected = resolveTier(options.tier ?? "fast");
  const paths = options.changed ? changedPaths() : [];
  if (options.changed) selected = selected.filter((entry) => entryMatchesPaths(entry, paths));
  return {
    tier: options.tier ?? "fast",
    purpose: tiers[options.tier ?? "fast"]?.purpose ?? "",
    changed: options.changed === true,
    changed_paths: paths,
    entries: selected,
  };
}

function runVerification(options = {}) {
  const plan = verificationPlan(options);
  if (options.list) {
    return { ok: true, executed: false, ...plan };
  }
  const tempDir = mkdtempSync(path.join(tmpdir(), "browser67-gate-"));
  const context = { managed_baseline: path.join(tempDir, "managed-tabs-baseline.json") };
  const completed = [];
  try {
    for (const entry of plan.entries) {
      const [command, ...args] = commandWithPlaceholders(entry, context);
      process.stdout.write(`\n>>> [${entry.id}] ${entry.label}\n`);
      const invocation = resolveSpawnInvocation(command, args);
      const result = spawnSync(invocation.command, invocation.args, {
        cwd: process.cwd(),
        env: process.env,
        stdio: "inherit",
      });
      const exitCode = spawnResultExitCode(result);
      if (exitCode !== 0) {
        process.stderr.write(
          `verification failed at: ${entry.id} (${spawnFailureDetails(result, invocation)})\n`,
        );
        return {
          ok: false,
          executed: true,
          ...plan,
          completed,
          failed: entry.id,
          exit_code: exitCode,
        };
      }
      completed.push(entry.id);
    }
    process.stdout.write(`\nverification tier ${plan.tier} ok (${completed.length} steps)\n`);
    return { ok: true, executed: true, ...plan, completed, exit_code: 0 };
  } finally {
    rmSync(tempDir, { recursive: true, force: true });
  }
}

function serializablePlan(result) {
  return {
    ...result,
    entries: result.entries.map((entry) => ({
      id: entry.id,
      command: entry.command,
      label: entry.label,
      changed_paths: entry.changed_paths,
      requirements: entry.requirements,
    })),
  };
}

function partitionExecutionBatches(entries = [], workers = 1) {
  const batches = [];
  if (workers <= 1) {
    for (const entry of entries) batches.push({ parallel: false, entries: [entry] });
    return batches;
  }
  let currentParallel = [];
  for (const entry of entries) {
    if (entry.parallel_safe === true) {
      currentParallel.push(entry);
    } else {
      if (currentParallel.length > 0) {
        batches.push({ parallel: currentParallel.length > 1, entries: currentParallel });
        currentParallel = [];
      }
      batches.push({ parallel: false, entries: [entry] });
    }
  }
  if (currentParallel.length > 0) {
    batches.push({ parallel: currentParallel.length > 1, entries: currentParallel });
  }
  return batches;
}

function runCommandBuffered(invocation) {
  return new Promise((resolvePromise) => {
    const child = spawn(invocation.command, invocation.args, {
      cwd: process.cwd(),
      env: process.env,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let stdout = "";
    let stderr = "";
    let spawnError = null;
    child.stdout?.on("data", (chunk) => {
      stdout += String(chunk);
    });
    child.stderr?.on("data", (chunk) => {
      stderr += String(chunk);
    });
    child.on("error", (error) => {
      spawnError = error;
    });
    child.on("close", (status, signal) => {
      resolvePromise({
        status,
        signal,
        error: spawnError,
        stdout,
        stderr,
      });
    });
  });
}

async function runParallelBatch(entries, context, workers) {
  const outcomes = new Array(entries.length);
  let nextIndex = 0;
  let stopScheduling = false;

  async function worker() {
    while (!stopScheduling) {
      const idx = nextIndex;
      nextIndex += 1;
      if (idx >= entries.length) return;
      const entry = entries[idx];
      const [command, ...args] = commandWithPlaceholders(entry, context);
      const invocation = resolveSpawnInvocation(command, args);
      const result = await runCommandBuffered(invocation);
      const exitCode = spawnResultExitCode(result);
      outcomes[idx] = { entry, invocation, result, exitCode };
      if (exitCode !== 0) {
        stopScheduling = true;
      }
    }
  }

  const count = Math.max(1, Math.min(workers, entries.length));
  await Promise.all(Array.from({ length: count }, () => worker()));
  return outcomes;
}

async function runVerificationAsync(options = {}) {
  const plan = verificationPlan(options);
  if (options.list) {
    return { ok: true, executed: false, ...plan };
  }
  const workers = Math.max(1, Number.isInteger(options.workers) ? options.workers : defaultWorkers());
  const tempDir = mkdtempSync(path.join(tmpdir(), "browser67-gate-"));
  const context = { managed_baseline: path.join(tempDir, "managed-tabs-baseline.json") };
  const completed = [];
  try {
    const batches = partitionExecutionBatches(plan.entries, workers);
    for (const batch of batches) {
      if (!batch.parallel) {
        for (const entry of batch.entries) {
          const [command, ...args] = commandWithPlaceholders(entry, context);
          process.stdout.write(`\n>>> [${entry.id}] ${entry.label}\n`);
          const invocation = resolveSpawnInvocation(command, args);
          const result = spawnSync(invocation.command, invocation.args, {
            cwd: process.cwd(),
            env: process.env,
            stdio: "inherit",
          });
          const exitCode = spawnResultExitCode(result);
          if (exitCode !== 0) {
            process.stderr.write(
              `verification failed at: ${entry.id} (${spawnFailureDetails(result, invocation)})\n`,
            );
            return {
              ok: false,
              executed: true,
              ...plan,
              completed,
              failed: entry.id,
              exit_code: exitCode,
            };
          }
          completed.push(entry.id);
        }
        continue;
      }
      const outcomes = await runParallelBatch(batch.entries, context, workers);
      for (const outcome of outcomes) {
        if (!outcome) continue;
        process.stdout.write(`\n>>> [${outcome.entry.id}] ${outcome.entry.label}\n`);
        if (outcome.result.stdout) process.stdout.write(outcome.result.stdout);
        if (outcome.result.stderr) process.stderr.write(outcome.result.stderr);
        if (outcome.exitCode !== 0) {
          process.stderr.write(
            `verification failed at: ${outcome.entry.id} (${spawnFailureDetails(outcome.result, outcome.invocation)})\n`,
          );
          return {
            ok: false,
            executed: true,
            ...plan,
            completed,
            failed: outcome.entry.id,
            exit_code: outcome.exitCode,
          };
        }
        completed.push(outcome.entry.id);
      }
    }
    process.stdout.write(`\nverification tier ${plan.tier} ok (${completed.length} steps)\n`);
    return { ok: true, executed: true, ...plan, completed, exit_code: 0 };
  } finally {
    rmSync(tempDir, { recursive: true, force: true });
  }
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    process.stdout.write(`${usage()}\n`);
    return 0;
  }
  const result = await runVerificationAsync(args);
  if (args.json) process.stdout.write(`${JSON.stringify(serializablePlan(result))}\n`);
  return result.ok ? 0 : result.exit_code ?? 1;
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  main().then((code) => {
    process.exitCode = code;
  }).catch((error) => {
    process.stderr.write(`verification runner failed: ${String(error?.stack ?? error)}\n`);
    process.exitCode = 1;
  });
}

export {
  changedPaths,
  entryMatchesPaths,
  parseArgs,
  partitionExecutionBatches,
  resolveSpawnInvocation,
  runVerification,
  runVerificationAsync,
  spawnFailureDetails,
  spawnResultExitCode,
  verificationPlan,
};
