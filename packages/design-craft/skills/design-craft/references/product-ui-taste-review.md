# Product UI taste review

Use this with `critique` when reviewing a concrete non-agent product UI for
taste, hierarchy, polish, "not generic" / "more premium" direction, or "why is
this not 100/100?" feedback. Live runtime evidence, scoped project rules,
`DESIGN.md`, tokens, components, and product context always outrank this rubric.

Pair with `design-move-library.md` for concrete redesign moves and
`foundational-visual-principles.md` for basic grouping/alignment/contrast. Do
not load by default on routine implementation tasks; infer reasonable defaults
when context is partial unless a missing answer changes visual direction or risk.

## Contents

- [Design read](#design-read)
- [Taste rules and calibration](#taste-rules-and-calibration)
- [100-point score](#100-point-score)
- [Evidence levels and severity](#evidence-levels-and-severity)
- [Page-type checks](#page-type-checks)
- [Output contract](#output-contract)

## Design read

Start with one sentence:

`This should feel <tone> for <audience>, optimized for <primary job>, but <main mismatch>.`

Judge whether visual language supports the product job (e.g., finance feeling
playful, enterprise dashboards feeling demo-like, premium UI buried under loud
borders/colors, or data UI lacking density and numeric alignment).

## Taste rules and calibration

Core judgment anchors:

- Restraint beats decoration: expensive-looking, restrained UI knows what not to
  emphasize, uses less color, and whispers structure through spacing and surface
  hierarchy rather than heavy borders or shadows.
- Order beats volume: show information in decision order, compose edges/baselines
  and white space intentionally, let typography carry voice, and treat missing
  accessibility or edge states as unfinished craft.

Reference anchors when project tokens do not override them:

- **Spacing scale:** `4px` micro, `8px` tight, `12px` compact, `16px` normal,
  `24px` group, `32px` section, `48px` page, `64px+` editorial/landing.
- **Type scale:** `12px` metadata, `14px` dense body/table, `16px` standard
  body, `20px` section title, `24px` page title, `32px` hero/major title.
- **Color & surface roles:** text (`primary`/`secondary`/`muted`), borders
  (`subtle`/`strong`), surfaces (`canvas`/`flat`/`raised`/`overlay`/`selected`/
  `muted`), actions (`primary`/`hover`), semantic (`danger`/`warning`/`success`/
  `info`).
- **Score-lowering implementation smells:** hardcoded literals where tokens
  exist, absolute positioning for normal flow, inconsistent component anatomy,
  missing `focus-visible`/disabled/loading/empty/error/success/long-text states,
  and color-only status or non-semantic HTML.

## 100-point score

This grades the reviewed UI surface, not `scripts/design_craft_score.py --self`.
When scoring is central, also read `taste-score-calibration.md` and state the
evidence level before the score.

| Dimension | Pts | What earns full marks vs. deductions |
| --- | ---: | --- |
| Design intent & taste direction | 10 | Category/audience fit; deduct for generic personality or decorative noise |
| Task focus & attention control | 10 | Clear first focus and dominant primary CTA; deduct for competing actions or buried decisions |
| Information order & structure | 10 | Decision flow from summary to details/actions; deduct for flat weights or premature advanced controls |
| Proximity & grouping | 10 | Related items grouped, unrelated separated; deduct for ambiguous whitespace or detached helper/error text |
| Alignment & grid discipline | 10 | Composed edges, baselines, control heights, numeric alignment; deduct for drifting axes or uneven padding |
| Repetition & system coherence | 10 | Consistent tokens, radii, borders, shadows, variants, states; deduct for one-off styling |
| Contrast & hierarchy | 10 | Clear action/heading/data separation without noise; deduct for timid or overly loud contrast |
| Typography, color & surface quality | 15 | Refined roles, readable measure/leading, restrained semantic color, purposeful elevation; deduct for noisy palettes or heavy frames |
| Interaction polish & microcopy | 10 | Complete interactive/async states, action-object labels, recovery errors, purposeful motion |
| Responsive robustness & frontend craft | 5 | Survives real content, narrow viewports, permissions, tokens, and reusable semantic primitives |

**Maturity bands:** `0-59` rough/unfinished · `60-74` functional/ordinary ·
`75-84` clean/generic · `85-92` polished/professional · `93-97` tasteful/refined
· `98-100` exceptional system-level craft (requires real content, states,
accessibility, responsive, and implementation evidence).

**Anchors:** on 10-pt rows `10` = intentional, `7` = coherent with minor
weakness, `4` = rough order, `1` = unclear; on 15-pt `15/11/7/3`; on 5-pt
`5/3/1`.

## Evidence levels and severity

Label the evidence level before scoring (full contract in
`validation-contract.md`): **L0 static** (screenshot/prose) · **L1 contextual**
(+ product/task context) · **L2 browser** (+ DOM/computed style/tokens) ·
**L3 resilient** (+ responsive & key states) · **L4 before/after** (+ diff and
validation commands). Never claim states, keyboard, or mobile behavior verified
below the level that actually exercised them.

**Severity:** **P0** blocks understanding, task completion, accessibility, or
safety · **P1** hurts hierarchy, trust, usability, or perceived quality ·
**P2** hurts polish or consistency · **P3** optional refinement.

## Page-type checks

- **Forms:** decision field order, local labels/help/errors, required clarity,
  submit placement, destructive confirmation.
- **Tables:** decision columns first, right-aligned numbers, scannable identity,
  adjacent filters, loading/empty/error states.
- **Dashboards:** lead metric first with comparison/time range, charts answering
  named questions, distinct anomalies, drill-down path.
- **Cards/lists:** consistent anatomy, clear click target, title/metadata/body
  order, no over-cardification.
- **Modals:** single purpose, decision title, concise consequence, distinct
  actions, focus/escape/scroll handling.
- **Navigation:** visible location, mutually exclusive labels, clear active
  state, separated global/local/contextual scopes.
- **Landing pages:** specific value promise, CTA hierarchy, proof sequence,
  generous rhythm, visuals supporting the argument.
- **Settings:** predictable categories, separated dangerous controls, clear
  toggle impact and save behavior, disclosed advanced options.

## Output contract

Default reviews stop after: `Method`, `Evidence level`, `Score` + band,
one-sentence diagnosis, design direction, up to 5 blocking + 5 secondary issues,
and the smallest acceptance checklist (**target <= 150 lines**).

- **Product-rule & workflow preservation:** separate historical reporting scope
  (e.g., reporting date range) from live operational triage filters (e.g.,
  overdue or next-hour deadlines) while keeping records with missing deadlines
  reachable; preserve incumbent metric definitions, user-controlled sorting,
  permissions, and existing row-action initiation, conditioning any proposed
  default ranking or status-color mapping on confirming existing business rules
  rather than inventing unverified color or sort semantics.
- **Move-budget & state coverage:** distribute capped moves across the full
  broken decision chain (lead urgency summary, diagnostic charts/insights,
  decision-first table, state family, and narrow-viewport/a11y), folding shell
  tweaks into adjacent moves so every blocker maps to a move. Give explicit
  per-state acceptance criteria for loading, healthy zero-exception queue vs.
  empty filter results, and stale/refresh-failure retry without zero-coercion,
  plus narrow-laptop column prioritization and long-name/translation wrapping.
- **Observable visual acceptance criteria:** for every cited type, contrast,
  spacing, border, radius, or elevation defect, name the affected role, project
  token or provisional floor, and hierarchy change. Use `14px/1.4` for primary
  row identity and decision columns, reserve `12-13px` strictly for secondary
  metadata, require non-color status text alongside badges and WCAG AA normal-
  text contrast, and cut generic insight copy unless it names entity, count/
  threshold, impact, owner, and a direct filter/action into affected rows.
- **Lean, decisive validation plan:** inspect the baseline first, then specify
  the smallest decisive checks: (1) measured rendered contrast of primary vs.
  metadata text and status tokens, (2) an end-to-end operator triage task across
  the urgency boundary that selects the priority record and initiates its
  existing row action, and (3) narrow-laptop, long-text/translation, and stale/
  error recovery checks.

When the user explicitly requests an exhaustive scorecard, expand with:

```markdown
Method: <single-context/degraded/dual-agent, truthfully stated>
Evidence level: L<0-4> - <what was actually checked>

## Overall Score
Score: __ / 100 | Band: <band>

## One-Sentence Diagnosis & Design Direction
<diagnosis + intended visual direction>

## Top Issues
| Priority | Location | Category | Problem | Why It Hurts Taste | Recommendation | Acceptance Criteria |
| --- | --- | --- | --- | --- | --- | --- |

## Detailed Review (only applicable dimensions; compress for small targets)
## Concrete Before / After Suggestions & Frontend Implementation Notes
(tokens, standardized variants, layout primitives, CSS/focus/token scanner fixes, Loading, empty, error & responsive coverage)
## Acceptance Checklist
(observable checks bound to cited defects and core job/accessibility/state gates)
```

Never hide a P0/P1 behind decorative polish.
