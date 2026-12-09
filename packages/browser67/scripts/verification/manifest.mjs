const DEFAULT_CHANGED_PATHS = ["src/**", "contracts/**", "scripts/**", "package.json"];
const SCREENSHOT_CHANGED_PATHS = [
  "src/browser-screenshot/**",
  "src/server/browser-core/screenshot.mjs",
  "src/mcp/browser/tool-registry.mjs",
  "src/tool-schemas/screenshot-ops.mjs",
  "src/tmwd-runtime/**",
  "extension/**",
  "contracts/browser-screenshot-live-smoke.mjs",
  "contracts/screenshot-stability-contract.mjs",
  "scripts/screenshot-stability.mjs",
  ".review-craft.json",
  "package.json",
];

function npmEntry(id, script, options = {}) {
  return {
    id,
    command: ["npm", "run", script, ...(options.args ?? [])],
    script,
    label: options.label ?? script,
    changed_paths: options.changed_paths ?? DEFAULT_CHANGED_PATHS,
    requirements: options.requirements ?? ["node"],
    parallel_safe: options.parallel_safe === true,
  };
}

function commandEntry(id, command, options = {}) {
  return {
    id,
    command,
    label: options.label ?? command.join(" "),
    changed_paths: options.changed_paths ?? DEFAULT_CHANGED_PATHS,
    requirements: options.requirements ?? ["node"],
    parallel_safe: options.parallel_safe === true,
  };
}

const entries = [
  npmEntry("update-release-contract", "check:update-release", { parallel_safe: true }),
  npmEntry("lint", "lint", { parallel_safe: true }),
  npmEntry("type-check", "type-check", { parallel_safe: true }),
  npmEntry("dependency-boundaries", "check:dependency-boundaries", { parallel_safe: true }),
  npmEntry("syntax", "check:syntax", { parallel_safe: true }),
  npmEntry("core-coverage", "coverage:core", {
    parallel_safe: true,
    changed_paths: [
      "src/browser/content/snapshot-store.mjs",
      "src/browser/execution/batch-references.mjs",
      "src/browser/execution/page-script.mjs",
      "src/runtime/adoption/**",
      "src/runtime/downloads/**",
      "src/runtime/network/**",
      "src/runtime/sessions/**",
      "src/runtime/tab-scheduler.mjs",
      "src/tmwd-runtime/health.mjs",
      "test/runtime-core.test.mjs",
      "package.json",
    ],
  }),
  npmEntry("security-invariants", "test:security", {
    parallel_safe: true,
    changed_paths: [
      "src/tab-workspace/**",
      "src/tmwd-hub/**",
      "src/auth/profile-store/**",
      "src/runtime/redaction.mjs",
      "test/security-invariants.test.mjs",
      "package.json",
    ],
  }),
  npmEntry("dst-state-machine", "test:dst", {
    parallel_safe: true,
    changed_paths: [
      "src/tab-workspace/navigation-guard.mjs",
      "src/tmwd-hub/**",
      "test/dst-state-machine.test.mjs",
      "package.json",
    ],
  }),
  npmEntry("bug-properties", "test:bug-properties", {
    parallel_safe: true,
    changed_paths: [
      "src/browser/content/semantic-diff.mjs",
      "src/browser-screenshot/clip.mjs",
      "src/js-reverse-server/artifacts.mjs",
      "src/runtime/downloads/store.mjs",
      "src/runtime/jobs/store.mjs",
      "src/runtime/redaction.mjs",
      "src/runtime/runs/**",
      "src/runtime/tool-errors.mjs",
      "scripts/setup-extension/registry.mjs",
      "test/bug-properties.test.mjs",
      "package.json",
    ],
  }),
  npmEntry("mutation-check", "check:mutation", {
    changed_paths: [
      "src/tab-workspace/**",
      "src/tmwd-hub/**",
      "src/auth/profile-store/**",
      "src/runtime/redaction.mjs",
      "scripts/mutation-check.mjs",
      "test/security-invariants.test.mjs",
      "contracts/browser-content-core-contract.mjs",
      "contracts/browser67-hub-relay-contract.mjs",
      "package.json",
    ],
  }),
  npmEntry("mcp", "check:mcp", { parallel_safe: true }),
  npmEntry("browser-runtime", "check:browser-runtime", { parallel_safe: true }),
  npmEntry("tool-journal", "check:tool-journal", { parallel_safe: true }),
  npmEntry("browser-content-core", "check:browser-content-core", { parallel_safe: true }),
  npmEntry("run-store", "check:run-store", { parallel_safe: true }),
  npmEntry("runtime-maintenance", "check:runtime-maintenance", {
    parallel_safe: true,
    changed_paths: [
      "src/runtime/**",
      "src/browser-screenshot/artifact.mjs",
      "scripts/audit-runtime-permissions.mjs",
      "scripts/prune-empty-run-groups.mjs",
      "scripts/terminalize-stale-runs.mjs",
      "contracts/runtime-maintenance-contract.mjs",
      "package.json",
    ],
  }),
  npmEntry("job-persistence", "check:job-persistence", { parallel_safe: true }),
  npmEntry("hub-control", "check:hub-control", { parallel_safe: true }),
  npmEntry("hub-relay", "check:hub-relay", { parallel_safe: true }),
  npmEntry("doctor-schema", "check:doctor-schema", { parallel_safe: true }),
  npmEntry("js-reverse-mcp", "check:js-reverse-mcp", { parallel_safe: true, changed_paths: ["src/mcp/js-reverse/**", "src/js-reverse-server/**", "contracts/js-reverse-**", "skills/js-reverse/**"] }),
  npmEntry("js-reverse-upstream", "check:js-reverse-upstream", { parallel_safe: true, changed_paths: ["docs/upstream/js-reverse/**", "contracts/js-reverse-**", "UPSTREAM.review.json"] }),
  npmEntry("js-reverse-upstream-audit-contract", "check:js-reverse-upstream-audit", { parallel_safe: true, changed_paths: ["docs/upstream/js-reverse/**", "contracts/js-reverse-**", "scripts/js-reverse-**"] }),
  npmEntry("js-reverse-absorption", "check:js-reverse-absorption-matrix", { parallel_safe: true, changed_paths: ["docs/upstream/js-reverse/**", "contracts/js-reverse-**"] }),
  npmEntry("active-skill-sync-contract", "check:active-skill-sync", { parallel_safe: true, changed_paths: ["skills/**", "contracts/active-skill-**", "scripts/active-skill-**"] }),
  npmEntry("skills-roots-audit-contract", "check:skills-roots-audit", { parallel_safe: true, changed_paths: ["skills/**", "contracts/skills-roots-**", "scripts/skills-roots-**"] }),
  npmEntry("browser67-naming", "check:browser67-naming", { parallel_safe: true, changed_paths: ["src/**", "docs/**", "skills/**", "README.md", "package.json"] }),
  npmEntry("readme", "check:readme", { parallel_safe: true, changed_paths: ["README.md", "docs/**", "THIRD_PARTY_NOTICES.md", "UPSTREAM.lock.json", "UPSTREAM.review.json", "contracts/readme-contract.mjs", "package.json"] }),
  npmEntry("runtime-home", "check:runtime-home", { parallel_safe: true, changed_paths: ["src/runtime/**", "scripts/migrate-**", "contracts/runtime-**"] }),
  npmEntry("project-structure", "check:project-structure", { parallel_safe: true, changed_paths: ["src/**", "scripts/project-structure-audit.mjs", "docs/project-structure.md"] }),
  npmEntry("change-set-contract", "check:change-set-contract", { parallel_safe: true, changed_paths: ["scripts/change-set-lib.mjs", "contracts/change-set-contract.mjs"] }),
  npmEntry("setup-extension", "check:setup-extension", { parallel_safe: true, changed_paths: ["extension/**", "src/extension/**", "scripts/setup-extension.mjs", "scripts/setup-extension/**", "scripts/build-extension.mjs", "contracts/setup-extension-contract.mjs"] }),
  npmEntry("extension-build", "check:extension-build", { parallel_safe: true, changed_paths: ["extension/**", "src/extension/**", "scripts/build-extension.mjs", "contracts/extension-build-contract.mjs"] }),
  npmEntry("extension-managed-runtime", "check:extension-managed-runtime", { parallel_safe: true, changed_paths: ["extension/**", "contracts/extension-managed-runtime-contract.mjs"] }),
  npmEntry("extension-debugger-runtime", "check:extension-debugger-runtime", { parallel_safe: true, changed_paths: ["extension/**", "scripts/build-extension.mjs", "contracts/extension-debugger-runtime-contract.mjs"] }),
  npmEntry("extension-install-doctor", "check:extension-install-doctor", { parallel_safe: true, changed_paths: ["extension/**", "src/extension/**", "scripts/build-extension.mjs", "scripts/extension-install-doctor.mjs", "contracts/extension-install-doctor-contract.mjs"] }),
  npmEntry("extension-reload-live-contract", "check:extension-reload-live", { parallel_safe: true, changed_paths: ["scripts/reload-extension-live.mjs", "contracts/extension-reload-live-contract.mjs"] }),
  npmEntry("agent-integration-doctor", "check:agent-integration-doctor", { parallel_safe: true, changed_paths: ["AGENTS.md", "docs/agent-setup.md", "docs/global-prompt-snippet.md", "skills/**", "scripts/agent-integration-doctor.mjs", "contracts/agent-integration-doctor-contract.mjs", "package.json"] }),
  npmEntry("performance-smoke", "check:performance-smoke", { changed_paths: ["src/**", "scripts/performance-smoke.mjs"] }),
  npmEntry("screenshot-stability-contract", "check:screenshot-stability-contract", { parallel_safe: true, changed_paths: SCREENSHOT_CHANGED_PATHS }),
  npmEntry("runtime-cleanup", "check:runtime-cleanup", { parallel_safe: true, changed_paths: ["src/runtime/runs/**", "src/runtime/jobs/**", "scripts/cleanup-runtime-artifacts.mjs", "contracts/runtime-artifact-cleanup-contract.mjs"] }),
  npmEntry("task-templates", "check:task-templates", { parallel_safe: true, changed_paths: ["docs/**", "scripts/task-template.mjs"] }),
  npmEntry("regression-matrix", "check:regression-matrix", { parallel_safe: true, changed_paths: ["scripts/regression-matrix.mjs", "package.json"] }),
  npmEntry("verification-manifest", "check:verification-manifest", { parallel_safe: true, changed_paths: ["scripts/verification/**", "scripts/verification-manifest.mjs", "scripts/run-verification.mjs", "scripts/verify.mjs", "package.json"] }),
  npmEntry("verification-runner", "check:verification-runner", { parallel_safe: true, changed_paths: ["scripts/run-verification.mjs", "contracts/verification-runner-contract.mjs", "package.json"] }),
  npmEntry("upstream-audit-contract", "check:upstream-audit", { parallel_safe: true, changed_paths: ["extension/**", "UPSTREAM.lock.json", "UPSTREAM.review.json", "contracts/upstream-**", "scripts/upstream-audit.mjs", "scripts/upstream-paths.mjs"] }),
  npmEntry("upstream-lock-contract", "check:upstream-lock", { parallel_safe: true, changed_paths: ["UPSTREAM.lock.json", "scripts/upstream-lock.mjs", "scripts/upstream-paths.mjs", "contracts/upstream-lock-contract.mjs"] }),
  npmEntry("extension-upstream-sync-contract", "check:extension-upstream-sync", { parallel_safe: true, changed_paths: ["extension/**", "scripts/sync-genericagent-extension.mjs", "scripts/upstream-paths.mjs", "UPSTREAM.review.json", "contracts/extension-upstream-sync-contract.mjs"] }),
  npmEntry("upstream-review-contract", "check:upstream-review", { parallel_safe: true, changed_paths: ["UPSTREAM.review.json", "contracts/upstream-review-**"] }),
  npmEntry("upstream-review-refresh-contract", "check:upstream-review-refresh-plan", { parallel_safe: true, changed_paths: ["UPSTREAM.review.json", "scripts/upstream-review-**", "contracts/upstream-review-**"] }),
  npmEntry("tmwd-runtime-dispose", "check:tmwd-runtime-dispose", { parallel_safe: true, changed_paths: ["src/tmwd-runtime/**", "contracts/tmwd-runtime-dispose-contract.mjs"] }),
  npmEntry("tmwd-transport-health", "check:tmwd-transport-health", { parallel_safe: true, changed_paths: ["src/tmwd-runtime/**", "contracts/tmwd-transport-health-contract.mjs"] }),
  npmEntry("extension-bridge", "check:extension", { parallel_safe: true, changed_paths: ["extension/**", "scripts/check-extension-bridge.mjs"] }),
  npmEntry("release-readiness-contract", "check:release-readiness", { parallel_safe: true, changed_paths: ["scripts/release-readiness.mjs", "package.json", "docs/**"] }),

  commandEntry("managed-baseline-start", ["node", "scripts/check-managed-tab-cleanup.mjs", "--write-baseline", "{managed_baseline}"], { label: "managed tab cleanup baseline", changed_paths: ["src/tab-workspace/**", "scripts/check-managed-tab-cleanup.mjs"] }),
  npmEntry("extension-upstream-check", "extension:check", { changed_paths: ["extension/**", "scripts/sync-genericagent-extension.mjs", "scripts/upstream-paths.mjs", "UPSTREAM.lock.json", "UPSTREAM.review.json"] }),
  npmEntry("upstream-lock-check", "upstream:check", { changed_paths: ["extension/**", "UPSTREAM.lock.json"] }),
  npmEntry("upstream-audit", "upstream:audit", { changed_paths: ["extension/**", "UPSTREAM.lock.json", "UPSTREAM.review.json"] }),
  npmEntry("upstream-audit-latest", "upstream:audit:latest", { changed_paths: ["extension/**", "UPSTREAM.lock.json", "UPSTREAM.review.json"], requirements: ["node", "network"] }),
  npmEntry("upstream-review-refresh", "upstream:review-refresh-plan", { changed_paths: ["UPSTREAM.review.json", "scripts/upstream-review-refresh-plan.mjs"] }),
  npmEntry("js-reverse-upstream-audit", "js-reverse:upstream-audit", { args: ["--", "--json"], changed_paths: ["docs/upstream/js-reverse/**", "scripts/js-reverse-upstream-audit.mjs"], requirements: ["node", "network"] }),
  npmEntry("skills-active-diff", "skills:active:diff", { changed_paths: ["skills/**", "scripts/active-skill-sync.mjs"] }),
  npmEntry("skills-roots-audit", "skills:roots:audit", { changed_paths: ["skills/**", "scripts/skills-roots-audit.mjs"] }),
  npmEntry("skills-check", "skills:check", { changed_paths: ["skills/**", "docs/js-reverse/**", "scripts/check-js-reverse-sync.mjs"] }),
  npmEntry("captcha-router", "check:captcha-router", { changed_paths: ["src/auth/captcha/**", "contracts/browser-captcha-**"] }),
  npmEntry("captcha-provider-jfbym", "check:captcha-provider-jfbym", { changed_paths: ["src/auth/captcha/**", "contracts/browser-captcha-**"] }),
  npmEntry("captcha-provider-jfbym-setup", "check:captcha-provider-jfbym-setup", { changed_paths: ["scripts/setup-captcha-provider-jfbym.mjs", "contracts/browser-captcha-provider-jfbym-setup-contract.mjs"] }),
  npmEntry("captcha-provider-jfbym-coordinate", "check:captcha-provider-jfbym-coordinate", { changed_paths: ["src/auth/captcha/**", "contracts/browser-captcha-provider-jfbym-coordinate-contract.mjs"] }),
  npmEntry("change-set", "check:change-set", { changed_paths: ["**"] }),
  npmEntry("readiness", "check:readiness", { changed_paths: ["**"] }),
  npmEntry("live-doctor", "check:live:doctor", { requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("browser-live", "check:live", { requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("js-reverse-live", "check:js-reverse-live", { requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("managed-tab-live", "check:managed-tab-live", { requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("tmwd-performance-live", "check:tmwd-performance-live", { requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("screenshot-live", "check:screenshot-live", { changed_paths: SCREENSHOT_CHANGED_PATHS, requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("screenshot-stability", "check:screenshot-stability", { changed_paths: SCREENSHOT_CHANGED_PATHS, requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("file-ops-live", "check:file-ops-live", { requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("console-live", "check:console-live", { requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("auth-live", "check:auth-live", { requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("captcha-assist-live", "check:captcha-assist-live", { requirements: ["node", "tmwd_hub", "browser67_extension"] }),
  npmEntry("native-pointer", "check:native-pointer", { requirements: ["node", "native_capability_probe"] }),
  npmEntry("native-live", "check:native-live", { requirements: ["node", "interactive_gui"] }),
  npmEntry("ljqctrl", "check:ljqctrl", { requirements: ["node", "platform_capability_probe"] }),
  npmEntry("optional-live-proofs", "check:optional-live-proofs", { requirements: ["node", "optional_external_proofs"] }),
  npmEntry("optional-live-plan", "plan:optional-live-proofs"),
  npmEntry("optional-live-status", "proof:optional-live-status"),
  commandEntry("managed-baseline-end", ["node", "scripts/check-managed-tab-cleanup.mjs", "--baseline-file", "{managed_baseline}"], { label: "managed tab cleanup finalizer", changed_paths: ["src/tab-workspace/**", "scripts/check-managed-tab-cleanup.mjs"] }),
  commandEntry("npm-audit", ["npm", "audit", "--audit-level=moderate"], { changed_paths: ["package.json", "package-lock.json"], requirements: ["node", "network"] }),
  npmEntry("active-skill-strict", "skills:active:check", { changed_paths: ["skills/**", "scripts/active-skill-sync.mjs"] }),
  npmEntry("remote-cdp", "check:remote-cdp", {
    changed_paths: [
      "src/cdp-runtime/**",
      "src/cdp-runtime/**",
      "src/browser/**",
      "src/server/browser-core/execute-js.mjs",
      "contracts/browser67-live-contract.mjs",
      "contracts/browser67-live-contract/**",
      "contracts/browser67-live-gate.mjs",
      "contracts/browser67-live-gate/**",
      "contracts/browser67-remote-cdp-contract/**",
    ],
    requirements: ["node", "local_chrome"],
  }),
  commandEntry("release-ready", ["node", "scripts/release-readiness.mjs", "--require-clean", "--require-synced", "--require-current-upstreams"], { changed_paths: ["**"], requirements: ["clean_git", "synced_origin_main", "network"] }),
  commandEntry("release-ready-strict", ["node", "scripts/release-readiness.mjs", "--require-clean", "--require-synced", "--require-current-upstreams", "--strict-optional-proofs"], { changed_paths: ["**"], requirements: ["clean_git", "synced_origin_main", "network", "optional_external_proofs"] }),
];

const tiers = {
  fast: {
    purpose: "Fast static and core runtime feedback for local edits.",
    steps: ["lint", "type-check", "dependency-boundaries", "syntax", "core-coverage", "security-invariants", "dst-state-machine", "bug-properties", "mcp", "browser-runtime", "tool-journal", "browser-content-core", "run-store", "runtime-maintenance", "job-persistence"],
  },
  check: {
    purpose: "Deterministic repository contracts without requiring a real browser profile.",
    steps: [
      "lint", "type-check", "dependency-boundaries", "syntax", "core-coverage", "security-invariants", "dst-state-machine", "bug-properties", "mcp", "browser-runtime", "tool-journal", "browser-content-core", "run-store", "runtime-maintenance", "job-persistence",
      "hub-control", "hub-relay", "doctor-schema", "js-reverse-mcp", "js-reverse-upstream", "js-reverse-upstream-audit-contract",
      "js-reverse-absorption", "active-skill-sync-contract", "skills-roots-audit-contract", "browser67-naming", "readme", "runtime-home",
      "project-structure", "change-set-contract", "setup-extension", "extension-build", "extension-managed-runtime", "extension-debugger-runtime", "extension-install-doctor", "screenshot-stability-contract",
      "extension-reload-live-contract", "agent-integration-doctor",
      "runtime-cleanup", "task-templates", "regression-matrix", "verification-manifest", "verification-runner", "upstream-audit-contract", "upstream-lock-contract", "extension-upstream-sync-contract", "upstream-review-contract",
      "upstream-review-refresh-contract", "tmwd-runtime-dispose", "tmwd-transport-health", "extension-bridge",
      "release-readiness-contract", "update-release-contract",
      "performance-smoke", "mutation-check",
    ],
  },
  ci: {
    purpose: "Deterministic checks, canonical skill sync, and dependency audit.",
    steps: ["@check", "skills-check", "npm-audit"],
  },
  verify: {
    purpose: "Release-grade local verification with live TMWD gates and managed-tab leak detection.",
    steps: [
      "managed-baseline-start", "extension-upstream-check", "upstream-lock-check", "upstream-audit", "upstream-audit-latest",
      "upstream-review-refresh", "js-reverse-upstream-audit", "skills-active-diff", "skills-roots-audit", "skills-check", "@check",
      "captcha-router", "captcha-provider-jfbym", "captcha-provider-jfbym-setup", "captcha-provider-jfbym-coordinate", "change-set",
      "readiness", "live-doctor", "browser-live", "js-reverse-live", "managed-tab-live", "tmwd-performance-live", "screenshot-live", "file-ops-live", "console-live", "auth-live", "captcha-assist-live",
      "native-pointer", "native-live", "ljqctrl", "optional-live-proofs", "optional-live-plan", "optional-live-status",
      "managed-baseline-end", "npm-audit",
    ],
  },
  local: {
    purpose: "Default verify plus strict active-skill drift detection.",
    steps: ["@verify", "active-skill-strict"],
  },
  live: {
    purpose: "Real-browser TMWD behavior without deterministic repository checks.",
    steps: ["live-doctor", "browser-live", "js-reverse-live", "managed-tab-live", "tmwd-performance-live", "auth-live", "captcha-assist-live", "screenshot-live", "file-ops-live", "console-live"],
  },
  platform: {
    purpose: "Explicit remote-CDP and native/platform capability gates.",
    steps: ["remote-cdp", "native-pointer", "native-live", "ljqctrl", "optional-live-proofs"],
  },
  all: {
    purpose: "Local release-grade verification plus isolated remote-CDP proof.",
    steps: ["@local", "remote-cdp"],
  },
  release: {
    purpose: "Verify then require a clean, synced checkout and current upstream evidence.",
    steps: ["@verify", "screenshot-stability", "release-ready"],
  },
  "release-strict": {
    purpose: "Release verification with required optional external proofs.",
    steps: ["@verify", "screenshot-stability", "release-ready-strict"],
  },
};

function entryMap() {
  return new Map(entries.map((entry) => [entry.id, entry]));
}

function resolveTier(tier, stack = []) {
  if (!tiers[tier]) throw new Error(`unknown verification tier: ${tier}`);
  if (stack.includes(tier)) throw new Error(`verification tier cycle: ${[...stack, tier].join(" -> ")}`);
  const byId = entryMap();
  const resolved = [];
  const seen = new Set();
  for (const step of tiers[tier].steps) {
    const nested = step.startsWith("@")
      ? resolveTier(step.slice(1), [...stack, tier])
      : [byId.get(step)];
    for (const entry of nested) {
      if (!entry) throw new Error(`verification tier ${tier} references missing entry: ${step}`);
      if (seen.has(entry.id)) continue;
      seen.add(entry.id);
      resolved.push(entry);
    }
  }
  return resolved;
}

export {
  entries,
  resolveTier,
  tiers,
};
