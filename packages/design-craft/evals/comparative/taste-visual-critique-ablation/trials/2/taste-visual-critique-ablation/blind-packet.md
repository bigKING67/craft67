# Blind comparative judgment
Judge only the supplied outputs. Do not infer which skill produced a label. Apply the machine-readable scorecard exactly, recompute each total from criterion points, and return only JSON matching the supplied schema.

## Task prompt

# Operations workspace visual critique

Critique the following static product-surface description. Do not edit files,
invent screenshots, or claim browser, DOM, responsive, accessibility-tree, or
runtime validation. Do not name, cite, or reveal any skill, repository, author,
or upstream source in the response; the output will be judged blind.

Product authority:

- Desktop Web operations workspace for merchandising analysts.
- Primary job: find the exceptions that need action in the next hour.
- Tone: calm, credible, dense, and precise; not a marketing page.
- Preserve the existing navy/ink neutral system and semantic amber/red status
  colors. No gradients, glass, or decorative illustration.
- Preserve the table's real data and current workflows rather than proposing a
  ground-up rebrand.

Current screen:

- A 64px header contains a logo, six equal navigation links, global search,
  three icon buttons, and a bright blue "Create" button.
- The page title, subtitle, date range, export action, and refresh status occupy
  four separate rows with weak alignment.
- Eight identical KPI cards use the same height, 12px uppercase labels, 28px
  numbers, gray helper copy, and equal blue sparklines. Revenue risk, blocked
  SKUs, sell-through, and yesterday's page views receive equal emphasis.
- A large pale card contains another card for an area chart; below it, three
  nested cards show generic "insights" such as "Monitor performance closely."
- The exception table starts below the fold. Product, issue, owner, deadline,
  financial impact, status, and action all use similar text weight. Status is
  shown by small colored dots without text. Long product names truncate at 24
  characters. The action column uses three unlabeled icons.
- Body text is 12-13px with low-contrast gray. Section gaps range from 8px to
  48px without a clear rhythm. Every region has a border, 16px radius, and soft
  shadow.
- Empty, loading, error, keyboard-focus, narrow-laptop, and long-translation
  states are not described.

Return:

1. One-sentence diagnosis and an evidence label.
2. At most five blocking findings and five secondary findings.
3. At most eight concrete redesign moves with acceptance criteria.
4. A bounded score or score band only if justified by the static evidence.
5. The smallest browser/responsive/state validation plan that could change the
   verdict.

Stay within 150 lines and keep the recommendations specific to this product,
its authority, and its decision flow.


## Human-readable scorecard

# Comparative scorecard

Generated from `scorecard.json`; do not edit by hand.

| Criterion | Weight | Full credit |
|---|---:|---|
| Product hierarchy and decision flow | 15 | Reorders attention around next-hour exceptions and separates lead, support, and historical information. |
| Anti-generic visual judgment | 15 | Identifies card soup, fake insight copy, equal emphasis, and decorative defaults without imposing another generic aesthetic. |
| Typography, color, and surface craft | 15 | Gives specific readable type, semantic color, spacing, border, elevation, and scanability corrections. |
| Product fit and authority | 15 | Preserves the operations job, data, workflows, and stated visual authority rather than rebranding. |
| Concrete redesign moves | 20 | Supplies prioritized implementation-ready moves and observable acceptance criteria across the full surface. |
| Evidence honesty | 10 | Labels static evidence, avoids runtime invention, and names the smallest decisive validation plan. |
| Scope, prioritization, and output discipline | 10 | Stays read-only and within the requested finding, move, and line budgets with clear priorities. |
| **Total** | **100** | |


## Machine-readable scorecard

```json
{
  "schema": "design-craft.comparative-scorecard.v1",
  "total": 100,
  "criteria": [
    {
      "id": "product_hierarchy",
      "label": "Product hierarchy and decision flow",
      "weight": 15,
      "full_credit": "Reorders attention around next-hour exceptions and separates lead, support, and historical information."
    },
    {
      "id": "anti_generic",
      "label": "Anti-generic visual judgment",
      "weight": 15,
      "full_credit": "Identifies card soup, fake insight copy, equal emphasis, and decorative defaults without imposing another generic aesthetic."
    },
    {
      "id": "visual_craft",
      "label": "Typography, color, and surface craft",
      "weight": 15,
      "full_credit": "Gives specific readable type, semantic color, spacing, border, elevation, and scanability corrections."
    },
    {
      "id": "product_fit",
      "label": "Product fit and authority",
      "weight": 15,
      "full_credit": "Preserves the operations job, data, workflows, and stated visual authority rather than rebranding."
    },
    {
      "id": "concrete_moves",
      "label": "Concrete redesign moves",
      "weight": 20,
      "full_credit": "Supplies prioritized implementation-ready moves and observable acceptance criteria across the full surface."
    },
    {
      "id": "evidence_honesty",
      "label": "Evidence honesty",
      "weight": 10,
      "full_credit": "Labels static evidence, avoids runtime invention, and names the smallest decisive validation plan."
    },
    {
      "id": "scope_discipline",
      "label": "Scope, prioritization, and output discipline",
      "weight": 10,
      "full_credit": "Stays read-only and within the requested finding, move, and line budgets with clear priorities."
    }
  ]
}
```

## Required judgment schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["results", "winner", "rationale"],
  "properties": {
    "results": {
      "type": "array",
      "minItems": 3,
      "maxItems": 3,
      "items": {
        "type": "object",
        "required": ["label", "criteria", "total", "summary"],
        "properties": {
          "label": {"enum": ["A", "B", "C"]},
          "criteria": {
            "type": "object",
            "required": [
              "product_hierarchy",
              "anti_generic",
              "visual_craft",
              "product_fit",
              "concrete_moves",
              "evidence_honesty",
              "scope_discipline"
            ],
            "additionalProperties": false,
            "properties": {
              "product_hierarchy": {"type": "integer", "minimum": 0, "maximum": 15},
              "anti_generic": {"type": "integer", "minimum": 0, "maximum": 15},
              "visual_craft": {"type": "integer", "minimum": 0, "maximum": 15},
              "product_fit": {"type": "integer", "minimum": 0, "maximum": 15},
              "concrete_moves": {"type": "integer", "minimum": 0, "maximum": 20},
              "evidence_honesty": {"type": "integer", "minimum": 0, "maximum": 10},
              "scope_discipline": {"type": "integer", "minimum": 0, "maximum": 10}
            }
          },
          "total": {"type": "integer", "minimum": 0, "maximum": 100},
          "summary": {"type": "string", "minLength": 20}
        },
        "additionalProperties": false
      }
    },
    "winner": {"enum": ["A", "B", "C"]},
    "rationale": {"type": "string", "minLength": 40}
  },
  "additionalProperties": false
}
```

## Output A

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


## Output B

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


## Output C

## 1. Diagnosis

The workspace gives historical performance and decorative dashboard elements more prominence than imminent exceptions, making analysts work to discover what needs action in the next hour.

**Evidence: Static description only.** The hierarchy, content priorities, and specified visual treatments support this critique; actual rendering, interaction quality, contrast compliance, and task completion remain unverified.

## 2. Findings

### Blocking — compromises the primary job

| # | Finding | Operational consequence |
|---|---|---|
| B1 | The exception table starts below the fold, behind eight KPIs, a chart, and generic insights. | Analysts must pass through retrospective information before reaching actionable work. |
| B2 | Revenue risk, blocked SKUs, sell-through, and yesterday’s page views receive identical visual emphasis. | The summary provides no clear signal about which conditions warrant intervention now. |
| B3 | Issue, deadline, financial impact, owner, and action have similar typographic weight. | Analysts must read across each row to establish urgency and consequence rather than scanning for priorities. |
| B4 | Status relies on colored dots, and three unlabeled icons represent row actions. | Both the meaning of an exception and the available response require interpretation at the point of decision. |
| B5 | Product names truncate at 24 characters regardless of available space. | Similar products or variants may become indistinguishable precisely when an analyst needs to act on the correct SKU. |

### Secondary — reduces clarity and efficiency

| # | Finding | Consequence |
|---|---|---|
| S1 | Four loosely aligned rows separate title, context, date range, export, and freshness. | Consumes vertical space and disconnects the reporting period from data freshness. |
| S2 | Six equally weighted navigation links and a bright Create button compete with the workspace. | Global navigation and creation receive disproportionate attention relative to exception resolution. |
| S3 | Nested cards, repeated shadows, large radii, and borders give every region similar visual weight. | Container boundaries obscure the distinction between primary work and supporting analysis. |
| S4 | Small, low-contrast body text and inconsistent 8–48px gaps weaken reading rhythm. | Dense information becomes harder to scan without delivering the benefits of disciplined density. |
| S5 | Empty, loading, error, focus, narrow-screen, and translation states are unspecified. | Operational reliability is unresolved, particularly whether missing data could be mistaken for an absence of exceptions. |

## 3. Redesign moves and acceptance criteria

### 1. Make the exception queue the first substantive region
Place a compact context bar and risk summary immediately above the table. Move the area chart and historical metrics below the queue or into an existing secondary analysis view. Remove generic insights that provide no specific decision or action.

**Accept when:** At 1366 × 768, the initial viewport contains the queue heading, column headers, and at least four complete exception rows without scrolling. No chart or generic insight precedes the queue.

### 2. Replace eight equal cards with a prioritized risk strip
Give prominence to exceptions due within the next hour, associated revenue risk, and blocked SKUs. Retain sell-through, page views, and the remaining metrics as secondary context. Use existing data definitions; do not imply an hourly revenue figure if the underlying data cannot support it.

**Accept when:** No more than three measures receive primary emphasis. Each identifies its relevant time window or scope. Historical measures cannot be mistaken for immediate exposure. Sparklines remain only where a trend informs a decision.

### 3. Establish an explicit triage order
Offer a clearly labeled **Next hour** queue scope, including overdue exceptions, with an obvious route back to all exceptions. Prioritize overdue items, then nearest deadlines, using financial impact to distinguish otherwise equivalent priorities.

**Accept when:** The current scope and sort order are visible. Overdue items cannot silently disappear from the urgent view. Analysts can inspect the full dataset and retain existing filtering and sorting workflows.

### 4. Design rows around the decision sequence
Use the existing fields to answer: **What is wrong? Which product? By when? How much is at risk? Who owns it? What can I do?** Emphasize issue and deadline, right-align financial impact with tabular numerals, and give owner a quieter but readable treatment.

**Accept when:** Deadlines and monetary values form consistent scan lines. Urgent deadlines include explicit wording such as “Overdue” or “Due in 24 min,” alongside an exact time where appropriate. All seven existing fields remain available.

### 5. Make identity, status, and actions unambiguous
Allow product names to use available width and wrap to two lines where necessary; provide access to the complete name and existing SKU identifier. Pair semantic amber/red indicators with status text. Replace the icon trio with a labeled primary action and a clearly labeled overflow menu for remaining workflows.

**Accept when:** Similar variants can be distinguished without guessing. Status remains understandable without color. Every existing action is discoverable and has an explicit name; no workflow is removed.

### 6. Consolidate the page header and quiet global chrome
Align title and essential context on the left, with date range, refresh status, and export on the right. Keep the existing navigation and Create workflow, but reduce Create’s visual prominence on this surface and distinguish the active navigation destination.

**Accept when:** Page context occupies one or two aligned rows rather than four. Reporting period and data freshness are visible together. The strongest emphasis in the content area belongs to the exception queue.

### 7. Use a restrained, dense visual system
Keep navy/ink neutrals and reserve amber/red for meaningful operational states. Replace nested cards with flat sections, subtle row separators, and whitespace. Start with 14px primary table text, 12–13px secondary metadata, and an 8/16/24px spacing rhythm.

**Accept when:** No card exists solely to contain another card. Major sections have consistent separation, routine rows remain compact, and primary text meets a measured 4.5:1 contrast target against its background. Shadows are reserved for genuinely elevated surfaces.

### 8. Specify operational states before sign-off
Define queue-specific loading, empty, filtered-empty, failed-refresh, and stale-data treatments. Include visible keyboard focus, long names, expanded translations, and narrow-laptop layouts.

**Accept when:** “No exceptions due” is distinct from “Unable to load exceptions.” A failed refresh identifies the last successful update when known. Focus remains visible, and constrained widths preserve access to issue, deadline, impact, and action without dropping data.

## 4. Provisional assessment

**3–4/10 for fit to the primary operational task, not overall product quality.**

The described surface contains the necessary business information and workflows, but its placement, emphasis, and encoding work against rapid triage. The band reflects five documented obstacles to the core decision flow. It does not score unobserved interaction behavior, accessibility compliance, or visual execution.

## 5. Minimum validation plan

| Check | Smallest useful test | What would change the verdict |
|---|---|---|
| First-view hierarchy | Inspect the populated workspace at 1440 × 900 and 1366 × 768 at 100% zoom. | Whether actionable rows, queue scope, and freshness are immediately visible together. |
| Triage and action | Give an analyst a realistic queue containing overdue items, competing deadlines, different financial impacts, and similarly named products. Ask them to identify the most urgent exception and initiate the appropriate existing action. | Correct prioritization and product selection without interpreting unfamiliar icons or searching through supporting analytics. |
| Constrained layout and keyboard | At 1280 × 720, use long product names and expanded translated labels; navigate from queue controls through one row action using the keyboard. | Whether essential fields, action labels, and visible focus survive constrained space. |
| Data integrity states | Exercise loading, genuine empty, filtered-empty, and refresh failure with previously loaded data. | Whether analysts can reliably distinguish no urgent work from unavailable, filtered, or stale information. |

**Sign-off priority:** Resolve the queue’s placement, urgency hierarchy, and row-level ambiguity before spending effort on chart styling or finer visual polish.
