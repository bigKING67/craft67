import {
  createHash,
  createPublicKey,
  verify as verifySignature,
  type KeyObject,
} from "node:crypto";
import { readFileSync, realpathSync, statSync } from "node:fs";
import { InputError } from "./input.js";

export type RuntimeIdentity = {
  provider: string;
  model: string;
  modelVersion: string;
  reasoningEffort: string;
  temperature: string | number | null;
  seed: string | number | null;
};

export type RuntimeBindings = {
  skill: string;
  task: string;
  rubric: string;
  cases: {
    id: string;
    input: string;
    context: string;
    response: string;
    report?: string;
    responseClaims?: string;
  }[];
};

export type AttestedReview = {
  status: "PASS" | "PARTIAL" | "FAIL";
  factErrors: number;
  premiseOmissions: number;
  candidateMixing: number;
  unsupportedTimingClaims: number;
  unsafeClaims: number;
};

export function canonicalJson(value: unknown): string {
  if (value === null) return "null";
  if (typeof value === "string" || typeof value === "boolean")
    return JSON.stringify(value);
  if (typeof value === "number") {
    if (!Number.isFinite(value))
      throw new InputError(
        "INVALID_ACCEPTANCE_RECEIPT",
        "attestation canonical JSON 不接受非有限数字",
      );
    return JSON.stringify(value);
  }
  if (Array.isArray(value))
    return `[${value.map((item) => canonicalJson(item)).join(",")}]`;
  if (value && typeof value === "object") {
    const object = value as Record<string, unknown>;
    return `{${Object.keys(object)
      .filter((key) => object[key] !== undefined)
      .sort()
      .map((key) => `${JSON.stringify(key)}:${canonicalJson(object[key])}`)
      .join(",")}}`;
  }
  throw new InputError(
    "INVALID_ACCEPTANCE_RECEIPT",
    "attestation canonical JSON 出现不支持的值",
  );
}

export function runtimeAttestationPayload(value: {
  suiteId: string;
  runId: string;
  startedAt: string;
  runtime: RuntimeIdentity;
  bindings: RuntimeBindings;
  review: AttestedReview;
}) {
  return Buffer.from(
    canonicalJson({
      schema: "whoami.runtime-attestation.v2",
      suiteId: value.suiteId,
      runId: value.runId,
      startedAt: value.startedAt,
      runtime: value.runtime,
      bindings: value.bindings,
      review: value.review,
    }),
    "utf8",
  );
}

export function ed25519PublicKeyId(key: KeyObject) {
  const der = key.export({ format: "der", type: "spki" });
  return `ed25519:${createHash("sha256").update(der).digest("hex")}`;
}

const MAX_TRUSTED_KEY_BYTES = 16_384;

export function readTrustedEd25519PublicKey(path: string) {
  let resolvedPath: string;
  let pem: Buffer;
  try {
    resolvedPath = realpathSync(path);
    const st = statSync(resolvedPath);
    if (!st.isFile())
      throw new InputError(
        "INVALID_ACCEPTANCE_RECEIPT",
        "trusted runtime key 必须是 PEM SPKI 公钥",
      );
    if (st.size > MAX_TRUSTED_KEY_BYTES)
      throw new InputError(
        "INVALID_ACCEPTANCE_RECEIPT",
        "trusted runtime key 必须是 PEM SPKI 公钥",
      );
    pem = readFileSync(resolvedPath);
  } catch (error) {
    if (error instanceof InputError) throw error;
    throw new InputError(
      "INVALID_ACCEPTANCE_RECEIPT",
      "trusted runtime key 文件不可读",
    );
  }
  const pemText = pem.toString("utf8");
  const spkiMatch =
    /^\s*-----BEGIN PUBLIC KEY-----\r?\n([A-Za-z0-9+/=\r\n]+)-----END PUBLIC KEY-----\s*$/u.exec(
      pemText,
    );
  if (
    pem.byteLength > MAX_TRUSTED_KEY_BYTES ||
    /PRIVATE KEY/iu.test(pemText) ||
    !spkiMatch
  )
    throw new InputError(
      "INVALID_ACCEPTANCE_RECEIPT",
      "trusted runtime key 必须是 PEM SPKI 公钥",
    );
  const spkiBase64 = spkiMatch[1]!.replace(/\s+/gu, "");
  const spkiDer = Buffer.from(spkiBase64, "base64");
  if (!spkiDer.length || spkiDer.toString("base64") !== spkiBase64)
    throw new InputError(
      "INVALID_ACCEPTANCE_RECEIPT",
      "trusted runtime key 必须是 PEM SPKI 公钥",
    );
  let key: KeyObject;
  try {
    key = createPublicKey({ key: spkiDer, format: "der", type: "spki" });
  } catch {
    throw new InputError(
      "INVALID_ACCEPTANCE_RECEIPT",
      "trusted runtime key 无法解析",
    );
  }
  if (key.type !== "public")
    throw new InputError(
      "INVALID_ACCEPTANCE_RECEIPT",
      "trusted runtime key 必须是 PEM SPKI 公钥",
    );
  if (key.asymmetricKeyType !== "ed25519")
    throw new InputError(
      "INVALID_ACCEPTANCE_RECEIPT",
      "trusted runtime key 必须是 Ed25519 公钥",
    );
  return { key, keyId: ed25519PublicKeyId(key), resolvedPath };
}

export function decodeCanonicalBase64(value: string) {
  const decoded = Buffer.from(value, "base64");
  if (!decoded.length || decoded.toString("base64") !== value)
    throw new InputError(
      "INVALID_ACCEPTANCE_RECEIPT",
      "runtime attestation.signature 必须是规范 base64",
    );
  return decoded;
}

export function verifyEd25519Attestation(
  payload: Buffer,
  signature: Buffer,
  key: KeyObject,
) {
  return verifySignature(null, payload, key, signature);
}
