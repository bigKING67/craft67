#!/usr/bin/env node
// 导出只含运行所需文件的 skill 分发目录；验收样例、质量记录、测试与研究扫描件留在仓库。
// 用法：npm run pack:skill -- <目标目录>（目标须不存在，不覆盖）。
import { execSync } from "node:child_process";
import { cpSync, existsSync, lstatSync, mkdirSync, readdirSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const realRoot = realpathSync(root);
const target = process.argv[2];
if (!target) {
  console.error("用法：npm run pack:skill -- <目标目录>");
  process.exit(2);
}
// npm run 会把 cwd 切到仓库根；相对路径按用户执行命令时的目录解析。
const out = resolve(process.env.INIT_CWD ?? process.cwd(), target);
let outExists = false;
try {
  lstatSync(out);
  outExists = true;
} catch (error) {
  if (error?.code !== "ENOENT") throw error;
}
if (outExists) {
  console.error(`目标已存在，不覆盖：${out}`);
  process.exit(1);
}
let ancestor = dirname(out);
while (!existsSync(ancestor)) {
  const parent = dirname(ancestor);
  if (parent === ancestor) break;
  ancestor = parent;
}
const realOut = existsSync(ancestor)
  ? resolve(realpathSync(ancestor), relative(ancestor, out))
  : out;
if (
  out === root ||
  out.startsWith(`${root}${sep}`) ||
  realOut === realRoot ||
  realOut.startsWith(`${realRoot}${sep}`)
) {
  console.error(`目标不能位于仓库内：${out}`);
  process.exit(1);
}
function rejectIfSymlink(entryPath, relPath) {
  const st = lstatSync(entryPath);
  if (st.isSymbolicLink()) {
    console.error(`导出源包含符号链接，拒绝导出：${relPath}`);
    process.exit(1);
  }
  return st;
}

function assertNoSymlinksInTree(entryPath, relPath) {
  const st = rejectIfSymlink(entryPath, relPath);
  if (st.isDirectory()) {
    for (const name of readdirSync(entryPath)) {
      assertNoSymlinksInTree(join(entryPath, name), `${relPath}/${name}`);
    }
  }
}

function assertPathSegmentsSafe(relPath) {
  const segments = relPath.split("/");
  let current = root;
  let prefix = "";
  for (const segment of segments) {
    current = join(current, segment);
    prefix = prefix ? `${prefix}/${segment}` : segment;
    try {
      rejectIfSymlink(current, prefix);
    } catch (error) {
      if (error?.code === "ENOENT") return false;
      throw error;
    }
  }
  return true;
}

assertPathSegmentsSafe("docs/research");
const researchDocs = existsSync(join(root, "docs/research"))
  ? readdirSync(join(root, "docs/research"))
      .filter((name) => name.endsWith(".md"))
      .map((name) => `docs/research/${name}`)
  : [];

const preBuildInclude = [
  "SKILL.md",
  "README.md",
  "LICENSE",
  "THIRD_PARTY_NOTICES.md",
  "package.json",
  "package-lock.json",
  "tsconfig.json",
  "references",
  "src",
  "examples/birth.json",
  "examples/report.md",
  "examples/followups.md",
  // SKILL.md 链接研究索引；只带顶层说明文档，不带扫描图片与校勘数据。
  ...researchDocs,
];

const preMissing = [];
for (const rel of preBuildInclude) {
  if (!assertPathSegmentsSafe(rel)) {
    preMissing.push(rel);
  } else {
    assertNoSymlinksInTree(join(root, rel), rel);
  }
}
if (preMissing.length) {
  console.error(`缺少文件：${preMissing.join("、")}`);
  process.exit(1);
}

// 清空 dist 后按当前 src 重建，避免过期或已删除模块的产物进入分发包。
rmSync(join(root, "dist"), { recursive: true, force: true });
execSync("npm run build", { cwd: root, stdio: "inherit" });

const include = [
  ...preBuildInclude.slice(0, 9),
  "dist",
  ...preBuildInclude.slice(9),
];

// 全部清单项存在且无符号链接后才创建目标目录，失败时不留下半成品。
const missing = [];
for (const rel of include) {
  if (!assertPathSegmentsSafe(rel)) {
    missing.push(rel);
  } else {
    assertNoSymlinksInTree(join(root, rel), rel);
  }
}
if (missing.length) {
  console.error(`缺少文件：${missing.join("、")}`);
  process.exit(1);
}
mkdirSync(out, { recursive: true });
let bytes = 0;
const walk = (entryPath) => {
  const st = rejectIfSymlink(entryPath, relative(root, entryPath) || entryPath);
  return st.isDirectory()
    ? readdirSync(entryPath).reduce((sum, name) => sum + walk(join(entryPath, name)), 0)
    : st.size;
};
for (const rel of include) {
  const from = join(root, rel);
  mkdirSync(dirname(join(out, rel)), { recursive: true });
  cpSync(from, join(out, rel), {
    recursive: true,
    filter: (src) => {
      rejectIfSymlink(src, relative(root, src) || src);
      return true;
    },
  });
  bytes += walk(from);
}
writeFileSync(
  join(out, "PACKAGE-CONTENTS.md"),
  [
    "# 分发包内容",
    "",
    "由 `npm run pack:skill` 从完整仓库导出，只含运行与重新构建所需文件。安装：`npm ci --omit=dev`（重新构建需完整 `npm ci` 后 `npm run build`）。",
    "",
    "未包含：tests、examples/acceptance、docs/quality、docs/research 的扫描件与校勘数据、scripts。`references/acceptance.md` 等维护文档中指向这些路径的链接在分发包内不可用；维护与验收请使用完整仓库。",
    "",
    ...include.map((rel) => `- ${rel}`),
    "",
  ].join("\n"),
);
console.log(JSON.stringify({ out, entries: include.length, bytes }));
