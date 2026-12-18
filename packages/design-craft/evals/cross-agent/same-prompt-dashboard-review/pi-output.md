# Dashboard critique — Revenue operations

## 1. Evidence level and score band

**Method:** Design-craft `critique` mode, single-context, read-only review.  
**Evidence level: L0 — Static.** Prose description with product context, but no visual artifact or runtime evidence.

| Assessment | Result |
|---|---|
| Provisional score band | **60–74 / 100 — Functional but ordinary** |
| Primary deduction | Flat hierarchy and weak decision prioritization |
| Strongest foundation | Relevant operational data and an existing account table |
| Confidence | Moderate for conceptual hierarchy; low for visual execution |
| Design sign-off | Incomplete — conceptual revision recommended |

The score reflects the described information architecture, not demonstrated usability. A precise numerical score would imply more evidence than is available.

## 2. Design read

**Reading this as:** a revenue operations console for internal ecommerce operators, with a restrained, dense-but-calm enterprise character, optimized for identifying and acting on the account or campaign that needs attention within the next hour.

**Diagnosis:** The concept is organized around displaying available information rather than helping an operator decide what to do next.

The dashboard should answer four questions in order:

1. **What needs attention now?**
2. Why is it a priority?
3. Which account or campaign is affected?
4. What should I do about it?

The existing table is potentially the most valuable component. It should become the center of the experience rather than the destination after an overview.

## 3. Top blocking findings

These are **P1 conceptual blockers** to product-fit approval. No P0 runtime failure can be established from the prompt.

| # | Finding | Why it matters |
|---|---|---|
| B1 | **Twelve equal KPI cards flatten priority.** | Routine totals receive the same visual authority as potentially urgent exceptions. The operator must establish importance manually. |
| B2 | **The action surface is subordinate to the overview.** | The described hierarchy puts aggregate information before the entity-level decision the operator needs to make. Campaign-level triage is also unclear. |
| B3 | **The area chart occupies space without a decision role.** | A decorative trend competes with actionable information without explaining an anomaly, its onset, or its consequence. |
| B4 | **Generic tips weaken product specificity.** | The right rail consumes valuable workspace without identifying affected entities, measurable impact, or a concrete next action. |
| B5 | **The prioritization contract is underspecified.** | The concept does not establish how urgency, revenue impact, comparison periods, and data freshness determine which issue comes first. |

The problem is not density itself. It is **density without an explicit decision hierarchy**.

## 4. Concrete design moves

Adopt the design-craft **`lead + support + action queue`** pattern, supported by a **task-first table**.

### Proposed composition

```text
Revenue operations          Scope · Period · Last updated · Filters
──────────────────────────────────────────────────────────────────
Needs attention             Supporting operational metrics
Lead exception count        Revenue delta · Spend · Conversion
──────────────────────────────────────────────────────────────────
Priority queue              Accounts / Campaigns    Sort · Filter

Entity        Status        Impact       Trigger       Next action
...
──────────────────────────────────────────────────────────────────
Diagnostic trends and historical comparisons
```

Illustrative structure only; metric definitions and thresholds require product confirmation.

| # | Design move | Acceptance condition | Covers |
|---|---|---|---|
| M1 | **Establish a command/context band.** Group scope, comparison window, freshness, and filters above the working surface. | Operators can identify which data and time period they are reviewing. | B5 |
| M2 | **Replace the KPI grid with a priority hierarchy.** Promote one actionable exception summary, compress a few supporting KPIs into a strip, and move diagnostic metrics into detail views. | The lead risk is identifiable within a proposed three-second scan; every displayed delta has comparison context. | B1, B5 |
| M3 | **Promote the exception queue.** Put prioritized account and campaign records immediately after the compact summary. Agree on a transparent default ranking based on urgency and business impact. | The initial viewport exposes actionable records at the target desktop size, without requiring traversal of the historical overview. | B2, B5 |
| M4 | **Make charts and insights earn their space.** Remove generic tips. Retain a trend only when it answers a named question, such as when a conversion decline began. Link diagnostic insights to affected rows. | Every retained insight identifies an entity or segment, observed change, consequence, and next action. | B3, B4 |
| M5 | **Rebuild the table around decision columns.** Lead with identity, status, estimated impact, trigger, and next action. Group secondary metadata behind progressive disclosure. | Operators can compare priority and reach an action without decoding unrelated columns. | B2, B5 |
| M6 | **Apply restrained enterprise visual grammar.** Use shared surfaces, spacing and typography tokens, tabular numerals, right-aligned numeric columns, and semantic status tokens with text labels. Avoid decorative elevation and hero-scale metrics. | Decision-bearing text meets the project standard or a provisional 14px/1.4 floor; normal text meets WCAG AA contrast. Color is never the sole status cue. | B1, B2 |
| M7 | **Design the operational state family.** Specify loading, no exceptions, no filter results, stale data, partial failure, permission restrictions, and retry behavior. | Unknown revenue is never presented as zero; a healthy queue is distinguishable from unavailable data. | B5 |
| M8 | **Preserve priority across viewport and input changes.** Keep urgent identity, impact, and action visible on narrow layouts; provide logical keyboard order, visible focus, and accessible chart details. | The core triage path remains available without hover-only interaction or mandatory horizontal scanning for essential information. | B2, B5 |

**Direction:** Fewer competing containers, stronger semantic grouping, and more decision-bearing information per screen. No marketing hero, decorative gradients, or new off-token accent colors.

## 5. Verified versus unverified claims

| Established by the supplied brief | Unverified — requires additional evidence |
|---|---|
| Twelve equal-weight KPI cards | Actual card dimensions, spacing, and alignment |
| Decorative area chart | Chart accuracy, legibility, scales, and tooltip behavior |
| Dense account table | Column order, sorting, filtering, row actions, and scanability |
| Generic tips rail | Actual rail width and viewport displacement |
| Next-hour operational decision as the primary job | Operator success rate and time to decision |
| Restrained, token-backed visual direction required | Actual token compliance, typography, contrast, and visual coherence |

Also unverified: responsive composition, keyboard navigation, focus visibility, hover behavior, loading, empty, error and recovery states, permissions, and real-content resilience.

The hierarchy concerns are reasoned conclusions from the described structure, not observed browser defects. Missing information is not proof of missing functionality.

## 6. Minimal validation plan before implementation

| Gate | Required check | Exit criterion |
|---|---|---|
| **1. Baseline inspection** | Obtain the current dashboard or representative captures at a normal operator desktop width and a constrained width. Inspect the first viewport, decision path, typography, contrast, and token usage where source/runtime access permits. | Confirm which suspected hierarchy problems actually occur. |
| **2. Decision contract** | Review representative account and campaign scenarios with operators. Agree on exception thresholds, comparison windows, impact estimates, freshness, and ranking rules. | Operators can explain why the first item deserves attention before the second. |
| **3. Task-first prototype** | Test the proposed hierarchy with realistic records, including competing urgent cases, long names, missing comparisons, and a healthy queue. | Operators identify the intended priority quickly and can explain and initiate the appropriate next action without prompting. |
| **4. State and accessibility review** | Walk through narrow layouts, keyboard and focus order, non-color status cues, loading, empty, stale, error, permission, and recovery specifications. | Every critical condition has an explicit presentation and usable recovery or next-action path. |

**Recommended next mode:** `shape` to settle the decision contract, followed by a focused `prototype` of the summary and priority queue. Visual polish should follow confirmation that the hierarchy supports the operator's job.

**Review status:** Read-only conceptual critique complete. No files edited, no browser validation performed, and no implementation or visual-quality sign-off claimed.
