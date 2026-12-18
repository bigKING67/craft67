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


## Output B

## 1. Diagnosis

The workspace gives historical performance, generic commentary, and global creation more visual priority than the time-sensitive exceptions analysts need to identify, assess, and resolve.

**Evidence: Static description only.** The hierarchy and information-design problems are supported by the description; actual rendering, interaction quality, and accessibility remain unverified.

## 2. Findings

### Blocking — directly impede the primary job

| # | Finding | Operational consequence |
|---|---|---|
| B1 | **The exception table starts below the fold.** Four introductory rows, eight KPIs, a chart, and generic insights precede it. | Analysts must navigate past secondary information before beginning triage. |
| B2 | **The KPI hierarchy does not reflect urgency.** Revenue risk and blocked SKUs compete equally with yesterday’s page views. | The summary cannot quickly communicate where intervention is needed. |
| B3 | **The table lacks a decision hierarchy.** Issue, deadline, impact, owner, and supporting information have similar weight. | Analysts must read across each row to establish urgency and consequence. |
| B4 | **Status and actions require interpretation.** Colored dots lack text, and three unlabeled icons represent available actions. | Analysts cannot reliably identify a state or predict an action from its visible presentation. |
| B5 | **Product identification is compromised.** Names truncate at a fixed 24 characters. | Products with shared prefixes may become indistinguishable precisely when an analyst needs to act on the correct item. |

### Secondary — reduce clarity, density, and confidence

| # | Finding | Operational consequence |
|---|---|---|
| S1 | The bright Create button and six equally prominent navigation links compete with local work. | Global controls attract attention without establishing the current operational priority. |
| S2 | Title, date range, export, and refresh status lack a shared alignment. | The relationship between the data, its reporting period, and its freshness is harder to establish. |
| S3 | Nested chart cards and generic insights consume substantial space without specifying an exception, cause, or action. | The interface spends attention without improving the next decision. |
| S4 | Small, low-contrast body copy and inconsistent spacing weaken scanning. | Dense information becomes harder to distinguish rather than more efficient to read. |
| S5 | Universal borders, large radii, and shadows flatten the distinction between regions. | Containers carry more visual emphasis than the information inside them. |

**Unverified, not counted as observed defects:** Empty, loading, error, keyboard-focus, narrow-laptop, and long-translation behavior are unspecified.

## 3. Redesign moves and acceptance criteria

Preserve the existing navy/ink palette, semantic amber/red, real table data, and available workflows. Change the hierarchy before changing the visual identity.

| # | Redesign move | Acceptance criteria |
|---|---|---|
| 1 | **Make the exception queue the primary surface.** Place it immediately after the compact page header and priority summary. Move historical analysis below it. | At 1366 × 768, the table heading, column headers, and at least five complete exception rows are visible without vertical scrolling at default zoom. |
| 2 | **Consolidate the page header.** Align title and scope on the left; date range, refresh status, and export on the right. Reduce Create to a quieter global control while retaining access. | Page context occupies no more than two aligned rows. The selected period and last refresh are visible together. Create is not the strongest visual element on the page. |
| 3 | **Replace the eight equal cards with a ranked summary.** Lead with revenue at risk and blocked SKUs; surface the next-hour workload where existing data supports it. Retain secondary metrics in a compact performance section. | No more than three measures receive primary emphasis. Each has a clear scope and period. Existing metrics remain available; sparklines appear only where the trend informs a decision. |
| 4 | **Design the table around triage.** Lead with product and issue, then deadline, financial impact, status, owner, and action. Offer a next-hour view that includes overdue work, using existing deadline data. | Analysts can isolate overdue and upcoming exceptions without inspecting every row. Deadline and impact are visually distinct; currency is right-aligned with tabular numerals. Existing sorting and filtering workflows remain available. |
| 5 | **Make status and actions explicit.** Pair existing status colors with short text labels. Expose the most frequent applicable action as a labeled control and place remaining actions in a labeled menu. | Every status is understandable without color. Every existing action remains reachable and identifiable before activation. Reserve amber/red for their established semantic meanings. |
| 6 | **Protect product identity.** Replace fixed character truncation with width-aware wrapping and retain existing distinguishing identifiers where available. | Products sharing their first 24 characters can be distinguished without opening a separate detail page. Full names are available by keyboard as well as pointer. |
| 7 | **Flatten the analysis area.** Remove the chart’s redundant container and generic insight cards. Retain the chart as secondary context; keep commentary only when supported by actual data. | The chart has one enclosing surface at most. Each retained insight identifies a specific condition and its operational relevance. No generic monitoring advice remains. |
| 8 | **Establish a dense, restrained visual system.** Use 14px body text as a starting point, 12–13px for secondary metadata, 40–48px standard rows, and a 4px spacing base. Favor ink text, subtle dividers, and flat surfaces. | Standard gaps follow an 8/16/24px rhythm. Ordinary regions have no decorative shadow or nested borders. Normal text meets a 4.5:1 contrast target; emphasis remains clear without relying on color. |

**Intended reading order:** What needs action in the next hour → which product and issue → by when → what is at risk → who owns it → what can I do.

## 4. Static score

**4–5/10 for task-oriented visual hierarchy.**

The surface contains the necessary operational data and recognizable workflows, but its described ordering, equal-weight metrics, and ambiguous table controls work against the primary job. The band reflects those structural weaknesses, not a measured usability, accessibility, or implementation score.

## 5. Minimum validation plan

These are proposed checks, not completed tests.

| Check | Minimum exercise | What would change the verdict |
|---|---|---|
| Desktop hierarchy | Inspect at 1440 × 900 and 1366 × 768 at default zoom. | The queue and meaningful rows are immediately visible, with urgency more prominent than historical performance. |
| Narrow laptop and translation | Inspect at 1280 × 720 with long product names and expanded translated labels. | Product identity, deadlines, and actions remain usable without clipping, overlap, or disappearing controls. |
| Operational task | Ask a merchandising analyst to find the highest-impact unresolved exception due within an hour, identify its owner, and locate the appropriate action. | Correct identification without guessing icon meanings, interpreting color alone, or opening unrelated sections would materially improve the assessment. |
| Keyboard and contrast | Traverse filters, table actions, menus, and full-name disclosure; check focus visibility and text contrast. | All critical operations are reachable, visibly focused, and understandable independently of color. |
| Data states | Exercise loading, no exceptions, no filter matches, and refresh failure with previously loaded data. | The workspace distinguishes genuinely clear queues from unavailable or stale data, retains useful context, and provides an appropriate recovery action. |

**Release priority:** Resolve B1–B5 before polishing the chart or decorative styling. The decisive improvement is whether an analyst can confidently identify and act on the right exception within the available hour.


## Output C

## 1. Diagnosis

The workspace gives a merchandising analyst eight equally prominent reasons to look at yesterday’s performance before showing the exceptions that need action in the next hour.

**Evidence: L0 — static description only.** Single-context heuristic critique. The hierarchy and content problems are explicit; rendered legibility, interaction quality, and state behavior remain unverified.

**Verdict: Blocking redesign needed for the primary task.** Retain the existing visual identity, data, and workflows; change what gets attention first.

## 2. Findings

### Blocking

| # | Finding | Operational consequence |
|---|---|---|
| B1 | **The exception queue starts below the fold.** Eight KPIs, an area chart, and generic insights precede it. | Analysts must pass through reporting content before beginning their actual work. |
| B2 | **Urgency has no clear visual hierarchy.** Revenue risk, blocked SKUs, sell-through, and page views receive identical treatment. | The screen does not distinguish immediate intervention from retrospective monitoring. |
| B3 | **The table obscures the decision sequence.** Issue, deadline, owner, impact, and action have similar emphasis; product names truncate at an arbitrary length. | Analysts must repeatedly read across rows to establish what is wrong, which product is affected, and what to handle first. |
| B4 | **Status and action require interpretation.** Colored dots lack text, and three unlabeled icons represent available actions. | Analysts must remember conventions or guess before acting. Color alone carries consequential information. |
| B5 | **The reading system works against sustained scanning.** Small, low-contrast body text is used throughout a dense operational surface. | Comparing deadlines, amounts, and ownership requires unnecessary effort, increasing the risk of overlooking exceptions. |

### Secondary

| # | Finding | Consequence |
|---|---|---|
| S1 | Four loosely aligned rows separate title, scope, export, and refresh status. | Data scope and freshness are harder to establish together. |
| S2 | Bright blue Create competes with the workspace’s primary task. | Global creation receives stronger emphasis than addressing existing problems. |
| S3 | Nested chart and insight cards provide little actionable information. | “Monitor performance closely” consumes space without identifying a cause, affected item, or next step. |
| S4 | Universal borders, shadows, 16px radii, and inconsistent gaps flatten hierarchy. | Decorative containment competes with meaningful grouping and reduces useful density. |
| S5 | Empty, loading, failure, focus, narrow-width, and localization treatments are unspecified. | Operational resilience is an open risk, especially when an empty queue could be mistaken for a failed refresh. |

## 3. Redesign moves and acceptance criteria

The intended reading order is **scope and freshness → immediate exposure → prioritized exceptions → action → supporting trends**.

| # | Redesign move | Acceptance criteria |
|---|---|---|
| 1 | **Make the exception table the main surface.** Place it immediately below a compact summary; move the chart and historical metrics beneath the queue. | At 1366 × 768, the proposed layout accommodates the table header and at least five complete populated rows without vertical scrolling. All existing reporting content remains reachable. |
| 2 | **Replace the eight-card grid with a priority summary.** Lead with exceptions due within an hour, blocked SKUs, and revenue risk. Derive time-based counts from existing deadlines and applicable statuses. | Immediate exposure is visually dominant. Counts reconcile with corresponding table records under the same scope. Historical metrics no longer receive equivalent size or sparklines. |
| 3 | **Consolidate workspace controls.** Align title and scope together, with refresh timestamp and Export on the same control band where space permits. Keep Create available but visually secondary. | An analyst can establish the active date range and data freshness without scanning four rows. Existing navigation, search, creation, and export workflows remain available. |
| 4 | **Organize rows around triage.** Emphasize product and issue, make the deadline conspicuous, right-align financial impact using tabular figures, and keep owner and action easy to locate. Offer an explicit next-hour view, accounting separately for overdue items. | The default triage view surfaces actionable overdue items and upcoming deadlines before later work. Sorting is visible and reversible. All original records and columns remain accessible. |
| 5 | **Make status and action self-explanatory.** Pair existing status colors with short text labels. Expose the most relevant existing row action as a verb; place remaining actions in a labeled menu. | Every status is distinguishable without color. Each action has an unambiguous name and is keyboard reachable. No existing operation disappears or changes meaning. |
| 6 | **Restore readable density.** Use approximately 14px ink-colored table text, 12–13px supporting labels, and 40–44px standard rows. Allow product names to wrap or expand instead of enforcing a 24-character cutoff. | Normal text reaches a 4.5:1 contrast target. Products sharing a long prefix can be distinguished without relying on hover. Deadlines, amounts, and actions remain legible when names expand. |
| 7 | **Flatten the visual system.** Retain navy/ink neutrals and semantic amber/red. Use row dividers, restrained headings, and an 8/16/24px spacing rhythm instead of nested elevated cards. | The queue reads as one continuous working surface. No chart-within-card-within-card structure remains. Generic insights are removed or replaced with specific, data-supported observations linked to affected records. |
| 8 | **Specify trustworthy operational states.** Distinguish loading, genuinely clear, filtered-empty, failed, and stale results. Define visible focus and narrow-laptop behavior. | A failed request never presents as zero exceptions. Retry preserves scope; stale data identifies its last successful refresh. Long translations and narrow widths preserve access to product identity, deadline, status, and action. |

These are proposed acceptance targets, not observed results.

## 4. Provisional score

**40–50/100 — static product-fit estimate.**

The bounded estimate is justified by three explicit structural failures: the primary task is displaced below the fold, urgency is visually undifferentiated, and consequential statuses and actions lack textual clarity.

The existing semantic palette, useful table schema, and established workflows provide a credible foundation. The score reflects the described prioritization and visual communication—not measured usability, accessibility compliance, responsive quality, or implemented state handling.

## 5. Minimum validation plan

| Check | Smallest useful test | What would change the verdict |
|---|---|---|
| **Desktop triage** | In a desktop browser at 1366 × 768, populate the queue with overdue, next-hour, and later exceptions, including conflicting financial impacts. Ask an analyst to identify the first item requiring intervention and initiate its existing action. | The analyst can correctly identify the item, deadline, owner, and action without first navigating through reporting content or guessing icon meanings. |
| **Narrow laptop and long content** | Repeat at 1280 × 720 with similar long product names, large monetary amounts, and expanded translated labels. | Critical fields remain identifiable and usable without clipping, ambiguous truncation, or losing the action column. |
| **Keyboard and visual clarity** | Complete the same triage path using only the keyboard; inspect focus visibility, status comprehension without color, and actual text contrast. | The entire path remains understandable and operable without pointer discovery or color recognition. |
| **Data-state integrity** | Exercise initial loading, genuine zero exceptions, filtered-empty results, and refresh failure with previously loaded data. | Each state has a distinct meaning, accurate freshness information, and an appropriate recovery path. |

**Release decision:** Reconsider the blocking verdict when the queue is immediately visible, urgency is correctly interpretable, and an analyst can identify and initiate the right action without ambiguity. Cosmetic improvements alone would not change it.
