## 1. Evidence level and score band

**Evidence: L0 static — prose-only concept review using design-craft.** Product context is supplied, but without a screenshot this does not reach L1 contextual evidence.

**Provisional band: 60–74, “functional but ordinary,” for the described concept—not verified functionality.** The concept includes relevant operational data, but its attention hierarchy favors overview and decoration over next-hour decisions. An exact score would imply unsupported precision; typography, spacing, rendering, and interaction quality cannot be scored from this prompt.

## 2. Design read

**Reading this as an Operate surface for revenue operators: restrained, dense, and calm, optimized for deciding which account or campaign needs attention in the next hour.**

Its decision sequence should be: **what needs attention → why now → likely impact → owner or next action → supporting evidence.** The current concept instead emphasizes how much information is available.

## 3. Top hierarchy and product-fit issues

These are **P1 concept-sign-off blockers**, not observed runtime failures. Repairs and acceptance checks are mapped below.

| ID | Prompt evidence and diagnosis | Unverified boundary | Repair / acceptance |
|---|---|---|---|
| F1 | **12 equal KPI cards:** flat hierarchy creates *card soup*. Routine totals receive the same structural emphasis as urgent exceptions. | Actual scanning time and visual emphasis are unknown. | M2. An operator should identify the leading risk within a proposed three-second scan. |
| F2 | **Dense account table after overview modules:** the likely work object is structurally secondary. Density itself is appropriate; priority is the problem. Campaign triage is also not described. | Columns, sorting, actions, fold position, and campaign access are unknown. | M1, M3. Operators can find the highest-priority account or campaign, explain its rank, and reach its next action. |
| F3 | **Decorative area chart:** occupies attention without a named operational question. | Data encoding and accuracy are unknown; an area chart is not inherently wrong. | M4. Every retained chart answers a decision question and connects to affected records. |
| F4 | **Generic tips rail:** competes with operational evidence without identifying an entity, urgency, or accountable next step. | Its actual copy and contextual behavior have not been inspected. | M5. Every retained insight provides specific evidence and an actionable destination; otherwise remove it. |

## 4. Concrete design moves

1. **M1 — Add a compact command/context band.**  
   Show scope, reporting window, timezone, and last successful update; keep filters adjacent to the queue they affect. Distinguish the *next-hour action horizon* from the historical measurement window. Avoid a hero-sized header.

2. **M2 — Replace the equal grid with lead / supporting / diagnostic tiers.**  
   Use a compact lead risk summary plus a supporting metric strip; move remaining KPIs into diagnostics. Every emphasized number needs a period and comparison or threshold. Preserve numeric signs and distinguish improvement from worsening using business semantics—not green for every increase.

3. **M3 — Make a task-first exception queue the primary work surface.**  
   Adapt the existing table rather than adding a competing duplicate. Prioritize entity, exception, urgency, business impact, owner, and next action; disclose secondary metadata. Include account/campaign scope where the data supports it. Agree ranking rules with operators rather than inventing an opaque urgency score.

4. **M4 — Make the chart diagnostic or remove it.**  
   For example, ask “When did this selected campaign diverge from its expected performance?” Choose the encoding only after confirming the available data. Show units, comparison window, and supported onset/threshold annotations; link evidence to real records. Place historical explanation below the triage surface.

5. **M5 — Remove generic tips; earn any retained rail.**  
   A useful item names the entity or segment, observed change or threshold, business impact, and owner or next action, with a direct filter or drill-down. If that information is unavailable, reclaim the width for the queue.

6. **M6 — Apply an enterprise-dense treatment, not a marketing treatment.**  
   Use established type, spacing, surface, and semantic-color tokens; subtle dividers and minimal elevation. Right-align numeric columns and use tabular numerals. Reserve emphasis for exceptions and selection, with text labels beyond color. Check normal-text contrast against WCAG AA; these are proposed constraints, not observed defects.

7. **M7 — Specify trustworthy states as component contracts.**  
   Separate “no exceptions” from “no matching results” and “data unavailable.” Show stale/partial data explicitly, preserve filters and last-known context during retry, and provide local recovery. Permission-limited actions should explain the restriction without implying the underlying data is absent.

8. **M8 — Preserve the decision flow across input modes and widths.**  
   Keep urgent summaries and actions ahead of diagnostics on narrow screens; disclose secondary columns rather than blindly stacking everything. Specify coherent reading/focus order, visible focus, keyboard sorting/filtering, and non-hover access to evidence. Do not let sticky controls obscure row actions.

## 5. Verified versus unverified claims

**Established from the brief:** the audience, next-hour decision job, four described layout elements, and restrained enterprise/token-backed style authority.

**Reasoned critique:** that the described hierarchy is poorly matched to triage. This is a design hypothesis grounded in the concept, not measured user failure.

**Unverified:** rendered appearance, token compliance, actual data semantics, prioritization logic, campaign support, contrast, target sizes, responsive layout, keyboard/focus/hover behavior, state coverage, chart correctness, and performance.

**No files were edited. No browser validation or screenshots were produced.**

## 6. Minimal validation plan before implementation

1. **Inspect the baseline first.** Obtain the actual screen or current runtime, if one exists, with representative data. Record target viewport/fold, current decision path, table anatomy, and chart purpose. Inspect computed type/contrast and token use only if runtime/source becomes available; otherwise retain those unknowns.
2. **Validate the operational model.** Walk through representative urgent account, urgent campaign, and no-action cases with operators. Confirm thresholds, ranking, impact definitions, freshness expectations, ownership, and permitted actions.
3. **Test a low-cost revised structure.** Use the same cases to check F1–F4 acceptance criteria. Test whether operators can identify the top risk quickly, explain why it matters, and find the next action—not merely prefer the layout aesthetically.
4. **Approve state and access specifications.** Review stale/partial/error/empty/permission and long-content examples, plus narrow-screen order and keyboard behavior, before production coding. A static artifact validates intended behavior only.
5. **Agree the later release gate now.** Require rendered desktop/narrow-layout review, real keyboard/focus checks, relevant state exercises, and chart/KPI reconciliation against source data after implementation. None of those checks has passed in this review.
