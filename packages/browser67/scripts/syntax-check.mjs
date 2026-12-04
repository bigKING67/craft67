#!/usr/bin/env node

import { execFile } from "node:child_process";
import { readdirSync } from "node:fs";
import { availableParallelism } from "node:os";
import { dirname, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(__dirname, "..");
const ignoredDirs = new Set([".git", "node_modules"]);

function listMjsFiles(rootDir) {
  const rows = [];
  function walk(currentDir) {
    for (const entry of readdirSync(currentDir, { withFileTypes: true })) {
      if (entry.isDirectory()) {
        if (!ignoredDirs.has(entry.name)) {
          walk(resolve(currentDir, entry.name));
        }
        continue;
      }
      if (entry.isFile() && entry.name.endsWith(".mjs")) {
        rows.push(resolve(currentDir, entry.name));
      }
    }
  }
  walk(rootDir);
  return rows.sort();
}

function checkFileSyntax(file) {
  return new Promise((resolvePromise) => {
    execFile(
      process.execPath,
      ["--check", file],
      { cwd: repoRoot, encoding: "utf8" },
      (error, stdout, stderr) => {
        if (!error) {
          resolvePromise(null);
          return;
        }
        resolvePromise({
          file: relative(repoRoot, file),
          stdout: String(stdout ?? "").trim(),
          stderr: String(stderr ?? "").trim(),
        });
      },
    );
  });
}

async function run() {
  const files = listMjsFiles(repoRoot);
  const concurrency = Math.min(16, Math.max(4, availableParallelism()));
  const failures = [];
  let cursor = 0;

  async function worker() {
    while (cursor < files.length) {
      const index = cursor;
      cursor += 1;
      const failure = await checkFileSyntax(files[index]);
      if (failure) {
        failures.push(failure);
      }
    }
  }

  await Promise.all(
    Array.from({ length: Math.min(concurrency, files.length) }, () => worker()),
  );
  failures.sort((left, right) => left.file.localeCompare(right.file));
  const payload = {
    ok: failures.length === 0,
    checked: files.length,
    failures,
  };
  process.stdout.write(`${JSON.stringify(payload)}\n`);
  return payload.ok ? 0 : 1;
}

try {
  process.exitCode = await run();
} catch (error) {
  process.stderr.write(`syntax-check failed: ${String(error?.message ?? error)}\n`);
  process.exitCode = 1;
}
