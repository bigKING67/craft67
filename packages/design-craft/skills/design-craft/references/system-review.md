# System consistency review

Prevents a locally correct UI change from shipping with a divergent visual or
interaction language. Defines the **lightweight completion gate** for every
visible UI change and the **full `system-review` mode** for project-level
consistency. Project authority, semantic roles, and live runtime evidence remain
primary; consistency never means forcing unlike controls to look identical.

## Contents

- [When to use each gate](#when-to-use-each-gate)
- [Lightweight completion gate](#lightweight-completion-gate)
- [Full system review workflow](#full-system-review-workflow)
- [Component primitive boundary](#component-primitive-boundary)
- [Reference fidelity matrix](#reference-fidelity-matrix)
- [State and theme matrix](#state-and-theme-matrix)
- [Browser-native surface consistency](#browser-native-surface-consistency)
- [Finding ledger and post-fix verdict](#finding-ledger-and-post-fix-verdict)
- [Sign-off status and route integration](#sign-off-status-and-route-integration)
- [False-pass guards](#false-pass-guards)

## When to use each gate

- **Lightweight completion gate:** mandatory before delivering every visible UI
  change (micro through multi-page) affecting rendered appearance or interaction
  feedback.
- **Full `system-review` mode:** run when scope covers a whole product/multiple
  routes, evolves a visual/interaction/motion system, spans multiple semantic
  families/shared primitives, responds to an escaped consistency regression, or
  is explicitly requested. Escalate local work only when shared-system impact or
  regression makes local comparison insufficient.

## Lightweight completion gate

Record the smallest evidence set answering applicable checks before delivery:

1. **Authority & semantic family:** identify governing `DESIGN.md`/tokens/shared
   component and semantic job (primary action, compact utility action, selection
   control, field, tab, disclosure, menu trigger, status indicator).
2. **Exemplar & Same-state comparison:** pick an existing project exemplar (never
   the edited instance itself) and compare siblings in the same applicable state
   (default, hover, pressed/active, focus-visible, open/selected, disabled,
   loading/pending, invalid, destructive) across Light/Dark or project themes.
3. **Rendered & reference review:** inspect required browser/native screenshots
   directly (attaching an artifact is not a critique). If an approved comp or
   reference is authoritative, inventory salient elements before reading the
   implementation summary and classify with the fidelity matrix below.
4. **Closeout:** finish with `pass`, `blocked`, or `incomplete`.

Same-family, same-priority controls share component grammar unless authority
documents an exception; different families may differ in fill/shape while still
sharing alignment, density, optical size, focus visibility, and feedback rhythm.

## Full system review workflow

1. **Declare scope, authority, and evidence:** state in-scope/excluded surfaces,
   product/style authority and exceptions, actual runtime/screenshot/DOM/source
   evidence, and covered vs. unverified themes/viewports/inputs/platforms. Never
   treat one route as whole-product coverage.
2. **Inventory authoritative references directly:** when an approved comp/design
   exists, inspect it before reading the implementation summary and record its
   topology, reading order, focal scale, density, type, geometry, material,
   icons, controls, overlaps, and interaction implications. Classify via the
   fidelity matrix (adaptations require cited accessibility, responsive, product,
   platform, safety, or user-approval evidence; mark `not_applicable` when none
   exists).
3. **Build a surface inventory:** list each route/surface with job, state, theme
   coverage, evidence source, and `reviewed`/`deferred`/`unavailable` status.
4. **Build a semantic component-family inventory:** for each repeated family,
   record role, canonical exemplar/authority, owning primitive, variants,
   routes, and intentional exceptions.
   A checkbox and a primary action do not need identical appearance, but sibling
   compact utility actions must not drift in shape, density, focus, and feedback
   without explicit authority.
5. **Build an interaction-pattern inventory:** compare trigger, feedback,
   keyboard/assistive behavior, pending, cancellation, and recovery across
   navigation, selection, disclosure, menus, dialogs, inline edit, drag,
   submission, optimistic work, loading, and errors.
6. **Review the four systems in one ledger** (record each defect once and link
   by ID): **Visual system** (tokens, type roles, spacing, radii, borders,
   elevation, icons, density, alignment, responsive), **Visual language**
   (hierarchy, restraint, brand character, semantic color, family resemblance),
   **Interaction system** (affordance, triggers, feedback, focus, keyboard/input
   parity, async ownership, errors/recovery), and **Motion system** (purpose,
   timing, origin, interruption, reduced motion, cohesion).
7. **Complete the state and theme matrix** (source proves a branch exists;
   rendered evidence proves appearance when runtime review applies), reconcile
   P0–P3 and scanner findings, run the post-fix verdict on original IDs when
   fixes landed, and emit one final status.

## Component primitive boundary

Primitive-library consistency cannot substitute for visual-system consistency,
and project-owned wrappers over multiple primitives can still be coherent. Do
not treat visual drift as proof to migrate between Radix UI, Base UI, React
Aria, or Ark UI: trace mismatches through shared components, variants, tokens,
semantic families, and the finding ledger first. Load
`component-primitive-selection.md` only when explicitly selecting/migrating a
library or when an unresolved blocker traces to the primitive contract, then
record `keep | adopt | migrate | defer`. Using one library is architecture
evidence, not visual acceptance or a `pass` signal, and never auto-closes
original findings.

## Reference fidelity matrix

| Reference element | Observed result | Classification | Adaptation evidence | Finding ID |
| --- | --- | --- | --- | --- |

`Classification` is one of: `match` (preserves commitment),
`acceptable_adaptation` (justified by cited accessibility, responsive, product,
platform, safety, or user-approved evidence), `missing`, `contradicted`, or
`added_without_approval`. Fidelity is not pixel tracing, but semantic/responsive
translation never authorizes silent recomposition, different type character, or
a second visual direction.

## State and theme matrix

Use one row per semantic family/variant with only applicable states and themes:

| Family / variant | Exemplar | Default | Hover | Pressed / active | Focus-visible | Open / selected | Disabled | Loading / pending | Light | Dark | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

Cells are `verified`, `not_applicable`, `unverified`, or a finding ID (`F-02`).
For native targets, substitute pressed, selected, keyboard/D-pad focus,
VoiceOver/TalkBack, Dynamic Type, and font-scale states.

## Browser-native surface consistency

Include when visible and styled by project authority: keyboard focus ring,
text selection highlight, editable-text caret, link underline thickness and offset,
tabular numerals in changing metrics, and product-owned scrollbars. Visible
focus is mandatory for keyboard-operable web controls; the rest are conditional.
Browser defaults are not automatically defects; this contract
does not require universal custom styling across unsupported or undeclared browsers.

## Finding ledger and post-fix verdict

Use one compact ledger for the entire review:

| ID | Severity | Scope | Family / pattern | State / theme | Authority and evidence | Finding | Required resolution | Verification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

Distinguish authority/exemplar, observed mismatch, evidence certainty (runtime
confirmed vs. source inferred vs. hypothesis), and minimum system fix.
Do not create a second numeric score for this review.

After fixes, re-observe the same decisive routes, viewports, states, themes, and
references, scoring each original finding once:

| Finding ID | Verdict | Evidence | Regression IDs |
| --- | --- | --- | --- |

`Verdict` is `resolved`, `partial`, or `unresolved`. Verification returns to the
original ledger; it does not restart an unbounded review or trust builder claims
without evidence. Log only fix-induced regressions as new IDs. Any P0/P1 with
`partial` or `unresolved` remains blocking; missing post-fix evidence yields
`incomplete` unless a known blocker already forces `blocked`.

## Sign-off status and route integration

Emit exactly one final status:

- `pass`: required scope, state, theme, and runtime evidence is complete and no
  P0/P1 remains unresolved (accepted P2/P3 follow-ups allowed if within policy).
- `blocked`: a confirmed unresolved P0/P1 exists in delivery scope (takes
  precedence even if secondary evidence is missing).
- `incomplete`: no confirmed blocker, but missing authority, surface, runtime,
  state, theme, or platform evidence makes `pass` unsafe. Never promote
  `incomplete` to `pass` merely because automation passed.

Consume host route fields directly: `visual_review_mode=baseline_only` (baseline
critique/shape), `visual_review_mode=before_after` (baseline + final lightweight
gate), `visual_review_mode=final_only` (final gate before delivery),
`final_visual_review_required=true` (mandatory final gate),
`visual_review_blocks_delivery=true` (unresolved blocking severities prevent
completion). Full `system-review` satisfies the final stage only when its scope
and evidence cover the changed surface.

## False-pass guards

None of these alone can produce `pass`: screenshot attachment or capture exit
code; target-size/height/overflow geometry checks; default-state computed styles;
zero CSS/focus/token/detector scanner findings; self-comparison or token-only
checks; reviewing one theme/viewport/idle state while others remain unverified;
automated tests without required visual judgment; shared primitive imports
alone; or visual drift without a confirmed primitive blocker. Stop at the
earliest missing decisive evidence without expanding into unrelated scope.
