# Changelog

All notable local changes to `design-craft` are recorded here.

## 0.11.0 - 2026-12-19

- Radically prune the installable `skills/design-craft/` Skill bundle from 35
  Markdown files (`5,791` lines / `284 KB`) down to a Tool-First 7-file
  architecture (`~320` lines / `34 KB`, `-88%` bytes): a 56-line `SKILL.md`
  that puts deterministic verification commands first plus 6 focused on-demand
  reference modules (`visual-and-surfaces.md`, `design-system-and-css.md`,
  `motion-physics.md`, `native-platforms.md`, `verification-protocol.md`,
  `reference-and-fidelity.md`).
- Validated by a pre-registered, bidirectionally blinded 3-arm real web-app
  generation ablation (`2` tasks x `3` conditions x `3` replicates = 18 runs;
  worker `openai/gpt-6.3-astra`, cross-family multimodal judge
  `deepseek/deepseek-flash` over live `browser67` 1440x900 & 390x844 renders):
  the pruned Tool-First Skill lifted cross-family blind median score from `79.0`
  (full `v0.10.0`) and `76.5` (bare model) to `91.5` (`+12.5` over full,
  `+15.0` over bare; `+19/+20` on 1->N legacy refactor), raised static
  High/Medium defect-free delivery from `0/6` to `6/6`, raised live Chrome
  desktop/mobile/dark physical audit pass rate from `2/6` to `6/6` (`0`
  undersized targets), and raised `design_craft_detect.sh` invocation from
  `0/6` to `6/6`.
- Fix CLI invocation syntax in `SKILL.md` and `verification-protocol.md`
  (`design_craft_detect.sh --target <dir> --full-json` and
  `design_craft_browser_evidence.py --audit-physical-defects <evidence.json>`)
  and add an explicit supplied-copy language and workflow-control preservation
  guard.
- Move `source-map.md` out of the runtime Skill bundle to `docs/source-map.md`,
  tighten `skill_schema.py` mechanical prose caps to `MAX_ENTRYPOINT_LINES = 140`
  and `MAX_TOTAL_PROSE_LINES = 1500`, add legacy-to-canonical conditional
  reference mapping in `route_contract.py` for compatibility with existing host
  route packs, and update required-files, evidence-graph, absorption, scoring,
  and unit-test contracts.

## 0.10.0 - 2026-12-18

- Add a zero-dependency structural frontend analyzer (`portable_structural_v1`)
  in `skills/design-craft/lib/design_craft/detector_policy.py` and overhaul
  `design_craft_css_smell_scan.py`, `design_craft_focus_audit.py`,
  `design_craft_token_audit.py`, `design_craft_static_review.py`, and
  `design_craft_detect.sh`: restore `.html` scanning, add `.vue`/`.svelte`/
  `.astro` SFC markup and `<style>` extraction, distinguish CSS custom-property
  / Tailwind v4 `@theme` declarations from literal token bypasses, add
  project-aware `:focus-visible` contract resolution, parse balanced nested JSX
  callback braces while exempting event-boundary modal wrappers, ignore `@media`
  / `@container` responsive min-widths and prose `#1234` identifiers, and
  deduplicate overlapping motion rules.
- Upgrade `design_craft_browser_evidence.py` (`design-craft.browser-evidence.v1`
  backward-compatible) with ancestor alpha-blended WCAG 2.2 and APCA (`Lc`)
  contrast calculation (including `oklch(...)` / CSS Color 4 canvas resolution),
  `<24x24px` and `<44x44px` interactive target-size audits, `elementFromPoint`
  sticky/fixed overlay occlusion detection, unhandled text-overflow clipping
  detection, accessible-name completeness checks, `--audit-physical-defects`,
  and runtime-metric score anti-inflation guards.
- Decouple `SKILL.md` and `impeccable-workflow.md` from hardcoded `~/.codex`
  routing in favor of `$DESIGN_CRAFT_RUNTIME/scripts/design_craft_route.sh`,
  add `adapters/antigravity/README.md` plus `--agent antigravity` init support,
  document host-global aesthetic rule vs project `DESIGN.md` conflict
  arbitration, and add Tailwind v4 `@theme`, OKLCH/APCA dark-surface legibility,
  `@container` / `subgrid`, View Transitions API, Scroll-driven Animations, and
  streaming AI UI mechanics while reducing net runtime prose by 17 lines and
  enforcing a mechanical `<= 5,800`-line prose budget in `skill_schema.py`.
- Add the `evals/generative/` end-to-end UI implementation benchmark suite
  (`ops-triage-workbench-0to1`, `legacy-card-soup-refactor-1toN`,
  `ai-streaming-agent-surface`) with red/green static contract verification and
  live `browser67` Chrome desktop and `390x844` mobile physical/a11y evidence
  (`scripts/design_craft_generative_eval.py`).

## 0.9.0 - 2026-12-15

- Harden deterministic static scanners (`design_craft_focus_audit.py`,
  `design_craft_css_smell_scan.py`, `design_craft_static_review.py`) with six
  new code-first checks (`clickable-non-interactive`, `positive-tabindex`,
  `icon-button-missing-label`, `img-missing-dimensions`,
  `implicit-boolean-state-cluster`, `motion-without-reduced-motion`), fix the
  `fixed-responsive-width` false positive on CSS `max-width`, and back them
  with positive and negative unit tests in `tests/unit/test_static_scanners.py`.
- Extend the redacted `design_craft_browser_evidence.py` runtime sampler
  (backward-compatible under `design-craft.browser-evidence.v1`) to capture
  `clsScore`, `clsEntryCount`, `fontResourceCount`, `fontTransferBytes`,
  `unsizedImageCount`, and `clickableDivCount`.
- Prune duplicated patch clauses, verbose checklists, and repository-only
  governance sections across installed runtime docs (`SKILL.md`,
  `validation-contract.md`, `impeccable-workflow.md`, `engineering-quality.md`,
  `visual-judgment.md`, `product-ui-taste-review.md`, `design-move-library.md`,
  `surface-playbooks.md`, `system-review.md` — net `-881` lines with zero new
  runtime files) while preserving all 25 package gates.
- Add five targeted, measurement-first UI workflows in place: cold-cache
  throttled and post-interaction CLS verification, measured-UI `Skeleton`
  sizing parity, keyboard-only end-to-end traversal, production first-load gzip
  JS/LCP and web-font byte-subsetting loops, implicit state-machine auditing,
  and copy-subtraction anti-slop discipline.
- Consolidate post-0.8.1 runtime library hardening and complexity reductions
  (`authority.py`, `comp_fidelity.py`, `reference_contract.py`,
  `sealed_rendition.py`, `design_craft_browser_evidence.py`,
  `design_craft_shadow_compare.py`), fix isolated `sys.path` loading in
  `tests/unit/test_dst_invariants.py`, and record the 2026-12-15 bounded
  upstream review (`emilkowalski/skills` through `8660ace`,
  `jakubkrehel/skills` through `f8457b0`, `impeccable` full 705-commit
  bare-clone screen through `a5e8518`).

## 0.8.1 - 2026-11-29

- Restore the scheduled upstream review in the craft67 workflow. Report drift
  and failed remote checks with an Actions summary and downloadable report.
- Cover concealed swipe actions, fixed overlays that obscure focus, and the
  interaction states needed to verify both behaviors in a browser.
- Clarify Motion for React spring and presence APIs. Check effective RTL
  direction at the affected rendered element before diagnosing mirroring.
- Record bounded reviews of the four registered upstreams and their selected
  guidance.
- Keep motion plans focused on the diagnosed interaction. Preserve position
  continuity on re-grab and rank work on frequent keyboard actions by impact.
- Refresh the repeated motion evaluations and the Codex and Pi observations.
  Include the React Native motion reference in the adaptive evaluation.
- Record installation release state from the annotated `design-craft/v*` tag.

## 0.8.0 - 2026-10-12

- Absorb selected upstream behavior: Operate/Read surfaces are code-led,
  Operate comps and dashboards carry real data, meaningful state color and
  headline-metric history (Impeccable); scenario cases are grouped in
  product language (Jakub); motion performance gains a 120Hz frame budget,
  cause-first diagnosis and cheaper-property swaps (Emil
  animation-performance); collapsible sidebars collapse to a usable icon
  rail (Taste redesign-skill).
- Motion audit plans name the candidates set aside, keep speculative
  experiments out of plans, and show complete current and replacement
  blocks.
- Comparative evidence now requires at least three independent trials per
  case and certifies on mean scores (`comparative-aggregate.v1`); archived
  single-run tranches validate for integrity only.
- Evaluation runners isolate operator configuration: Pi runs without user
  extensions or prompt templates, Claude hosts load project settings only,
  and Codex hosts use a private home with only the model provider and
  API-key auth. Runners close stdin for argument prompts, and the Claude
  judge accepts the judgment schema.
- Cross-agent output admission accepts a "Concrete moves" heading, and
  committed behavior domains resolve from the package root inside the
  craft67 monorepo.
- Collected current evidence: nine admitted Codex/Pi/Claude host runs and
  repeated-trial ablations in which design-craft has the highest mean in
  all four cases.

## 0.7.0 - 2026-09-19

- Refresh six controlled Codex/Pi observations and four independently judged
  blind ablations against current behavior projections. Keep static critique
  results separate from Simulator, Emulator, and physical-device evidence.

- Configure native Android CI to install `platform-tools` explicitly instead
  of requesting the retired SDK `tools` package.

- Include submodule revision changes in recovered local upstream comparisons
  even when local Git settings ignore submodules, preserving complete coverage
  and absorption recommendations without changing user configuration.

- Record the bounded Impeccable Rust-engine assessment and current detector
  compatibility boundary. Review the complete upstream delta through
  `f2c7051`, defer adoption, and preserve the compatible pinned revision.

- Decode local Git comparison output explicitly as UTF-8 so Windows locale
  defaults cannot corrupt non-ASCII paths; preserve literal filename newlines.

- Detect incomplete GitHub comparison file and commit lists before issuing an
  absorption recommendation. Recover complete forward ranges from existing
  local Git objects, or explicitly retain manual-review status without fetching
  or advancing upstream review metadata.

- Register Jakub Krehel skills as a fourth pinned provenance submodule, with
  selective adoption metadata, inventory/hash checks, and shared freshness and
  explicit-pin synchronization support. Keep remaining entrypoints deferred.

- Add a persistent-agent surface playbook for truthful task status,
  control handoff, task-shaped results, and recurring work, with scoped use
  and attribution to xAI's design case study. Preserve product architecture,
  execution authority, and runtime evidence boundaries.

- Clarify loaded-Skill helper paths versus repository maintenance commands,
  existing-project authority diagnosis, and bounded Shadow Lab retries while
  preserving failed receipts and source/runtime evidence boundaries.

- Selectively adapt Jakub Krehel's fixed-revision product-writing and component
  scenario guidance into existing design-system and hardening references;
  preserve MIT attribution and local runtime/authority boundaries. Other
  entrypoints remain deferred; no additional host runtime is added.

- Add project-neutral chart/report intent, question-and-data-shape selection,
  encoding-integrity, multi-chart composition, and browser-evidence guidance
  after a fixed-commit Lieflat Charts review. Record it as a restricted external
  reference without redistributing its source, templates, catalogs, tokens,
  media, runtime, or dependencies.
- Add an evidence-mode route axis for measurement-only comp fidelity and
  sealed-rendition closeout, including global Codex route policy, portable
  fallback behavior, visual/runtime boundaries, semantic probes, Skill discovery
  metadata, and concise repository-level Agent maintenance guidance.
- Review Taste through `ccbc156`, Impeccable through `4c5243f`, and Emil's
  skills through `d23d7f8`; selectively absorb a freshness-checked committed
  visual-baseline fallback without advancing pinned compatibility snapshots or
  importing upstream detector/browser/provider, generated-host, general
  Swift-editing, forced-agent, hook, or persistent critique runtimes.
- Make implicit `DESIGN.md` and `PRODUCT.md` authority fail closed at project
  and workspace boundaries. Bounded non-symlink metadata reads, workspace
  negation and flow-YAML handling, package-local asset roots, and explicit
  degraded signals prevent invalid or external metadata from silently shaping
  routing; detector stdout and stderr now redact URL userinfo before emission.
- Add dependency-proven React Native/Expo motion guidance for UI/worklet state
  ownership, interruption, causal haptics, Reduced Motion, and release-build
  evidence on each actually shipped platform, without universal library,
  timing, spring, or performance prescriptions.
- Add a dependency-free, measurement-only comp-fidelity workflow with bounded
  immutable input snapshots, strict PNG parsing, exact-coordinate overall and
  per-region metrics, heatmap and side-by-side artifacts, versioned schemas,
  hash-bound strict validation, Windows binary-mode descriptor reads, and an
  explicit human visual-review boundary.
- Add a sealed-rendition gate for either existing Shadow Lab commits or generic
  hash-inventory manifests. Preflight fails before capture on input drift,
  ordered browser/PDF plans stay external-runtime owned, closeout reuses strict
  comp-fidelity validation and audits source mutation, and visual acceptance
  remains an explicit decision with no global changed-pixel PASS threshold.
- Bind optional Shadow Lab install/build and browser capture evidence into the
  sealed-rendition authority graph. Phase receipts now preserve declared
  network policy, real external-egress enforcement, command/output hashes, and
  source-state audits; browser receipts fail closed on viewport, theme,
  rendered-hash, external-origin, or deterministic stabilization drift without
  treating runtime integrity as human visual acceptance.
- Track the live frontend route-pack browser lifecycle V2 receipt and
  observation schemas in semantic validation and maintenance guidance, so a
  correct Browser Instance-aware global route pack is no longer reported as
  stale V1 drift.
- Make the strict GitHub Actions allowlist model reviewed transitive
  dependencies of `actions/attest-build-provenance` explicitly, so publication
  attestation setup remains allowed without broadening policy to `actions/*`.
- Promote the original Ubuntu 24.04/Python 3.13 full artifact from workflow run
  `33857608115` as the v0.7.0 benchmark baseline (artifact SHA-256
  `15e7e81c934b5e6a7c77e854df1926165a1d71f65ecebd3928f29fddcfd4e684`)
  after three sequential hosted runs at source commit `3b8eefe`. It forms a
  bidirectionally passing cluster with run `33858222081`; the faster run
  `33857151645` remains an unpromoted outlier.

## 0.6.1 - 2026-08-18

- Stabilize the real portable-validation benchmark on CPU-limited hosted
  runners by executing isolated unit, integration, adversarial, and installer
  tasks through one shared CPU-capped process pool instead of competing nested
  pools and a serial integration discovery process.
- Keep installer coverage explicit without measuring it twice: portable and
  release source profiles include it in the shared source test suite,
  development maturity no longer duplicates it, and Operational and Certified
  maturity still retain independent installer evidence.
- Supersede the unpublished `v0.6.0` candidate after two immutable tag-bound
  benchmark runs exposed the same portable-validation regression. The failed
  tag and artifacts remain preserved; thresholds and benchmark provenance are
  unchanged.

## 0.6.0 - 2026-08-18

- Close visual-critique findings against measurable craft acceptance: explicit
  type, contrast, spacing, numeric alignment, and surface-treatment facts must
  map to a concrete move, while validation inspects the current viewport,
  computed values, and decision path before a redesigned artifact.
- Tighten motion-review evidence language so static property, timing, and input
  facts remain distinct from unobserved claims about lag, jumps, smoothness, or
  perceived responsiveness; definitive feel claims now require an identified
  browser trace or representative-device observation.
- Make combined production audits explicitly route resilience, accessibility,
  responsive, performance, and validation guidance together. Static unbounded
  work remains a decisive architecture risk without being promoted to P0 before
  target-runtime evidence. Explicit output limits now require a line-counted,
  non-repeating finding ledger, preserve numerically specified defects, and
  reserve space for provisional measurable gates and rollback conditions.
- Add a bounded visual-reference intelligence workflow with versioned Reference
  Card, Catalog, and task-specific Reference Pack contracts. Mutable discovery
  sources such as Peekpaper remain subordinate to project authority, and every
  reusable mechanism keeps source, license, fixed revision, adaptation, and
  validation provenance instead of copying third-party product identity or
  assets.
- Require reference-assisted work to prove target relevance and comparative
  value before promotion. Golden and target fixtures bind screen roles,
  acceptance rules, screenshots, runtime checks, and explicit
  `absorb | adapt | reject | unverified` decisions; a visually attractive
  screenshot or passing static detector is not standalone acceptance evidence.
- Add repo-external Shadow Labs for evaluating real frontend repositories as
  fixed-commit, disposable inputs without including dirty tracked content,
  untracked content, `.git`, submodules, or source-repository writes. Manifests
  bind Git baselines and isolation boundaries, while cleanup requires an owned
  root marker, direct-child layout, explicit confirmation, and a matching
  source-state report.
- Add comparative Shadow Lab closeout for two to five distinct variants from
  the same source commit, with shared acceptance rules and evidence roles plus
  per-variant divergence axes, hypotheses, invariants, risks, runtime results,
  hash-bound external artifacts, and explicit selection authority.
- Keep generated package-manager symlinks verifiable only when they remain
  inside the disposable lab, reject absolute or escaping links, and make the
  output-root boundary portable to native Windows. POSIX ownership and mode
  checks remain strict on POSIX; Windows skips those synthetic fields without
  claiming an ACL audit, while all structural isolation and cleanup checks stay
  enforced.

- Add a framework-neutral component primitive decision contract with
  `keep | adopt | migrate | defer`, project authority, compatibility,
  accessibility, maintenance, migration-cost, rollback, and visual-system
  evidence. Base UI is positively supported when a project selects it, while a
  Base UI-only universal prescription remains rejected. Three project-neutral
  cases lock the existing-Radix repair path, evidence-gated new-project choice,
  and existing-Base UI application; primitive-library consistency is explicitly
  insufficient as visual-system acceptance.
- Selectively absorb current upstream behavior without importing its runtime:
  pin the Impeccable source detector at `80e4dd0` for style-carrier,
  comment-safe, versioned-stylesheet, `rounded-none`, retired single-font,
  YAML-escape, and Blade-suffix correctness; add reference-first fidelity,
  post-fix verdict, and conditional browser-native surface review; and add a
  framework-neutral `prototype` mode from Emil's `70744e3` behavior while
  rejecting fixed picker CSS/wiring, universal visual bans, live/provider/hook
  runtime, and forced delegation.
- Make source-detector capability explicit: selected Impeccable behavior is
  covered at function level, while the wrapper reports `available`,
  `available_regex_fallback`, or `unavailable`, preserves findings from upstream
  exit code `2`, and never presents a missing optional static HTML/CSS parser as
  full runtime parity.
- Normalize explicit detector paths inside the wrapper and route Python-driven
  shell tests through the configured Git Bash executable with POSIX script
  paths, preserving prototype and system-review CLI coverage on Windows.
- Add a two-level visual-system consistency contract: every visible UI change
  now closes against its semantic family, project exemplar, same-state
  siblings, applicable interaction states, and themes, while the new
  `system-review` mode inventories project surfaces, component families, and
  interaction patterns before a `pass | blocked | incomplete` sign-off.
  Screenshot presence, geometry/default-style checks, scanners, and successful
  automation are explicitly insufficient as standalone visual acceptance.
- Make `contracts/validation/gates.json` the single source of truth for source
  validation. The stable `validate.sh` entry now only preserves portable shell
  setup and optional external validation before delegating to the bounded
  parallel runner; `contract-tests` is a declared profile rather than a second
  command list. Validation result v2 reports wall time separately from summed
  per-gate process time.
- Recompute benchmark p50, p95, and max from recorded samples, reject source
  commit changes during measurement, and mark low-sample smoke comparisons as
  diagnostic-only evidence.
- Measure the real end-to-end portable validation profile as a wall-clock
  benchmark, require machine-readable synthetic scopes for tree, incremental,
  and cache fixtures, and require Operational candidate runs to name an
  explicit committed baseline with the current metric contract.
- Promoted the original Ubuntu 24.04/Python 3.13 full artifact from run
  `30185332403` as the v0.5.6 benchmark baseline (artifact SHA-256
  `9f02d459f5525797f579735570a27d02a00127240ea1ef66ee353f071cd72f32`)
  after three hosted runs. It forms a bidirectionally passing cluster with run
  `30185173232`; the faster run `30185009281` remains an unpromoted outlier.
- Move portable route resolution from an embedded-Python shell controller to a
  directly tested single-process Python runtime behind the unchanged
  `design_craft_route.sh` entrypoint. This preserves route JSON and exit codes
  while removing repeated interpreter startup from the measured user path.
- Exclude Python bytecode caches from npm packaging and make package validation
  reject any `__pycache__`, `.pyc`, or `.pyo` path that reaches the pack
  manifest.
- Remove the admin-only `RELEASE_GOVERNANCE_TOKEN` from release certification.
  Certification now relies on the repository-scoped Actions token for exact
  tag, workflow-run, artifact, benchmark, and digest verification; live
  ruleset and Actions-policy inspection remains an explicit maintenance audit
  rather than a release-blocking dependency.
- Allow maintainers to fast-forward locally verified commits directly to
  `main`; Validate remains post-push evidence while deletion and force-push
  protection stays active for `main` and release tags.
- Compress the always-loaded canonical `SKILL.md` from 387 lines/22.5 KB to
  234 lines/11.1 KB while retaining every routed reference, authority rule,
  mode, quality gate, and delivery field. Specialized evidence, output-budget,
  interaction-physics, and performance-severity rules now live in their
  task-scoped references.
- Make comparative validation self-checks usable during intentional Skill
  edits: dirty current-source evidence must still be rejected, while the
  isolated observed-evidence fixture can validate before the final commit.
- Split the 977-line comparative validator into responsibility-scoped
  definition, run-evidence, judge-evidence, result, case, fixture, and CLI
  modules while preserving its compatibility entrypoint and evidence contract.
- Split the 883-line cross-agent validator into score, run-evidence,
  current-source, output, task, fixture, and CLI modules while preserving its
  compatibility entrypoint and current/history evidence boundaries.
- Split the 692-line maturity gate catalog into development, evidence,
  repository, execution, and registry modules while preserving all gate IDs,
  public imports, profiles, and process behavior.
- Split the 582-line route semantic audit into declarative path/fragment
  contracts, static checks, runtime probes, and a thin orchestrator. Static
  reads now execute while the already-submitted runtime probe batch is active,
  without changing the report schema or issue ordering.
- Stabilize Operational candidate validation on CPU-limited hosted runners by
  reusing a CPU-capped process pool, scheduling long gates first, and keeping
  the exact route-pack self-check free of unrelated CLI and semantic-audit
  imports. Regression tests preserve both the worker cap and startup boundary.

## 0.5.6 - 2026-07-25

- Preserve `v0.5.5` as a failed release-candidate record: tag-bound Native run
  `30148003556` attempt 2 succeeded, but Operational candidate run
  `30149383541` failed because its benchmark output dirtied the checkout and
  Codex/Pi evidence still described the older `0.5.4` behavior source. No final
  certification or GitHub Release was created, and the tag is not moved.
- Add Evidence Graph v2 with explicit behavioral, performance, native-runtime,
  and release domains. Cross-agent score v5/run v3 and comparative run/result
  v4 now execute exact task/case Skill projections, retain full-tree forensic
  provenance, and verify the domain fingerprint at both the recorded source
  commit and the current checkout.
- Keep old cross-agent score v2-v4/run v2 and comparative run/result v3 evidence
  read-only; projection evidence must come from a real new host run rather than
  transcribing an earlier full-tree result.
- Separate comparative definition validation from observed-evidence admission,
  so source gates can create the clean immutable commit required by projected
  runners while Operational gates still require fresh run/result v4 evidence.
- Stage smoke, full, and Operational-candidate benchmark outputs under
  `RUNNER_TEMP`, preserve the final certification artifact layout, and add
  negative workflow-contract tests that reject checkout-relative outputs.
- Harden iOS Simulator evidence against host marker-visibility races: the app
  creates a persistent pending marker, URL/app/marker receipts share one
  attempt token, nonzero `simctl openurl` remains diagnostic after delivery,
  marker grace blocks destructive fallback, and every poll is preserved in the
  hash-bound launch log.

## 0.5.5 - 2026-07-25

- Make release performance certification deterministic: the tag-bound
  Operational candidate runs the full benchmark exactly once and uploads the
  raw `benchmark-result-full.json` beside its candidate evidence.
- Make final certification observe the exact successful tag-bound benchmark
  workflow, download that run's immutable candidate artifact, and verify the
  selected result's source commit, clean-worktree flag, full-suite scale,
  baseline comparison, workflow binding, and SHA-256 without rerunning timing
  measurements on a second shared runner.
- Include the benchmark run observation and raw result in the relocatable
  certification bundle, so publication verification retains the complete
  performance provenance rather than only the derived maturity check.
- Upload a bounded release-verification diagnostic artifact even when final
  gates fail, while keeping the GitHub Release publication contract restricted
  to its exact four public assets.
- Make visual critiques translate typography, contrast, spacing, surface, and
  generic-insight findings into measurable, product-preserving acceptance
  rules instead of vague polish language.
- Require gesture critiques to state the complete bounded velocity-projection
  candidate even when product-owned snap semantics remain conditional, and ban
  unsupported workload-size claims in static performance evidence.
- Emit case, variant, judge, duration, and atomic-publication progress for long
  comparative runs so release orchestration can monitor real work without
  repeated process polling.

## 0.5.4 - 2026-07-25

- Preserve `v0.5.4` as a failed certification record: tag-bound Validate and
  Native succeeded, but final certification run `30143168299` reran the full
  benchmark and failed `performance_regression` after the earlier Operational
  candidate had passed. No GitHub Release was published and the tag is not
  moved or reused.
- Keep live upstream freshness in release-candidate readiness while making
  final tag certification depend only on the committed review snapshot and
  lock parity, so external commits after tagging cannot change an immutable
  version's certification result.
- Review Impeccable `08676d5..73819ff` without advancing the compatibility pin:
  retain local artifact-evidence and anti-radial-glow behavior while rejecting
  random concept selection, forced reviewer/documenter delegation, and the
  upstream hook/provider/full-detector runtime boundary.
- Make bounded production audits use one non-repeating finding ledger, require
  concrete rendered/recovery behavior for every missing state, and keep global
  state concurrency claims conditional unless the call path proves overlap.
- Bound rendered UI verification to one batched inspection and one confirmation
  pass, avoiding costly per-tweak screenshot loops without weakening required
  desktop, mobile, or state coverage.
- Keep mutable upstream review heads and provenance-only ranges in repository
  governance metadata rather than the installed Skill source map, so review-only
  drift no longer invalidates current-source behavioral evidence.
- Make capped production audits use no more than eight compact ledger entries,
  require exact replacement behavior for cited fixed responsive geometry, and
  keep unmeasured static performance risks at P1 unless source or runtime proof
  establishes release-blocking failure.

## 0.5.3 - 2026-07-25

- Preserve `v0.5.3` as a failed certification record: final certification run
  `30138205680` failed `upstream_remote_review`; no GitHub Release was
  published and the tag is not moved or reused.
- Refresh Codex, Pi, and comparative current-source evidence after the
  certification receipt fix changed the release-candidate skill tree.
- Make capped critique outputs reconcile identified blockers and high-impact
  secondary layers with the final redesign move budget.
- Preserve hash-bound model output whitespace and recognize common Chinese
  wording for concrete design changes in cross-agent validation.

## 0.5.2 - 2026-07-24

- Normalize the `actions/upload-artifact` certification digest output from raw
  hexadecimal or canonical `sha256:` form into the canonical release receipt
  format, and enforce that normalization through the workflow contract gate.

## 0.5.1 - 2026-07-24

- Reviewed post-candidate upstream drift without advancing compatibility pins:
  Taste sponsor-only changes are provenance-only; Impeccable's
  workspace-relative artifact guidance is already represented, while forced
  subagent authorization and provider/runtime copies remain rejected.
- Split final certification from publication so evidence and exact assets can
  be certified without granting release-write or attestation permissions, and
  split publication itself into read-only verification plus a digest-only write
  job that executes no repository validation code.
- Made native release-evidence bindings artifact-relative and independently
  relocatable while retaining temporary read compatibility for v0.5.0 absolute
  runner paths.
- Added benchmark result schema v2 with stable runner-family identity, explicit
  v1 migration, and diagnostic-only kernel/image patch metadata.
- Added a fail-closed `RELEASE_GOVERNANCE_TOKEN` preflight with machine-readable
  credential and Administration-permission error classification.
- Archived the exact v0.5.0 comparative and cross-agent evidence under immutable
  history roots and reset active v0.5.1 task directories to definition/pending
  state instead of presenting released evidence as current-source proof.
- Recorded fresh Codex and Pi cross-agent score-v4/run-v2 evidence for the
  dashboard, motion, and native/adaptive tasks against the clean
  `main@7429d8d` Skill tree; Cursor and Claude remain explicitly pending.
- Re-ran all four Pi ablations with an isolated Codex blind judge. `design-craft`
  won motion `98/95/84`, motion planning `96/81/78`, visual critique
  `99/94/97`, and production hardening `96/95/91` against the focused upstream
  and no-skill variants.
- Promoted a schema-v2 Ubuntu 24.04/Python 3.13 full benchmark baseline from
  run `30064094199` (artifact SHA-256
  `8294b7ef04343cd4e72c7733d530fcdbeec8681015c931592d1f0fff388ec1a9`)
  after three hosted full runs and a passing cluster comparison with run
  `30064371635`; the operational-candidate workflow now consumes that v0.5.1
  baseline instead of the legacy v1 baseline.

## 0.5.0 - 2026-07-23

- Added a five-Skill Emil Kowalski absorption contract and human-readable
  matrix. The gate verifies all five entrypoints, three auxiliary Markdown
  files, local capability mappings, the pinned commit, and the upstream fact
  that there is no non-Markdown implementation library to vendor.
- Deepened the Emil fusion with concrete web motion recipes, tooltip/transient
  lifecycle handling, reusable-component craft, optical typography details,
  and the previously omitted spring, ambient-motion, and animation-principle
  vocabulary while explicitly rejecting overbroad static performance claims,
  forced delegation/read-only policy, and promotional response text.
- Fixed remote portability validation by resolving the platform-specific npm
  executable and fetching the privacy-history baseline in portable/Windows CI.
  Hardened iOS runtime evidence around a fresh ephemeral Simulator and a fully
  declared URL scheme so stale hosted-runner migration state cannot invalidate
  the deep-link interaction proof.
- Added a root MIT license, preserved upstream Apache/MIT license and notice
  text, and documented the separate Vercel snapshot redistribution boundary.
- Restricted the Pi/npm payload to the canonical skill plus required legal
  metadata. A deterministic package gate now rejects repository-only paths,
  user-home strings, payloads above 1 MB compressed or 2 MB unpacked, and more
  than 100 files.
- Replaced committed workstation-specific evidence paths with home-relative or
  documented repository aliases and added a whole-repository privacy and
  portability gate for macOS, Linux, and Windows user-home paths.
- Split historical L4 metadata validation from real artifact availability.
  Normal portable/local gates no longer overstate repo-external screenshots,
  while certified releases require every referenced L4 artifact to exist.
- Made 100-point certification two-phase: all source, remote, evidence, native,
  and temporary-install checks now pass before the live skill installation is
  atomically published.
- Added a `desktop` maturity profile for the actual installed computer-based
  frontend workflow. It normalizes the applicable local gates to 100/100 while
  reporting four-host and physical-device gaps as optional release
  certification status; the existing portable/local and `release-certify`
  contracts remain strict and unchanged.
- Replaced the old cross-agent invocation path with isolated run-manifest v2
  workspaces and score schema v3. Every host now copies and hashes the exact
  Skill tree it used, fingerprints the source worktree before/after execution,
  and derives host/model/command metadata from the controlled run. Existing
  Codex/Pi artifacts remain historical until all four hosts are rerun against a
  clean current source; Cursor/Claude evidence is not claimed in advance.
- Moved the former Codex/Pi v2 benchmarks into self-contained historical
  snapshots with their matching old prompts and scorecards. Active cases now
  carry explicit four-host unverified notes until real v3/run-v2 evidence is
  generated; hash editing or field backfills cannot promote history.
- Preserved per-runtime native truth while upgrading certification to evidence
  schema v3 and role-specific artifacts. Earlier Simulator/Emulator v2 evidence
  is archived as immutable history until regenerated against the final clean
  source, and physical-device evidence remains required independently.
- Split operational maturity from certification evidence: validated historical
  run baselines support the normal 95/100 workflow, while current four-host and
  native evidence exclusively controls the 95-to-100 certification cap.
- Added compact JSON and human-readable frontend route outputs so normal agent
  handoffs do not need to ingest the full static delivery contract. Moved
  architecture-intent and performance-surface triggers into the routing JSON
  truth source, added schema and semantic probes, and removed stale `0.4.x`
  wording from the route-v2 delivery contract.
- Reworked iOS certification around a real `simctl openurl` transition against
  the running app with a cold deep-link fallback, explicit URL-received logs,
  and no test-only confirmation argument. Strengthened Android activity/UI
  readiness and system-dialog recovery, and upgraded GitHub Actions pins to
  their current Node 24 runtime releases.
- Added Dependabot coverage for GitHub Actions and npm metadata while retaining
  full-SHA action pinning and normal review gates.
- Added a Windows Git Bash portable CI lane while keeping its status explicit:
  native Windows remains pending until the current-source remote lane succeeds;
  WSL is a compatible fallback rather than separate certification evidence.
- Reduced broad-task context loading to a three-reference core with explicit
  conditional additions, preventing cross-host context dilution from loading
  the full reference library by default.
- Extracted package metadata and workflow/native contract checks from the
  monolithic validation shell into independently testable validators.
- Split installation provenance into `skill_source_dirty` and `repo_dirty`.
  Install parity now remains valid across unrelated ancestor commits and
  repo-level benchmark WIP when the installed skill tree is unchanged, while
  release certification continues to require a completely clean worktree.
- Bound installation provenance to the actual `skills/<name>` tree stored at
  the recorded source commit, so naming an unrelated ancestor can no longer
  pass merely because the current and installed trees happen to match.
- Added a single-writer release lock with start/end HEAD and clean-worktree
  invariants, and bound tag verification to the latest tag-triggered workflow
  runs instead of accepting any older success for the same commit.
- Fixed the native-runtime workflow by compiling the UIKit fixture as a
  library-style `@main` module, enabling KVM access for the Android runner, and
  replacing fragile `/sdcard` UIAutomator pulls with retried
  `/data/local/tmp` capture and `adb exec-out` reads. The iOS deep-link
  interaction now uses the required `UIScene` lifecycle for both cold-launch
  and already-running URL contexts, then waits for a bounded,
  filesystem-backed confirmation marker.
- Hardened native evidence with platform-specific assertion and artifact-role
  contracts, hashed runtime identifiers, XML/PNG content validation, decisive
  Android before/after tree hashes, push-time fixture builds, and a reproducible
  physical Android device capture runner.
- Split the Codex frontend route core into dedicated authority, browser,
  delivery, runtime, and telemetry modules and made all five required by the
  route-pack/snapshot manifest and strict semantic audit.
- Added live runtime truth resolution for `gpt-5.6-sol/max`: paired explicit
  environment evidence wins, the current session's latest `turn_context`
  provides verified fallback evidence, and `config.toml` remains explicitly
  unverified. Session reads are field-limited and evidence paths are redacted
  to Codex-home-relative paths.
- Added privacy-safe route telemetry with context isolation, bounded rotation,
  p50/p95/max summaries, distribution counts, latency thresholds, and a
  dedicated regression test. General route tests, release route smoke, and
  strict route-pack probes now disable telemetry writes and session discovery
  to avoid production-log pollution or caller-session reads.
- Defined two honest maturity levels: the normal portable/local release path
  remains usable at 95/100, while certified 100/100 now additionally requires
  current-source score schema v3/run-manifest v2 evidence from Codex, Pi,
  Cursor, and Claude plus observed
  iOS Simulator, Android Emulator, and real-device runtime evidence.
- Added cryptographically bound cross-agent evidence with skill version,
  source commit, skill-tree, prompt, scorecard, output, run-manifest, and
  runner/adapter-contract hashes; v3 scores are recomputed from per-criterion
  earned points instead of accepting arbitrary headline integers.
- Added two controlled no-skill/current-Emil/design-craft ablations. The Pi
  runner isolates all three variants, anonymizes outputs, and requires an
  independent blind judge whose raw output, normalized judgment, host metadata,
  and worktree fingerprints are preserved. Real observed runs remain a strict
  release requirement rather than being inferred from offline self-checks.
- Selectively absorbed Emil's `improve-animations` recon, frequency-map,
  eight-dimension audit, vetted prioritization, self-contained planning, and
  reconciliation workflow. Added `motion-plan` mode and a deterministic plan
  scaffold while keeping absolute heuristics subordinate to project authority
  and runtime evidence.
- Added a deterministic native Release bundle that binds the exact latest
  successful `v<VERSION>` tag-push run, iOS Simulator, Android Emulator, and
  physical-device evidence. Its validator rejects undeclared or duplicate tar
  members, links/devices, path traversal, non-normalized metadata, stale source
  hashes, and non-deterministic builds. GitHub Release verification now requires
  six assets across the package and native triplets.
- Added dependency-free Python/shell/JSON/Node lint plus a dedicated contract
  test lane for cross-agent, comparative, native, release, workflow, and
  governance self-checks. All Validate jobs now have timeouts and workflow
  concurrency policies.
- Hardened GitHub branch/tag ruleset validation: both rulesets require empty
  bypass lists, the main branch requires all 12 matrix jobs plus Android,
  Windows, lint, and contract-test contexts, and branch creation remains exempt
  only through `do_not_enforce_on_create=true`.
- Allowed host-specific Claude/Cursor skill copies to use separate clean
  provenance only when their complete skill trees match, and made custom score
  output paths validate the artifact that was actually written.
- Bound native evidence to the current `web | iOS | Android | adaptive` release
  skill and fixture trees, required a clean source for certification, and added
  a real iOS runtime interaction with before/after artifacts.
- Added `make release-certify`, release metadata verification, and source/install
  plus Codex route-pack `sync-status` reporting. These contracts prevent the
  95/100 operational release gate from being mistaken for certified 100/100.

- Split the deterministic local release gate from mutable upstream freshness;
  `make release-readiness` now adds the remote review requirement explicitly.
- Changed the scheduled upstream audit from weekly to daily, added GitHub
  compare details, path classification, workflow summaries, retained artifacts,
  and an automatically maintained review-required issue.
- Reviewed pinned Impeccable repository-operations-only and Emil README-only
  ranges without importing unrelated behavior; mutable remote freshness remains
  a release-time gate rather than a historical changelog claim.
- Rebuilt local installation around a lock, same-filesystem staging, atomic
  replacement, rollback, bounded backups, generated provenance metadata, and a
  dedicated source/install verifier that rejects non-ancestor source commits,
  skill-scoped dirty-state, source-root, and source-path mismatches even when
  tree hashes match.
- Removed active-install parity from `release-gate-source`; the atomic installer
  now runs first and `sync-status-check` is enforced immediately afterward,
  eliminating the stale-install circular dependency.
- Added installed `VERSION` and Codex route-pack compatibility contracts,
  refreshed existing legacy aliases by default, and exposed install/route
  compatibility through doctor and maturity checks.
- Replaced duplicate Codex route-pack file lists with the global route-pack
  manifest, added required snapshot-coverage enforcement, included the split
  route/worker cores and routing schema, and moved strict semantic validation to
  the real Python cores plus browser-tool and unauthorized-`ultra` probes.
- Expanded portable CI from a single Python 3.13 lane to a Python
  3.11/3.12/3.13 matrix across Ubuntu/macOS and Node 22/24, plus Windows Git
  Bash, Android fixture build, lint, and contract-test lanes.
- Added strict native-runtime evidence schemas, environment probing, and
  self-checks; evidence now requires a present, non-empty, directory-contained
  artifact with matching byte count and SHA-256, so placeholder JSON cannot
  satisfy the maturity gate.
- Added minimal UIKit and Android framework fixtures plus a manual/tag-triggered
  Simulator/Emulator workflow that builds, launches, interacts where supported,
  hashes artifacts, records evidence JSON, and validates it before upload.
- Generalized cross-agent evidence validation so Cursor and Claude can move
  independently from explicit unverified notes to real output/score artifacts.

## 0.4.0 - 2026-07-10

- Expanded the canonical workflow from web/frontend quality into explicit
  `web | iOS | Android | adaptive` product design engineering, with conservative
  platform detection, platform-specific references, native/adaptive fixtures,
  and runtime-validation contracts.
- Added optional `PRODUCT.md` authority for register, platform, users, purpose,
  positioning, and accessibility. `DESIGN.md` remains the sole authority for
  visual direction, tokens, components, themes, and motion.
- Added portable runtime scripts under `skills/design-craft/scripts/`; repo-root
  entries now remain compatibility wrappers, and missing Codex/Impeccable
  integrations emit explicit degraded contracts instead of silent success.
- Added direct-manipulation and interaction-physics guidance covering
  presentation-value interruption, spring response/damping, velocity handoff,
  momentum projection, hysteresis, rubber-banding, and Reduced Motion.
- Separated deterministic source completeness from operational maturity:
  `design_craft_score.py` targets 100/100 source completeness, while
  `design_craft_maturity.py` enforces portable/local maturity gates.
- Set the 0.4.0 operational maturity boundary to 95/100 because iOS Simulator,
  Android Emulator, and real-device native runtime evidence remain unverified
  locally; static scans and fixtures are never presented as runtime proof.
- Added Ubuntu/macOS CI across Node 22/24 and Python 3.13, scheduled
  fail-on-unreviewed upstream audits, platform fixture gates, installed-skill
  runtime checks, and observed Codex/Pi motion plus native-adaptive benchmarks.
- Preserved the remotely added npm lockfile, aligned it to 0.4.0, and made
  `VERSION`, `package.json`, and `package-lock.json` parity a release gate.
- Reviewed the current upstream heads and recorded explicit provenance
  decisions: Emil Kowalski's design-engineering interaction principles were
  absorbed, Impeccable was selectively absorbed, and taste-skill remained
  provenance-only for this range.
- Upgraded the local Codex route-pack contract to V2: the main agent owns every
  frontend tier by default, model/reasoning inherit from runtime profiles, and
  delegation is conditional on independent work, bounded write scopes,
  authorization, and net coordination benefit.
- Added semantic route-pack validation for stale model pins, worker inheritance,
  V2 route invariants, and redacted runtime model/reasoning compatibility against
  `codex debug models --bundled`.
- Added `agents/worker.toml` and `tools/frontend_preflight_run.sh` to the required
  portable route pack so the executable route contract can no longer drift
  outside structural audits.
- Aligned GPT-5.6 reasoning semantics: explicit frontend overrides now cover
  `low` through `max`, while `ultra` remains runtime-profile-only because the
  bundled model catalog defines it as automatic task delegation.

## 0.3.0 - 2026-07-01

- Added a Codex frontend route-pack audit/export helper plus adapter docs, so
  local `~/.codex` frontend route policy can be hashed, validated, and migrated
  without copying unrelated Codex state.
- Narrowed the canonical `design-craft` trigger description and added an
  explicit "when not to use" boundary for backend-only, database-only,
  algorithm-only, CLI-only, and non-visual refactor tasks.
- Added cross-agent adapter docs for Codex, Cursor, Claude, Pi, and generic
  Agent Skills-compatible clients, plus `design_craft_init_agent.sh` and
  `design_craft_doctor.sh` for portable install dry-runs and capability checks.
- Added `foundational-visual-principles.md` and `design-move-library.md` so the
  workflow can translate taste critique into concrete design moves.
- Added static scanner helpers for CSS smells, focus-state risks, and token
  bypasses, and wired them into detector/validation smoke coverage.
- Added an aggregate `design_craft_static_review.py` helper that normalizes
  scanner results into one JSON handoff packet with severity counts, top
  findings, and design interpretation prompts.
- Expanded the design move library with product-mood treatment variants and
  before/after anatomy patterns for dashboards, tables, forms, landing pages,
  and mobile adaptations.
- Added L4 before/after and cross-agent benchmark scaffolds without counting
  templates as completed evidence.
- Recorded Codex and Pi same-prompt dashboard benchmark outputs while keeping
  Cursor and Claude explicitly unverified for this release.
- Split validation into portable clone-safe checks and local full release
  checks, and changed the default Pi package/install surface to expose only the
  canonical `design-craft` skill unless the legacy alias is requested.
- Added an L4 screenshot manifest validator so before/after cases can check
  screenshot artifact paths, hashes, dimensions, viewport metadata, and layout
  metrics before claiming real evidence.
- Added a generic strict L4 manifest fixture and allowed either
  `path`/`sha256` or `artifact_path`/`artifact_sha256` naming in screenshot
  manifests so TMWD artifact metadata can stay tool-shaped without schema
  rewrites.
- Added a generic invalid L4 manifest fixture plus negative validation so
  strict mode must reject base64 paths, bad hashes, zero dimensions, invalid
  layout metric types, and unmatched before/after artifact keys.
- Added complete L4 before/after case-directory validation with generic valid
  and invalid fixtures, checking required files, placeholder text, score
  evidence, screenshot manifest alignment, and before/after score direction.
- Added the `ops-dashboard-decision-surface-l4` project-neutral L4 fixture,
  capturing a dashboard card-soup to decision-surface before/after improvement
  with repo-external viewport screenshot metadata and strict case validation.

## 0.2.1 - 2026-06-30

- Removed the repository-root `DESIGN.md` because this repository is a reusable
  agent-skill system, not a product UI target.
- Changed route smoke to use a temporary fixture project with its own
  `DESIGN.md`, preserving the rule that real target projects must provide a
  design authority.
- Removed root `DESIGN.md` from validation requirements and clarified that
  `design-craft` supplies workflow guidance only.

## 0.2.0 - 2026-06-30

- Added root `DESIGN.md` as the repository-level style authority for route
  smoke and maintenance checks, without overriding target project authority.
- Documented repository-root route smoke in the README and maintenance
  checklist.
- Added repository-root route smoke to `make release-gate` and moved seed
  dry-run checks to a temporary directory so root `DESIGN.md` stays protected.
- Updated the L3 browser evidence JSON files to the canonical
  `design-craft.browser-evidence.v1` schema while preserving historical
  screenshot artifact paths.
- Renamed the canonical workflow from `frontend-craft` to `design-craft` to
  reflect the broader long-term scope: UI, UX, visual taste, motion,
  design-system governance, frontend implementation, and product experience
  quality.
- Kept `skills/frontend-craft` and `scripts/frontend_craft_*` as legacy
  compatibility aliases/wrappers only; new route, preflight, install, and
  release-gate paths use `design-craft`.
- Added pinned `emilkowalski/skills` provenance and absorbed its motion quality
  guidance into `references/motion-quality.md` and
  `references/motion-vocabulary.md`.
- Added a first-class `motion` quality pass plus detector signals for
  transition-all, ease-in UI responses, scale(0), origin-aware popovers, long UI
  durations, layout-property animation, hover gating, and reduced-motion review.
- Added `scripts/design_craft_browser_evidence.py` plus the
  `evals/product-ui-taste/groland-content-assets-l3` case to validate
  redacted DOM/computed-style evidence, responsive/state L3 coverage, and
  anti-inflation rules for product UI taste scores.
- Added `evals/product-ui-taste/live-browser-samples` with four real Chrome
  tab L2 product UI taste calibration samples backed by TMWD screenshot
  artifacts and DOM/computed-style evidence.
- Validation now checks every product UI taste `score.json` and requires at
  least one L2+ browser evidence case.
- Added TMWD `browser_screenshot_ops` screenshot evidence to the frontend
  validation contract, route summary, and delivery expectations.
- Added `references/product-ui-taste-review.md` for concrete product UI scoring,
  top issues, page-type checks, frontend implementation notes, and acceptance
  criteria without bloating `SKILL.md`.
- Added `references/taste-score-calibration.md`,
  `scripts/design_craft_taste_review.sh`, and the first
  `evals/product-ui-taste/material-ops-home` calibration case so screenshot
  taste scores carry evidence levels, score bands, and false-positive guards.
- Added `scripts/upstream_absorption_report.py --remote` for non-mutating remote
  upstream drift checks before syncing submodules.
- Updated the pinned `impeccable` upstream to
  `c979ac37c361da564dcce100a4f2623d94ef54c8` and absorbed its critique
  provenance/degraded-run guidance into the local fusion layer.
- Added `scripts/design_craft_pass.sh` as the preferred neutral wrapper for
  critique/audit/polish/harden/optimize/structure/architecture passes while
  keeping `design_craft_audit.sh` as a compatibility entrypoint.
- Added `references/intent-map.md` to map subjective requests such as "太 AI",
  "颜色平", "排版不对", "文案弱", "移动端差", and "卡顿" to the smallest useful
  design-craft pass.
- Added `scripts/design_craft_seed_design.sh` to seed `DESIGN.md` and
  `DESIGN.dark.md` from the bundled Vercel Geist templates without overwriting
  existing project authority unless `--force` is explicit.
- Added `critique` as a first-class read-only design-craft pass for
  design-rightness, product fit, hierarchy, and anti-slop review.
- Added route-summary `vercel_geist_seed_applicable` output so weak
  developer-product surfaces expose the default seed decision explicitly.
- Vendored Vercel Geist `design.md` and `design.dark.md` as complete default
  seed templates for new or weak developer-product design systems.
- Added a design-system contract reference covering `DESIGN.md` structure,
  token role separation, theme parity, component states, focus-visible, motion,
  and UI copy quality.
- Renamed the internal visual reference from `design-taste.md` to
  `visual-judgment.md` to make `design-craft` the active workflow and keep
  upstream taste-skill only as provenance/manual absorption input.
- Added the first golden real-task card for DataHub `marketing/industry-news`
  route behavior and validation expectations.
- Added an upstream absorption report command to classify pinned submodule drift
  before manually merging upstream ideas into the fusion layer.
- Extended the detector wrapper with local design-craft review signals while
  preserving raw upstream JSON compatibility.

## 0.1.0 - 2026-06-24

- Initialized `design-craft` as a personal Codex frontend workflow skill.
- Added a fusion layer that combines local route planning, `DESIGN.md`
  authority, browser validation, taste-skill anti-slop guidance, and
  Impeccable-style audit/polish/harden/optimize/detector loops.
- Added pinned upstream provenance for `taste-skill` and `impeccable`.
- Added deterministic helper scripts for route summaries, detector runs, source
  scoring, local install, upstream sync, and validation.
- Added forward-test and DataHub/report-oriented evaluation artifacts.
- Added local maintenance and release-gate documentation.
