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
