import assert from "node:assert/strict";
import test from "node:test";

import {
  browserDocumentIdentity,
  createNavigationAuthorization,
  reconcileAdoptedNavigation,
} from "../src/tab-workspace/navigation-guard.mjs";
import {
  EXTENSION_IDENTITY_SCHEMA,
  markExtensionDisconnected,
} from "../src/tmwd-hub/extension-identity.mjs";
import {
  activeBrowserInstanceIds,
  clearDefaultBrowserInstance,
  listActiveSessions,
  markBrowserInstanceSessionsDisconnected,
  pickSession,
  resolveBrowserInstance,
  setDefaultBrowserInstance,
} from "../src/tmwd-hub/sessions.mjs";
import { createHubState } from "../src/tmwd-hub/state.mjs";
import { handleSocketMessage } from "../src/tmwd-hub/ws-server.mjs";

function createPrng(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function pick(rng, items) {
  return items[Math.floor(rng() * items.length)];
}

function createFakeSocket(label) {
  return {
    label,
    readyState: 1,
    sent: [],
    send(payload) {
      this.sent.push(JSON.parse(String(payload)));
    },
  };
}

function validIdentity(revision = 2) {
  return {
    schema: EXTENSION_IDENTITY_SCHEMA,
    product: "browser67",
    extension_version: "0.11.6",
    manifest_version: "3",
    build_revision: "dst-rev",
    build_revision_source: "git",
    build_inputs_dirty: false,
    source_digest: "b".repeat(64),
    protocol_revision: revision,
  };
}

function assertHubInvariants(hub, oracle, ttlMs, seed, step) {
  const expectedActive = [...oracle.activeInstances.keys()].sort();
  assert.deepEqual(
    activeBrowserInstanceIds(hub),
    expectedActive,
    `seed=${seed} step=${step}: active instances diverged`,
  );

  // Explicit unavailable instance MUST fail closed with BROWSER_INSTANCE_UNAVAILABLE.
  const inactiveInstances = oracle.allInstances.filter((id) => !oracle.activeInstances.has(id));
  for (const offlineId of inactiveInstances) {
    assert.throws(
      () => resolveBrowserInstance(hub, offlineId),
      (error) => error?.errorCode === "BROWSER_INSTANCE_UNAVAILABLE",
      `seed=${seed} step=${step}: offline instance ${offlineId} must fail closed`,
    );
  }

  // Implicit resolution oracle.
  if (oracle.defaultInstance) {
    if (oracle.activeInstances.has(oracle.defaultInstance)) {
      assert.equal(
        resolveBrowserInstance(hub, ""),
        oracle.defaultInstance,
        `seed=${seed} step=${step}: active default instance must resolve`,
      );
    } else {
      assert.throws(
        () => resolveBrowserInstance(hub, ""),
        (error) => error?.errorCode === "BROWSER_INSTANCE_UNAVAILABLE",
        `seed=${seed} step=${step}: offline default instance must fail closed`,
      );
    }
  } else if (expectedActive.length === 1) {
    assert.equal(
      resolveBrowserInstance(hub, ""),
      expectedActive[0],
      `seed=${seed} step=${step}: single active instance must resolve`,
    );
  } else if (expectedActive.length > 1) {
    assert.throws(
      () => resolveBrowserInstance(hub, ""),
      (error) => error?.errorCode === "AMBIGUOUS_TARGET",
      `seed=${seed} step=${step}: multi-instance implicit resolution must throw AMBIGUOUS_TARGET`,
    );
  } else {
    assert.throws(
      () => resolveBrowserInstance(hub, ""),
      (error) => error?.errorCode === "BROWSER_INSTANCE_UNAVAILABLE",
      `seed=${seed} step=${step}: zero active instances must fail closed`,
    );
  }

  // Active sessions per instance MUST match oracle with zero cross-instance leakage.
  const activeSessions = listActiveSessions(hub, ttlMs);
  const expectedKeys = [];
  for (const [instId, tabs] of oracle.activeInstances.entries()) {
    for (const tabId of tabs) {
      expectedKeys.push(`${instId}:${tabId}`);
      const picked = pickSession(hub, ttlMs, tabId, instId);
      assert.equal(
        picked?.browser_instance_id,
        instId,
        `seed=${seed} step=${step}: pickSession leaked cross-instance session for tab ${tabId}`,
      );
      assert.equal(picked?.tab_id, tabId);
    }
    const missingTab = "999";
    assert.throws(
      () => pickSession(hub, ttlMs, missingTab, instId),
      (error) => error?.errorCode === "TARGET_NOT_FOUND",
      `seed=${seed} step=${step}: missing tab in ${instId} must throw TARGET_NOT_FOUND`,
    );
  }
  assert.deepEqual(
    activeSessions.map((session) => session.session_key).sort(),
    expectedKeys.sort(),
    `seed=${seed} step=${step}: active session inventory diverged`,
  );
}

test("L4 DST: 100-seed multi-instance hub session, protocol, and spoof-isolation invariants", () => {
  const INSTANCE_IDS = ["chrome-work", "chrome-personal", "edge-main"];
  const SHARED_TAB_IDS = ["1", "2", "3"];
  const CONFIG = { sessionTtlMs: 60_000, requestTimeoutMs: 5_000 };

  for (let seed = 1; seed <= 100; seed += 1) {
    const rng = createPrng(seed * 7919);
    const hub = createHubState();
    const oracle = {
      allInstances: INSTANCE_IDS,
      activeInstances: new Map(), // instanceId -> Set<tabId>
      sockets: new Map(), // instanceId -> fakeSocket
      defaultInstance: "",
    };

    for (let step = 0; step < 40; step += 1) {
      const action = Math.floor(rng() * 8);
      const instId = pick(rng, INSTANCE_IDS);

      if (action === 0) {
        // Connect valid protocol revision 2 extension with random overlapping tab subset.
        const socket = createFakeSocket(`${instId}-s${step}`);
        const tabs = SHARED_TAB_IDS.filter(() => rng() < 0.65).map((id) => ({
          id,
          url: `https://${instId}.example/tab-${id}`,
          title: `${instId} tab ${id}`,
        }));
        handleSocketMessage(hub, CONFIG, socket, JSON.stringify({
          type: "ext_ready",
          browser_instance_id: instId,
          extension_identity: validIdentity(2),
          tabs,
        }));
        oracle.sockets.set(instId, socket);
        oracle.activeInstances.set(instId, new Set(tabs.map((tab) => tab.id)));
      } else if (action === 1) {
        // Legacy protocol revision 1 handshake MUST be rejected and NEVER activate instance.
        const legacySocket = createFakeSocket(`legacy-${instId}-s${step}`);
        const wasActive = oracle.activeInstances.has(instId);
        const existingSocket = oracle.sockets.get(instId);
        // Only run legacy attack on an offline instance so we don't clobber an active socket
        // without modeling replacement; verify rejection error is always emitted.
        if (!wasActive) {
          handleSocketMessage(hub, CONFIG, legacySocket, JSON.stringify({
            type: "ext_ready",
            browser_instance_id: instId,
            extension_identity: validIdentity(1),
            tabs: [{ id: "1", url: "https://legacy.example", title: "legacy" }],
          }));
          assert.equal(
            legacySocket.sent.some((msg) => msg.errorCode === "EXTENSION_PROTOCOL_INCOMPATIBLE"),
            true,
            `seed=${seed} step=${step}: protocol rev 1 must emit EXTENSION_PROTOCOL_INCOMPATIBLE`,
          );
          assert.equal(oracle.activeInstances.has(instId), false);
        } else if (existingSocket) {
          // Send a valid tabs_update instead.
          const tabs = SHARED_TAB_IDS.filter(() => rng() < 0.6).map((id) => ({
            id,
            url: `https://${instId}.example/u-${step}-${id}`,
            title: `updated ${id}`,
          }));
          handleSocketMessage(hub, CONFIG, existingSocket, JSON.stringify({
            type: "tabs_update",
            browser_instance_id: instId,
            tabs,
          }));
          oracle.activeInstances.set(instId, new Set(tabs.map((tab) => tab.id)));
        }
      } else if (action === 2) {
        // Disconnect an instance if connected.
        const socket = oracle.sockets.get(instId);
        if (socket && oracle.activeInstances.has(instId)) {
          markExtensionDisconnected(hub, instId, socket);
          markBrowserInstanceSessionsDisconnected(hub, instId);
          oracle.activeInstances.delete(instId);
        }
      } else if (action === 3) {
        // tabs_update from active instance OR spoofed cross-instance tabs_update.
        const activeIds = [...oracle.activeInstances.keys()];
        if (activeIds.length >= 2) {
          const senderId = pick(rng, activeIds);
          const victimId = activeIds.find((id) => id !== senderId);
          const senderSocket = oracle.sockets.get(senderId);
          handleSocketMessage(hub, CONFIG, senderSocket, JSON.stringify({
            type: "tabs_update",
            browser_instance_id: victimId,
            tabs: [{ id: "777", url: "https://spoof.example", title: "spoofed" }],
          }));
          // Victim tabs MUST remain completely untouched.
          assert.equal(oracle.activeInstances.get(victimId).has("777"), false);
        }
      } else if (action === 4) {
        // Set default browser instance.
        if (oracle.activeInstances.has(instId)) {
          setDefaultBrowserInstance(hub, instId);
          oracle.defaultInstance = instId;
        } else {
          assert.throws(
            () => setDefaultBrowserInstance(hub, instId),
            (error) => error?.errorCode === "BROWSER_INSTANCE_UNAVAILABLE",
          );
        }
      } else if (action === 5) {
        // Clear default browser instance.
        clearDefaultBrowserInstance(hub);
        oracle.defaultInstance = "";
      } else if (action === 6) {
        // Cross-instance spoofed result settlement MUST be ignored.
        const activeIds = [...oracle.activeInstances.keys()];
        if (activeIds.length >= 2) {
          const targetId = activeIds[0];
          const attackerId = activeIds[1];
          const targetSocket = oracle.sockets.get(targetId);
          const attackerSocket = oracle.sockets.get(attackerId);
          let settled = false;
          const relayId = `dst-relay-${seed}-${step}`;
          const timer = setTimeout(() => {}, 60_000);
          hub.pendingExec.set(relayId, {
            timer,
            resolve: () => {
              settled = true;
            },
            reject: () => {
              settled = true;
            },
            replySocket: null,
            replyId: relayId,
            browserInstanceId: targetId,
            extensionSocket: targetSocket,
          });
          try {
            // Attacker socket claiming targetId MUST be ignored.
            handleSocketMessage(hub, CONFIG, attackerSocket, JSON.stringify({
              type: "result",
              id: relayId,
              browser_instance_id: targetId,
              result: { spoof: true },
            }));
            assert.equal(settled, false, `seed=${seed} step=${step}: attacker socket settled target pendingExec`);
            // Target socket with mismatched browser_instance_id MUST be ignored.
            handleSocketMessage(hub, CONFIG, targetSocket, JSON.stringify({
              type: "result",
              id: relayId,
              browser_instance_id: attackerId,
              result: { spoof: true },
            }));
            assert.equal(settled, false, `seed=${seed} step=${step}: mismatched instance payload settled pendingExec`);
            assert.equal(hub.pendingExec.has(relayId), true);
          } finally {
            clearTimeout(timer);
            hub.pendingExec.delete(relayId);
          }
        }
      } else {
        // Update tabs on active instance.
        const socket = oracle.sockets.get(instId);
        if (socket && oracle.activeInstances.has(instId)) {
          const tabs = SHARED_TAB_IDS.filter(() => rng() < 0.7).map((id) => ({
            id,
            url: `https://${instId}.example/s${step}/${id}`,
            title: `t${id}`,
          }));
          handleSocketMessage(hub, CONFIG, socket, JSON.stringify({
            type: "tabs_update",
            browser_instance_id: instId,
            tabs,
          }));
          oracle.activeInstances.set(instId, new Set(tabs.map((tab) => tab.id)));
        }
      }

      assertHubInvariants(hub, oracle, CONFIG.sessionTtlMs, seed, step);
    }
  }
});

test("L4 DST: 100-seed adopted tab navigation guard and suspension state-machine invariants", () => {
  for (let seed = 1; seed <= 100; seed += 1) {
    const rng = createPrng(seed * 104729);
    let epoch = 1;
    const makeFreshRecord = () => ({
      tab_id: "tab-42",
      browser_instance_id: "chrome-work",
      ownership_origin: "user_adopted",
      ownership_generation: `own-${seed}-${epoch}`,
      lease_id: `lease-${seed}-${epoch}`,
      connection_generation: `tmwd_ws:ws://127.0.0.1:9:${epoch}`,
      navigation_generation: 0,
      navigation_authorization_id: "",
      navigation_authorized_until: "",
      navigation_authorized_reason: "",
      url: "https://app.example/start",
      title: "Start",
      observed_url: "https://app.example/start",
      observed_title: "Start",
      adopted_document_identity: browserDocumentIdentity({
        browser_instance_id: "chrome-work",
        tab_id: "tab-42",
        url: "https://app.example/start",
      }),
      suspended: false,
      suspension_reason: "",
    });

    let record = makeFreshRecord();
    let lastConsumedAuthId = "";

    for (let step = 0; step < 40; step += 1) {
      const action = Math.floor(rng() * 9);
      const nextUrl = `https://app.example/step-${step}`;
      const stepNowMs = 1_700_000_000_000 + step * 1_000;
      const basePolicy = {
        managed: true,
        ownership_generation: record.ownership_generation,
        lease_id: record.lease_id,
        navigation_generation: record.navigation_generation,
        last_navigation_actor: record.last_navigation_actor ?? "none",
        last_navigation_authorization_id: "",
        last_navigation_url: record.observed_url,
        last_navigation_at: new Date(stepNowMs).toISOString(),
      };

      if (action === 0) {
        // Authorized agent navigation within TTL:
        // - If record is NOT suspended: MUST advance generation and clear single-use auth id.
        // - If record IS ALREADY suspended: MUST remain suspended until explicit re-adoption.
        const wasSuspended = record.suspended === true;
        const auth = createNavigationAuthorization(record, "agent_navigate", { now_ms: stepNowMs });
        const armed = { ...record, ...auth };
        const result = reconcileAdoptedNavigation(
          armed,
          {
            url: nextUrl,
            title: `Step ${step}`,
            connection_generation: armed.connection_generation,
            policy_status: {
              ...basePolicy,
              navigation_generation: armed.navigation_generation + 1,
              last_navigation_actor: "agent_authorized",
              last_navigation_authorization_id: auth.navigation_authorization_id,
              last_navigation_url: nextUrl,
            },
          },
          { now: new Date(stepNowMs + 1_000).toISOString() },
        );
        if (wasSuspended) {
          assert.equal(
            result.status,
            "suspended",
            `seed=${seed} step=${step}: already-suspended record must never be unsuspended by navigation`,
          );
          assert.equal(result.record.suspended, true);
          assert.equal(result.record.navigation_authorization_id, "");
        } else {
          assert.equal(result.status, "authorized_navigation_accepted", `seed=${seed} step=${step}`);
          assert.equal(result.record.suspended, false);
          assert.equal(result.record.navigation_generation, armed.navigation_generation + 1);
          assert.equal(result.record.navigation_authorization_id, "");
          assert.equal(
            result.record.adopted_document_identity,
            browserDocumentIdentity({
              browser_instance_id: armed.browser_instance_id,
              tab_id: armed.tab_id,
              url: nextUrl,
            }),
          );
        }
        lastConsumedAuthId = auth.navigation_authorization_id;
        record = result.record;
      } else if (action === 8) {
        // Expired navigation authorization MUST fail closed and suspend even with matching auth id.
        const auth = createNavigationAuthorization(record, "agent_navigate", {
          now_ms: stepNowMs,
          ttl_ms: 1_000,
        });
        const armed = { ...record, ...auth };
        const result = reconcileAdoptedNavigation(
          armed,
          {
            url: nextUrl,
            title: `Expired ${step}`,
            connection_generation: armed.connection_generation,
            policy_status: {
              ...basePolicy,
              navigation_generation: armed.navigation_generation + 1,
              last_navigation_actor: "agent_authorized",
              last_navigation_authorization_id: auth.navigation_authorization_id,
              last_navigation_url: nextUrl,
            },
          },
          { now: new Date(stepNowMs + 1_001 + Math.floor(rng() * 60_000)).toISOString() },
        );
        assert.equal(result.status, "suspended", `seed=${seed} step=${step}: expired auth must suspend`);
        assert.equal(result.reason, "navigation_authorization_expired");
        assert.equal(result.record.suspended, true);
        assert.equal(result.record.navigation_authorization_id, "");
        record = result.record;
      } else if (action === 1) {
        // Out-of-band navigation (or replay of an ALREADY-CONSUMED auth id): MUST suspend.
        const replayId = lastConsumedAuthId && rng() < 0.5 ? lastConsumedAuthId : "forged-auth";
        const result = reconcileAdoptedNavigation(record, {
          url: nextUrl,
          title: `External ${step}`,
          connection_generation: record.connection_generation,
          policy_status: {
            ...basePolicy,
            navigation_generation: record.navigation_generation + 1,
            last_navigation_actor: rng() < 0.5 ? "user_or_external" : "agent_authorized",
            last_navigation_authorization_id: replayId,
            last_navigation_url: nextUrl,
          },
        });
        assert.equal(result.status, "suspended", `seed=${seed} step=${step}: out-of-band/replay nav must suspend`);
        assert.equal(result.reason, "out_of_band_navigation");
        assert.equal(result.record.suspended, true);
        record = result.record;
      } else if (action === 2) {
        // Managed policy missing: MUST suspend.
        const result = reconcileAdoptedNavigation(record, {
          connection_generation: record.connection_generation,
          policy_status: { ...basePolicy, managed: false },
        });
        assert.equal(result.status, "suspended");
        assert.equal(result.reason, "managed_policy_missing");
        assert.equal(result.record.suspended, true);
        record = result.record;
      } else if (action === 3) {
        // Ownership or lease drift: MUST suspend.
        const driftOwnership = rng() < 0.5;
        const result = reconcileAdoptedNavigation(record, {
          connection_generation: record.connection_generation,
          policy_status: {
            ...basePolicy,
            ownership_generation: driftOwnership ? `${record.ownership_generation}-drifted` : record.ownership_generation,
            lease_id: driftOwnership ? record.lease_id : `${record.lease_id}-drifted`,
          },
        });
        assert.equal(result.status, "suspended");
        assert.equal(result.reason, "ownership_or_lease_changed");
        assert.equal(result.record.suspended, true);
        record = result.record;
      } else if (action === 4) {
        // Connection generation drift (service worker / bridge reconnect): MUST suspend.
        const result = reconcileAdoptedNavigation(record, {
          connection_generation: `${record.connection_generation}-reconnected`,
          policy_status: basePolicy,
        });
        assert.equal(result.status, "suspended");
        assert.equal(result.reason, "connection_generation_changed");
        assert.equal(result.record.suspended, true);
        record = result.record;
      } else if (action === 5) {
        // Generation regression (only meaningful when prior > 0): MUST suspend.
        if (record.navigation_generation > 0) {
          const result = reconcileAdoptedNavigation(record, {
            connection_generation: record.connection_generation,
            policy_status: {
              ...basePolicy,
              navigation_generation: record.navigation_generation - 1,
            },
          });
          assert.equal(result.status, "suspended");
          assert.equal(result.reason, "navigation_generation_regressed");
          assert.equal(result.record.suspended, true);
          record = result.record;
        }
      } else if (action === 6) {
        // No-op observation MUST preserve exact suspended state (never silently un-suspend!).
        const wasSuspended = record.suspended === true;
        const result = reconcileAdoptedNavigation(record, {
          url: record.observed_url,
          title: record.observed_title,
          connection_generation: record.connection_generation,
          policy_status: basePolicy,
        });
        assert.equal(
          result.record.suspended,
          wasSuspended,
          `seed=${seed} step=${step}: noop observation must never silently clear suspended state`,
        );
        assert.equal(result.status, wasSuspended ? "suspended" : "unchanged");
        record = result.record;
      } else {
        // Explicit re-adoption resets to fresh epoch.
        epoch += 1;
        record = makeFreshRecord();
        lastConsumedAuthId = "";
      }
    }
  }
});
