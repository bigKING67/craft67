import { WebSocket } from "ws";

import {
  normalizeTmwdWsEndpoint,
} from "../runtime/config/endpoints.mjs";
import { normalizeTimeoutMs } from "../runtime/config/limits.mjs";
import { randomId } from "../runtime/identity.mjs";
import { defaultSessionRegistry } from "../runtime/sessions/registry.mjs";
import {
  cachedTabsCanSatisfySelection,
  normalizeSessionCacheTtlMs,
  normalizeTmwdTabsPayload,
  selectCachedTabs,
} from "./session-normalization.mjs";

const MAX_TMWD_PENDING_REQUESTS = 256;

function clampDisposeTimeoutMs(raw) {
  const parsed = Number(raw ?? 1_000);
  if (!Number.isFinite(parsed)) return 1_000;
  return Math.max(100, Math.min(10_000, Math.floor(parsed)));
}

function createTmwdWsRuntime(options = {}) {
  const WebSocketImpl = options.WebSocketImpl ?? WebSocket;
  const sessionStore = options.sessionStore ?? defaultSessionRegistry;
  const maxPending = Math.max(1, Number(options.max_pending ?? MAX_TMWD_PENDING_REQUESTS));
  const state = {
    endpoint: "",
    socket: null,
    status: "idle",
    connectPromise: null,
    cancelConnect: null,
    pending: new Map(),
    tabUpdateListeners: new Set(),
    lastTabs: [],
    lastTabsUpdatedAtMs: 0,
    lastTabsSource: "none",
    activeBrowserInstanceIds: null,
    defaultBrowserInstanceId: null,
    connectionGeneration: 0,
    disposed: false,
  };

  function assertActive() {
    if (state.disposed) throw new Error("tmwd ws runtime is disposed");
  }

  function notifyTabUpdateListeners(tabs, source) {
    if (state.tabUpdateListeners.size === 0) return;
    const meta = {
      activeBrowserInstanceIds: state.activeBrowserInstanceIds ? [...state.activeBrowserInstanceIds] : null,
      defaultBrowserInstanceId: state.defaultBrowserInstanceId,
    };
    for (const listener of [...state.tabUpdateListeners]) {
      try {
        listener(tabs, source, meta);
      } catch {
        // Ignore listener errors so cache notifications never break WS reception.
      }
    }
  }

  function resetSessionCache() {
    state.lastTabs = [];
    state.lastTabsUpdatedAtMs = 0;
    state.lastTabsSource = "none";
    state.activeBrowserInstanceIds = null;
    state.defaultBrowserInstanceId = null;
  }

  function updateSessionCache(tabs, source, instanceMeta = null) {
    state.lastTabs = [...tabs];
    state.lastTabsUpdatedAtMs = Date.now();
    state.lastTabsSource = source;
    if (Array.isArray(instanceMeta?.activeBrowserInstanceIds)) {
      state.activeBrowserInstanceIds = [...instanceMeta.activeBrowserInstanceIds];
      const defaultId = String(instanceMeta.defaultBrowserInstanceId ?? "").trim();
      state.defaultBrowserInstanceId = defaultId || null;
    }
    sessionStore.sync(tabs);
    notifyTabUpdateListeners(state.lastTabs, source);
  }

  function clearPending(errorMessage) {
    for (const [, pending] of state.pending) {
      clearTimeout(pending.timer);
      pending.reject(Object.assign(new Error(errorMessage), { executionMayHaveStarted: true }));
    }
    state.pending.clear();
  }

  function closeConnection(reason) {
    const socket = state.socket;
    const cancelConnect = state.cancelConnect;
    // Revoke ownership before close() can dispatch callbacks synchronously.
    state.socket = null;
    state.status = "idle";
    state.connectPromise = null;
    state.cancelConnect = null;
    resetSessionCache();
    notifyTabUpdateListeners([], "closed");
    cancelConnect?.(new Error(reason || "tmwd ws closed"));
    if (reason) clearPending(reason);
    if (socket) {
      try {
        socket.close();
      } catch {
        // Connection teardown is best effort; pending calls receive the decisive error below.
      }
    }
  }

  async function waitForSocketClose(socket, timeoutMs) {
    if (!socket || socket.readyState === WebSocketImpl.CLOSED) return "already_closed";
    return new Promise((resolve) => {
      let settled = false;
      const finish = (status) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        resolve(status);
      };
      const timer = setTimeout(() => finish("timeout"), timeoutMs);
      try {
        socket.addEventListener("close", () => finish("closed"), { once: true });
        socket.addEventListener("error", () => finish("error"), { once: true });
      } catch {
        finish("listener_unavailable");
      }
    });
  }

  function onMessage(eventData) {
    let payload;
    try {
      payload = JSON.parse(String(eventData));
    } catch {
      return;
    }
    if (!payload || typeof payload !== "object") return;
    if (payload.type === "ext_ready" || payload.type === "tabs_update") {
      const tabs = normalizeTmwdTabsPayload(payload.tabs ?? payload.result ?? payload.data);
      updateSessionCache(
        tabs,
        payload.type === "ext_ready" ? "push_ext_ready" : "push_tabs_update",
        {
          activeBrowserInstanceIds: payload.active_browser_instance_ids,
          defaultBrowserInstanceId: payload.default_browser_instance_id,
        },
      );
      return;
    }
    const responseId = String(payload.id ?? "").trim();
    if (!responseId) return;
    const pending = state.pending.get(responseId);
    if (!pending) return;
    state.pending.delete(responseId);
    clearTimeout(pending.timer);
    if (payload.type === "error") {
      pending.resolve({
        success: false,
        error: payload.error ?? "tmwd ws returned error",
        errorCode: payload.errorCode,
        details: payload.details,
        result: payload.result,
        newTabs: Array.isArray(payload.newTabs) ? payload.newTabs : [],
      });
      return;
    }
    pending.resolve({
      success: true,
      result: payload.result,
      error: payload.error,
      activeBrowserInstanceIds: payload.active_browser_instance_ids,
      defaultBrowserInstanceId: payload.default_browser_instance_id,
      newTabs: Array.isArray(payload.newTabs) ? payload.newTabs : [],
    });
  }

  async function connect(args, connectOptions = {}) {
    assertActive();
    const endpoint = normalizeTmwdWsEndpoint(args?.tmwd_ws_endpoint ?? process.env.BROWSER_STRUCTURED_TMWD_WS_ENDPOINT);
    const connectTimeoutMs = Math.min(
      connectOptions.probe === true ? 1_500 : 5_000,
      normalizeTimeoutMs(args?.timeout_ms),
    );
    if (
      state.socket
      && state.status === "open"
      && state.endpoint === endpoint
      && state.socket.readyState === WebSocketImpl.OPEN
    ) {
      return endpoint;
    }
    if (state.connectPromise && state.endpoint === endpoint) {
      await state.connectPromise;
      return endpoint;
    }
    if (state.socket || state.connectPromise) {
      closeConnection(state.endpoint !== endpoint ? "tmwd ws endpoint changed" : "tmwd ws closed before reconnect");
    }
    state.endpoint = endpoint;
    state.status = "connecting";
    const connectPromise = new Promise((resolve, reject) => {
      const socket = new WebSocketImpl(endpoint);
      state.socket = socket;
      const isCurrent = () => !state.disposed && state.socket === socket;
      let settled = false;
      const timer = setTimeout(() => {
        if (isCurrent()) closeConnection(`tmwd ws connect timeout after ${String(connectTimeoutMs)}ms`);
      }, connectTimeoutMs);
      const finishResolve = () => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        resolve(undefined);
      };
      const finishReject = (error) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        reject(error);
      };
      state.cancelConnect = finishReject;
      socket.addEventListener("open", () => {
        if (!isCurrent() || settled) return;
        state.status = "open";
        state.connectionGeneration += 1;
        resetSessionCache();
        finishResolve();
      }, { once: true });
      socket.addEventListener("message", (event) => {
        if (isCurrent() && state.status === "open") onMessage(event.data);
      });
      socket.addEventListener("close", () => {
        const reason = "tmwd ws closed";
        if (isCurrent()) closeConnection(reason);
        finishReject(new Error(reason));
      });
      socket.addEventListener("error", (event) => {
        const detail = String(event?.message ?? "").trim();
        const reason = detail.length > 0
          ? `tmwd ws error: ${detail}`
          : `tmwd ws connection failed endpoint=${endpoint}`;
        if (isCurrent()) closeConnection(reason);
        finishReject(new Error(reason));
      });
    });
    state.connectPromise = connectPromise;
    try {
      await connectPromise;
      return endpoint;
    } finally {
      if (state.connectPromise === connectPromise) {
        state.connectPromise = null;
        state.cancelConnect = null;
        if (state.status === "connecting") state.status = "idle";
      }
    }
  }

  async function send(args, payload, timeoutMs) {
    const startedAtMs = Date.now();
    const totalTimeoutMs = normalizeTimeoutMs(timeoutMs);
    const endpoint = await connect({
      ...(args ?? {}),
      timeout_ms: totalTimeoutMs,
    }, { probe: false });
    const socket = state.socket;
    if (!socket || socket.readyState !== WebSocketImpl.OPEN || state.endpoint !== endpoint) {
      throw new Error("tmwd ws is not connected");
    }
    if (state.pending.size >= maxPending) {
      throw new Error(`tmwd ws pending request limit reached (${String(maxPending)})`);
    }
    const requestId = randomId("tmwd_ws");
    const requestTimeoutMs = Math.floor(totalTimeoutMs - (Date.now() - startedAtMs));
    if (requestTimeoutMs < 100) {
      throw new Error(`tmwd ws request timeout before send after ${String(totalTimeoutMs)}ms`);
    }
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        state.pending.delete(requestId);
        reject(Object.assign(new Error(`tmwd ws request timeout id=${requestId}`), { executionMayHaveStarted: true }));
      }, requestTimeoutMs);
      state.pending.set(requestId, { resolve, reject, timer });
      try {
        socket.send(JSON.stringify({
          id: requestId,
          browser_instance_id: payload.browser_instance_id,
          tabId: payload.tabId,
          code: payload.code,
          monitorNewTabs: payload.monitorNewTabs !== false,
        }));
      } catch (error) {
        state.pending.delete(requestId);
        clearTimeout(timer);
        reject(error);
      }
    });
  }

  async function listSessionsWithMeta(args, listOptions = {}) {
    const timeoutMs = listOptions.probe === true
      ? 1_500
      : Math.min(10_000, normalizeTimeoutMs(args?.timeout_ms));
    const endpoint = await connect(args, { probe: listOptions.probe === true });
    const socket = state.socket;
    if (!socket || socket.readyState !== WebSocketImpl.OPEN || state.endpoint !== endpoint) {
      throw new Error("tmwd ws is not connected");
    }
    const cacheTtlMs = normalizeSessionCacheTtlMs(listOptions.cache_ttl_ms ?? args?.session_cache_ttl_ms);
    const cacheAgeMs = state.lastTabsUpdatedAtMs > 0
      ? Date.now() - state.lastTabsUpdatedAtMs
      : Number.POSITIVE_INFINITY;
    const cachedTabs = (
      listOptions.refresh !== true
      && args?.refresh_sessions !== true
      && cacheAgeMs <= cacheTtlMs
    )
      ? selectCachedTabs(args, state.lastTabs, {
        activeBrowserInstanceIds: state.activeBrowserInstanceIds,
        defaultBrowserInstanceId: state.defaultBrowserInstanceId,
      })
      : null;
    if (cachedTabs) {
      return {
        tabs: cachedTabs,
        cache: {
          hit: true,
          source: state.lastTabsSource,
          age_ms: cacheAgeMs,
          ttl_ms: cacheTtlMs,
          connection_generation: state.connectionGeneration,
        },
      };
    }
    const response = await send(args, {
      browser_instance_id: args?.browser_instance_id ?? args?.browserInstanceId,
      code: { cmd: "tabs" },
    }, timeoutMs);
    if (state.socket !== socket) throw new Error("tmwd ws endpoint changed during tabs request");
    if (!response.success) {
      throw Object.assign(new Error(String(response.error ?? "tmwd ws tabs failed")), {
        errorCode: response.errorCode,
        details: response.details,
      });
    }
    const tabs = normalizeTmwdTabsPayload(response.result);
    updateSessionCache(tabs, "pull_tabs", {
      activeBrowserInstanceIds: response.activeBrowserInstanceIds,
      defaultBrowserInstanceId: response.defaultBrowserInstanceId,
    });
    return {
      tabs: [...tabs],
      cache: {
        hit: false,
        source: "pull_tabs",
        age_ms: 0,
        ttl_ms: cacheTtlMs,
        connection_generation: state.connectionGeneration,
      },
    };
  }

  async function listSessions(args, listOptions = {}) {
    return (await listSessionsWithMeta(args, listOptions)).tabs;
  }

  function stats() {
    return {
      endpoint: state.endpoint || null,
      state: state.status,
      disposed: state.disposed,
      pending_count: state.pending.size,
      max_pending: maxPending,
      cached_tab_count: state.lastTabs.length,
      connection_generation: state.connectionGeneration,
    };
  }

  async function dispose(disposeOptions = {}) {
    if (state.disposed) return { status: "success", action: "dispose_tmwd_runtime", already_disposed: true, after: stats() };
    const socket = state.socket;
    const timeoutMs = clampDisposeTimeoutMs(disposeOptions.timeout_ms ?? disposeOptions.timeoutMs);
    const before = { ...stats(), had_socket: Boolean(socket) };
    const waitClose = socket ? waitForSocketClose(socket, timeoutMs) : Promise.resolve("no_socket");
    closeConnection(String(disposeOptions.reason ?? "tmwd runtime disposed"));
    resetSessionCache();
    state.disposed = true;
    const closeStatus = await waitClose;
    return {
      status: "success",
      action: "dispose_tmwd_runtime",
      close_status: closeStatus,
      timeout_ms: timeoutMs,
      before,
      after: { ...stats(), had_socket: Boolean(state.socket) },
    };
  }

  function waitForTabUpdate(predicate, timeoutMs) {
    const boundedMs = Math.max(0, Math.floor(Number(timeoutMs ?? 0)));
    if (boundedMs <= 0 || state.disposed || state.status !== "open") return Promise.resolve(false);
    const currentMeta = {
      activeBrowserInstanceIds: state.activeBrowserInstanceIds ? [...state.activeBrowserInstanceIds] : null,
      defaultBrowserInstanceId: state.defaultBrowserInstanceId,
    };
    if (typeof predicate === "function" && predicate(state.lastTabs, state.lastTabsSource, currentMeta)) {
      return Promise.resolve(true);
    }
    return new Promise((resolve) => {
      let settled = false;
      const finish = (matched) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        state.tabUpdateListeners.delete(onUpdate);
        resolve(matched);
      };
      const onUpdate = (tabs, source, meta) => {
        if (source === "closed") {
          finish(false);
          return;
        }
        if (typeof predicate !== "function" || predicate(tabs, source, meta)) finish(true);
      };
      const timer = setTimeout(() => finish(false), boundedMs);
      state.tabUpdateListeners.add(onUpdate);
    });
  }

  return Object.freeze({ connect, dispose, listSessions, listSessionsWithMeta, send, stats, waitForTabUpdate });
}

const defaultTmwdWsRuntime = createTmwdWsRuntime();

const disposeTmwdRuntime = (...args) => defaultTmwdWsRuntime.dispose(...args);
const listTmwdWsSessions = (...args) => defaultTmwdWsRuntime.listSessions(...args);
const listTmwdWsSessionsWithMeta = (...args) => defaultTmwdWsRuntime.listSessionsWithMeta(...args);
const sendTmwdWsRequest = (...args) => defaultTmwdWsRuntime.send(...args);

export {
  cachedTabsCanSatisfySelection,
  MAX_TMWD_PENDING_REQUESTS,
  createTmwdWsRuntime,
  defaultTmwdWsRuntime,
  disposeTmwdRuntime,
  listTmwdWsSessions,
  listTmwdWsSessionsWithMeta,
  normalizeSessionCacheTtlMs,
  sendTmwdWsRequest,
};
