import { normalizeTimeoutMs } from "../../runtime/config/limits.mjs";
import { waitForNetworkIdle } from "../../browser/network/observation.mjs";
import { handleBrowserExecuteJs } from "./execute-js.mjs";

const WAIT_TIMEOUT_MIN_MS = 100;
const WAIT_TIMEOUT_MAX_MS = 120_000;
const WAIT_TRANSPORT_HEADROOM_MS = 3_000;

function normalizeWaitTimeout(raw) {
  return Math.max(WAIT_TIMEOUT_MIN_MS, Math.min(WAIT_TIMEOUT_MAX_MS, normalizeTimeoutMs(raw)));
}

function resolveWaitTimeouts(rawTimeoutMs) {
  const requestedTimeoutMs = normalizeWaitTimeout(rawTimeoutMs);
  const transportTimeoutMs = Math.min(
    WAIT_TIMEOUT_MAX_MS,
    requestedTimeoutMs + WAIT_TRANSPORT_HEADROOM_MS,
  );
  const inPageTimeoutMs = Math.min(
    requestedTimeoutMs,
    Math.max(WAIT_TIMEOUT_MIN_MS, transportTimeoutMs - WAIT_TRANSPORT_HEADROOM_MS),
  );
  return {
    requestedTimeoutMs,
    inPageTimeoutMs,
    transportTimeoutMs,
  };
}

function waitCode(args = {}) {
  const input = {
    type: String(args.type ?? "selector"),
    selector: String(args.selector ?? ""),
    text: String(args.text ?? ""),
    predicate: String(args.predicate ?? args.code ?? ""),
    visible: args.visible !== false,
    stable_ms: Math.max(50, Math.min(30_000, Number(args.stable_ms ?? 750))),
    interval_ms: Math.max(25, Math.min(5_000, Number(args.interval_ms ?? 100))),
    timeout_ms: normalizeWaitTimeout(args.timeout_ms),
    root_selector: String(args.root_selector ?? ""),
    ignore_selectors: Array.isArray(args.ignore_selectors) ? args.ignore_selectors.map(String) : [],
    ignore_attributes: Array.isArray(args.ignore_attributes) ? args.ignore_attributes.map(String) : [],
    mutation_threshold: Math.max(0, Math.min(10_000, Number(args.mutation_threshold ?? 0))),
  };
  return `
return await (async (input) => {
  const started = Date.now();
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const deadline = started + input.timeout_ms;
  let compiledPredicate = null;
  const isVisible = (node) => {
    if (!node) return false;
    const rect = node.getBoundingClientRect();
    if (!(Number(rect.width) > 0 && Number(rect.height) > 0)) return false;
    const style = getComputedStyle(node);
    return style.visibility !== "hidden" && style.display !== "none";
  };
  const pass = async () => {
    if (input.type === "selector") {
      const node = document.querySelector(input.selector);
      return {
        ok: Boolean(node) && (input.visible ? isVisible(node) : true),
        detail: node ? {
          tag: node.tagName,
          id: node.id || "",
          className: String(node.className || "").slice(0, 160),
          text: String(node.innerText || node.textContent || "").replace(/\\s+/g, " ").trim().slice(0, 240)
        } : null
      };
    }
    if (input.type === "text") {
      const bodyText = String(document.body?.innerText || document.documentElement?.innerText || "");
      return { ok: input.text.length > 0 && bodyText.includes(input.text), detail: { text: input.text } };
    }
    if (input.type === "function") {
      if (!compiledPredicate) {
        compiledPredicate = Function("return (" + input.predicate + ")")();
      }
      const value = await compiledPredicate();
      return { ok: Boolean(value), detail: { value } };
    }
    if (input.type === "dom_stable") {
      const root = input.root_selector ? document.querySelector(input.root_selector) : document.documentElement;
      if (!root) return { ok: false, detail: { error: "root_selector_not_found", root_selector: input.root_selector } };
      let lastChange = Date.now();
      let relevantMutations = 0;
      let ignoredMutations = 0;
      let mutationsSinceReset = 0;
      const ignoreAttrSet = new Set(input.ignore_attributes);
      const validIgnoreSelectors = [];
      for (const selector of input.ignore_selectors) {
        if (!selector) continue;
        try {
          document.createDocumentFragment().querySelector(selector);
          validIgnoreSelectors.push(selector);
        } catch {}
      }
      const combinedIgnoreSelector = validIgnoreSelectors.join(", ");
      const ignoredBySelector = combinedIgnoreSelector
        ? (node) => {
          try {
            const element = node?.nodeType === 1 ? node : node?.parentElement;
            return Boolean(element?.matches?.(combinedIgnoreSelector) || element?.closest?.(combinedIgnoreSelector));
          } catch { return false; }
        }
        : () => false;
      const observer = new MutationObserver((records) => {
        for (const record of records) {
          if (
            ignoredBySelector(record.target)
            || (record.type === "attributes" && ignoreAttrSet.has(record.attributeName || ""))
          ) {
            ignoredMutations += 1;
            continue;
          }
          relevantMutations += 1;
          mutationsSinceReset += 1;
        }
        if (mutationsSinceReset > input.mutation_threshold) {
          lastChange = Date.now();
          mutationsSinceReset = 0;
        }
      });
      observer.observe(root, { childList: true, subtree: true, attributes: true, characterData: true });
      try {
        while (Date.now() < deadline) {
          const now = Date.now();
          const elapsedStable = now - lastChange;
          if (elapsedStable >= input.stable_ms) {
            return { ok: true, detail: {
              stable_ms: input.stable_ms,
              root_selector: input.root_selector || null,
              mutation_threshold: input.mutation_threshold,
              relevant_mutations: relevantMutations,
              ignored_mutations: ignoredMutations
            } };
          }
          const remainingStable = input.stable_ms - elapsedStable;
          const remainingDeadline = deadline - now;
          await sleep(Math.max(1, Math.min(input.interval_ms, remainingStable, remainingDeadline)));
        }
        return { ok: false, detail: {
          stable_ms: input.stable_ms,
          last_change_age_ms: Date.now() - lastChange,
          root_selector: input.root_selector || null,
          mutation_threshold: input.mutation_threshold,
          relevant_mutations: relevantMutations,
          ignored_mutations: ignoredMutations
        } };
      } finally {
        observer.disconnect();
      }
    }
    if (input.type === "resource_quiet") {
      let lastCount = performance.getEntriesByType("resource").length;
      let stableSince = Date.now();
      while (Date.now() < deadline) {
        const now = Date.now();
        const remainingStable = input.stable_ms - (now - stableSince);
        const remainingDeadline = deadline - now;
        await sleep(Math.max(1, Math.min(input.interval_ms, remainingStable, remainingDeadline)));
        const count = performance.getEntriesByType("resource").length;
        if (count !== lastCount) {
          lastCount = count;
          stableSince = Date.now();
        }
        if (Date.now() - stableSince >= input.stable_ms) {
          return { ok: true, detail: { resource_count: count, stable_ms: input.stable_ms } };
        }
      }
      return { ok: false, detail: { resource_count: lastCount, stable_ms: input.stable_ms } };
    }
    return { ok: false, detail: { error: "unsupported wait type: " + input.type } };
  };
  let last = null;
  let lastCheckFinishedAt = started;
  let pendingWake = null;
  let wakeObserver = null;
  const triggerWake = () => {
    const wake = pendingWake;
    if (wake) wake();
  };
  const useEventWake = input.type === "selector" || input.type === "text" || input.type === "function" || input.type === "dom_stable";
  const minGapMs = Math.min(8, input.interval_ms);
  const ensureWakeObserver = () => {
    if (!useEventWake || wakeObserver || typeof MutationObserver !== "function") return;
    const target = document.documentElement || document;
    if (!target) return;
    wakeObserver = new MutationObserver(triggerWake);
    wakeObserver.observe(target, { childList: true, subtree: true, attributes: true, characterData: true });
    if (document.readyState !== "complete") {
      window.addEventListener("load", triggerWake, { once: true });
      document.addEventListener("DOMContentLoaded", triggerWake, { once: true });
    }
  };
  const waitForNextCheck = () => new Promise((resolve) => {
    const remaining = deadline - Date.now();
    if (remaining <= 0) {
      resolve();
      return;
    }
    ensureWakeObserver();
    const waitMs = Math.max(1, Math.min(input.interval_ms, remaining));
    let settled = false;
    let coalesceTimer = null;
    const done = () => {
      if (settled) return;
      settled = true;
      clearTimeout(fallbackTimer);
      if (coalesceTimer !== null) clearTimeout(coalesceTimer);
      pendingWake = null;
      resolve();
    };
    const fallbackTimer = setTimeout(done, waitMs);
    pendingWake = () => {
      const sinceLast = Date.now() - lastCheckFinishedAt;
      if (sinceLast >= minGapMs) {
        Promise.resolve().then(done);
      } else if (coalesceTimer === null) {
        coalesceTimer = setTimeout(done, Math.max(1, minGapMs - sinceLast));
      }
    };
  });
  try {
    while (Date.now() < deadline) {
      try {
        last = await pass();
      } catch (error) {
        last = { ok: false, detail: { error: String(error?.message || error) } };
      }
      lastCheckFinishedAt = Date.now();
      if (last?.ok) {
        return { status: "passed", elapsed_ms: Date.now() - started, type: input.type, detail: last.detail };
      }
      if (Date.now() >= deadline) break;
      await waitForNextCheck();
    }
  } finally {
    pendingWake = null;
    if (wakeObserver) wakeObserver.disconnect();
    window.removeEventListener("load", triggerWake);
    document.removeEventListener("DOMContentLoaded", triggerWake);
  }
  return { status: "timeout", elapsed_ms: Date.now() - started, type: input.type, detail: last?.detail || null };
})(${JSON.stringify(input)});
`;
}

async function handleBrowserWait(args = {}, options = {}) {
  const type = String(args.type ?? "selector");
  if (type === "selector" && !String(args.selector ?? "").trim()) {
    return {
      status: "invalid_argument",
      ok: false,
      wait_type: type,
      error: "browser_wait selector wait requires selector",
    };
  }
  if (type === "text" && !String(args.text ?? "").trim()) {
    return {
      status: "invalid_argument",
      ok: false,
      wait_type: type,
      error: "browser_wait text wait requires text",
    };
  }
  if (type === "function" && !String(args.predicate ?? args.code ?? "").trim()) {
    return {
      status: "invalid_argument",
      ok: false,
      wait_type: type,
      error: "browser_wait function wait requires predicate or code",
    };
  }
  const { requestedTimeoutMs, inPageTimeoutMs, transportTimeoutMs } = resolveWaitTimeouts(args.timeout_ms);
  if (type === "network_idle") {
    const startedAt = Date.now();
    const result = await waitForNetworkIdle({ ...args, timeout_ms: requestedTimeoutMs }, options);
    return {
      status: result.status,
      ok: result.status === "passed",
      wait_type: "network_idle",
      elapsed_ms: Date.now() - startedAt,
      detail: result,
      transport: result.transport,
      tab_id: result.tab_id,
      session_id: result.tab_id,
      network_observation_id: result.network_observation_id,
    };
  }
  const executed = await handleBrowserExecuteJs({
    ...args,
    // Keep internal execute-js payload uncompacted so structured waitResult parses cleanly;
    // the outer MCP tool registry still applies args.output_mode to browser_wait's response.
    output_mode: "full",
    script: waitCode({ ...args, timeout_ms: inPageTimeoutMs }),
    // Reserve transport headroom so in-page wait timeouts settle cleanly before WS/CDP aborts.
    timeout_ms: transportTimeoutMs,
    no_monitor: true,
  }, options);
  const waitResult = executed.js_return && typeof executed.js_return === "object"
    ? executed.js_return
    : null;
  if (executed.status !== "success") {
    return {
      status: "failed",
      ok: false,
      wait_type: String(args.type ?? "selector"),
      execute: executed,
    };
  }
  return {
    status: waitResult?.status ?? "failed",
    ok: waitResult?.status === "passed",
    wait_type: waitResult?.type ?? String(args.type ?? "selector"),
    elapsed_ms: waitResult?.elapsed_ms,
    detail: waitResult?.detail,
    transport: executed.transport,
    transport_attempts: executed.transport_attempts,
    tab_id: executed.tab_id,
    session_id: executed.session_id,
  };
}

export {
  WAIT_TRANSPORT_HEADROOM_MS,
  handleBrowserWait,
  resolveWaitTimeouts,
};
