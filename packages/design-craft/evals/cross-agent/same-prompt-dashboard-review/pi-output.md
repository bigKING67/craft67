## 1. Evidence level and score band

**Evidence: L0 — static, prose-only.** Single-context, read-only `design-craft` critique. Product context is available, but no rendered interface or implementation evidence is available.

**Provisional score band: 60–74/100 — Functional but ordinary.**

- **Strength:** KPIs, historical data, and account-level detail are appropriate ingredients for a revenue operations console.
- **Main deduction:** The described hierarchy prioritizes displaying information over identifying the next intervention.
- **Confidence:** Moderate for structural and product-fit judgments; low for visual execution. The band does not establish that the task flow works.

The flat KPI hierarchy and card-heavy composition would cap the design at 84 under design-craft calibration, even if the execution proved visually clean.

## 2. Design read

**Reading this as:** an internal revenue operations dashboard for ecommerce operators, with a restrained, dense-but-calm enterprise character, optimized for identifying and investigating the highest-priority account or campaign within the next hour.

The dashboard should answer four questions in order:

1. What needs attention now?
2. How significant is the potential impact?
3. What changed, and compared with what?
4. What should I investigate or do next?

**Product-fit verdict:** The concept is organized as a reporting dashboard when the primary job calls for an operational decision surface.

## 3. Blocking hierarchy and product-fit findings

| Priority | Finding | Why it matters |
|---|---|---|
| P1 | **Twelve equally weighted KPIs flatten priority.** | Routine totals compete with urgent exceptions. The operator must construct the hierarchy mentally. |
| P1 | **No explicit exception queue is described.** | The primary decision—which account or campaign needs attention—is left to manual discovery. |
| P1 | **The decorative chart consumes decision space.** | A prominent visualization without a named diagnostic question competes with actionable information. |
| P1 | **The account table is positioned as downstream detail.** | The most promising operational surface comes after the overview rather than organizing the experience. Its decision-column order and actions are unspecified. |
| P1 | **Generic tips occupy valuable workspace.** | Advice disconnected from an entity, observed change, impact, and next action provides little operational value. |

These are **concept-level redesign blockers**, not verified runtime defects.

The density itself is not the problem. The problem is that the described density does not distinguish urgent work from background information.

## 4. Concrete design moves

Adopt the design-craft **lead + support + action queue** pattern.

| # | Move | Concrete direction |
|---|---|---|
| 1 | **Lead risk object** | Replace the equal-card opening with a compact summary band identifying the most consequential exception, its impact, comparison period, and freshness. No marketing hero. |
| 2 | **Priority hierarchy** | Compress supporting KPIs into a single metric strip. Retain only those needed for immediate triage; move diagnostic metrics into detail views. |
| 3 | **Exception queue** | Surface affected accounts and campaigns near the top, ranked by an agreed combination of urgency and business impact. Explain why each item is flagged. |
| 4 | **Task-first table** | Make the table the primary working surface. Order columns around entity, status, impact, change, and next action. Right-align numeric values and use tabular numerals. |
| 5 | **Diagnostic visualization** | Replace the decorative area chart with a chart answering a named question, such as “When did conversion fall below baseline?” Connect it to the selected exception. |
| 6 | **Contextual action surface** | Remove generic tips. Reclaim the width for the table or use a contextual detail panel containing evidence, owner, and a specific investigation action. |
| 7 | **Semantic restraint** | Use existing semantic tokens for risk and status, neutral surfaces for routine information, and typography and spacing for hierarchy. Pair color with explicit text or symbols. |
| 8 | **Operational context and states** | Keep filters adjacent to the queue. Show comparison windows and data freshness; distinguish no exceptions, missing baselines, delayed data, loading, and failure. |

### Proposed information architecture

```text
Revenue operations                  Scope · Time range · Last updated
────────────────────────────────────────────────────────────────────
Lead risk / highest-priority exception              Investigate →
Supporting metrics · comparison deltas · relevant thresholds
────────────────────────────────────────────────────────────────────
Needs attention                         Filters · Sort · View all
Entity       Status       Impact       Change       Next action
Account      …            …            …            …
Campaign     …            …            …            …
────────────────────────────────────────────────────────────────────
Selected exception: diagnostic trend and supporting evidence
```

This is a proposed hierarchy, not a rendered or validated layout.

**Acceptance target:** An operator should be able to identify the highest-priority exception and its next action within three seconds, without interpreting twelve independent metrics.

## 5. Verified versus unverified claims

| Evidence status | Claims |
|---|---|
| **Established by the brief** | Operator audience, next-hour decision horizon, twelve equal KPI cards, decorative chart, dense account table, generic tips rail, and enterprise style constraints. |
| **Heuristic judgment** | Flat priority, reporting-first composition, weak exception discovery, and an opportunity to reclaim space for operational work. |
| **Unverified visual execution** | Actual spacing, typography, contrast, alignment, viewport occupancy, token compliance, chart readability, and table legibility. |
| **Unverified behavior** | Sorting, filtering, drill-down, hover, keyboard navigation, focus visibility, responsive behavior, and recovery flows. |
| **Unverified data and resilience** | KPI definitions, risk ranking, data freshness, comparison validity, long-content handling, permissions, and loading, empty, and error states. |

**Visual and system consistency sign-off: incomplete.** No browser, screenshot, DOM, accessibility, or runtime validation was performed.

## 6. Minimal validation plan before implementation

| Gate | Minimum evidence | Decision criterion |
|---|---|---|
| **1. Operational semantics** | Review representative account and campaign incidents with an operator. Agree on urgency, impact, thresholds, and available actions. | The proposed ranking reflects real intervention priorities. |
| **2. Hierarchy prototype** | Produce a low-fidelity desktop layout using representative data, including competing exceptions and long entity names. | Operators can identify the first intervention and explain why it outranks the others. |
| **3. Task walkthrough** | Test a clickable prototype from exception discovery through investigation, including a narrow viewport and keyboard path. | Identity, risk, evidence, and next action remain discoverable without unnecessary navigation. |
| **4. State and system review** | Review proposed token roles and variants for normal, empty, loading, stale, error, and unavailable-comparison states. | No state implies false certainty; meaning survives without color, and recovery is explicit. |

**Recommended next mode:** `shape` → `prototype`, before `craft` or `polish`. Resolve decision hierarchy and ranking semantics before investing in visual refinement. Actual browser and accessibility verification remains a subsequent implementation gate.

**Bottom line:** Keep the enterprise density. Replace the equal-weight overview with a ranked, evidence-backed work queue. The dashboard should make the next decision easier, not merely make more data visible.
