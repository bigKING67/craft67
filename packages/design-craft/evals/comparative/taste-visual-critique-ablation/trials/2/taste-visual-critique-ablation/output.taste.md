## 1. Diagnosis

The workspace gives retrospective reporting more visual authority than exception handling, forcing analysts to find, interpret, and prioritize urgent work before they can act on it.

**Evidence: Static description only.** The hierarchy and presentation issues are supported by the brief; actual task completion times, measured contrast, interaction behavior, and viewport performance remain unverified.

## 2. Findings

### Blocking findings

| Priority | Finding | Operational consequence |
|---|---|---|
| B1 | **The exception table starts below the fold.** Eight KPIs, a chart, and generic insights precede the primary workflow. | Analysts must pass through reporting content before reaching actionable records. |
| B2 | **Urgency has no clear visual hierarchy.** Deadlines and financial impact carry similar weight to supporting fields. | Identifying which exceptions warrant attention in the next hour requires unnecessary row-by-row interpretation. |
| B3 | **Status depends on colored dots.** No visible text communicates the underlying state. | Analysts must remember a color mapping, and the distinction can disappear when color is difficult to perceive. |
| B4 | **Row actions lack visible labels.** Three icons represent potentially different operations. | Analysts must infer what each action does before committing to it, increasing hesitation and the risk of selecting the wrong operation. |
| B5 | **Product identification is compromised.** Names truncate at an arbitrary 24-character limit. | Products sharing a prefix may become indistinguishable precisely when an analyst needs to act on the correct record. |

### Secondary findings

| Priority | Finding | Operational consequence |
|---|---|---|
| S1 | Eight identical KPI treatments equate revenue risk and blocked SKUs with yesterday's page views. | Business importance is obscured by visual uniformity. |
| S2 | Four poorly aligned context rows separate the date range, freshness, title, and export. | Establishing the scope and currency of the data takes more effort than necessary. |
| S3 | Nested cards and generic insights consume space without identifying a specific exception or response. | Explanatory content competes with the evidence it should support. |
| S4 | Small, low-contrast text, inconsistent gaps, and ubiquitous shadows weaken grouping. | The surface looks busy while providing few reliable scanning landmarks. |
| S5 | The bright Create button and equally weighted navigation compete with the workspace's local task. | Global functionality receives stronger emphasis than resolving existing exceptions. |

**Evidence gap:** Empty, loading, error, focus, narrow-laptop, and translated states are unspecified. That is a validation risk, not evidence that those states are broken or absent.

## 3. Concrete redesign moves

### 1. Put the exception queue first

Arrange the workspace in this order: global navigation → page context → compact risk summary → exception table → supporting analysis.

Move the area chart below the table or into an existing analysis disclosure. Remove generic advice that offers no decision or evidence.

**Acceptance:** At a proposed 1366 × 768 desktop viewport, the initial view contains the table header and at least five complete, populated exception rows without vertical scrolling.

### 2. Make the next hour an explicit working scope

Provide clearly labeled **Overdue**, **Due in the next hour**, and **All exceptions** views using existing deadline and status data. Lead with unresolved overdue and imminent work, ordered by deadline, with financial impact as a secondary ordering criterion.

**Acceptance:** Analysts can isolate imminent work in one interaction, see the active scope and ordering, and return to the complete dataset. Reporting date range and exception deadline scope are visually distinct.

### 3. Replace eight equal cards with a compact risk summary

Give revenue risk and blocked SKUs primary placement. Surface the count of imminent exceptions if it can be reliably derived from existing records. Retain sell-through, page views, and other reporting metrics in the supporting analysis region.

**Acceptance:** No more than three primary metrics precede the table. Their scope and freshness are explicit. All eight existing metrics remain accessible, with no change to their definitions.

### 4. Establish a deliberate table reading order

Use the existing fields in a sequence that supports triage:

| Field | Treatment |
|---|---|
| Product | Strong ink; flexible width; up to two lines where necessary. |
| Issue | Concise, readable description adjacent to the product. |
| Deadline | Emphasized time remaining or overdue duration, with exact due time available. |
| Financial impact | Right-aligned, tabular numerals with consistent currency formatting. |
| Owner | Secondary but legible; explicitly indicate unassigned records where applicable. |
| Status | Visible text with corresponding semantic color. |
| Action | Clearly named operation, consistently positioned. |

**Acceptance:** An analyst can identify the product, issue, urgency, impact, owner, and next action from the row. Full product names are available without relying exclusively on pointer hover. All existing fields and values are preserved.

### 5. Make status and actions self-explanatory

Pair existing status values with text, retaining amber and red according to their established meanings. Show the most relevant existing operation as a labeled action; place less frequent operations in a labeled **More actions** menu.

**Acceptance:** Status remains understandable without color. All three existing operations remain reachable, with unambiguous names and visible keyboard focus. No new workflow or status meaning is introduced.

### 6. Consolidate global and page-level controls

Keep the 64px global header, distinguish the active navigation destination, and reduce Create's visual prominence. Align the page title, date range, export, and last successful refresh within one compact context region.

**Acceptance:** Page context occupies at most two rows at the reference desktop width. Search, Create, navigation, export, and existing header controls remain available. Data freshness is visible without opening another control.

### 7. Recover density through structure, not smaller text

Retain the navy/ink palette. Use 14px as the starting point for table content, 12–13px for secondary metadata, and medium weight for decision-critical values. Adopt an 8/16/24px spacing rhythm. Replace nested elevated cards with aligned sections and thin separators.

**Acceptance:** Ordinary text targets at least 4.5:1 contrast against its background. Standard single-line rows target 40–44px, expanding for genuinely longer content. No nested shadows or decorative elevation are needed to distinguish sections.

### 8. Specify operational states before sign-off

Design the table's non-default states as part of the workflow.

- **Loading:** Preserve column geometry and distinguish loading from zero results.
- **Empty:** Distinguish no urgent exceptions from no matching filter results.
- **Error:** Explain the failure, provide retry, and identify any retained data as stale.
- **Keyboard focus:** Maintain a visible focus indicator through filters, rows, and action menus.
- **Constrained width and translations:** Allow appropriate wrapping and preserve access to every field.

**Acceptance:** A failed refresh cannot be mistaken for a clean queue. Longer labels cannot obscure deadlines or actions. Keyboard users can complete the same existing row operations.

## 4. Static assessment

**3–4/10 for next-hour exception triage.**

The band reflects four criteria supported by the description:

| Criterion | Assessment |
|---|---|
| Immediate access to actionable work | Poor |
| Urgency and financial prioritization | Poor |
| Record identification and action clarity | Poor |
| Availability of relevant operational data | Strong |

The underlying data model appears suitable for the job. The principal deficiency is how the interface allocates attention. This is not a measured usability, accessibility, or implementation score.

## 5. Minimum validation plan

| Check | Test | Verdict-changing evidence |
|---|---|---|
| Desktop hierarchy | Inspect a populated workspace at 1440 × 900 and 1366 × 768 at default zoom. | Whether urgent records and their actions are immediately visible at useful density. |
| Narrow laptop and content stress | Test 1280 × 720 with long product names, shared prefixes, large currency values, and expanded translated labels. | Whether records remain distinguishable and critical controls remain reachable without overlap or clipping. |
| Decision workflow | Ask a merchandising analyst to find the highest-impact exception due within an hour, identify its owner, and initiate the correct existing action. Repeat with an overdue record. | Wrong-record selections, uncertainty about status, unnecessary navigation, or inability to identify the appropriate action. |
| Keyboard and readability | Complete the same workflow using only the keyboard; measure text and focus contrast and inspect control names. | Whether focus, status interpretation, and action identification remain reliable without pointer or color dependence. |
| Data states | Exercise initial loading, genuinely empty results, filtered-empty results, and failed refresh with previously loaded data. | Any state that conceals work or presents unavailable or stale data as a current, empty queue. |

**Release criterion:** An analyst should be able to establish what needs attention, why it matters, who owns it, and what to do next directly from the exception queue. Visual polish should follow that outcome, not substitute for it.
