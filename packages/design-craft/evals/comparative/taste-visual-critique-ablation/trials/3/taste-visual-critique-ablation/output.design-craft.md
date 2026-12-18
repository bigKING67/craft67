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
