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

The screen gives navigation, historical metrics, and decorative containers more prominence than urgent exceptions, delaying the merchandising analyst’s primary decision: what needs action in the next hour.

**Evidence label: Static description only.** Findings below assess the stated hierarchy and content; actual rendering, interaction, accessibility, and responsive behavior remain unverified.

## 2. Blocking findings

| Finding | Evidence and operational consequence |
|---|---|
| **The action queue is buried.** | The exception table starts below the fold, behind eight KPIs, a chart, and generic insights. Analysts must pass lower-priority material before identifying actionable work. |
| **Urgency has no clear hierarchy.** | Revenue risk and blocked SKUs receive the same treatment as yesterday’s page views; deadline, impact, and other table fields have similar weight. Neither summary nor queue clearly directs attention to the next-hour workload. |
| **Status and actions require interpretation.** | Small colored dots lack status text, while three unlabeled action icons obscure available operations. This introduces ambiguity where analysts need confident, fast decisions. |
| **Product identification is constrained.** | Truncating names at 24 characters can hide distinguishing variants or suffixes, increasing the risk of acting on the wrong product. Whether another identifier mitigates this is not described. |
| **Dense information is rendered weakly.** | Described low-contrast gray body text at 12–13px makes a reading-intensive queue harder to scan. Exact contrast compliance cannot be determined from the description. |

## 3. Secondary findings

1. **The header competes with triage.** Six equal navigation links and a bright Create button lack a priority relationship to exception work.
2. **Page context is fragmented.** Four weakly aligned rows separate title, date range, export, and freshness information, consuming height and making scope harder to establish.
3. **Containers add hierarchy without meaning.** Nested cards, universal borders, 16px radii, and shadows create visual layers that do not correspond to operational priority.
4. **The insight copy offers no decision support.** “Monitor performance closely” identifies neither an affected item nor a reason or action.
5. **State coverage is unspecified.** Loading, empty, error, focus, narrow-laptop, and translation behavior are unknown—not demonstrated defects, but important release uncertainties.

## 4. Redesign moves and acceptance criteria

| Move | Acceptance criteria |
|---|---|
| **1. Put the exception queue immediately after a compact context-and-summary area.** Move the chart and historical metrics below the queue or into an existing secondary view. | At the agreed desktop target, the initial viewport contains the queue heading, column headings, and actionable rows. No generic insights or large chart intervenes. |
| **2. Turn equal KPI cards into a triage summary.** Prioritize revenue risk and blocked SKUs; add a next-hour exception count only if current data supports it. De-emphasize historical measures and remove sparklines that do not inform action. | Every prominent metric has a defined scope and supports a queue decision. Any queue-linked metric opens the matching existing filter without changing the underlying data. Yesterday’s page views cannot visually outrank urgent risk. |
| **3. Give the queue a visible urgency model.** Use existing deadline and status data to distinguish overdue and due-next-hour work; expose the active sort and retain user sorting/filtering. Emphasize issue, deadline, and impact rather than every cell. | A reviewer can identify overdue versus next-hour items, their owners, and financial impact from the row alone. Sorting uses a documented rule; missing deadlines or impact values are explicit, not silently treated as zero. |
| **4. Make row meaning explicit.** Pair semantic status colors with text; replace ambiguous icons with named existing actions or a labeled “More actions” control. Allow product names to wrap or expand, retaining any existing SKU identifier. | Status and action meaning do not depend on color or icon recognition. Full product identity is available before a consequential action, including by keyboard. Existing permissions and confirmation steps remain intact. |
| **5. Consolidate the page controls.** Align title and scope with date range, refresh status, and export in a compact block. Keep Create available but visually subordinate to triage; clearly mark the current navigation destination. | Scope and data freshness are visible beside the queue context. Export and Create remain reachable without dominating the page or occupying separate full-width rows. |
| **6. Replace card-on-card styling with a restrained information system.** Preserve navy/ink neutrals and amber/red semantics; use one surface per meaningful region, subtle dividers, and a consistent spacing scale. Increase critical row text toward 14px, subject to rendered testing. | No nested container exists solely for decoration. Use a documented spacing rhythm, such as 8/16/24px. Rendered normal text meets 4.5:1 contrast; density comes from layout, not faint text. No gradients, glass, or illustration are introduced. |
| **7. Remove unsupported “insights.”** Retain only statements tied to a specific exception set, measured change, or existing action. | Each retained insight names the issue, scope, and next step and links to relevant records where supported. If the data cannot support that specificity, omit the module rather than invent advice. |
| **8. Specify operational states before release.** Define first load, refresh, filtered-empty, genuinely empty, and failure states, plus focus and constrained-width behavior. | Empty results distinguish “no exceptions” from “no matches.” Refresh failures visibly identify stale data and offer retry. Focus remains visible and stable. Narrow layouts preserve access to product identity, urgency, and actions; long labels do not overlap or disappear. |

## 5. Verdict and score

**Verdict: The described hierarchy needs revision before it can credibly support next-hour triage.**

**Static task-fit score: 2/5** on a scale from 1 (primary task obstructed) to 5 (primary task clearly prioritized). The relevant data and workflows exist, but their placement and visual encoding obstruct prioritization. This is not a measured usability, accessibility, or implementation score.

## 6. Smallest validation plan that could change the verdict

- **Two viewport checks:** inspect the intended desktop size and a narrow laptop size—for example, 1440×900 and 1280×720 at 100% zoom. Verify initial queue visibility, readable density, and access to all essential columns and actions.
- **One realistic triage task with representative analysts:** find the highest-impact exception due within an hour, confirm product and owner, and invoke the correct existing action. Record first correct selection, misidentification, and action hesitation against the current screen.
- **One keyboard pass:** traverse filters, sorting, product disclosure, and row actions; verify visible focus, meaningful control names, and focus preservation after refresh.
- **One compact state fixture set:** exercise loading, no exceptions, no filter matches, refresh failure with stale data, and long product names/translations at the narrow size. Check actual text contrast in the rendered interface.

The verdict would improve if urgent work is immediately discoverable and analysts can identify and act on the correct item without ambiguity; polished spacing alone would not change it.


## Output B

## 1. Diagnosis

This should be a calm, precise exception queue for merchandising analysts, but the described hierarchy prioritizes dashboard summaries and chrome over identifying, assessing, and acting on exceptions due in the next hour.

**Evidence: static description plus supplied product context only.** No visual, browser, DOM, accessibility-tree, responsive, or runtime validation was performed.

## 2. Findings

“Blocking” means blocking design acceptance for the stated job—not a verified inability to use the application.

### Blocking
| ID | Finding and supplied evidence | Consequence / unverified boundary |
|---|---|---|
| B1 | **The work queue is subordinate.** Four heading rows, eight equal KPI cards, and nested chart/insight cards precede the below-fold table. Revenue risk and blocked SKUs compete equally with yesterday’s page views. | The hierarchy makes analysts traverse context before reaching actionable exceptions. Actual first-viewport capacity and discovery time remain untested. |
| B2 | **Rows do not communicate decision priority.** Product, issue, owner, deadline, financial impact, status, and action have similar weight; product names truncate at 24 characters. | Urgency, exposure, and identity are difficult to distinguish from supporting detail. Full-name disclosure and existing sorting behavior are unknown. |
| B3 | **State and action meaning are visually ambiguous.** Status uses only small colored dots; actions use three unlabeled icons. | Analysts must infer both the problem state and the consequence of clicking. Accessible names, tooltips, and keyboard behavior are not described. |
| B4 | **Decision-bearing text is underpowered.** Body text is 12–13px and described as low-contrast gray. | Dense work becomes harder to scan reliably; actual contrast ratios and readability at zoom are unmeasured. |

### Secondary
| ID | Finding and supplied evidence | Consequence / unverified boundary |
|---|---|---|
| S1 | **Supporting analysis lacks an actionable purpose.** An area chart sits inside nested cards; insights say “Monitor performance closely.” | Space is spent without identifying an affected entity, urgency, or next action. The chart’s actual analytical usefulness is unknown. |
| S2 | **The shell competes with the task.** The 64px header contains six equal navigation links, search, three icon buttons, and a bright blue Create button; page controls occupy four weakly aligned rows. | Global affordances compete with local triage. Navigation importance and Create frequency need confirmation before changing placement. |
| S3 | **Surface treatment obscures grouping.** Gaps range from 8px to 48px, and every region has a border, 16px radius, and soft shadow. | Everything appears equally separate and equally important, contrary to a dense operations workspace. Exact geometry remains unobserved. |
| S4 | **Resilience is unspecified, not proven absent.** Empty, loading, error, focus, narrow-laptop, and long-translation states are not described. | These are acceptance gaps requiring evidence, rather than established implementation failures. |

## 3. Redesign moves and acceptance criteria

1. **Make the exception queue the main surface (B1).**  
   Order the page: compact heading/controls → compact actionable summary → exception table → supporting analysis. Make “Due in the next hour” an explicit, reversible view alongside access to all exceptions; include overdue unresolved work and disclose the time basis. Preserve existing data and workflows.  
   **Accept when:** at 1366×768 and 1440×900, the table header and at least three populated rows are visible without scrolling; the time window and active filters are evident.

2. **Give KPIs unequal, task-based weight (B1).**  
   Lead with revenue risk and blocked SKUs; retain sell-through and yesterday’s page views as secondary context. Stop giving all eight metrics identical 28px values and equally prominent blue sparklines. Show scope and period without assuming every metric shares the queue’s time window.  
   **Accept when:** the two action-relevant metrics dominate the compact summary, every existing metric remains reachable, and sparklines remain only where their trend informs a decision.

3. **Rebuild row hierarchy without removing columns (B2).**  
   Make product identity and issue the scan anchors; emphasize deadline and financial impact, keep owner secondary, and right-align tabular financial figures. Replace fixed 24-character truncation with width-aware wrapping and a keyboard-accessible full-name disclosure. Offer explicit deadline/impact sorting while preserving existing sort choices.  
   **Accept when:** similarly prefixed product names can be distinguished, complete names are available without hover alone, and analysts can identify urgency, exposure, and owner without opening each record.

4. **Make status and actions explicit (B3).**  
   Pair each status with text, retaining amber/red only for their established meanings. Replace the most frequent existing row action with its actual verb label; put remaining actions in a labeled menu if space requires. Do not invent a new resolution workflow.  
   **Accept when:** every state remains understandable without color, every action has a visible meaningful label when presented, and keyboard users can invoke the same existing actions with visible focus.

5. **Make supporting analysis earn its space (S1).**  
   Flatten the chart into one section below the queue. Retain it if it answers a concrete operational question; otherwise move it to secondary analysis without deleting its data. Remove generic insight cards or replace them with evidence-backed statements naming the affected segment, count/threshold, urgency or impact, and a link to the relevant rows.  
   **Accept when:** no “Monitor performance closely” filler remains, every retained insight leads to supporting records, and chart title, units, and time range explain its relevance.

6. **Consolidate the shell and page controls (S2).**  
   Keep the 64px header and existing destinations, distinguish the current location, and reduce Create’s visual dominance unless its use justifies prominence. Align title/subtitle on the left and date range/export on the right, with refresh status adjacent to the data controls rather than in its own full row.  
   **Accept when:** page identity and controls occupy no more than two rows at the target desktop sizes; all existing global actions remain discoverable and usable.

7. **Apply a restrained density system (B4, S3).**  
   Preserve navy/ink neutrals and semantic amber/red; introduce no gradients, glass, or decorative illustration. Use a provisional **14px/1.4 minimum for decision-bearing table text**, reserving 12–13px for metadata. Use 8px within control groups, 16px panel padding, and 24px between sections. Replace nested boxes with headings/dividers; reserve shadows for overlays and use existing compact-radius tokens, provisionally 4–8px where none exist.  
   **Accept when:** normal text meets 4.5:1 contrast, related elements share alignment axes, no content region relies on border + shadow + 16px radius simultaneously, and density does not depend on shrinking essential text.

8. **Specify the missing state and width contracts (S4).**  
   Separate “no exceptions need action” from “no filter matches”; provide clear reset/retry actions. Preserve table geometry during loading, label stale data after refresh failure, and retain active filters. At narrow laptop widths, keep identity, urgency, and actions usable; allow contained table scrolling rather than silently removing data. Let translated controls wrap.  
   **Accept when:** loading is not mistaken for zero results, errors offer recovery, refresh does not discard context or focus, and long content neither overlaps controls nor makes actions unreachable.

## 4. Verdict and score

**Verdict: revise before design acceptance for next-hour triage.** The described information order and ambiguous row semantics justify that judgment.

**No numeric score assigned:** the description supports specific hierarchy findings, but not a defensible overall score for rendered quality, interaction behavior, or resilience.

## 5. Smallest validation plan that could change the verdict

Start with the **current implementation**, not a redesigned mockup:

- **One supported desktop browser, two widths:** 1440×900 and 1366×768. Check the actual fold, visible rows, header competition, table overflow, computed text size/contrast, and spacing.
- **One realistic triage task:** ask a merchandising analyst to identify the highest-impact unresolved exception due within an hour, confirm its owner, and start the existing action. Record time, wrong selections, and any need to guess icons or reveal names.
- **One keyboard pass:** reach the time-window control, sort the table, reveal a full product name, and invoke a row action; inspect focus visibility and control names.
- **One compact state fixture set:** loading, true empty, filtered empty, refresh error with stale data, and populated data with long names/expanded translations. Test the latter at the narrower width and 200% zoom.

Reconsider the verdict if the baseline demonstrates that urgent work is immediately discoverable, row meaning is explicit, and existing interactions resolve the described ambiguities; otherwise use the same checks to evaluate the targeted redesign.


## Output C

## 1. Diagnosis

The screen gives retrospective reporting and decorative containers priority over actionable exceptions, making “what needs attention in the next hour?” harder to answer than the product’s purpose warrants.

**Evidence label: description-only critique.** Findings below follow from the supplied static description; actual usability, contrast ratios, implementation semantics, and unspecified states remain unverified.

## 2. Findings

### Blocking for the primary job
1. **The action queue is below the fold.** Eight KPIs, a chart, and generic insights precede the exception table, delaying access to the work analysts came to do.
2. **Urgency has no clear visual priority.** Revenue risk and blocked SKUs compete equally with yesterday’s page views; within rows, deadline, impact, and issue receive little differentiation. Analysts must construct the priority order themselves.
3. **Status and actions require interpretation.** Colored dots provide no explicit status meaning, and three unlabeled action icons conceal the available operations. This is a visible clarity problem; accessible names cannot be inferred.
4. **Product identification is compromised.** Truncating every name at 24 characters can hide distinguishing variants, increasing the risk of acting on the wrong product.
5. **Essential information is difficult to scan.** Small, reportedly low-contrast text weakens readability across the surface, particularly for deadlines, ownership, and financial impact. Exact contrast compliance is unknown.

### Secondary
1. **The four-row page heading wastes operational space.** Weak alignment separates scope, freshness, and controls that should be read together.
2. **The header competes with triage.** Equal navigation emphasis and a bright “Create” button give no clear priority to the current workspace. The 64px height itself is not the problem.
3. **Nested cards create hierarchy without meaning.** Borders, large radii, and shadows around every region obscure which groups actually belong together.
4. **The insights do not support a decision.** “Monitor performance closely” identifies neither an exception nor a next step.
5. **State coverage is unspecified.** Empty, loading, error, focus, narrow-laptop, and translation behavior are evidence gaps, not confirmed implementation failures.

## 3. Redesign moves and acceptance criteria

1. **Make the exception table the first substantial content region.**
   - Order: compact page heading → operational summary → exception controls and table → supporting analysis.
   - **Accept when:** at 1366×768 and 1280×720, the table header and at least three normal-height rows are visible without page scrolling; all existing chart data and workflows remain reachable.

2. **Add an explicit next-hour view without replacing existing views.**
   - Offer a clearly labeled filter for overdue and next-hour deadlines, using existing deadline and status definitions.
   - Show the active sort; propose earliest deadline first, with financial impact as a tie-breaker, subject to analyst confirmation.
   - **Accept when:** qualifying rows match the underlying data, timezone is explicit, missing deadlines are not silently treated as safe, and users can restore their existing view.

3. **Replace eight equal cards with a compact, ranked summary.**
   - Lead with revenue risk and blocked SKUs; retain other metrics in a secondary summary or analysis region. Keep sparklines only where their trend informs triage.
   - **Accept when:** metric values, periods, and definitions remain unchanged; summary scope is explicit; yesterday’s page views no longer command the same prominence as operational risk.

4. **Give table content a deliberate reading order.**
   - Make product and issue easy to identify, deadline and financial impact easy to compare, and owner secondary but readable. Right-align financial values and use tabular numerals.
   - Replace fixed-character truncation with width-aware wrapping and a keyboard-accessible full-name disclosure; retain any existing product identifier.
   - **Accept when:** similarly named products can be distinguished before acting, full names are available without hover, and no underlying values are lost.

5. **Make status and row actions explicit.**
   - Pair existing status colors with their actual text labels. Preserve amber/red meanings rather than introducing new severity rules.
   - Label the most-used existing row action; place remaining actions in a labeled menu where appropriate.
   - **Accept when:** status is understandable without color, each operation has an unambiguous name, and existing permissions, confirmations, and outcomes are preserved.

6. **Consolidate the heading and quiet global chrome.**
   - Align title and concise context on the left; group date range, export, and refresh information on the right, with a second line only when needed.
   - Retain all navigation destinations and search; identify the current destination and reduce “Create” to secondary visual emphasis.
   - **Accept when:** scope and last successful refresh are readable together, controls do not overlap, and no existing destination or action disappears.

7. **Flatten surfaces and establish a dense, readable system.**
   - Preserve navy/ink neutrals and semantic amber/red; use separators and restrained surface changes instead of nested cards and repeated shadows.
   - Start with 14px table/body text, an 8/16/24px spacing rhythm, and compact control radii. Retain the existing typeface unless it proves inadequate.
   - Move the chart below triage; replace generic insights only with data-supported, specific findings linked to relevant rows, otherwise remove the filler.
   - **Accept when:** normal text measures at least 4.5:1 contrast, grouping is consistent, and no gradients, glass, decorative imagery, or invented insight claims are introduced.

8. **Specify operational states before sign-off.**
   - Distinguish “no exceptions” from “no filter matches”; preserve table geometry during initial loading.
   - On refresh failure, retain available data with an explicit stale timestamp and retry; distinguish this from an initial-load failure.
   - **Accept when:** empty results cannot be mistaken for failed loading, action failures retain context, keyboard focus remains visible, and long labels do not hide essential controls.

## 4. Verdict and scoring

**Verdict: substantial hierarchy revision required before visual sign-off for next-hour triage.**

No numeric score is warranted: the description supports a strong critique of information priority, but not a defensible overall usability or accessibility rating.

## 5. Smallest validation plan that could change the verdict

*Proposed checks only; none have been performed.*

- **Two viewport checks in the primary supported browser:** 1366×768 and 1280×720, using representative real rows, including long product names. Check initial table visibility, header fit, and access to every column and action; keep any necessary horizontal scrolling inside the table.
- **One short analyst task test:** ask two merchandising analysts to identify the most urgent next-hour exception, explain its deadline and impact, and begin the correct existing action. Record hesitation, wrong-product selections, and misunderstood status or actions.
- **One keyboard-only pass:** move from filters through a long product name to a row action and back. Check visible, unobscured focus, understandable control names, and focus restoration.
- **One compact state fixture set:** initial loading, no exceptions, no filter matches, initial failure, stale-data refresh failure, and row-action failure. Repeat the narrow-laptop check with the longest supported translations and at 200% zoom.
- **Targeted contrast measurement:** body text, secondary metadata, status labels, and focus indicators.

The verdict could improve if analysts reliably find and start the correct urgent action and these checks pass; hidden urgent rows, mistaken product identity, ambiguous actions, or stale data presented as current would sustain it.
