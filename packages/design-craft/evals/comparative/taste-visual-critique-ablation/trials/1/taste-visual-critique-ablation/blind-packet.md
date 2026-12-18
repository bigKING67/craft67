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

# Operations workspace — visual critique

**Diagnosis:** The workspace prioritizes reporting over intervention, making analysts work through an undifferentiated dashboard before they can identify, assess, and act on time-sensitive exceptions.

**Evidence:** Static product-surface description only. Hierarchy and information-design findings are supported by the description; rendered appearance, interaction behavior, and accessibility compliance remain unverified.

## 1. Blocking findings

| # | Finding | Operational consequence |
|---|---|---|
| B1 | **The primary workflow starts below the fold.** Eight KPIs, a chart, and generic insights precede the exception table. | Analysts must navigate past historical context before reaching actionable work. |
| B2 | **Urgency has no clear visual hierarchy.** Revenue risk competes equally with yesterday’s page views; deadlines compete equally with every other table field. | The interface does not communicate what deserves attention in the next hour. |
| B3 | **Status and actions require interpretation.** Colored dots carry status without text, and three unlabeled icons represent available actions. | Analysts must remember visual codes before deciding whether and how to intervene. |
| B4 | **Product identification is compromised.** Fixed 24-character truncation can conceal distinguishing product or variant information. | Similar products may become indistinguishable precisely where accurate intervention matters. |
| B5 | **Reading and comparison are unnecessarily difficult.** Small, low-contrast body text combines with nearly uniform table emphasis. | Repeated scanning of deadlines, ownership, and financial impact becomes more demanding. |

## 2. Secondary findings

| # | Finding | Why it matters |
|---|---|---|
| S1 | Four loosely aligned rows of page-level information | Consumes valuable vertical space and separates data freshness from reporting scope. |
| S2 | Bright global Create button and six equally weighted navigation links | Global controls compete with the workspace’s immediate operational purpose. |
| S3 | Nested chart cards and generic insights | Add visual and spatial overhead without identifying an exception or recommending a specific decision. |
| S4 | Universal borders, shadows, 16px radii, and irregular spacing | Give unrelated regions similar prominence and weaken the perception of a coherent workspace. |
| S5 | Unspecified loading, empty, error, focus, narrow-laptop, and translation states | Leaves material design risks unresolved, particularly whether unavailable data could be mistaken for a clear queue. This is an evidence gap, not a confirmed implementation defect. |

## 3. Recommended redesign

**Target reading order:** What needs action → How soon → What is at risk → Who owns it → What can I do?

Retain the navy/ink system, semantic amber and red, existing data, and established workflows. Change the allocation of attention rather than the brand.

| Priority | Redesign move | Acceptance criteria |
|---|---|---|
| P0 · B1, B2 | **Make the exception queue the main surface.** Place it immediately after a compact page toolbar and operational summary. Move historical charts and supporting metrics below it. | At a proposed 1366 × 768 desktop viewport, the table heading, controls, column headers, and at least five complete populated rows are visible without scrolling. |
| P0 · B2 | **Establish an explicit urgency model.** Provide an obvious next-hour view, distinguish overdue from upcoming work, and retain access to the full queue. Use existing deadlines and business rules rather than inventing a priority score. | Analysts can isolate overdue and next-hour exceptions, see the active scope and count, and return to all exceptions. Missing deadlines remain identifiable rather than silently disappearing. |
| P0 · B2, B5 | **Recompose rows around the decision.** Give product and issue a clear identity block; emphasize deadline, right-align financial impact with tabular numerals, and keep owner legible but quieter. | Every existing field remains available. Deadlines show an unambiguous time and relative urgency; financial values share a consistent alignment and currency convention. |
| P0 · B3 | **Replace implicit codes with explicit meaning.** Pair status color with short text. Surface the most relevant existing action as a labeled control and group secondary actions in a named menu. | Status remains understandable without color. Each action has an identifiable purpose before activation, and all three existing actions remain reachable by keyboard. |
| P0 · B4 | **Protect product identity.** Replace character-count truncation with width-aware wrapping and expose the full name on demand. Retain existing SKU or variant identifiers where available. | Products sharing the first 24 characters can be distinguished without opening an unrelated workflow. Full names are available without relying exclusively on pointer hover. |
| P1 · B1, B2, S1–S3 | **Compress the reporting layer.** Align title, date scope, refresh timestamp, and export in one compact toolbar. Prioritize revenue risk and blocked SKUs in a restrained summary; relocate the remaining KPIs and chart. Reduce Create’s visual prominence without removing it. | No more than two compact page-level bands precede the queue beneath global navigation. All eight metrics remain accessible. Generic insights are removed unless they identify a concrete condition and relevant next step. |
| P1 · B5, S4 | **Introduce a disciplined density system.** Use 14px primary table text, 13px secondary text, restrained ink weights, 8/16/24px spacing, and simple row dividers. Remove nested containers and routine shadows. | Normal text meets a 4.5:1 contrast target. Related controls align to shared edges; row separation does not depend on individual cards. Amber/red communicate defined operational states, not decoration. |
| P1 · S5 | **Specify resilient workspace states.** Preserve the queue structure during loading, distinguish no urgent work from no matching results, and provide recovery from failed refreshes. Define focus and narrow-width behavior. | Empty, filtered-empty, loading, stale-data, and error states are distinguishable. Failed refreshes never imply zero exceptions. Focus remains visible, and longer labels do not obscure deadlines or actions. |

## 4. Provisional score

**4–5/10 — static task-fit and information hierarchy only.**

The screen contains the necessary operational data and workflows, so the underlying product structure is recoverable. However, the placement of the queue, equal emphasis on unequal information, and ambiguous row controls materially conflict with its primary job.

This is not a score for rendered polish, accessibility compliance, responsiveness, or implementation quality. Those dimensions cannot be reliably assessed from the description.

## 5. Minimum validation plan

| Check | Smallest useful test | What would change the verdict |
|---|---|---|
| Desktop hierarchy | Inspect the populated workspace at 1440 × 900 and 1366 × 768 in a supported desktop browser. | The urgent queue and several actionable rows are immediately visible, with no reporting region competing for first attention. |
| Decision flow | Use representative existing records containing overdue, next-hour, later, and missing deadlines, including similar product names. Ask an analyst to identify the next exception, its impact, owner, and available action. | Accurate identification without deciphering icons, opening unrelated details, or manually comparing every row would resolve the central task-fit concern. |
| Narrow layout and translation | Check 1280 × 720 with long product names and approximately 30% expanded interface labels. | Product identity, urgency, and actions remain usable without overlap or loss of information. |
| Keyboard and readability | Navigate the queue, filters, and actions by keyboard; measure text and focus contrast and check status comprehension without color. | Visible focus, understandable controls, and measurable contrast would resolve the principal readability and interaction risks. |
| Data states | Exercise loading, zero urgent exceptions, filtered-empty results, and refresh failure with previously loaded data. | Analysts can reliably distinguish a clear queue from unavailable, stale, or excluded data and recover appropriately. |

**Verdict: Prioritize a hierarchy correction before visual polish.** The highest-value improvement is to make the next hour of work visible and understandable on arrival—not to make the eight KPI cards more attractive.


## Output B

## 1. Diagnosis

**Evidence: Static product description only.** The workspace gives historical metrics, generic commentary, and global controls more visual priority than time-sensitive exceptions, forcing analysts to search for the work they came to do.

## 2. Findings

### Blocking — compromises the primary decision flow

| Finding | Evidence and consequence |
|---|---|
| **B1. The action queue is buried.** | Eight KPI cards, a chart, and three insight cards precede the exception table. Analysts cannot immediately identify what needs attention in the next hour. |
| **B2. Urgency has no visual hierarchy.** | Deadline, issue, financial impact, and owner receive similar emphasis. The table provides no clear scanning path from urgency to consequence to responsibility. |
| **B3. Status and actions require interpretation.** | Colored dots lack text, and three unlabeled icons represent row actions. Analysts must remember meanings before making potentially consequential decisions. |
| **B4. Product identification is compromised.** | Truncating names at 24 characters can hide distinguishing product variants, making similar SKUs difficult to differentiate before acting. |
| **B5. The summary obscures operational priorities.** | Revenue risk and blocked SKUs compete equally with yesterday’s page views. Identical sparklines imply that every trend deserves immediate investigation. |

### Secondary — reduces clarity, density, or confidence

| Finding | Evidence and consequence |
|---|---|
| **S1. Page context is fragmented.** | Four loosely aligned rows separate the title, reporting period, export, and freshness information. The analyst must reconstruct the scope of the data. |
| **S2. Containers overwhelm the content.** | Repeated borders, shadows, large radii, and nested cards create visual boundaries without communicating meaningful groups. |
| **S3. Typography makes sustained scanning harder.** | Small, low-contrast body copy weakens differentiation between operational data and supporting information. Actual contrast remains unverified. |
| **S4. Global controls compete with local work.** | Six equally weighted links and a bright Create button draw attention away from exception resolution. |
| **S5. Operational resilience is unspecified.** | Loading, failure, empty, focus, narrow-width, and translated states are undescribed. This is an evidence gap, not proof that these states fail. |

## 3. Redesign moves and acceptance criteria

**Design direction:** Make the exception queue the main surface, with metrics providing context rather than competing for attention. Retain the navy/ink system, semantic amber/red, existing data, and current workflows.

| # | Redesign move | Acceptance criteria |
|---|---|---|
| **1** | **Compress the page heading.** Align the title and date range with refresh status and export; place the subtitle directly beneath the title if it adds necessary context. | Page context occupies at most two aligned rows at standard desktop width. Reporting period and last refresh are visible together without opening a menu. |
| **2** | **Replace the equal-weight KPI grid with a compact operational summary.** Prioritize revenue risk and blocked SKUs. Include a due-within-an-hour count if existing data supports it. Move historical metrics into a secondary summary. | No more than three metrics receive primary emphasis. All eight original metrics remain accessible. Sparklines appear only where the trend informs an operational decision. |
| **3** | **Bring the exception table above the chart.** Move trend analysis below the queue, flatten the chart container, and remove generic insight copy. | At 1366 × 768, the initial viewport shows the table heading, column labels, and at least five complete data rows without scrolling. Existing chart data remains available. |
| **4** | **Establish a time-first queue.** Provide an explicit “Due within 1 hour” view alongside access to all exceptions. Surface overdue items first, then approaching deadlines, using financial impact to break equivalent urgency. | Analysts can isolate imminent work in one interaction, identify the active scope, and return to all exceptions. Overdue items cannot disappear because the one-hour window starts at the current time. |
| **5** | **Rebuild the row hierarchy around decisions.** Lead with product and issue; emphasize deadline and financial impact; keep owner quieter but readable. Right-align monetary values and use tabular numerals. | Each row communicates *what is wrong, when it matters, what is at risk, and who owns it*. Deadlines include an absolute time and a relative cue such as “In 35 min.” Long names wrap or offer an immediately discoverable full-name disclosure; existing SKU identifiers remain visible where available. |
| **6** | **Make status and actions explicit.** Pair status color with concise text. Show the most common existing action as a labeled control and group less frequent actions in a clearly labeled menu. | Status remains understandable without color. Every existing action is retained and identifiable before activation. Amber and red are reserved for meaningful warning and critical conditions, not decoration. |
| **7** | **Simplify the visual system.** Use ink for primary data, muted navy-gray for secondary metadata, 14px table text, and 12–13px supporting labels. Adopt a 4/8px spacing scale, restrained corners, and row dividers instead of repeated shadows. Quiet the global Create button without removing it. | One visual boundary per meaningful region; no nested chart cards. Standard rows target 40–44px with expansion for necessary content. Normal text meets a measured 4.5:1 contrast target. The queue, not Create, is the dominant visual destination. |
| **8** | **Specify operational states and width behavior.** Preserve queue context while loading; distinguish no urgent work from no matching results; expose stale data and retry on failure. Prioritize decision-critical columns on narrower laptops. | Loading does not masquerade as zero exceptions. Errors show freshness and recovery options. Keyboard focus is visible, translated controls do not overlap, and narrow layouts retain access to product, issue, deadline, status, impact, and actions. |

## 4. Provisional score

**4–5/10 for task-oriented visual hierarchy**, based on the static description alone.

The workspace contains the necessary operational data and workflows, but its composition prioritizes reporting over intervention. The below-fold queue, undifferentiated urgency, and ambiguous controls justify a below-midpoint assessment.

This is not a score for measured usability, accessibility, implementation quality, or visual polish; those require direct inspection.

## 5. Minimum validation plan

| Check | Smallest useful test | What would change the verdict |
|---|---|---|
| **Desktop hierarchy** | Inspect at 1440 × 900 and 1366 × 768 at 100% zoom with representative exceptions. | The urgent queue is immediately visible, with enough complete rows to compare priorities without scrolling. |
| **Decision flow** | Include an overdue item, an imminent high-impact item, a later high-impact item, and two similarly named variants. Ask an analyst to identify the first item to address, its owner, and the appropriate action. | The analyst can correctly prioritize and distinguish products without decoding icons, guessing at status, or consulting unrelated charts. |
| **Narrow width and translation** | Inspect at 1280 × 720 with long product names, large monetary values, and approximately 30% label expansion. | Decision-critical information remains legible and reachable without collisions or ambiguous truncation. |
| **Keyboard and contrast** | Traverse the urgent filter, row actions, and overflow menu by keyboard; measure text and focus contrast. | Focus is visible, actions are understandable and operable, and primary data meets the stated contrast target. |
| **Operational states** | Inspect loading, no urgent exceptions, no filter matches, and failed refresh with previously loaded data. | Analysts can distinguish a healthy queue from unavailable or stale information and know how to recover. |

**Release priority:** Resolve B1–B5 before spending effort on chart styling or decorative refinement. The decisive test is whether an analyst can open the workspace and confidently determine what to act on next.


## Output C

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
