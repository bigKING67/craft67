import { randomUUID } from "node:crypto";
import { chmod, rename, unlink, writeFile } from "node:fs/promises";
import path from "node:path";

import {
  PRIVATE_FILE_MODE,
  ensurePrivateDirectory,
} from "./private-path.mjs";

/**
 * @param {string} filePath
 * @param {string | Uint8Array} content
 * @param {import("node:fs").WriteFileOptions} [options]
 */
async function atomicWriteFile(filePath, content, options = "utf8") {
  const resolved = path.resolve(filePath);
  const tempPath = `${resolved}.${process.pid}.${randomUUID().slice(0, 8)}.tmp`;
  await ensurePrivateDirectory(path.dirname(resolved));
  const writeOptions = typeof options === "string"
    ? { encoding: options, mode: PRIVATE_FILE_MODE }
    : { ...(options ?? {}), mode: PRIVATE_FILE_MODE };
  try {
    await writeFile(tempPath, content, writeOptions);
    await chmod(tempPath, PRIVATE_FILE_MODE);
    await rename(tempPath, resolved);
  } catch (error) {
    await unlink(tempPath).catch(() => {});
    throw error;
  }
}

async function atomicWriteJson(filePath, payload) {
  await atomicWriteFile(filePath, `${JSON.stringify(payload, null, 2)}\n`, "utf8");
}

export {
  atomicWriteFile,
  atomicWriteJson,
};
