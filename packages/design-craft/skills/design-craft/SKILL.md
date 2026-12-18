---
name: design-craft
description: "设计、实现或评审 Web/桌面 UI，以及明确的 iOS/Android 原生界面。作为 UX、设计系统、动效、可访问性与视觉验证基线；不用于纯后端、数据库、算法或 CLI 任务。"
---

# Design Craft

Production-grade, web-first design engineering for product UI, UX, visual
quality, motion, design systems, frontend implementation, performance,
architecture, project quality, and directory governance. Native references are
optional and load only when source or product evidence establishes an iOS,
Android, or adaptive target.

Default to `platform=web`. A mobile viewport, PWA, WebView, or responsive page
does not by itself make a target native.

## Scope

Use this skill for user-visible product surfaces, frontend architecture,
design-system work, visual review, interaction quality, UI performance, and
frontend structure. Do not use it for backend-only, database-only,
algorithm-only, CLI-only, or copy-only tasks with no interface or layout
contract.

## Authority order and evidence

Use this authority order when guidance conflicts:

1. Live runtime behavior and browser/native evidence.
2. Scoped `AGENTS.md`, repo conventions, and current source.
3. Project `PRODUCT.md` and product/platform context.
4. Project `DESIGN.md` or equivalent style authority.
5. Local frontend route output.
6. Bundled developer-product seed templates for new or weak systems.
7. Task-relevant `design-craft` references.
8. Generic upstream guidance.

Project authority wins over generic taste rules. When a host-level global
aesthetic rule conflicts with an explicit user brief or target-project
`DESIGN.md`/live runtime world, honor the user's current-turn brief or existing
project authority and surface the conflict instead of mixing two visual systems.
Source can prove code shape and explicit branches; it cannot prove visual feel,
smoothness, device behavior, or whole-product state coverage. Use
`references/validation-contract.md` for the full evidence and completion boundary.

## Core workflow

1. Start at the task boundary.
   - **L0 local visual refinement or read:** inspect applicable instructions,
     the requested surface, directly associated components/exemplars, and only
     the visual authority needed (`DESIGN.md`, tokens, shared component, or
     verified runtime pattern). Check `git status --short` before repo edits;
     do not load unrelated `PRODUCT.md`, platform targets, or build scripts as
     ceremony. Visible work still requires the applicable runtime and
     visual-acceptance gates.
   - **L1+ frontend work, and every functional, system, architecture, or
     platform change:** inspect `git status --short`, relevant `AGENTS.md`,
     `PRODUCT.md`, `DESIGN.md`, package/build scripts, platform targets,
     tokens, components, routes, and nearby implementations. Resolve platform
     from evidence and apply the full product and style-authority contract.
2. For L1+ frontend work, run the bundled route wrapper:
   `bash "$DESIGN_CRAFT_RUNTIME/scripts/design_craft_route.sh" --target <repo> --surface <surface> --intent <intent> --scope <scope> [--platform <auto|web|ios|android|adaptive>] [--product-context-path <abs PRODUCT.md>] [--style-authority-path <abs DESIGN.md>] --json-only`.
   It delegates to an installed global route pack when present and falls back
   deterministically on all hosts. Pass fixed enum values, not free-form prose.
3. Treat route `candidate_skills` as candidates; report `selected_skills` only
   for skills actually read and applied.
4. Pick the smallest covering mode and load only its routed references.
5. Establish visual (and for L1+, product) authority before changing visual
   language. Measure before selecting or claiming performance fixes.
6. For headless component primitive selection or migration, read
   `references/component-primitive-selection.md` and record
   `keep | adopt | migrate | defer` (healthy existing libraries default to
   `keep`; changes require project-specific evidence).
7. Implement the smallest complete change, verify visible behavior in a real
   browser or native runtime when required, and report only observed artifacts.
8. Before delivering visible UI work, run the lightweight system-consistency
   closeout in `references/system-review.md` (escalating to full review when
   the task or observed regression crosses its trigger boundary).
9. Report files changed, structure impact, validation, observed runtime
   evidence, performance impact, and remaining risks; never upgrade static or
   planned checks into runtime claims.

## Modes

- `shape`: product/UX brief before implementation.
- `craft`: new feature or substantial UI build.
- `critique`: read-only design-rightness and product-fit review.
- `audit`: read-only engineering and quality review.
- `prototype`: isolated divergence for one UI piece; production promotion waits
  for explicit selection.
- `system-review`: read-only visual, interaction, state, theme, and cross-surface
  consistency review with explicit sign-off.
- `polish`: refinement of an already-correct interface.
- `harden`: hostile data, recovery, accessibility, and edge states.
- `optimize`: measured UI performance work.
- `structure`: file and directory governance.
- `architecture`: frontend interfaces, state, and data-flow review.

For combined production work, use one causal order: baseline and audit,
correctness/hardening, measured optimization, visual polish, then validation.
For combined production audits spanning resilience, accessibility, responsive
behavior, and performance, load `references/impeccable-workflow.md`,
`references/performance-quality.md`, and `references/validation-contract.md`
together for severity calibration, provisional numeric gates, target-size
floors, and strict output/ledger budgets.

## Helpers

Resolve helper paths from the Skill directory actually loaded in this task,
not from the target project's working directory. Set `DESIGN_CRAFT_RUNTIME`
to that absolute directory (the one containing this `SKILL.md`); invoke
`python3 "$DESIGN_CRAFT_RUNTIME/scripts/<helper>.py"` or
`bash "$DESIGN_CRAFT_RUNTIME/scripts/<helper>.sh"`. Pass the target through
the helper's documented arguments. Do not guess a global install location or
switch from reviewed source to an installed copy silently. Repository-only
maintenance commands are explicitly separated in `references/validation-contract.md`.

Use the smallest relevant bundled helper when available:

- Route and pass: `scripts/design_craft_route.sh`,
  `scripts/design_craft_pass.sh`, `scripts/design_craft_audit.sh`.
- Design authority and motion plans: `scripts/design_craft_seed_design.sh`,
  `scripts/design_craft_motion_plan.py`.
- Review signals: `scripts/design_craft_detect.sh`,
  `scripts/design_craft_taste_review.sh`,
  `scripts/design_craft_static_review.py`,
  `scripts/design_craft_css_smell_scan.py`,
  `scripts/design_craft_focus_audit.py`, and
  `scripts/design_craft_token_audit.py`.
- Evidence: `scripts/design_craft_l4_eval_case.sh`,
  `scripts/design_craft_l4_capture.py`, and
  `scripts/design_craft_browser_evidence.py`.
- Visual references: `scripts/design_craft_reference.py` for bounded source
  ingestion, contract validation, and task-specific Reference Packs;
  `scripts/design_craft_shadow_lab.py` for disposable fixed-commit snapshots
  when a real target repository must remain source-read-only; and
  `scripts/design_craft_shadow_compare.py` for hash-bound, multi-direction
  closeout without production promotion; and
  `scripts/design_craft_comp_fidelity.py` for exact-coordinate, measurement-only
  comp comparisons after an existing capture path produces PNG evidence; and
  `scripts/design_craft_sealed_rendition_gate.py` for hash-first capture plans,
  strict comparison closeout, source mutation audit, optional hash-bound
  Shadow/browser runtime receipts, and an explicit visual decision when a fixed
  Git snapshot or sealed manifest is the input authority.
- Platform checks: `scripts/design_craft_platform_scan.py`.

If automation is unavailable, continue with the relevant references and report
the skipped automation, risk, and next command instead of failing the task.

## Reference routing

Read only references required by the current task.

### Product and visual direction

- Visual direction and anti-slop judgment: `references/visual-judgment.md`.
- Hierarchy, proximity, alignment, repetition, contrast, and Gestalt reasoning:
  `references/foundational-visual-principles.md`.
- Product users, purpose, positioning, platform, and accessibility context:
  `references/product-context.md`.
- Product correctness, agency, familiarity, wayfinding, and feedback:
  `references/product-design-principles.md`.
- Subjective briefs such as "too AI", flat color, weak copy, poor mobile,
  jank, or messy structure: `references/intent-map.md`.
- Surface-specific landing, dashboard, persistent-agent workspace, data-viz,
  report, and mobile Web viewport/input rules:
  `references/surface-playbooks.md`.
- Supplied or selected design-image implementation:
  `references/image-reference-implementation.md`.
- Requested web concept images or section comps:
  `references/web-image-direction.md`; generation is optional, not a UI prerequisite.
- Discovery-source references, Reference Cards/Packs, pattern promotion, and
  Shadow Labs: `references/reference-workflow.md`.
- Approved comp versus captured implementation measurements:
  `references/comp-fidelity.md`; use only after both images share a controlled
  coordinate and capture context. The same reference defines sealed-rendition
  orchestration when capture must fail closed before browser or PDF work.

### Design systems and concrete redesign

- Tokens, `DESIGN.md`, themes, states, focus, motion, and UI copy:
  `references/design-system-contract.md`.
- Product UI taste review and acceptance criteria:
  `references/product-ui-taste-review.md`; add
  `references/taste-score-calibration.md` when scoring is central.
- Lightweight visible-change consistency and full project-system review:
  `references/system-review.md`.
- Base UI, Radix UI, React Aria, Ark UI, other headless primitives, and
  project-owned equivalents: `references/component-primitive-selection.md`.
- Isolated multi-direction exploration before production promotion:
  `references/prototype-workflow.md`.
- Concrete redesign moves and blocker-to-move coverage:
  `references/design-move-library.md`.
- Impeccable-style critique/audit/polish/harden/optimize flow:
  `references/impeccable-workflow.md`.
- New or weak developer-product systems:
  `templates/developer-product/design.md` and
  `templates/developer-product/design.dark.md`.

### Motion and direct manipulation

- Motion principles, accessibility, and anti-patterns:
  `references/motion-quality.md`.
- Web implementation recipes and transient UI lifecycle:
  `references/motion-patterns.md`.
- Whole-codebase motion recon and executable planning:
  `references/motion-audit-planning.md`.
- Drag, swipe, sheets, interruption, velocity, projection, and springs:
  `references/interaction-physics.md`.
- React Native/Expo animation ownership, gestures, haptics, and release-build
  evidence: `references/react-native-expo-motion.md`; load it only when project
  dependencies or native targets prove that runtime.
- Motion naming and reverse lookup: `references/motion-vocabulary.md`.

### Engineering, performance, and structure

- Components, state, types, APIs, and observable errors:
  `references/engineering-quality.md`.
- Measured Web Vitals, render hot paths, charts, tables, and assets:
  `references/performance-quality.md`.
- Interfaces, data flow, migrations, and compatibility:
  `references/architecture-quality.md`.
- File placement and shared-abstraction rules:
  `references/project-structure.md`.
- Evidence-heavy reports, exports, and business-review surfaces:
  `references/report-quality.md`.

### Platform, validation, and provenance

- iOS/iPadOS: `references/ios-quality.md`.
- Android: `references/android-quality.md`.
- Cross-platform adaptation: `references/adaptive-quality.md`.
- Validation commands, browser/native evidence, screenshots, route fields,
  output limits, and unverified work: `references/validation-contract.md`.
- Upstream provenance and pinned source commits: `references/source-map.md`.

For broad "make this frontend excellent" work, start with
`references/visual-judgment.md`,
`references/product-ui-taste-review.md`, and
`references/validation-contract.md`. Add other references only when the task
actually needs their domain. Native tasks additionally load product context,
the matching platform reference, and interaction physics when gestures exist.

## Design read

Before major visual work, state one concise design read:

`Reading this as: <surface> for <audience>, with <vibe>, optimized for <primary job>.`

Ask one focused question only when the missing answer materially changes the
implementation and cannot be inferred from repository or product evidence.

## Quality gates

Do not call the work done until relevant gates pass or are reported unverified:

- Visual & Product: clear hierarchy/density, responsive composition, accessible
  contrast, no generic AI tells; preserves the user's job with owned loading,
  empty, error, long-data, permission, and recovery states.
- Design system & Accessibility: respects token roles, style authority, theme
  parity, component states, semantic-family exemplars, and
  sibling same-state consistency with specific UI copy; keyboard, focus,
  labels, semantics, contrast, target size, and Reduced Motion match platform
  and input mode.
- Engineering, Performance & Architecture: explicit state ownership, observable
  failures, justified abstractions, dependency and evidence-bound primitive
  decisions; measurement-first performance, bounded render/data work, no layout
  thrashing; explicit interfaces, migrations, and project-consistent directory
  structure (avoid `utils`/`helpers`/`common`/`misc` dumping grounds).
- Validation: targeted type/lint/test/build plus browser or native evidence
  when visible behavior requires it. Screenshot success requires an actual
  artifact when `browser_screenshot_required` is set, and is not visual review.

Follow routed references for direct manipulation, responsive geometry,
static-evidence boundaries, scoring, state coverage, and output budgets.

## Delivery contract

Report only fields that apply: route summary (`frontend_tier`/`design_tier`,
platform source/confidence, product context), `candidate_skills` vs actual
`selected_skills`, style authority/design-system contract, applicable primitive
decision (`keep | adopt | migrate | defer`, evidence, rollback), files changed
and structure/architecture impact, targeted validation and actual
browser/native/screenshot artifacts, visual-review stages and
`pass`/`blocked`/`incomplete` consistency sign-off, plus performance impact,
unresolved risks, and unverified hosts/devices. Respect response-size limits
and `references/validation-contract.md`.
