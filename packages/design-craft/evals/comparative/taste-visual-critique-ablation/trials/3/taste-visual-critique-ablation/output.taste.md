# Operations workspace — visual critique

**Diagnosis:** The screen prioritizes reviewing historical performance over identifying urgent exceptions, forcing merchandising analysts to navigate past secondary information before they can make their primary decision.

**Evidence: Static description only.** The hierarchy and presentation problems below follow from the supplied description. Actual rendering, interaction behavior, accessibility compliance, and task completion speed remain unverified.

## 1. Blocking findings

| # | Finding | Operational consequence |
|---|---|---|
| B1 | **The exception table starts below the fold.** Eight KPI cards, a chart, and generic insights precede the primary workflow. | Analysts must scroll before they can identify an actionable exception. |
| B2 | **Urgency has no distinct visual hierarchy.** Deadlines, financial impact, ownership, and other table fields receive similar emphasis. | Analysts must interpret each row individually rather than quickly isolate time-critical, high-impact issues. |
| B3 | **Status depends on color alone.** Small dots carry the entire status meaning. | Analysts cannot reliably distinguish states without knowing the color mapping and being able to perceive it. |
| B4 | **Product identification is compromised.** Names truncate at a fixed 24 characters. | Products sharing long name prefixes may become indistinguishable precisely where analysts need to choose the correct item. |
| B5 | **Row actions are ambiguous.** Three unlabeled icons represent the available operations. | Analysts must recall or discover each icon's meaning before acting, increasing hesitation and the risk of choosing the wrong operation. |

## 2. Secondary findings

| # | Finding | Why it matters |
|---|---|---|
| S1 | Eight equally prominent KPIs and identical blue sparklines flatten priority. | Yesterday's page views compete with revenue exposure and blocked inventory. |
| S2 | Four weakly aligned page-heading rows and a prominent global Create button compete with the workspace. | Scope, data freshness, and the primary task lack a clear relationship. |
| S3 | Nested chart cards and generic insights consume space without identifying a specific decision. | “Monitor performance closely” supplies neither a cause, affected product, nor next step. |
| S4 | Small, low-contrast body text, inconsistent spacing, and universal borders, radii, and shadows create competing visual signals. | The interface spends visual space on containers while making the actual data harder to scan. |
| S5 | Empty, loading, failure, focus, narrow-laptop, and translation states are unspecified. | Operational resilience cannot be assessed. In particular, an empty queue must be distinguishable from unavailable data. |

## 3. Redesign moves and acceptance criteria

The intended reading order should be **scope and freshness → urgent exposure → exception queue → individual action → supporting analysis**.

| # | Redesign move | Acceptance criteria |
|---|---|---|
| 1 | **Make the exception queue the primary surface.** Place it immediately after a compact heading and risk summary. Move trend analysis and secondary metrics below it. | At a proposed 1366 × 768 desktop viewport, the initial view contains the table header and at least five complete standard-height data rows without scrolling. |
| 2 | **Give the next hour an explicit view.** Provide a clearly labeled next-hour scope alongside access to all exceptions. Surface overdue items separately, then prioritize upcoming deadlines. | Analysts can distinguish overdue, due within 60 minutes, and later items using existing deadline data. The active scope is visible, and the complete dataset remains available. |
| 3 | **Replace the eight-card opening with a compact risk summary.** Prioritize revenue risk, blocked SKUs, and the count of urgent exceptions where supported by existing data. Retain other metrics in secondary analysis. | The summary occupies one compact desktop band. Each value has a clear scope and unit; contextual metrics and repeated sparklines no longer precede the queue. |
| 4 | **Rebuild hierarchy within the existing table.** Emphasize product and issue, make deadlines conspicuous, right-align financial impact using tabular numerals, and keep ownership readable but quieter. | All seven existing fields remain available. Deadlines include an unambiguous time, impact values share an alignment edge, and long product names can wrap or be revealed in full without relying exclusively on hover. |
| 5 | **Make status and actions self-explanatory.** Pair existing semantic amber/red indicators with explicit status text. Give the most relevant existing action a visible verb and place remaining operations in a labeled menu where appropriate. | Status remains understandable without color. Every existing operation remains reachable and identifiable without guessing an icon's meaning. |
| 6 | **Consolidate the page controls.** Keep the navigation and search workflows, reduce Create's visual dominance, and align the page title, date range, export, and refresh information in a compact toolbar. | Page-level context occupies no more than two desktop rows. The current reporting period and last successful refresh are visible alongside the queue context. |
| 7 | **Remove unnecessary surface decoration.** Preserve navy/ink neutrals and semantic status colors. Use thin row dividers, flat sections, and a consistent 4/8/16/24px spacing scale. Remove nested chart containers and non-actionable insights. | No card-within-card treatment remains. Primary table text targets 14px with a 20px line height and at least 4.5:1 contrast. Standard rows target 40–44px, expanding for necessary content. Shadows are reserved for genuine overlays. |
| 8 | **Specify operational states before sign-off.** Define loading, no exceptions, no filter matches, retrieval failure, stale data, keyboard focus, and content expansion. | Loading never presents as zero exceptions. Failures identify unavailable or stale data and offer recovery. Focus is visible, and longer labels do not obscure deadlines or actions. |

These are proposed acceptance targets, not measured properties of the current screen.

## 4. Static assessment

**3–4/10 for visual support of next-hour exception triage.**

The lower band is justified by three directly described problems: the primary workflow is below the fold, urgent information lacks visual priority, and both status and actions require interpretation.

The screen retains a useful foundation: the relevant operational fields already exist, the underlying workflows can be preserved, and the established color system can support a clearer hierarchy.

This is a task-specific visual assessment, not a measured usability or accessibility score.

## 5. Minimum validation plan

The following checks would be sufficient to reconsider the verdict without commissioning a broad redesign study.

| Check | Minimum coverage | What would change the verdict |
|---|---|---|
| **Desktop hierarchy** | Primary supported browser at 1440 × 900 and 1366 × 768, using representative existing records. | Urgent exceptions and their actions are visible immediately, with enough rows to compare competing priorities. |
| **Narrow-laptop resilience** | 1280 × 720, including long product names, expanded translations, and a 200% zoom pass. | Product identity, deadline, status, and actions remain obtainable without overlap, inaccessible clipping, or loss of data. |
| **Decision-flow test** | Ask three merchandising analysts to identify the most urgent exception, explain its impact, identify its owner, and initiate the appropriate existing action. Include competing deadlines and similar product names. | Analysts consistently select the correct record and action without prompting, decoding icons, or consulting a color legend. |
| **Keyboard and contrast** | Traverse scope controls, table actions, and menus using only the keyboard; measure text and focus contrast and inspect programmatic names. | The complete triage path is operable with visible focus, meaningful control names, and status information independent of color. |
| **Data states** | Exercise loading, genuinely empty, filtered-empty, failed refresh, and stale-data scenarios. | Analysts can distinguish “nothing needs attention” from “the system cannot establish what needs attention.” |

**Release priority:** Fix queue placement, urgency, product identification, status, and action clarity before spending time refining chart styling or global navigation. The workspace succeeds when analysts can confidently determine what needs intervention, how soon, and at what financial consequence.
