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

The screen prioritizes uniformly styled summaries and chrome over the analyst’s next-hour exception queue, obscuring urgency, financial exposure, and the next action. **Evidence: supplied static description only; no rendered or behavioral validation.**

## 2. Blocking findings

1. **The primary task starts below the fold.** Eight equal KPIs, a chart, and generic insights precede the exception table, delaying access to the work that matters in the next hour.
2. **Metric hierarchy does not reflect operational urgency.** Revenue risk and blocked SKUs compete equally with yesterday’s page views; identical blue sparklines imply equal relevance.
3. **The table hides decision priority.** Similar weights across issue, deadline, impact, and supporting fields make it difficult to distinguish “act now” from “review later.”
4. **Status and actions require interpretation.** Small colored dots provide no explicit status, while three unlabeled action icons obscure what an analyst can do.
5. **Product identity and reading comfort are compromised.** Fixed 24-character truncation can hide distinguishing product information; small, low-contrast body text weakens sustained scanning. Exact contrast compliance cannot be determined from the description.

## 3. Secondary findings

1. **The page context is fragmented.** Four weakly aligned rows separate title, date range, export, and freshness information.
2. **Global chrome competes with local work.** Six equal navigation links and a bright Create button lack a clear relationship to exception triage.
3. **Containers overwhelm content hierarchy.** Nested cards, ubiquitous borders, rounded corners, and shadows consume space without clarifying meaning.
4. **Spacing lacks a repeatable rhythm.** Gaps ranging from 8px to 48px make grouping and section boundaries harder to interpret.
5. **Important states are unspecified.** Loading, empty, error, focus, constrained-width, and translation behavior remain unknown—not demonstrated failures.

## 4. Concrete redesign moves and acceptance criteria

| # | Redesign move | Acceptance criteria |
|---|---|---|
| 1 | **Make the exception queue the main surface.** Put it immediately after a compact context bar and a short priority summary; move the chart and historical metrics below it or into an existing secondary view. | At the agreed minimum desktop viewport, the table header and at least three actionable rows are visible without scrolling. Every existing metric and workflow remains reachable. |
| 2 | **Replace equal KPI emphasis with a small operational hierarchy.** Lead with revenue risk and blocked SKUs; add a next-hour count only if existing deadline and status data support a trustworthy calculation. Demote historical metrics and remove sparklines that do not inform action. | No more than three metrics dominate the summary. Each states its scope and period; any metric that filters the queue visibly exposes that filter. No unsupported urgency or financial totals are introduced. |
| 3 | **Make table priority explicit and reversible.** Offer a visible “Next hour” view using existing deadline/status rules, with overdue items distinguishable and financial impact available for ranking. Preserve current filters and access to the full queue. | Analysts can identify which items need attention within an hour and why. Active scope and sort are visible; missing deadlines or impact values are shown explicitly rather than silently treated as low priority. |
| 4 | **Establish a row-level reading sequence.** Emphasize product identity and issue, make deadline urgency explicit, right-align financial impact, and keep owner quieter but readable. Replace dots with text statuses and give the primary action a visible verb; retain secondary actions in a labeled menu if appropriate. | Each row answers “what, why now, exposure, owner, next step” without a tooltip. Status remains understandable without color. Existing actions retain their meaning and availability. |
| 5 | **Preserve identifiable product information.** Replace fixed character truncation with width-aware wrapping; allow up to two lines and provide a reliable route to the full name. Show an existing SKU identifier where needed to distinguish similar names. | The longest real names and near-duplicate products remain distinguishable. Full names are available by keyboard as well as pointer; no data is discarded. |
| 6 | **Compress and align page chrome.** Use one title/context row and one aligned control row for date range, filters, refresh status, and export. Keep global navigation intact, but reduce Create’s prominence unless it directly serves triage. | Current scope and last successful refresh are visible beside the queue controls. Context occupies no more than two rows at the target desktop width; all existing header functions remain available. |
| 7 | **Flatten the visual system without rebranding.** Retain navy/ink neutrals and meaningful amber/red statuses. Remove card-inside-card framing and generic insights; use restrained dividers, consistent 8/16/24px spacing roles, and approximately 14px table text. | The queue is the strongest region. No decorative shadows or blue sparklines compete with urgency. Measured text contrast meets applicable AA thresholds; generic advice is removed or replaced by a specific, data-backed exception and action. |
| 8 | **Specify safe operational states.** Distinguish “no exceptions” from “no filter matches,” preserve context during loading, and show stale-data/error messaging with retry. Define visible focus and constrained-width behavior. | Failed refreshes cannot appear current. Loading does not imply an empty queue. Keyboard users can reach every action without clipping or hidden focus; narrow layouts and expanded labels preserve identity, deadline, status, and action access. |

## 5. Score

**Not scored.** Static evidence supports a verdict of **substantial hierarchy and decision-clarity revision required**, but not a defensible numerical usability or accessibility rating.

## 6. Smallest validation plan that could change the verdict

Validate the existing screen first, then repeat the same checks after revision:

- **Two desktop widths:** use 1440×900 and 1280×720 as provisional test sizes, replacing them with actual supported targets if known. Check queue visibility, readable column widths, product differentiation, and action access.
- **One representative triage task:** with a small sample of merchandising analysts, ask them to identify the most consequential exception needing action within an hour, explain why, and initiate the correct existing workflow. Observe time to first correct decision, status misinterpretations, and wrong-action attempts.
- **One keyboard pass:** traverse filters, sorting, row actions, and full-name disclosure. Check visible focus, meaningful control names, and return focus after menus or dialogs.
- **One compact state fixture set:** exercise loading, zero exceptions, zero filter matches, failed refresh with stale data, and long product/translated labels at the narrower width.

The verdict could improve if those checks show fast, accurate triage despite the described hierarchy; confusion about urgency, identity, or action would confirm the blockers.


## Output B

## Diagnosis
This should be a calm, precise exception-triage workspace for merchandising analysts, but its equal-weight summaries and decorative containers prioritize general monitoring over deciding what needs action in the next hour.

**Evidence: static description plus product context only.** No rendered interface or behavior was inspected; “blocking” below means a blocker to the stated design goal, not a demonstrated inability to complete a task.

## Findings

### Blocking
| ID | Finding and supplied evidence | Decision-flow consequence / unknown |
|---|---|---|
| B1 | **Urgent work is buried.** Eight identical KPI cards, a chart, and nested insights precede the below-fold exception table; yesterday’s page views compete equally with revenue risk and blocked SKUs. | Analysts must pass background information before reaching actionable records. Exact fold position at target laptop sizes remains unverified. |
| B2 | **Rows do not communicate priority or safe action.** Issue, deadline, impact, owner, and action have similar weight; status uses color-only dots; three action icons lack labels; product names truncate at 24 characters. | Recognizing urgency, distinguishing similar products, and choosing the correct action require avoidable interpretation. Actual accessible names and detail-reveal behavior are unknown. |
| B3 | **Decision-bearing text is visually weak.** Body text is described as 12–13px and low-contrast gray. | Dense scanning becomes harder where deadlines, ownership, and impact must be compared accurately. Actual contrast ratios are unknown. |
| B4 | **Insights consume attention without directing work.** “Monitor performance closely” offers neither a specific exception nor an actionable next step; the large, nested chart treatment takes substantial space. | The workspace spends its most valuable area on advice that does not shorten triage. Whether the chart supports a useful exception question is unspecified. |
| B5 | **Operational resilience is unspecified.** Empty, loading, error, focus, narrow-laptop, and translation states are not described. | Freshness, recovery, keyboard operation, and constrained-layout usability cannot be signed off. This is an evidence gap, not proof these states are absent. |

### Secondary
| ID | Finding and supplied evidence | Consequence / unknown |
|---|---|---|
| S1 | **The header competes with the job.** Six equal navigation links, search, three icons, and a bright blue Create button occupy the 64px header. | Create appears more prominent than triage despite no stated primacy in this workflow. Actual crowding and navigation state are unknown. |
| S2 | **Page context is fragmented.** Title, subtitle, date range, export, and refresh status occupy four weakly aligned rows. | Scope and freshness are harder to associate with the data, while excessive header depth delays the table. Exact dimensions are unknown. |
| S3 | **Containers substitute for hierarchy.** Gaps vary from 8px to 48px; every region has a border, 16px radius, and shadow. | Summaries, analytical context, and actionable work look equally elevated. Token use and rendered visual weight are unknown. |

## Concrete redesign moves and acceptance criteria

1. **Make exceptions the first working surface — B1.**  
   Order the page: compact context → compact actionable summary → exception table → supporting analysis. Emphasize revenue risk and blocked SKUs; demote historical page views and general sell-through without deleting them. Remove equal decorative sparklines unless each supports a meaningful comparison.  
   **Accept:** At 1366×768, the table heading, controls, and at least three complete rows are visible without scrolling. Analysts can expose overdue and next-hour exceptions using existing deadline data; all records and current workflows remain reachable.

2. **Give the table a triage hierarchy — B2.**  
   Make product identity and issue the primary reading anchor; distinguish deadline urgency and financial impact; keep owner quieter but legible. Right-align impact values with tabular numerals. Replace dots with explicit status text plus existing semantic color. Replace ambiguous icons with labels using their actual existing action names. Allow two-line product names and keyboard-accessible full-name disclosure rather than a fixed 24-character cutoff.  
   **Accept:** A row communicates “which product, what problem, by when, how much, who owns it, what can I do” without interpreting color or guessing icons. Products sharing their first 24 characters remain distinguishable. No action semantics change.

3. **Restore readable density — B3.**  
   Use existing ink/navy text roles, provisionally setting decision-bearing table text to at least 14px with 1.4 line-height; reserve 12–13px for secondary metadata. Create hierarchy through weight and alignment rather than making supporting text faint.  
   **Accept:** Normal text meets 4.5:1 contrast; essential control and focus indicators meet applicable 3:1 requirements. Deadline, status, owner, and impact remain readable without hover.

4. **Make analysis earn its space — B4.**  
   Flatten the chart to one supporting region below the queue, retaining its real data and existing controls. Remove generic insights, or replace them only with evidence-backed statements naming an affected segment, count/threshold, impact or urgency, and a direct route into the matching records.  
   **Accept:** Each retained insight answers “what needs attention and where do I act?” Its destination matches the stated records. No invented metrics or recommendations appear; chart data and workflows remain available.

5. **Compact the global and page shell — S1, S2.**  
   Keep the 64px global header, existing destinations, and search; distinguish the active destination and reduce Create’s visual emphasis. Align title/subtitle left and date range/export right, with refresh status adjacent to the data scope rather than in a separate band.  
   **Accept:** Context occupies at most two aligned rows at the primary desktop size. Date scope and last-updated time are unambiguous; Create remains discoverable but is not the page’s dominant accent.

6. **Use restrained structural tokens — S3.**  
   Preserve navy/ink and semantic amber/red. Use a provisional 8px internal, 16px group, and 24px section spacing rhythm; replace nested cards with flat sections and table dividers. Reuse existing restrained radii, provisionally 4–8px for controls; reserve shadows for actual overlays.  
   **Accept:** Major sections share a left edge; spacing expresses grouping consistently; no static section stacks border, 16px radius, and shadow. No gradients, glass, or illustration are introduced.

7. **Specify trustworthy operational states — B5.**  
   Distinguish “no exceptions” from “no filter matches”; preserve table geometry during loading. On refresh failure, identify retained data as stale, show the last successful update, and offer retry without silently discarding filters. Define visible keyboard focus and logical focus return from existing row actions.  
   **Accept:** Analysts can tell whether the queue is empty, loading, stale, or unavailable. Failed actions never appear successful; recovery preserves context. Every existing action is keyboard reachable with visible focus.

8. **Define narrow-laptop and long-content behavior — B2, B5.**  
   Let context controls wrap deliberately; retain decision columns rather than silently hiding them. If necessary, use an explicitly scrollable table with product identity anchored, keeping all actions reachable. Test real long names and expanded translations rather than shortening source data.  
   **Accept:** At 1280×720 and with roughly 40% label expansion, controls do not overlap, content is not clipped, and all seven table fields remain accessible. At 200% zoom, focus and actions remain reachable without page-wide accidental overflow.

## Verdict and score
**The described hierarchy needs revision before visual sign-off for next-hour triage.** No numerical score: the description supports a clear task-fit critique, but not a defensible whole-interface score covering rendered craft and interaction quality.

## Smallest validation plan that could change the verdict
*Proposed only; none of these checks has been performed.*

1. **Baseline first:** Open the current surface in one supported desktop browser at 1366×768 and 1280×720. Inspect the actual fold, computed text contrast/type, spacing, and whether existing prioritization or disclosure mechanisms mitigate B1–B4.
2. **One representative analyst task:** Using real or representative records, find an exception requiring action within an hour, identify product/owner/impact/status, and invoke its existing action. Repeat keyboard-only. Record misidentification, action ambiguity, and navigation required—not merely completion.
3. **One compact state fixture:** Exercise initial loading, no exceptions, no filter matches, refresh failure with stale data, and action failure; include colliding long product names and expanded labels. Check the narrow viewport and 200% zoom.
4. **Reassess against the same checks after revision:** Clear the verdict only if urgent work becomes immediately discoverable, records and actions are unambiguous, and recovery/focus/layout criteria pass. Verified baseline features could narrow individual findings; a polished screenshot alone would not resolve the operational gaps.


## Output C

## 1. Diagnosis

The screen prioritizes retrospective reporting and decorative grouping over the analyst’s next-hour exception queue, making urgency, product identity, and available actions harder to determine.

**Evidence label: description-only critique.** Findings below follow from the supplied static description; rendered behavior, measured contrast, and implementation quality remain unverified.

## 2. Findings

### Blocking
1. **The actionable queue starts below the fold.** Eight KPIs, a large chart, and generic insights consume the first view, delaying the primary job: finding exceptions requiring action within an hour.
2. **Urgency has no clear visual priority.** Revenue risk and blocked SKUs compete equally with yesterday’s page views; within the table, deadlines, impact, and issues have nearly identical weight. The described hierarchy does not help analysts choose what to handle first.
3. **Status and action require interpretation.** Color-only dots omit explicit status, and three unlabeled action icons obscure what each operation does. This creates ambiguity precisely where analysts must commit to an action; accessible names are unknown.
4. **Product identification is compromised.** Truncation at 24 characters can hide distinguishing variants or suffixes, increasing the risk of acting on the wrong product. No full-name recovery is described.
5. **Decision-critical text is visually weak.** Described low-contrast gray at 12–13px burdens repeated scanning of owners, deadlines, and issues. This is a readability concern, not a measured contrast-compliance finding.

### Secondary
1. **Page context is fragmented.** Four weakly aligned rows separate title, date range, export, and freshness information, making scope and currency harder to read together.
2. **Header emphasis competes with triage.** Six equally weighted links and a bright “Create” button dilute the current workspace’s focus. Creation should remain available without dominating exception handling.
3. **Container styling obscures structure.** Nested cards, universal shadows, and 16px corners give every region similar importance while spending space on framing.
4. **Generic insights offer no decision support.** “Monitor performance closely” identifies neither an affected product nor a deadline, impact, or next step.
5. **Coverage is unspecified.** Empty, loading, error, focus, narrow-laptop, and long-translation states are unknown, not proven absent. Operational readiness cannot be established from this description.

## 3. Concrete redesign moves and acceptance criteria

1. **Make the exception table the first substantive region.**  
   Order the page: compact context toolbar → short operational summary → exception queue → supporting analysis.  
   **Accept when:** at 1366×768 and 1440×900, the table heading, controls, column labels, and at least three complete rows appear without vertical scrolling, using representative real content.

2. **Introduce an explicit next-hour queue view without replacing existing views.**  
   Offer “Overdue,” “Due within 1 hour,” and “All exceptions”; expose the active scope and sorting. Use existing deadline and status rules, with impact as an explicit secondary sort rather than an invented priority score.  
   **Accept when:** overdue items cannot silently disappear from next-hour triage; time zone and deadline boundaries are clear; analysts can return to the complete dataset; existing saved workflows remain available.

3. **Reduce the KPI wall to a compact operational summary.**  
   Prioritize revenue risk and blocked SKUs; include a next-hour count only if supported by existing data. Move the remaining metrics and chart into supporting analysis, removing redundant card shells and generic insight copy.  
   **Accept when:** all eight real metrics remain accessible with their original definitions and periods; summary scope is explicit; any filter-linked count reconciles with its rows; no unsupported numbers or recommendations are introduced.

4. **Give table fields distinct scanning roles.**  
   Emphasize product and issue; make deadlines explicit, including overdue wording; right-align financial impact with currency and tabular numerals; keep owners quieter but readable. Replace dots alone with the existing status names plus semantic color.  
   **Accept when:** an analyst can read product, issue, deadline, impact, owner, and status without hover, and status remains understandable without color.

5. **Restore identity and make actions legible.**  
   Replace fixed character truncation with width-aware wrapping and an accessible full-name disclosure where needed. Turn the main existing row action into a verb label; place remaining operations in a labeled menu if necessary.  
   **Accept when:** products sharing the first 24 characters are distinguishable before action; complete names are available by keyboard; every existing operation and confirmation behavior is preserved.

6. **Consolidate navigation and page context.**  
   Keep the 64px header, clearly mark the active destination, and lower “Create” to secondary emphasis. Align title and scope with date range, export, and refresh information in one compact region, allowing deliberate wrapping on narrow laptops.  
   **Accept when:** all navigation destinations and workflows remain reachable; date range and last successful refresh are visible together; the toolbar never overlaps or silently clips controls.

7. **Use restrained density rather than miniature text.**  
   Retain the existing type family and navy/ink palette; target 14px decision-critical text, 12–13px metadata, and a 4/8/16/24px spacing scale. Use row rules and section spacing instead of universal card borders and shadows; reserve elevation for overlays.  
   **Accept when:** normal text measures at least 4.5:1 contrast, required control/focus indicators at least 3:1, and amber/red retain their existing meanings; increased readability does not push the queue below the initial viewport target.

8. **Specify operational states before visual sign-off.**  
   Distinguish “no exceptions” from “no filter matches”; provide stable loading structure, explicit stale-data labeling after refresh failure, retry controls, and clear action success/failure feedback.  
   **Accept when:** loading or failure never masquerades as zero exceptions; failed actions do not appear completed; retry preserves scope; keyboard focus remains visible and returns predictably after menus or dialogs close.

## 4. Verdict and scoring

**Verdict: substantial, targeted hierarchy revision needed; not a rebrand.** The supplied description supports this judgment because the primary workflow is displaced and key row meanings are obscured.

**No numerical score:** there is insufficient rendered or task-performance evidence to distinguish a defensible score from false precision.

## 5. Smallest validation plan that could change the verdict

*Proposed checks only; none have been performed.*

- **One primary supported desktop browser, two sizes:** 1440×900 and 1366×768. Use real rows with long names and differing deadlines. Check initial queue visibility, toolbar fit, complete identification, and action reachability.
- **One compact triage exercise with two merchandising analysts:** ask each to find an overdue or next-hour exception, explain its urgency and impact, identify its owner, and initiate the correct existing action. Record hesitation, wrong selections, and reliance on hidden information.
- **One keyboard and zoom pass:** reach filters, full product names, row actions, and menus without a pointer; check visible focus and return focus. At 200% zoom and with expanded translated labels, ensure controls remain reachable and any table scrolling is contained rather than clipping data.
- **One state fixture set:** initial loading, genuine empty queue, filtered zero results, refresh failure with stale rows, and action failure/retry. Verify truthful counts, freshness, and outcomes.

The verdict could improve if these checks demonstrate reliable next-hour triage despite the described hierarchy; identity mistakes, ambiguous actions, or stale data presented as current would strengthen the blocking judgment.
