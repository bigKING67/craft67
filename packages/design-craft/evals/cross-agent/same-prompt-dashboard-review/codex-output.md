**1. Evidence level and score band**

**L0 static: prose concept only.** Product context informs this critique, but without a screenshot it does not meet design-craft’s L1 contextual threshold.

**Provisional band: 60–74, “functional but ordinary,” for the described hierarchy and product fit only.** Functionality itself is unverified. No exact visual score is defensible; flat KPI hierarchy also rules out a score above 84.

**2. Design read**

Reading this as a restrained, dense-but-calm enterprise **Operate** surface for ecommerce operators, optimized for identifying **which account or campaign needs attention, why now, and what to do next within the next hour**.

The described composition prioritizes overview metrics over that decision.

**3. Prioritized findings and concrete repairs**

These are P1 concept-level blockers to design approval, not demonstrated runtime failures. Four findings and eight moves follow.

| Finding | Prompt evidence and product-fit issue | Runtime unknown | Concrete moves | Acceptance evidence required |
|---|---|---|---|---|
| **F1 — Flat attention hierarchy** | Twelve equal KPI cards grant equal emphasis to potentially unequal priorities. Operators must infer urgency themselves. | Actual card dimensions, first fold, and scanning time. | **M1:** Apply **lead / supporting / diagnostic tiers**: a compact lead risk summary, a supporting metric strip, and secondary metrics behind disclosure. **M2:** Add a compact context band showing scope, time window, comparison, and data freshness; place filters near affected data. | At the agreed viewport, operators identify the leading risk within a provisional three-second target and correctly explain its scope and comparison. |
| **F2 — Decision evidence displaced by decoration** | The chart is explicitly decorative; generic tips occupy a dedicated rail without a stated operational purpose. | Whether either module contains useful evidence or working links despite that description. | **M3:** Remove the chart unless it answers a named diagnostic question, such as “When did this campaign diverge from its expected pace?” If retained, show units, comparison, and supported onset evidence. **M4:** Replace generic tips with an **exception queue** naming entity, observed threshold/change, impact or urgency, owner or next action, and a direct path into affected data. Remove the rail if it only duplicates the queue. | Every retained chart supports a decision; every queue item has traceable evidence and an actionable destination. |
| **F3 — The central work object is underdefined** | A dense account table is specified, but campaign triage, prioritization, and the next action are not described. Density alone is not a defect. | Existing columns, sorting, filters, campaign drill-down, and row actions. | **M5:** Use a **task-first table**: identity → status/reason → impact → owner → next action; move secondary metadata later. Provide account-to-campaign drill-down or an explicit entity switch. Rank exceptions using operator-agreed urgency and impact rules, with the reason visible. | Operators can find the correct entity, explain its priority, and reach the relevant investigation/action without reconstructing the decision across unrelated modules. |
| **F4 — Decision trust and interaction contracts remain unresolved** | The brief supplies style authority but no state, accessibility, or responsive evidence. This is a specification gap, not proof those features are absent. | Token compliance, legibility, data failure handling, keyboard access, and narrow-layout behavior. | **M6:** Apply **enterprise-dense treatment**: flat grouped surfaces, subtle dividers, minimal elevation, right-aligned tabular numbers, and token-backed semantic status with text cues. **M7:** Specify loading, no exceptions, filtered-empty, stale/partial data, error/retry, and permission states; unavailable values must not look like zero. **M8:** Specify priority-preserving responsive composition, visible keyboard focus, named actions, and essential information accessible without hover. | Review token mappings and state specimens; then verify computed styles, keyboard order, and responsive behavior in the eventual implementation. “No exceptions” must remain distinguishable from “data unavailable.” |

**4. Design constraints for those moves**

M1–M8 should create a clear **density gradient** through placement, typography, and grouping while preserving useful data density. No marketing hero treatment is warranted.

For M6, use existing project typography tokens; absent a defined standard, propose decision-bearing table text at **14px / 1.4 line-height**, with smaller text reserved for secondary metadata. Require normal-text contrast of at least **4.5:1**. These are proposed acceptance criteria, not observed defects.

Metric deltas must follow business meaning: an increase is not automatically good. Preserve the sign and comparison window, and label unavailable baselines honestly.

**5. Verified versus unverified**

- **Established by the prompt:** audience, next-hour task, twelve equal KPIs, decorative chart, dense account table, generic tips rail, and restrained token-backed style authority.
- **Inferred:** the structure likely increases triage effort and weakens operational priority. User testing must confirm that effect.
- **Unverified:** actual visual quality, spacing, typography, contrast, tokens, data correctness, interactions, responsive behavior, focus, hover, loading, errors, and performance.

No files were edited. No browser validation was performed.

**6. Minimal validation plan before implementation**

1. **Establish the baseline first:** obtain the current artifact, target viewport/fold, representative account and campaign data, and existing decision path. If a runtime exists, inspect computed typography, contrast, spacing, and token use; otherwise keep those checks explicitly pending.
2. **Confirm semantics with operators:** agree on urgency, impact, comparison windows, freshness limits, ownership, and supported next actions. Do not invent a risk score.
3. **Test a small revised prototype:** use urgent, routine, and stale-data scenarios. Observe whether operators identify the right entity, explain why it matters now, and reach the intended next step. Apply the acceptance checks in F1–F3.
4. **Review the F4 contracts before coding:** approve state specimens, token roles, narrow-layout priorities, and keyboard/focus behavior. Prototype review establishes design intent; browser checks remain required before implementation sign-off.