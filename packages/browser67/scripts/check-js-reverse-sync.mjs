#!/usr/bin/env node

import { existsSync, readdirSync, statSync } from "node:fs";
import { dirname, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(__dirname, "..");
const retiredMirrorRoot = resolve(repoRoot, "docs/js-reverse");
const skillsRoot = resolve(repoRoot, "skills/js-reverse");
const REQUIRED_FILES = ["SKILL.md", "agents/openai.yaml"];

function listFiles(rootDir) {
  if (!existsSync(rootDir) || !statSync(rootDir).isDirectory()) {
    throw new Error(`missing directory: ${rootDir}`);
  }
  const rows = [];
  function walk(currentDir) {
    for (const entry of readdirSync(currentDir, { withFileTypes: true })) {
      const absolute = resolve(currentDir, entry.name);
      if (entry.isDirectory()) {
        walk(absolute);
        continue;
      }
      if (entry.isFile()) {
        rows.push(relative(rootDir, absolute).replaceAll("\\", "/"));
      }
    }
  }
  walk(rootDir);
  return rows.sort();
}

function run() {
  const skillsFiles = listFiles(skillsRoot);
  const skillsSet = new Set(skillsFiles);
  const missingRequired = REQUIRED_FILES.filter((file) => !skillsSet.has(file));
  const retiredMirrorPresent = existsSync(retiredMirrorRoot);
  const payload = {
    ok: missingRequired.length === 0 && !retiredMirrorPresent,
    skills_root: skillsRoot,
    file_count: skillsFiles.length,
    missing_required: missingRequired,
    retired_mirror_present: retiredMirrorPresent,
  };
  process.stdout.write(`${JSON.stringify(payload)}\n`);
  return payload.ok ? 0 : 1;
}

try {
  process.exitCode = run();
} catch (error) {
  process.stderr.write(`check-js-reverse-sync failed: ${String(error?.message ?? error)}\n`);
  process.exitCode = 1;
}
