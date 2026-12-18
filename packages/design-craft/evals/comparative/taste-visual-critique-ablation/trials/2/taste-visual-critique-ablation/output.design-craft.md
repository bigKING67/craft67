## 1. Diagnosis

This should feel like a calm, precise work queue for merchandising analysts, but the current hierarchy prioritizes reporting and dashboard decoration over identifying, prioritizing, and acting on exceptions due in the next hour.

**Evidence: Static description only.** The structural and visual hierarchy can be critiqued; actual rendering, interaction quality, accessibility compliance, and state behavior remain unverified.

## 2. Findings

### Blocking — compromises the primary job

| ID | Finding | Operational consequence |
|---|---|---|
| B1 | **The work queue is below the fold.** Eight KPIs, a chart, and generic insights precede the exception table. | Analysts must navigate past contextual information before reaching actionable records. |
| B2 | **Urgency has no visual hierarchy.** Revenue risk, blocked SKUs, sell-through, and yesterday’s traffic receive identical treatment. | The screen does not communicate which information should influence the next hour’s decisions. |
| B3 | **The table does not support rapid prioritization.** Issue, deadline, impact, owner, and product have similar emphasis. | Comparing time pressure and business exposure requires unnecessarily deliberate reading. |
| B4 | **Status and actions depend on interpretation.** Colored dots lack text, and three unlabeled icons represent row actions. | Analysts must remember conventions to understand a record and determine what they can do about it. |
| B5 | **Product identity is unnecessarily obscured.** Names truncate at an arbitrary 24 characters. | Products sharing a common prefix may be difficult to distinguish, increasing the risk of acting on the wrong item. |

### Secondary — weakens clarity and credibility

| ID | Finding | Consequence |
|---|---|---|
| S1 | Four loosely aligned rows separate title, scope, freshness, and export. | The reporting context consumes space without forming a coherent control group. |
| S2 | Six equally prominent navigation links and a bright Create button compete with workspace content. | Global navigation attracts attention disproportionate to the current task. |
| S3 | Nested cards, repeated shadows, large radii, and inconsistent gaps obscure grouping. | Decorative boundaries compete with meaningful information boundaries. |
| S4 | Small, low-contrast body text carries operational information. | Sustained scanning is likely to be more demanding than necessary; actual contrast is unknown. |
| S5 | Generic insights provide no specific evidence or next step. | Valuable space is occupied by statements that cannot change an analyst’s decision. |

**Separate evidence gap:** Empty, loading, error, focus, narrow-layout, and localization behavior are unspecified. These are unresolved release risks, not demonstrated implementation failures.

## 3. Redesign moves and acceptance criteria

The intended reading order is **scope and freshness → immediate exposure → prioritized exceptions → supporting analysis**. Keep the existing data, workflows, and navy/ink palette.

| # | Redesign move | Acceptance criteria |
|---|---|---|
| 1 | **Make the exception queue the primary surface.** Move the chart and secondary reporting below the table. | At a proposed 1366 × 768 desktop baseline, the table heading, controls, column headers, and at least five ordinary rows are visible without scrolling. No chart precedes the queue. |
| 2 | **Replace eight equal cards with a compact priority summary.** Lead with exceptions due within an hour, revenue at risk, and blocked SKUs. Retain other KPIs in secondary reporting. | No more than three prominent summary measures. Each has an explicit scope and unit. Counts reconcile with the underlying records; time-sensitive measures use existing deadline and status rules. Equal decorative sparklines are removed. |
| 3 | **Give urgency an explicit working view.** Provide a clearly selected `Next hour` view alongside `Overdue` and `All exceptions`, preserving existing filters and access to records. | Overdue work remains immediately apparent. The next-hour boundary and time zone are unambiguous. Default ordering prioritizes overdue and earliest deadlines, then financial impact for ties. Analysts can change the order. |
| 4 | **Recompose the table around decision-making.** Emphasize product, issue, and deadline; right-align financial impact using tabular numerals; give owner quieter but legible treatment. | All seven existing fields remain available. Deadlines show an absolute time with useful relative context. Product names can wrap to two lines, with the full name accessible by keyboard and pointer. Similar names remain distinguishable. |
| 5 | **Make status and actions self-explanatory.** Pair semantic amber/red indicators with status text. Expose the most relevant existing action as a verb and place remaining actions in a labeled menu. | Every status is understandable without color. Every action has an unambiguous name and preserves its existing behavior and permissions. No essential action requires guessing an icon. |
| 6 | **Consolidate workspace controls.** Align title and scope on the left; date range, refresh timestamp, and Export on the right. Quiet the global Create treatment without removing it. | The page-level controls occupy one compact band, or two aligned rows when necessary. The active navigation destination is distinguishable. Refresh information sits beside the data scope it describes. |
| 7 | **Flatten the visual system.** Use the existing navy/ink hierarchy, subtle dividers, and restrained surface changes. Remove nested card shells and generic insights. | Use 14px as the working table-text baseline, 12px only for supporting metadata, and an 8/16/24px spacing rhythm. Normal text targets at least 4.5:1 contrast. No repeated shadows or card-within-card framing. Supporting analysis names a specific change, scope, or consequence. |
| 8 | **Design the operational states explicitly.** Define initial loading, refreshing, no exceptions, no filter matches, failed refresh, keyboard focus, and expanded translations. | A failed refresh never resembles an empty queue. Retained data is marked with its last successful update; retry and filter recovery are available. Focus is visible, and longer labels do not obscure deadlines or actions. |

The proposed dimensions are **acceptance targets**, not measurements of the current interface.

## 4. Provisional score

**40–50/100 — static product-fit assessment.**

The screen earns credit for containing the relevant operational data, established workflows, and a suitable underlying color vocabulary. It loses substantial ground on task hierarchy, information order, meaningful density, status clarity, and action discoverability.

The band reflects the described composition, not implementation quality or measured usability. A narrower score would imply visual and behavioral evidence that is unavailable.

## 5. Minimum validation plan

Three focused checks could materially change the verdict:

| Check | Proposed test | Decision criterion |
|---|---|---|
| **Desktop triage** | At 1366 × 768, use representative records containing overdue, imminent, and high-impact exceptions. Ask an analyst to identify the next item requiring action, its owner, exposure, and available action. | The correct record and action are identifiable without scrolling past reporting content, interpreting a legend, or guessing controls. |
| **Narrow laptop and difficult data** | At 1280 × 720, repeat with long, similar product names, expanded translated labels, and large financial values. Navigate the queue by keyboard and inspect rendered contrast. | Product identity, urgency, impact, and actions remain usable; focus is visible and unobscured; no critical information overlaps or clips. |
| **State and recovery** | Exercise loading, successful empty results, filtered empty results, and refresh failure with previously loaded data. | Analysts can distinguish no work from unavailable or stale data, understand freshness, and recover without losing their working context. |

**Verdict:** Rework the information hierarchy before investing in visual polish. The highest-value change is bringing a readable, actionable exception queue into the initial viewport—not making the existing dashboard cards more attractive.
