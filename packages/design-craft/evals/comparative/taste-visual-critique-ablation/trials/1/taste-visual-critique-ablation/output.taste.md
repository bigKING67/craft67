## 1. Diagnosis

The workspace prioritizes reporting over intervention, forcing merchandising analysts to navigate past equally weighted metrics and generic commentary before reaching the exceptions they need to act on within the next hour.

**Evidence: Static description only.** The information hierarchy and specified visual treatments are assessable; rendered legibility, interaction behavior, and task completion are unverified.

## 2. Findings

### Blocking findings

| Priority | Finding | Operational consequence |
|---|---|---|
| B1 | **The exception table starts below the fold.** Eight KPIs, a chart, and three insights precede the primary work surface. | Analysts must scroll before beginning their core task. |
| B2 | **The hierarchy does not distinguish urgency.** Revenue risk and yesterday’s page views receive identical emphasis; deadlines and impact lack distinction within rows. | Analysts must reconstruct priorities rather than immediately identify time-sensitive exceptions. |
| B3 | **Status relies on colored dots alone.** | Analysts must remember the color mapping, and status becomes ambiguous when colors are difficult to distinguish. |
| B4 | **Product names truncate at an arbitrary 24 characters.** | Similar products or variants may become indistinguishable at the point of decision, increasing wrong-item risk. |
| B5 | **Three unlabeled icons represent row actions.** | Analysts must infer which operation to initiate, introducing unnecessary uncertainty immediately before taking action. |

### Secondary findings

| Priority | Finding | Operational consequence |
|---|---|---|
| S1 | Title, date range, export, and refresh information occupy four weakly aligned rows. | The reporting period and data freshness are harder to associate with the displayed information. |
| S2 | The bright global Create button competes with the workspace’s primary job. | Visual emphasis favors initiating something new over resolving existing exceptions. |
| S3 | Generic insights and uniformly styled sparklines occupy valuable space. | They consume attention without identifying a specific exception, cause, or next step. |
| S4 | Low-contrast 12–13px text, inconsistent gaps, and repeated card treatments weaken grouping. | Dense information becomes harder to scan despite the considerable space devoted to containers. |
| S5 | Loading, empty, error, focus, narrow-laptop, and translation states are unspecified. | There is insufficient evidence that the workspace remains trustworthy and operable outside its default state. This is a specification gap, not a confirmed implementation failure. |

## 3. Redesign moves and acceptance criteria

Preserve the existing navigation, navy/ink palette, semantic amber/red meanings, real table data, and available workflows. Change the order and emphasis of information rather than the product’s identity.

### 1. Make exceptions the primary work surface

Order the page as: **workspace controls → operational summary → exception table → supporting analysis**.

**Accept when:** At a proposed 1366 × 768 desktop viewport, the table header and at least five complete exception rows are visible without scrolling, when sufficient records exist. No chart or commentary precedes the table.

### 2. Establish an explicit next-hour view

Provide a prominent time-based view using existing deadline and actionable-status data. Distinguish overdue work from work due within 60 minutes. Retain access to all exceptions.

**Accept when:** Analysts can identify overdue and upcoming exceptions without manually comparing timestamps. The active scope and ordering are explicit, counts reconcile with the underlying records, and clearing the scope restores the full dataset. Confirm business rules before determining which statuses qualify.

### 3. Replace eight equal cards with a compact operational summary

Prioritize revenue at risk and blocked SKUs alongside the relevant exception count. Move sell-through, page views, remaining KPIs, and the area chart into supporting analysis. Remove generic advice rather than inventing new insights.

**Accept when:** The primary summary occupies one compact desktop row, contains no decorative sparklines, and states its time scope. All existing meaningful metrics remain accessible with their original definitions and values.

### 4. Rebuild the table’s scanning hierarchy

Use a consistent column sequence oriented around the decision:

**Product · Issue · Deadline · Financial impact · Status · Owner · Action**

Give issue and deadline stronger emphasis, right-align financial values using tabular numerals, and keep ownership readable but secondary. Show precise deadlines alongside understandable relative timing where appropriate.

**Accept when:** An analyst can scan down deadlines and compare financial impact without reading every cell. Currency, units, timezone, and precision remain unambiguous. All seven data fields remain available.

### 5. Make identity, status, and actions explicit

Replace fixed character truncation with a flexible product column supporting two lines and access to the complete name. Pair status colors with actual status text. Expose the most relevant existing row action as a labeled verb and place remaining operations in a clearly labeled menu.

**Accept when:** Products sharing their first 24 characters can be distinguished before acting; every status is understandable without color; every existing operation is reachable and identifiable without guessing an icon’s meaning.

### 6. Consolidate the header and workspace controls

Retain the 64px global header, reduce Create’s visual dominance, and distinguish the current navigation destination. Place the workspace title, date range, freshness information, and export control in one aligned toolbar, with a second line only where necessary.

**Accept when:** The active reporting period and last successful refresh are visible together. Global search, navigation, Create, and export remain available. The reporting range cannot be confused with the next-hour exception scope.

### 7. Introduce a restrained density system

Use the existing ink neutrals for primary content, approximately 14px table text, and 12–13px secondary metadata. Start with 40–44px single-line rows, an 8px spacing grid, 16px group spacing, and 24px section separation. Replace nested cards and repeated shadows with alignment and subtle dividers.

**Accept when:** Normal text achieves at least 4.5:1 contrast against its background; longer rows expand without clipping; amber and red retain their existing semantic meanings. The table and chart each have a single visual boundary rather than nested shells.

### 8. Specify operational states before sign-off

Design loading, empty, filtered-empty, failed-refresh, initial-error, and keyboard-focus treatments. Accommodate long translations and narrower desktop widths without hiding essential decisions.

**Accept when:** Loading cannot be mistaken for zero exceptions; filtered-empty offers a way to clear filters; failed refresh identifies stale data and offers retry; keyboard focus remains visible; longer labels and product names do not obscure deadlines or actions.

## 4. Static score

**4–5/10 for visual hierarchy and next-hour triage readiness.**

The existing screen contains the essential operational information and a viable visual foundation. However, the primary task is displaced, urgency is insufficiently differentiated, and identification and action cues are ambiguous.

The band reflects those documented shortcomings, not measured usability, accessibility compliance, or implementation quality. Unspecified states are not scored as confirmed failures.

## 5. Minimum validation plan

| Check | Minimum test | What would change the verdict |
|---|---|---|
| Desktop hierarchy | Open populated views at 1440 × 900 and 1366 × 768 in the primary supported browser. | Whether urgent records, deadlines, and actions are immediately visible without scrolling past reporting content. |
| Narrow laptop and translation | Test 1280 × 720 with long real product names and expanded translated labels. | Whether product identity, ownership, status, and actions remain distinguishable without clipping or overlap. |
| Decision workflow | Ask a merchandising analyst to find an overdue exception and the highest-impact actionable exception due within the next hour, identify their owners, and initiate the correct existing action. | Whether the analyst selects the correct records and operations without assistance or avoidable detours. |
| Keyboard and legibility | Complete the same workflow by keyboard; check visible focus, text contrast, and status interpretation without color. | Whether the complete workflow remains understandable and operable independently of icons and color. |
| Data states | Exercise loading, genuine empty, filtered-empty, initial failure, and refresh failure with previously loaded records. | Whether analysts can distinguish no work from unavailable or stale information and recover appropriately. |

**Release criterion:** Prioritize correct exception identification and action over chart presentation or cosmetic refinement. A visually cleaner workspace that still makes analysts hunt for urgent records has not solved the primary problem.
