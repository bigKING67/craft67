import { randomUUID } from "node:crypto";
import { readFile, readdir, stat } from "node:fs/promises";
import path from "node:path";

import { resolveBrowser67HomePath } from "../paths/home.mjs";

const RUN_SCHEMA_VERSION = "browser67.run.v2";
const RUN_INDEX_SCHEMA_VERSION = "browser67.run-index.v1";
const RUN_INDEX_META_SCHEMA_VERSION = "browser67.run-index-meta.v1";
const DEFAULT_RUN_ROOT = path.join(resolveBrowser67HomePath(), "runtime", "runs");

function configuredRunRoot() {
  return path.resolve(process.env.BROWSER_STRUCTURED_RUN_ROOT || DEFAULT_RUN_ROOT);
}

function safeSegment(value, fallback = "default") {
  const normalized = String(value ?? "").trim().replace(/[^a-zA-Z0-9_.-]/g, "_");
  if (!normalized || /^\.+$/.test(normalized)) return fallback;
  return normalized;
}

function assertPathWithinRoot(rootDir, targetPath, label = "path") {
  const resolvedRoot = path.resolve(rootDir);
  const resolvedTarget = path.resolve(targetPath);
  const relative = path.relative(resolvedRoot, resolvedTarget);
  if (
    !relative
    || relative === "."
    || relative === ".."
    || relative.startsWith(`..${path.sep}`)
    || path.isAbsolute(relative)
  ) {
    throw new Error(`${label} escapes root directory: ${resolvedTarget}`);
  }
  return resolvedTarget;
}

function resolveRunGroup(args = {}) {
  return safeSegment(args.workspace_key ?? args.task_id ?? args.group ?? "default");
}

function makeRunId(args = {}, now = new Date()) {
  const raw = String(args.run_id ?? "").trim();
  if (raw) {
    const safe = safeSegment(raw, "");
    if (safe) return safe;
  }
  const stamp = now.toISOString().replace(/[-:.]/g, "");
  return `${stamp}-${randomUUID().slice(0, 8)}`;
}

async function readJsonIfExists(filePath) {
  try {
    return JSON.parse(await readFile(filePath, "utf8"));
  } catch (error) {
    if (error?.code === "ENOENT") return null;
    throw error;
  }
}

function indexRecord(run, revision = 1) {
  return {
    schema_version: RUN_INDEX_SCHEMA_VERSION,
    revision,
    run_id: String(run.run_id ?? ""),
    group: String(run.group ?? ""),
    run_dir: String(run.run_dir ?? ""),
    status: String(run.status ?? "unknown"),
    created_at: String(run.created_at ?? ""),
    updated_at: String(run.updated_at ?? ""),
    finished_at: run.finished_at ?? null,
    title: String(run.title ?? ""),
  };
}

function compactIndexRecord(record) {
  return {
    run_id: record.run_id,
    run_dir: record.run_dir,
    status: record.status,
    created_at: record.created_at,
    updated_at: record.updated_at,
    finished_at: record.finished_at,
    title: record.title,
  };
}

async function directoryUpdatedAt(directory) {
  const info = await stat(directory).catch(() => null);
  return info?.mtime?.toISOString?.() ?? "";
}

async function readCachedIndexMeta(cache, group, metaPath) {
  const cached = cache.get(group);
  if (cached) {
    const info = await stat(metaPath, { bigint: true }).catch(() => null);
    if (info && info.mtimeNs === cached.mtimeNs && info.size === cached.size) {
      return cached.meta;
    }
    cache.delete(group);
  }
  const meta = await readJsonIfExists(metaPath);
  if (meta?.schema_version === RUN_INDEX_META_SCHEMA_VERSION) {
    const info = await stat(metaPath, { bigint: true }).catch(() => null);
    if (info) cache.set(group, { meta, mtimeNs: info.mtimeNs, size: info.size });
  }
  return meta;
}

async function storeCachedIndexMeta(cache, group, metaPath, meta) {
  const info = await stat(metaPath, { bigint: true }).catch(() => null);
  if (info) cache.set(group, { meta, mtimeNs: info.mtimeNs, size: info.size });
  else cache.delete(group);
}

async function isRunLikeDirectory(runDir) {
  const entries = await readdir(runDir, { withFileTypes: true }).catch((error) => {
    if (error?.code === "ENOENT" || error?.code === "EACCES") return [];
    throw error;
  });
  const names = new Set(entries.map((entry) => entry.name));
  return names.has("artifacts")
    || names.has("events.ndjson")
    || names.has("jobs")
    || names.has("logs");
}

function addStorageUsage(storage, usage, kind) {
  storage.bytes += usage.bytes;
  storage.entries += usage.entries;
  storage.files += usage.files;
  storage.directories += usage.directories;
  storage.unreadable_count += usage.unreadable_count;
  if (kind === "untracked") storage.untracked_run_bytes += usage.bytes;
  else storage.indexed_run_bytes += usage.bytes;
}

export {
  DEFAULT_RUN_ROOT,
  RUN_INDEX_META_SCHEMA_VERSION,
  RUN_INDEX_SCHEMA_VERSION,
  RUN_SCHEMA_VERSION,
  addStorageUsage,
  assertPathWithinRoot,
  compactIndexRecord,
  configuredRunRoot,
  directoryUpdatedAt,
  indexRecord,
  isRunLikeDirectory,
  makeRunId,
  readCachedIndexMeta,
  readJsonIfExists,
  resolveRunGroup,
  safeSegment,
  storeCachedIndexMeta,
};
