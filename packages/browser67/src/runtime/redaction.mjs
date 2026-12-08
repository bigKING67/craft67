import { createHash } from "node:crypto";

const SENSITIVE_KEY = /(?:^|[_-])(?:password|passwd|pwd|secret|access[_-]?token|refresh[_-]?token|id[_-]?token|auth[_-]?token|oauth[_-]?token|session[_-]?token|bearer[_-]?token|api[_-]?key|authorization|cookie|session[_-]?secret|otp|one[_-]?time|mfa|oauth[_-]?code|private[_-]?key)(?:$|[_-])/i;
const SAFE_SENSITIVE_DESCRIPTOR_KEY = /_(?:selector|selectors|source|warning|reason|status|method|kind|type)$/i;
const SAFE_COUNT_KEY = /(?:^has_|_(?:length|count|present|redacted)$)/i;
const BEARER_PATTERN = /\bBearer\s+[A-Za-z0-9._~+\/-]+=*\b/gi;
const API_KEY_PATTERN = /\b(?:sk|pk|rk)-[A-Za-z0-9_-]{12,}\b/g;
const JWT_PATTERN = /\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b/g;
const HASH_PARAM_PATTERN = /(?:^|[?&])[^=&#]+=[^&#]+/;
const CLEAN_NORMALIZED_URL = /^https?:\/\/[a-z0-9.-]+(?::\d+)?\/[^\s?#%@\\]*$/;
const MAX_KEY_CLASSIFICATION_CACHE = 1_024;
const KEY_CLASSIFICATION_CACHE = new Map();
/** @type {Readonly<{ url: boolean }>} */
const OPTS_PLAIN = Object.freeze({ url: false });
/** @type {Readonly<{ url: boolean }>} */
const OPTS_URL = Object.freeze({ url: true });

function classifyKey(key) {
  const cached = KEY_CLASSIFICATION_CACHE.get(key);
  if (cached !== undefined) {
    return cached;
  }
  const lowerKey = key.toLowerCase();
  const isSensitiveKey = SENSITIVE_KEY.test(key);
  const rule = {
    isRedactedBoolKey: key === "redacted" || key.endsWith("_redacted"),
    isSafeCountKey: SAFE_COUNT_KEY.test(key),
    isSafeDescriptorKey: SAFE_SENSITIVE_DESCRIPTOR_KEY.test(key),
    isSensitiveKey,
    sensitiveReason: isSensitiveKey ? `sensitive_key:${lowerKey}` : "",
    isUrl: lowerKey === "url"
      || lowerKey === "href"
      || lowerKey.endsWith("_url")
      || lowerKey.endsWith("_href"),
  };
  if (KEY_CLASSIFICATION_CACHE.size >= MAX_KEY_CLASSIFICATION_CACHE) {
    KEY_CLASSIFICATION_CACHE.clear();
  }
  KEY_CLASSIFICATION_CACHE.set(key, rule);
  return rule;
}

function sha256(value) {
  return createHash("sha256").update(String(value ?? "")).digest("hex");
}

function redactedValue(value, reason = "sensitive_field") {
  const text = value === undefined || value === null ? "" : String(value);
  return {
    present: text.length > 0,
    length: text.length,
    redacted: true,
    reason,
  };
}

function redactUrl(value) {
  const text = String(value ?? "");
  if (!text) {
    return text;
  }
  if (!text.includes("?") && !text.includes("#") && !text.includes("/.") && CLEAN_NORMALIZED_URL.test(text)) {
    return text;
  }
  try {
    const url = new URL(text);
    if (url.username || url.password) {
      if (url.username) {
        url.username = "[REDACTED]";
      }
      if (url.password) {
        url.password = "[REDACTED]";
      }
    }
    if (url.search.length > 1) {
      for (const key of [...url.searchParams.keys()]) {
        url.searchParams.set(key, "[REDACTED]");
      }
    }
    if (
      url.hash
      && (SENSITIVE_KEY.test(url.hash) || HASH_PARAM_PATTERN.test(url.hash.slice(1)))
    ) {
      url.hash = "#[REDACTED]";
    }
    return url.href;
  } catch {
    return text;
  }
}

function redactString(value) {
  let redacted = String(value ?? "");
  const length = redacted.length;
  if (length < 8) {
    return redacted;
  }
  if (redacted.includes("B") || redacted.includes("b")) {
    redacted = redacted.replace(BEARER_PATTERN, "[REDACTED]");
  }
  if (length >= 15 && redacted.includes("k-")) {
    redacted = redacted.replace(API_KEY_PATTERN, "[REDACTED]");
  }
  if (length >= 29 && redacted.includes("eyJ")) {
    redacted = redacted.replace(JWT_PATTERN, "[REDACTED]");
  }
  return redacted;
}

function isStringArray(item) {
  if (!Array.isArray(item)) return false;
  for (let i = 0; i < item.length; i += 1) {
    if (typeof item[i] !== "string") return false;
  }
  return true;
}

/**
 * @param {any} value
 * @param {{ url?: boolean }} [options]
 * @param {WeakSet<object> | null} [seen]
 */
function redactBrowserValue(value, options = OPTS_PLAIN, seen = null) {
  if (value === null || value === undefined) {
    return value;
  }
  const valueType = typeof value;
  if (valueType === "string") {
    return options?.url === true ? redactUrl(value) : redactString(value);
  }
  if (valueType !== "object") {
    return value;
  }
  const visited = seen ?? new WeakSet();
  if (visited.has(value)) {
    return "[CIRCULAR]";
  }
  visited.add(value);
  if (Array.isArray(value)) {
    const length = value.length;
    const result = new Array(length);
    for (let i = 0; i < length; i += 1) {
      result[i] = redactBrowserValue(value[i], options, visited);
    }
    visited.delete(value);
    return result;
  }
  const result = {};
  for (const key in value) {
    if (!Object.hasOwn(value, key)) continue;
    const item = value[key];
    const rule = classifyKey(key);
    const itemType = typeof item;
    if (rule.isRedactedBoolKey && itemType === "boolean") {
      result[key] = item;
      continue;
    }
    if (rule.isSensitiveKey && itemType !== "boolean") {
      const safeSensitiveMetadata = (
        rule.isSafeCountKey && itemType === "number"
      ) || (
        rule.isSafeDescriptorKey
        && (itemType === "string" || itemType === "number" || isStringArray(item))
      );
      if (!safeSensitiveMetadata) {
        result[key] = redactedValue(item, rule.sensitiveReason);
        continue;
      }
    }
    result[key] = redactBrowserValue(item, rule.isUrl ? OPTS_URL : OPTS_PLAIN, visited);
  }
  visited.delete(value);
  return result;
}

function summarizeSensitiveInput(value) {
  const text = value === undefined || value === null ? "" : String(value);
  return {
    present: text.length > 0,
    length: text.length,
    sha256: sha256(text),
  };
}

export {
  redactBrowserValue,
  redactString,
  redactUrl,
  redactedValue,
  sha256,
  summarizeSensitiveInput,
};
