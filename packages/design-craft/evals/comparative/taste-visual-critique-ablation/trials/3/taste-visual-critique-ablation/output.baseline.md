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
