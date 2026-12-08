import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import test, { after } from "node:test";

const TEST_TEMP_ROOT = mkdtempSync(path.join(os.tmpdir(), "b67-sec-inv-"));
const PREVIOUS_REGISTRY_PATH = process.env.BROWSER_STRUCTURED_TAB_REGISTRY_PATH;
process.env.BROWSER_STRUCTURED_TAB_REGISTRY_PATH = path.join(
  TEST_TEMP_ROOT,
  "managed-tabs.json",
);

const { PROJECT_ROOT } = await import("../src/auth/profile-store/constants.mjs");
const { ensureRepoExternalProfileDir } = await import("../src/auth/profile-store/paths.mjs");
const { resolveProfileForOrigin } = await import("../src/auth/profile-store/resolution.mjs");
const {
  sanitizeProfileId,
  validateExactHttpOrigin,
} = await import("../src/auth/profile-store/validation.mjs");
const { redactBrowserValue, redactString, redactUrl } = await import("../src/runtime/redaction.mjs");
const {
  createNavigationAuthorization,
  reconcileAdoptedNavigation,
} = await import("../src/tab-workspace/navigation-guard.mjs");
const {
  adoptExisting,
  closeAdopted,
  createAdoptionRuntime,
} = await import("../src/tab-workspace/adoption.mjs");
const { resolveManagedPresentation } = await import("../src/tab-workspace/presentation.mjs");
const { deleteManagedTab, recordManagedTab } = await import("../src/tab-workspace/registry.mjs");
const { findReusableManagedTab } = await import("../src/tab-workspace/reuse.mjs");
const {
  EXTENSION_IDENTITY_SCHEMA,
  normalizeExtensionIdentity,
  registerExtensionHandshake,
} = await import("../src/tmwd-hub/extension-identity.mjs");
const { settlePendingFromExtension } = await import("../src/tmwd-hub/relay.mjs");
const { disposeTmwdRuntime } = await import("../src/tmwd-runtime/index.mjs");

after(async () => {
  await disposeTmwdRuntime().catch(() => {});
  if (PREVIOUS_REGISTRY_PATH === undefined) {
    delete process.env.BROWSER_STRUCTURED_TAB_REGISTRY_PATH;
  } else {
    process.env.BROWSER_STRUCTURED_TAB_REGISTRY_PATH = PREVIOUS_REGISTRY_PATH;
  }
  rmSync(TEST_TEMP_ROOT, { recursive: true, force: true });
});

test("presentation rejects current window policy without explicit adoption", () => {
  assert.throws(
    () => resolveManagedPresentation({ window_policy: "current" }, { transport: "tmwd_ws" }),
    (error) => error?.errorCode === "CURRENT_WINDOW_REQUIRES_ADOPTION",
  );
});

test("presentation rejects foreground policy without confirm_foreground", () => {
  assert.throws(
    () => resolveManagedPresentation({ focus_policy: "foreground" }, { transport: "tmwd_ws" }),
    (error) => error?.errorCode === "FOREGROUND_NOT_CONFIRMED",
  );
});

test("presentation rejects active=true under background_only focus policy", () => {
  assert.throws(
    () => resolveManagedPresentation(
      { focus_policy: "background_only", active: true },
      { transport: "tmwd_ws" },
    ),
    (error) => error?.errorCode === "INVALID_ARGUMENT",
  );
});

test("reuse never selects a user_adopted tab as a normal managed tab", async () => {
  const url = "https://example.test/adopted-guard/home";
  const live = [{ id: "101", tab_id: "101", browser_instance_id: "inst-a", url }];
  await recordManagedTab({
    tab_id: "101",
    browser_instance_id: "inst-a",
    ownership_origin: "agent_created",
    window_ownership: "browser67_agent",
    window_policy: "dedicated",
    workspace_key: "ws-adopted",
    url,
  });
  try {
    const positiveControl = await findReusableManagedTab(
      { browser_instance_id: "inst-a", workspace_key: "ws-adopted", window_policy: "dedicated" },
      url,
      live,
    );
    assert.equal(positiveControl.record?.tab_id, "101");

    await recordManagedTab({
      tab_id: "101",
      browser_instance_id: "inst-a",
      ownership_origin: "user_adopted",
      window_ownership: "browser67_agent",
      window_policy: "dedicated",
      workspace_key: "ws-adopted",
      url,
    });
    const adoptedResult = await findReusableManagedTab(
      { browser_instance_id: "inst-a", workspace_key: "ws-adopted", window_policy: "dedicated" },
      url,
      live,
    );
    assert.equal(adoptedResult.record, null);
  } finally {
    await deleteManagedTab("101", "inst-a");
  }
});

test("reuse under dedicated policy never selects a tab outside browser67_agent window", async () => {
  const url = "https://example.test/dedicated-guard/home";
  const live = [{ id: "102", tab_id: "102", browser_instance_id: "inst-a", url }];
  await recordManagedTab({
    tab_id: "102",
    browser_instance_id: "inst-a",
    ownership_origin: "agent_created",
    window_ownership: "browser67_agent",
    window_policy: "dedicated",
    workspace_key: "ws-dedicated",
    url,
  });
  try {
    const positiveControl = await findReusableManagedTab(
      { browser_instance_id: "inst-a", workspace_key: "ws-dedicated", window_policy: "dedicated" },
      url,
      live,
    );
    assert.equal(positiveControl.record?.tab_id, "102");

    await recordManagedTab({
      tab_id: "102",
      browser_instance_id: "inst-a",
      ownership_origin: "agent_created",
      window_ownership: "current_user_window",
      window_policy: "current",
      workspace_key: "ws-dedicated",
      url,
    });
    const userWindowResult = await findReusableManagedTab(
      { browser_instance_id: "inst-a", workspace_key: "ws-dedicated", window_policy: "dedicated" },
      url,
      live,
    );
    assert.equal(userWindowResult.record, null);
  } finally {
    await deleteManagedTab("102", "inst-a");
  }
});

test("adoptExisting rejects calls without confirm_adopt=true", async () => {
  const runtime = createAdoptionRuntime({ start_timer: false });
  await assert.rejects(
    () => adoptExisting({ adoption_token: "adopt-missing" }, { adoptionRuntime: runtime }),
    (error) => error?.errorCode === "ADOPTION_NOT_CONFIRMED",
  );
});

test("closeAdopted requires both close_adopted and confirm_close_adopted", async () => {
  const runtime = createAdoptionRuntime({ start_timer: false });
  await assert.rejects(
    () => closeAdopted(
      { close_token: "close-missing", close_adopted: true, confirm_close_adopted: false },
      { adoptionRuntime: runtime },
    ),
    (error) => error?.errorCode === "ADOPTED_CLOSE_NOT_CONFIRMED",
  );
});

test("adoption token rejects mismatched browser_instance_id or tab_id without consuming token", async () => {
  const now = Date.now();
  const runtime = createAdoptionRuntime({ now: () => now, start_timer: false });
  runtime.putAdoptionToken("adopt-bound-1", {
    token: "adopt-bound-1",
    tab_id: "tab-1",
    browser_instance_id: "inst-a",
    scope: { workspace_key: "ws", task_id: "t1" },
    document_identity: "doc-1",
    connection_generation: "conn-1",
    ownership_generation: "unmanaged",
    route_args: {
      browser_instance_id: "inst-a",
      tmwd_ws_endpoint: "ws://127.0.0.1:9",
      tmwd_link_url: "http://127.0.0.1:9",
      timeout_ms: 100,
    },
    expires_at_ms: now + 60_000,
  });
  try {
    await assert.rejects(
      () => adoptExisting(
        {
          adoption_token: "adopt-bound-1",
          browser_instance_id: "inst-b",
          tab_id: "tab-1",
          confirm_adopt: true,
        },
        { adoptionRuntime: runtime },
      ),
      (error) => error?.errorCode === "ADOPTION_TARGET_CHANGED",
    );
    assert.equal(runtime.adoptionTokens.has("adopt-bound-1"), true);
  } finally {
    await runtime.dispose();
    await disposeTmwdRuntime().catch(() => {});
  }
});

test("hub relay ignores cross-instance spoofed extension results", () => {
  const legitSocket = { readyState: 1 };
  const wrongSocket = { readyState: 1 };
  let settled = false;
  const pendingEntry = {
    timer: setTimeout(() => {}, 60_000),
    resolve: () => {
      settled = true;
    },
    reject: () => {
      settled = true;
    },
    replySocket: null,
    replyId: "req-1",
    browserInstanceId: "inst-a",
    extensionSocket: legitSocket,
  };
  try {
    const hub = {
      pendingExec: new Map([["relay-1", pendingEntry]]),
      socketBrowserInstances: new Map([
        [legitSocket, "inst-a"],
        [wrongSocket, "inst-b"],
      ]),
    };

    // Spoofed message_instance on legitimate socket must be ignored.
    settlePendingFromExtension(hub, legitSocket, {
      id: "relay-1",
      type: "result",
      browser_instance_id: "inst-b",
      result: { forged: true },
    });
    assert.equal(settled, false);
    assert.equal(hub.pendingExec.has("relay-1"), true);

    // Matching message_instance from a socket mapped to another instance must be ignored.
    hub.socketBrowserInstances.set(legitSocket, "inst-b");
    settlePendingFromExtension(hub, legitSocket, {
      id: "relay-1",
      type: "result",
      browser_instance_id: "inst-a",
      result: { forged: true },
    });
    assert.equal(settled, false);
    assert.equal(hub.pendingExec.has("relay-1"), true);
  } finally {
    clearTimeout(pendingEntry.timer);
  }
});

test("extension handshake rejects legacy protocol_revision below 2", () => {
  const baseIdentity = {
    schema: EXTENSION_IDENTITY_SCHEMA,
    product: "browser67",
    extension_version: "0.11.6",
    manifest_version: "3",
    build_revision: "abc123",
    build_revision_source: "git",
    build_inputs_dirty: false,
    source_digest: "a".repeat(64),
    protocol_revision: 1,
  };
  assert.equal(normalizeExtensionIdentity(baseIdentity), null);
  const hub = {
    browserInstances: new Map(),
    socketBrowserInstances: new Map(),
  };
  const record = registerExtensionHandshake(hub, "inst-legacy", { id: "sock-1" }, baseIdentity);
  assert.equal(record?.identity_status, "invalid");
  assert.notEqual(
    normalizeExtensionIdentity({ ...baseIdentity, protocol_revision: 2 }),
    null,
  );
});

test("auth profile dir rejects paths inside the repository", () => {
  assert.throws(
    () => ensureRepoExternalProfileDir(path.join(PROJECT_ROOT, "runtime", "profiles")),
    (error) => error?.errorCode === "INVALID_ARGUMENT"
      && error?.details?.reason === "profile_dir_inside_repo",
  );
  const externalDir = path.join(os.tmpdir(), "b67-external-profiles-check");
  assert.equal(ensureRepoExternalProfileDir(externalDir), path.resolve(externalDir));
});

test("auth origin validation rejects wildcard origins", () => {
  const result = validateExactHttpOrigin("https://*.example.test");
  assert.equal(result.ok, false);
  assert.equal(result.reason, "wildcard_origin_not_allowed");
});

test("auth origin validation rejects non-HTTP(S) schemes", () => {
  for (const origin of ["javascript:alert(1)", "file:///etc/passwd", "chrome://settings"]) {
    const result = validateExactHttpOrigin(origin);
    assert.equal(result.ok, false);
    assert.equal(result.reason, "origin_protocol_not_allowed");
  }
  assert.equal(validateExactHttpOrigin("https://auth.example.test/login").ok, true);
});

test("auth sanitizeProfileId rejects traversal and invalid characters", () => {
  assert.equal(sanitizeProfileId("corp-login_01.prod"), "corp-login_01.prod");
  for (const badId of ["..", ".", "../escape", "sub/dir", "bad id"]) {
    assert.throws(
      () => sanitizeProfileId(badId),
      (error) => error?.errorCode === "INVALID_ARGUMENT"
        && error?.details?.reason === "invalid_profile_id",
    );
  }
});

test("auth resolveProfileForOrigin blocks explicit profile on unallowed origin", () => {
  const profiles = [{
    profile_id: "corp-a",
    allowed_origins: ["https://corp-a.example"],
  }];
  const resolved = resolveProfileForOrigin(
    profiles,
    { profile_id: "corp-a" },
    "https://evil.example/login",
  );
  assert.equal(resolved.blocked_reason, "origin_not_allowed_for_profile");
});

test("redaction scrubs Bearer tokens inside plain non-sensitive fields", () => {
  const rawToken = "header-secret-canary-987654321";
  assert.equal(
    redactString(`Authorization: Bearer ${rawToken}`).includes(rawToken),
    false,
  );
  const payload = redactBrowserValue({ note: `captured Bearer ${rawToken}` });
  assert.equal(payload.note.includes(rawToken), false);
  assert.equal(payload.note.includes("[REDACTED]"), true);
});

test("property: redactUrl never leaks embedded URL credentials across randomized URLs", () => {
  let state = 0x517cc1b7;
  const nextInt = (max) => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state % max;
  };
  const alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_";
  const randToken = (len) => {
    let out = "";
    for (let i = 0; i < len; i += 1) out += alphabet[nextInt(alphabet.length)];
    return out;
  };
  for (let i = 0; i < 100; i += 1) {
    const scheme = i % 2 === 0 ? "https" : "http";
    const user = i % 5 === 0 ? "" : `usr_${randToken(8 + (i % 6))}`;
    const pass = i % 3 === 0 ? "" : `pwd_${randToken(10 + (i % 8))}`;
    if (!user && !pass) continue;
    const auth = pass ? `${user}:${pass}` : user;
    const host = `srv-${i}.internal.example`;
    const port = i % 4 === 0 ? `:${8000 + i}` : "";
    const query = i % 2 === 0 ? `?token=tok_${randToken(8)}` : "";
    const rawUrl = `${scheme}://${auth}@${host}${port}/v1/items/${i}${query}`;
    const scrubbed = redactUrl(rawUrl);
    if (user) {
      assert.equal(scrubbed.includes(user), false, `leaked username on case ${i}: ${scrubbed}`);
    }
    if (pass) {
      assert.equal(scrubbed.includes(pass), false, `leaked password on case ${i}: ${scrubbed}`);
    }
    assert.equal(scrubbed.includes(host), true, `host should remain intact on case ${i}`);
    const viaObject = redactBrowserValue({ url: rawUrl, target_href: rawUrl });
    if (user) {
      assert.equal(viaObject.url.includes(user), false);
      assert.equal(viaObject.target_href.includes(user), false);
    }
    if (pass) {
      assert.equal(viaObject.url.includes(pass), false);
      assert.equal(viaObject.target_href.includes(pass), false);
    }
  }
  assert.equal(
    redactUrl("https://clean.example/path/only"),
    "https://clean.example/path/only",
  );
});

test("property: reconcileAdoptedNavigation enforces TTL expiry across randomized timestamps", () => {
  const baseRecord = {
    tab_id: "tab-ttl",
    browser_instance_id: "inst-ttl",
    ownership_origin: "user_adopted",
    ownership_generation: "own-1",
    lease_id: "lease-1",
    connection_generation: "tmwd_ws:ws://127.0.0.1:9:1",
    navigation_generation: 4,
    suspended: false,
    suspension_reason: "",
    url: "https://app.example/home",
  };
  for (let i = 0; i < 40; i += 1) {
    const startMs = 1_750_000_000_000 + i * 10_000;
    const ttlMs = 500 + (i % 10) * 500;
    const auth = createNavigationAuthorization(baseRecord, "agent_nav", {
      now_ms: startMs,
      ttl_ms: ttlMs,
    });
    const armed = { ...baseRecord, ...auth };
    const observation = {
      url: `https://app.example/next/${i}`,
      connection_generation: baseRecord.connection_generation,
      policy_status: {
        managed: true,
        ownership_generation: baseRecord.ownership_generation,
        lease_id: baseRecord.lease_id,
        navigation_generation: baseRecord.navigation_generation + 1,
        last_navigation_actor: "agent_authorized",
        last_navigation_authorization_id: auth.navigation_authorization_id,
        last_navigation_url: `https://app.example/next/${i}`,
      },
    };
    const valid = reconcileAdoptedNavigation(armed, observation, {
      now: new Date(startMs + ttlMs).toISOString(),
    });
    assert.equal(valid.status, "authorized_navigation_accepted");
    assert.equal(valid.record.suspended, false);

    const expired = reconcileAdoptedNavigation(armed, observation, {
      now: new Date(startMs + ttlMs + 1 + i * 37).toISOString(),
    });
    assert.equal(expired.status, "suspended");
    assert.equal(expired.reason, "navigation_authorization_expired");
    assert.equal(expired.record.suspended, true);
    assert.equal(expired.record.navigation_authorization_id, "");
  }
});

test("reconcileAdoptedNavigation never unsuspends an already-suspended adopted tab", () => {
  const startMs = 1_760_000_000_000;
  const suspendedRecord = {
    tab_id: "tab-susp",
    browser_instance_id: "inst-susp",
    ownership_origin: "user_adopted",
    ownership_generation: "own-susp",
    lease_id: "lease-susp",
    connection_generation: "tmwd_ws:ws://127.0.0.1:9:1",
    navigation_generation: 2,
    suspended: true,
    suspension_reason: "out_of_band_navigation",
    url: "https://app.example/start",
  };
  const auth = createNavigationAuthorization(suspendedRecord, "agent_nav", { now_ms: startMs });
  const armed = { ...suspendedRecord, ...auth };
  const result = reconcileAdoptedNavigation(
    armed,
    {
      url: "https://app.example/after",
      connection_generation: armed.connection_generation,
      policy_status: {
        managed: true,
        ownership_generation: armed.ownership_generation,
        lease_id: armed.lease_id,
        navigation_generation: armed.navigation_generation + 1,
        last_navigation_actor: "agent_authorized",
        last_navigation_authorization_id: auth.navigation_authorization_id,
        last_navigation_url: "https://app.example/after",
      },
    },
    { now: new Date(startMs + 500).toISOString() },
  );
  assert.equal(result.status, "suspended");
  assert.equal(result.record.suspended, true);
  assert.equal(result.reason, "out_of_band_navigation");
  assert.equal(result.record.navigation_authorization_id, "");
});
