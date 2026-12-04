import { normalizeIdToken } from "../runtime/sessions/registry.mjs";

function normalizeTmwdSessions(raw) {
  if (!Array.isArray(raw)) {
    return [];
  }
  return raw
    .map((item) => {
      if (typeof item !== "object" || item === null) {
        return null;
      }
      const id = normalizeIdToken(item.id ?? item.sessionId);
      if (!id) {
        return null;
      }
      const browserInstanceId = normalizeIdToken(item.browser_instance_id ?? item.browserInstanceId);
      const tabId = normalizeIdToken(item.tab_id ?? item.tabId ?? id);
      const sessionKey = normalizeIdToken(item.session_key ?? item.sessionKey)
        || (browserInstanceId ? `${browserInstanceId}:${tabId}` : id);
      return {
        id: sessionKey,
        tab_id: tabId,
        browser_instance_id: browserInstanceId,
        browser_instance_default: item.browser_instance_default === true,
        title: String(item.title ?? ""),
        url: String(item.url ?? ""),
        active: true,
        type: String(item.type ?? "ext_ws"),
      };
    })
    .filter((item) => item !== null);
}

function normalizeTmwdTabsPayload(raw) {
  if (Array.isArray(raw)) {
    return normalizeTmwdSessions(raw);
  }
  if (raw && typeof raw === "object" && Array.isArray(raw.data)) {
    return normalizeTmwdSessions(raw.data);
  }
  return [];
}

function normalizeSessionCacheTtlMs(raw) {
  const value = Number(raw ?? process.env.BROWSER_STRUCTURED_TMWD_SESSION_CACHE_TTL_MS ?? 1_500);
  return Number.isFinite(value) ? Math.max(0, Math.min(10_000, Math.floor(value))) : 1_500;
}

function resolveCachedBrowserInstanceId(args, instanceMeta) {
  const requested = String(args?.browser_instance_id ?? args?.browserInstanceId ?? "").trim();
  const activeIds = Array.isArray(instanceMeta?.activeBrowserInstanceIds)
    ? instanceMeta.activeBrowserInstanceIds
    : null;
  if (requested) {
    if (activeIds && !activeIds.includes(requested)) return "";
    return requested;
  }
  if (!activeIds) return "";
  const defaultId = String(instanceMeta?.defaultBrowserInstanceId ?? "").trim();
  if (defaultId) return activeIds.includes(defaultId) ? defaultId : "";
  return activeIds.length === 1 ? activeIds[0] : "";
}

function selectCachedTabs(args, tabs, instanceMeta = null) {
  const browserInstanceId = resolveCachedBrowserInstanceId(args, instanceMeta);
  if (!browserInstanceId) return null;
  const scopedTabs = tabs.filter((tab) => tab.browser_instance_id === browserInstanceId);
  if (scopedTabs.length === 0) return null;
  const sessionId = String(
    args?.switch_tab_id ?? args?.tab_id ?? args?.tabId ?? args?.session_id ?? args?.sessionId ?? "",
  ).trim();
  if (sessionId) {
    const compositeSessionId = sessionId.includes(":") ? sessionId : `${browserInstanceId}:${sessionId}`;
    const matched = scopedTabs.some((tab) => (
      String(tab.id) === sessionId || String(tab.tab_id) === sessionId || String(tab.id) === compositeSessionId
    ));
    if (!matched) return null;
  }
  const urlPattern = String(args?.session_url_pattern ?? args?.url_pattern ?? "").trim();
  if (!urlPattern) return scopedTabs;
  try {
    const expression = new RegExp(urlPattern);
    return scopedTabs.some((tab) => expression.test(String(tab.url ?? ""))) ? scopedTabs : null;
  } catch {
    return scopedTabs.some((tab) => String(tab.url ?? "").includes(urlPattern)) ? scopedTabs : null;
  }
}

function cachedTabsCanSatisfySelection(args, tabs, instanceMeta = null) {
  return selectCachedTabs(args, tabs, instanceMeta) !== null;
}

export {
  cachedTabsCanSatisfySelection,
  normalizeSessionCacheTtlMs,
  normalizeTmwdSessions,
  normalizeTmwdTabsPayload,
  resolveCachedBrowserInstanceId,
  selectCachedTabs,
};
