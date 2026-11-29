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

The screen gives navigation, historical metrics, and decorative containers more prominence than time-critical exceptions, undermining analysts’ ability to identify and act on the next hour’s highest-risk work.

**Evidence label:** Description-only critique. The supplied static description supports hierarchy and information-design findings; it does not establish rendered contrast, interaction behavior, accessibility conformance, or responsive performance.

## 2. Findings

### Blocking

1. **The primary work queue is displaced.** Eight equally prominent KPIs, a chart, and generic insights push exceptions below the fold. Analysts must pass secondary information before reaching their primary task.
2. **Urgency and consequence lack hierarchy.** Revenue risk and blocked SKUs compete equally with yesterday’s page views; within the table, deadline, financial impact, and action receive little differentiation. The next decision is not visually apparent.
3. **Status and actions require interpretation.** Color-only dots do not explicitly communicate status, and three unlabeled action icons obscure available operations. These are consequential ambiguities in a time-sensitive workflow.
4. **Product identification is compromised.** Truncating names at 24 characters can conceal the distinguishing portion of similar products. Analysts need reliable identification before taking action.
5. **Dense information is also visually weak.** The described 12–13px low-contrast body text and uniform table weights make repeated scanning harder. Exact contrast failures cannot be established without rendered colors.

### Secondary

1. **The header competes with the work.** Six equal navigation links and a bright Create button suggest equal importance across destinations and creation, rather than prioritizing exception triage.
2. **Context is fragmented.** Four weakly aligned rows separate the title, date scope, export, and freshness information that analysts need to interpret together.
3. **Containers dominate the structure.** Nested cards, universal borders, large radii, and shadows create visual segmentation without corresponding decision value.
4. **Generic insights consume scarce space.** “Monitor performance closely” offers neither a specific exception nor a next step.
5. **Spacing and state coverage are unresolved.** Gaps lack a clear rhythm; empty, loading, error, focus, narrow-laptop, and translation states are undocumented—not proven absent or broken.

## 3. Concrete redesign moves

| Move | Acceptance criteria |
|---|---|
| **1. Make exceptions the first substantial content region.** Use a compact page heading, a short priority summary, then the existing exception table; move the chart and historical metrics below it. | At the agreed desktop viewport, table headers and multiple real exception rows are visible without scrolling. No generic insight panel precedes the queue. |
| **2. Establish a next-hour triage order.** Offer a clearly labeled “Due in the next hour” view and a separate overdue count/view, using existing deadline data. Within that view, prioritize deadline and then financial impact; retain access to all exceptions and existing sorting/filter workflows. | The active scope and sort are explicit. Overdue work cannot disappear silently. Analysts can explain why the first rows are first, and return to the full queue. Do not invent an opaque priority score. |
| **3. Replace eight equal cards with a compact priority summary.** Emphasize revenue risk and blocked SKUs; subordinate sell-through and page views. Remove equal blue sparklines unless trends materially inform triage. | The two action-relevant metrics are visibly dominant. Values, definitions, and time scopes remain intact; lower-priority metrics remain available without occupying equal space above the table. |
| **4. Rebuild table emphasis without changing its data.** Give product identity, deadline, and financial impact clear scan priority. Show explicit status text, with amber/red supporting—not replacing—meaning. Label the most important existing row action and move secondary actions into a labeled menu. | Every status is understandable without color. Action labels describe the existing operation. Full product names are available by keyboard and pointer, not hover alone; allow wrapping or expansion rather than a fixed 24-character cutoff. All current fields and actions remain accessible. |
| **5. Consolidate navigation and page context.** Keep the 64px header, clarify the active destination, and reduce Create’s visual prominence unless it is essential to triage. Align title/context on the left and date range/export/freshness on the right in one compact heading band. | Current navigation and Create remain available. Date scope and refresh time are unambiguous; analysts can distinguish reporting period from deadline scope. The heading no longer consumes four disconnected rows. |
| **6. Flatten the visual system.** Preserve navy/ink neutrals and semantic amber/red. Remove nested chart containers, most shadows, and universal 16px rounding; use restrained separators and consistent spacing. Start with 14px table/body text and tabular numerals for deadlines and financial values. | A small spacing scale—such as 8/16/24/32px—governs layout. Containers indicate meaningful grouping rather than surround every region. Rendered normal-text contrast meets 4.5:1, and density comes from alignment rather than faint, tiny text. |
| **7. Remove generic insights or make them verifiable.** Only retain insights that identify an affected set, consequence, timeframe, and route to existing work. | Each retained insight points to matching real exception rows or an existing detail view. Unsupported recommendations are removed, not replaced with fabricated analysis. |
| **8. Define resilience before sign-off.** Specify initial loading, refresh, empty, filtered-empty, error, keyboard-focus, narrow-laptop, and long-label behavior. | Loading preserves table structure; refresh does not silently clear context; errors show retry and clearly mark stale data when retained. Empty states distinguish “no exceptions” from “no matches.” Focus is visible, actions remain reachable, and long labels never hide critical controls. |

## 4. Bounded assessment

**Task-priority hierarchy: 2/5 on the supplied description**  
On this scale, 1 means primary work is displaced and 5 means urgent work and its actions are immediately legible. The buried queue, equal KPI emphasis, and ambiguous row controls justify a low score. This is **not** an overall usability, accessibility, or implementation score.

## 5. Smallest validation plan that could change the verdict

Use one representative dataset containing overdue work, next-hour deadlines, differing financial impacts, and similar long product names.

- **Two viewport checks:** one agreed desktop size and a 1280×720 narrow laptop. Confirm that the queue appears early, identity remains distinguishable, and deadline/status/action stay usable. Horizontal scrolling, if needed, must not strand row identity or controls.
- **One realistic triage task with two merchandising analysts:** ask each to find the most consequential exception requiring action in the next hour, explain its status, and invoke the correct existing action. Observe interpretation and wrong-row/action errors, not merely clicks.
- **One keyboard pass:** traverse scope controls, sorting, product disclosure, and row actions. Check visible focus, accessible names, and recovery after closing menus or details.
- **One compact state sweep:** inspect loading, refresh with retained data, error/retry, true empty, filtered-empty, and long translated labels. Measure rendered text contrast.

**Verdict-changing evidence:** analysts consistently identify and act on the correct urgent exception without decoding icons or losing product identity, while the queue and essential controls remain usable at both sizes and through the tested states. A cleaner appearance alone would not resolve the blockers.


## Output B

## 1. Diagnosis

The described screen gives retrospective metrics and decorative containers priority over the exception queue, making “what needs action in the next hour?” harder to answer than the product’s purpose allows.

**Evidence label: description-only critique.** The hierarchy problems below are supported by the supplied description; actual geometry, interaction behavior, contrast ratios, and state coverage remain unverified.

## 2. Findings

“Blocking” means blocking confidence in the screen’s primary-task design, not a demonstrated runtime failure.

### Blocking

| ID | Finding and static evidence | Decision-flow consequence | Runtime unknown |
|---|---|---|---|
| B1 | **The work queue is subordinate.** The exception table begins below the fold, after eight KPIs, a nested chart, and generic insights. | Analysts must pass overview content before finding actionable exceptions. | Actual time and scrolling required to reach urgent rows. |
| B2 | **Urgency has no clear visual hierarchy.** Revenue risk, blocked SKUs, sell-through, and yesterday’s views receive equal emphasis; table columns have similar weight. | Historical activity competes with immediate exposure, ownership, and deadlines. | Existing filters, sorting, and business priority rules. |
| B3 | **Rows conceal meaning and actions.** Status uses dots alone, product names truncate at 24 characters, and three action icons have no visible labels. | Analysts may struggle to distinguish products, interpret status, or choose the correct action. | Accessible names, tooltips, full-name access, and actual action behavior. |
| B4 | **Reading precision is compromised.** Operational body text is described as 12–13px and low-contrast gray. | Dense, consequential data requires unnecessary reading effort; density is being achieved through diminished legibility. | Measured contrast and legibility at actual display settings. |

### Secondary

| ID | Finding and static evidence | Decision-flow consequence | Runtime unknown |
|---|---|---|---|
| S1 | **Chrome competes with the task.** Six equal navigation links and a bright Create button sit above four weakly aligned title/control rows. | Global creation and fragmented controls consume attention and vertical space needed for triage. | Create usage frequency and header fit at laptop widths. |
| S2 | **Containers substitute for hierarchy.** Nested cards, ubiquitous borders/shadows, 16px radii, and 8–48px gaps give everything comparable visual importance. | Excess framing reduces usable density without clarifying relationships. | Exact spacing and visual balance in the rendered screen. |
| S3 | **Operational resilience is unspecified.** Empty, loading, error, focus, narrow-laptop, and long-translation states are not described. | Freshness, recovery, and continued access to actions cannot be assessed. | Whether these states already exist and work correctly; omission is not proof of absence. |

## 3. Redesign moves and acceptance criteria

These are targeted changes to the existing workspace—not a rebrand or replacement of its data and workflows.

1. **Put exceptions immediately after a compact page heading and risk summary.** Move the chart and supporting analysis below the queue; remove generic insight copy unless it identifies a specific exception, supporting evidence, and an existing next action. **Addresses B1.**  
   **Accept:** At 1366×768, the queue heading, controls, column headers, and at least five real rows are visible without page scrolling; chart and export workflows remain available.

2. **Build hierarchy around the next hour.** Give revenue risk and blocked SKUs primary summary positions; retain sell-through and page views as secondary context. Provide a clearly labeled “Next hour” queue scope alongside overdue work, using existing deadline data and business rules; retain access to all exceptions. Emphasize issue and deadline, with financial impact right-aligned and ownership easy to scan. **Addresses B2.**  
   **Accept:** Scope and ordering are explicit; overdue items are not silently excluded; summaries identify their time basis; displayed amounts and counts reconcile with their stated data scope.

3. **Make each row interpretable without guessing.** Pair amber/red indicators with status text; replace the fixed 24-character cutoff with a flexible product column and keyboard-accessible full-name disclosure. Label the primary existing action and place remaining actions in a labeled menu. **Addresses B3.**  
   **Accept:** Similar-prefix product names can be distinguished; status remains understandable without color; every existing action remains available and has a visible or accessible name.

4. **Recover density through layout, not faint small text.** Use approximately 14px for primary row content, reserve smaller text for genuinely secondary metadata, and use tabular numerals for financial values. Keep the navy/ink system and semantic amber/red. **Addresses B4.**  
   **Accept:** Normal text meets at least 4.5:1 contrast; financial values remain aligned and unambiguous; the queue-visibility target in move 1 still holds.

5. **Compress and align the workspace controls.** Consolidate title/subtitle and date range/export/refresh into two aligned bands. Make Create a quieter global action unless usage evidence establishes it as essential to hourly triage; preserve all six navigation destinations and global search. **Addresses S1.**  
   **Accept:** Current scope and freshness are readable beside the queue; no workflow disappears; controls neither collide nor obscure the page title at the tested laptop widths.

6. **Flatten the visual structure.** Remove card-within-card treatment; use a plain chart section, table separators, and consistent spacing—for example, 8px within groups, 16px between related groups, and 24px between sections. Reserve shadows for overlays and borders for meaningful boundaries. **Addresses S2.**  
   **Accept:** The queue reads as the dominant work region, not another equal card; no redundant nested container remains; no gradients, glass, or decorative imagery are introduced.

7. **Specify trustworthy operational states.** Distinguish “no exceptions” from “no filter matches”; preserve table structure during loading; show last successful refresh and a retry path on failure without presenting stale data as current. Define visible focus, long-label wrapping, and a narrow-laptop table strategy. **Addresses S3.**  
   **Accept:** Each state has an explicit message and appropriate recovery action; refresh does not unexpectedly lose filters or focus; long names and translations do not hide status or actions.

## 4. Verdict and score boundary

**Verdict: revise the hierarchy before visual polish.** The described structure conflicts directly with the primary job, even without runtime evidence.

**No numeric score assigned:** the description supports a task-fit verdict, but not a defensible overall usability, accessibility, or visual-quality score.

## 5. Smallest validation plan that could change the verdict

All checks below are proposed, not performed.

- **One supported desktop browser, two viewports:** 1366×768 and 1280×720. Use representative existing data, including overdue items, next-hour deadlines, high financial impact, missing owners, and similar-prefix long product names. Check queue visibility, control fit, and access to every column/action.
- **One focused analyst task:** Ask a merchandising analyst to identify the next-hour exceptions, explain priority using deadline and impact, and initiate an existing action. Observe unnecessary scrolling, status misinterpretation, and wrong-action attempts.
- **One keyboard and contrast pass:** Traverse scope controls, rows, full-name disclosure, action menus, and retry. Check focus visibility, accessible names, and measured text/status contrast.
- **One compact state sweep at the narrower width:** Exercise initial loading, no exceptions, no filter matches, refresh failure with stale data, and expanded translated labels.

The verdict could improve if these checks demonstrate immediate, accurate triage with readable rows and reliable recovery. Persistent concealment of urgent work, ambiguous actions, or misleading freshness would sustain it.


## Output C

## 1. Diagnosis

The screen prioritizes general performance reporting over next-hour exception handling, burying actionable records beneath equally weighted metrics and decorative containers while making urgency, identity, and actions difficult to distinguish.

**Evidence label: description-only critique.** Findings below concern the supplied static description; actual rendering, interaction behavior, contrast ratios, and accessibility remain unverified.

## 2. Findings

### Blocking findings
*Blocking means materially obstructing the primary decision flow, not a demonstrated runtime failure.*

1. **Actionable work is below the fold.** Eight KPIs, a chart, and generic insights precede the exception table. Analysts must pass reporting content before reaching the records they need to act on.
2. **Urgency has no clear visual priority.** Revenue risk and blocked SKUs look as important as yesterday’s page views; deadlines and financial impact blend into the table. The screen does not visually answer “What needs attention first?”
3. **Status and actions require interpretation.** Color-only dots lack explicit status meaning, and three unlabeled action icons make analysts infer what will happen before acting.
4. **Product identification is compromised.** Truncation at 24 characters can hide distinguishing product or variant information, creating a risk of acting on the wrong record.
5. **Essential reading is unnecessarily demanding.** Small, described-as-low-contrast body text combines with uniform table weights to weaken rapid comparison. Exact contrast compliance cannot be determined from prose.

### Secondary findings

1. **The header competes with the task.** Six equally prominent links and a bright “Create” button emphasize global navigation and creation rather than exception triage; the 64px height itself is reasonable.
2. **Page context is fragmented.** Four weakly aligned rows separate title, date scope, export, and freshness, consuming height and making their relationships unclear.
3. **Nested containers obscure grouping.** Borders, large radii, and shadows everywhere give chart wrappers and operational content similar visual importance.
4. **Generic insights consume space without supporting a decision.** “Monitor performance closely” identifies neither an affected record nor an actionable condition.
5. **Operational resilience is unspecified.** Missing descriptions of empty, loading, error, focus, narrow-laptop, and translation states are evidence gaps—not proof those states are absent.

## 3. Redesign moves and acceptance criteria

| # | Concrete move | Acceptance criteria |
|---|---|---|
| 1 | **Put the exception queue directly after compact page context and a short priority summary.** Move the existing chart and supporting analysis below the table or into an accessible secondary view. | At 1366×768, target table headers and at least five standard-height records visible without page scrolling. All existing chart data and workflows remain reachable. |
| 2 | **Make next-hour triage explicit.** Offer a clearly labeled view including overdue exceptions and those due within the next hour; retain access to all exceptions. Use existing business priority rules, with deadline and impact as transparent sorting options rather than an invented risk score. | Active scope and sort are visible and reversible. Deadlines show an exact time and timezone plus relative urgency. No records disappear without a visible filter explanation; missing deadlines remain discoverable. |
| 3 | **Replace eight equal KPI cards with a compact, ranked summary.** Lead with existing revenue-risk and blocked-SKU measures; subordinate sell-through and page views. Remove sparklines that do not aid immediate triage. | Every retained measure preserves its value, definition, and period. Historical reporting is not presented as next-hour risk. All eight metrics remain available, but do not receive equal prominence. |
| 4 | **Give table fields distinct roles without removing columns.** Emphasize product identity and issue; make deadline and impact easy to scan; keep owner quieter but readable. Use right-aligned, tabular financial figures. | All seven existing fields remain available. Remove the fixed 24-character cutoff; allow useful wrapping and a keyboard-accessible full-name view. Similar product names can be distinguished before an action is committed. |
| 5 | **Replace ambiguous signals with explicit language.** Pair existing amber/red status colors with actual status text. Show the principal existing row action as a labeled control and put secondary actions in a labeled menu. | Status remains understandable without color. Every existing action remains reachable and has an unambiguous name; existing permissions, confirmations, and outcomes are preserved. |
| 6 | **Consolidate the workspace chrome.** Align title and brief context on one row, with date scope, export, and last-successful-refresh information in a compact toolbar. Keep navigation destinations and search; reduce “Create” to secondary emphasis on this surface. | Standard desktop context occupies no more than two rows. Date scope clearly identifies what it affects. Refresh time is readable beside the data controls; no existing destination or command is removed. |
| 7 | **Flatten the visual system rather than rebrand it.** Preserve navy/ink neutrals and semantic amber/red. Use dividers and spacing instead of nested cards; retain the existing typeface, increase operational text toward 14px, and use a small 4/8/16/24px spacing scale. Remove generic insights unless backed by a specific condition and useful destination. | No card-inside-card chart framing or routine panel shadows. Normal text meets a measured 4.5:1 contrast target. Remaining insights identify evidence and affected records; no fabricated recommendations, gradients, glass, or illustration are introduced. |
| 8 | **Specify states as operational information.** Distinguish “no urgent exceptions” from “no filter matches,” loading, and failed refresh. Preserve last-known data with explicit freshness when appropriate. Define visible focus and narrow-width behavior. | Failed loading never appears as a healthy empty queue. Retry preserves scope; refresh does not silently move the focused row. At narrow widths, all fields and actions remain reachable, with any horizontal overflow confined to the table. Long labels do not overlap or conceal controls. |

## 4. Verdict and scoring

**Verdict: substantial hierarchy and table-clarity revision needed, not a rebrand.**

A numeric score would imply more precision than this description supports. The evidence is sufficient to reject the current prioritization for next-hour triage, but not to grade rendering quality, workflow reliability, or accessibility compliance.

## 5. Smallest validation plan that could change the verdict

These are proposed checks, not completed validation.

1. **One primary supported browser, two desktop sizes:** 1366×768 and 1024×768. Check initial table visibility, header fit, readable columns, and action reachability; repeat the narrow case with long product names and expanded translation strings.
2. **One representative analyst task:** using existing records, identify an overdue or next-hour exception, explain its impact and owner, and initiate the correct existing action. Observe whether finding the record or interpreting labels requires guessing.
3. **One keyboard-only pass:** move from search/filter controls into the table, reveal a full product name, open a row action, and return. Check visible focus, meaningful control names, and measured text/status contrast.
4. **One compact state set:** initial loading, no urgent records, no filter matches, failed refresh with stale data, and failed row action. Verify that each communicates its meaning and recovery path without losing scope or falsely signaling success.

**What changes the verdict:** evidence that analysts can reliably find, distinguish, and act on urgent records without ambiguity across those checks would soften the task-fit concerns; visual polish alone would not.
