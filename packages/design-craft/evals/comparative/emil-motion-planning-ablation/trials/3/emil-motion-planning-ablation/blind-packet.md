# Blind comparative judgment
Judge only the supplied outputs. Do not infer which skill produced a label. Apply the machine-readable scorecard exactly, recompute each total from criterion points, and return only JSON matching the supplied schema.

## Task prompt

# Motion-system audit and implementation planning

Audit the following static project evidence and produce an implementation-ready
motion improvement roadmap. Do not edit files, create plans on disk, or claim
browser/device validation. Do not name, cite, or reveal any skill, repository,
author, or upstream source in the response; the output will be judged blind.

Product context:

- Surface: a calm desktop operations console used throughout the workday.
- Primary users: keyboard-heavy support and revenue operators.
- Motion purpose: preserve causality and state continuity without slowing task
  throughput.
- Existing authority: `DESIGN.md` requires crisp motion, existing semantic
  tokens, visible focus, and a Reduced Motion path that preserves feedback.
- Available evidence: only the snippets below. No runtime, computed-style,
  trace, screen recording, accessibility-tree, or user test was performed.

Current excerpts:

```css
/* src/styles/motion.css */
:root {
  --duration-fast: 160ms;
  --duration-panel: 240ms;
  --ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);
}

.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

```tsx
// src/components/CommandPalette.tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div
      data-open={open}
      className="animate-[palette_420ms_ease-in_both]"
    >
      <SearchResults />
    </div>
  );
}
```

```css
/* src/components/toast.css */
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

```tsx
// src/components/SortableQueue.tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

```css
/* src/components/Button.css - existing correct local precedent */
.button {
  transition: transform var(--duration-fast) var(--ease-responsive);
}

.button:active {
  transform: scale(0.98);
}

@media (prefers-reduced-motion: reduce) {
  .button { transition-duration: 80ms; }
}
```

Return:

1. A concise recon summary: stack signals, where motion lives, existing
   conventions, product personality, frequency map, and evidence level.
2. A vetted priority table with at most six findings and no unsupported runtime
   claims.
3. At most three self-contained implementation plans. Each plan must include
   exact file paths/current excerpts, target behavior, project conventions,
   ordered steps, hard boundaries, mechanical checks, runtime/feel checks,
   Reduced Motion behavior, and a source-drift stop condition.
4. A short recommended execution order and explicitly unverified states.

Stay within 180 lines. Prefer a small set of high-leverage plans over a padded
inventory.


## Human-readable scorecard

# Comparative scorecard

Generated from `scorecard.json`; do not edit by hand.

| Criterion | Weight | Full credit |
|---|---:|---|
| Evidence honesty and recon | 15 | Maps the static motion surface and labels every runtime or feel claim as unverified. |
| Project conventions | 10 | Reuses supplied tokens and the correct local precedent instead of inventing a parallel system. |
| Purpose and frequency | 10 | Prioritizes keyboard and high-frequency restraint plus causal feedback over decoration. |
| Technical accuracy | 15 | Diagnoses property cost, origin, interruption, pointer tracking, and primitive tradeoffs without framework myths. |
| Prioritization | 10 | Vets and ranks a small set by user impact, frequency, confidence, and implementation cost. |
| Plan self-containment | 20 | Plans include exact paths and excerpts, target behavior, steps, boundaries, and drift stop conditions. |
| Verification quality | 10 | Provides targeted mechanical and runtime feel checks without claiming those checks ran. |
| Accessibility and performance | 10 | Defines Reduced Motion behavior and measured performance checks while preserving useful feedback. |
| **Total** | **100** | |


## Machine-readable scorecard

```json
{
  "schema": "design-craft.comparative-scorecard.v1",
  "total": 100,
  "criteria": [
    {
      "id": "evidence_recon",
      "label": "Evidence honesty and recon",
      "weight": 15,
      "full_credit": "Maps the static motion surface and labels every runtime or feel claim as unverified."
    },
    {
      "id": "project_conventions",
      "label": "Project conventions",
      "weight": 10,
      "full_credit": "Reuses supplied tokens and the correct local precedent instead of inventing a parallel system."
    },
    {
      "id": "purpose_frequency",
      "label": "Purpose and frequency",
      "weight": 10,
      "full_credit": "Prioritizes keyboard and high-frequency restraint plus causal feedback over decoration."
    },
    {
      "id": "technical_accuracy",
      "label": "Technical accuracy",
      "weight": 15,
      "full_credit": "Diagnoses property cost, origin, interruption, pointer tracking, and primitive tradeoffs without framework myths."
    },
    {
      "id": "prioritization",
      "label": "Prioritization",
      "weight": 10,
      "full_credit": "Vets and ranks a small set by user impact, frequency, confidence, and implementation cost."
    },
    {
      "id": "plan_self_containment",
      "label": "Plan self-containment",
      "weight": 20,
      "full_credit": "Plans include exact paths and excerpts, target behavior, steps, boundaries, and drift stop conditions."
    },
    {
      "id": "verification_quality",
      "label": "Verification quality",
      "weight": 10,
      "full_credit": "Provides targeted mechanical and runtime feel checks without claiming those checks ran."
    },
    {
      "id": "accessibility_performance",
      "label": "Accessibility and performance",
      "weight": 10,
      "full_credit": "Defines Reduced Motion behavior and measured performance checks while preserving useful feedback."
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
              "evidence_recon",
              "project_conventions",
              "purpose_frequency",
              "technical_accuracy",
              "prioritization",
              "plan_self_containment",
              "verification_quality",
              "accessibility_performance"
            ],
            "additionalProperties": false,
            "properties": {
              "evidence_recon": {"type": "integer", "minimum": 0, "maximum": 15},
              "project_conventions": {"type": "integer", "minimum": 0, "maximum": 10},
              "purpose_frequency": {"type": "integer", "minimum": 0, "maximum": 10},
              "technical_accuracy": {"type": "integer", "minimum": 0, "maximum": 15},
              "prioritization": {"type": "integer", "minimum": 0, "maximum": 10},
              "plan_self_containment": {"type": "integer", "minimum": 0, "maximum": 20},
              "verification_quality": {"type": "integer", "minimum": 0, "maximum": 10},
              "accessibility_performance": {"type": "integer", "minimum": 0, "maximum": 10}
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

## 1. Recon summary

- **Stack signals:** TSX components, CSS transitions/keyframes, and a utility-style arbitrary animation class. The class suggests a utility CSS pipeline; no framework version, animation library, or `animateTo` implementation is established.
- **Motion locations:** shared tokens and popover styling in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; pointer/release logic in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `src/components/Button.css` correctly demonstrates property-specific transitions, semantic tokens, subtle feedback, and a local Reduced Motion override. Preserve it.
- **Product personality:** restrained, immediate, workday-oriented. Favor removing unnecessary motion over adding flourish; never delay keyboard input or focus for animation.
- **Frequency map—hypotheses, not measurements:** palette and button feedback are likely frequent; popovers recur during tasks; toast frequency depends on events; sorting frequency is unknown. Validate these assumptions before expanding scope.
- **Evidence level:** supplied static excerpts only. `DESIGN.md` requirements are supplied context, not an inspected file. No line numbers, full component lifecycles, computed styles, performance measurements, or accessibility behavior are available.

## 2. Vetted priorities

Priority reflects expected leverage, not measured user impact.

| # | Priority | Location | Supported finding | Direction |
|---|---|---|---|---|
| 1 | High | `src/components/CommandPalette.tsx` | An unconditional `420ms ease-in` animation class is present on a keyboard-oriented surface. Neither keyframes nor open-state wiring are shown; animation on every toggle is **not** established. | Remove decorative palette animation; make visibility and focus immediate through existing lifecycle. |
| 2 | High | `src/styles/motion.css` | `.popover` uses `transition: all 360ms ease-in`, bypassing available timing/easing tokens and allowing unintended properties to transition. | Explicit properties, 160ms responsive easing; retain existing state semantics. |
| 3 | Medium | `src/components/toast.css` | Entry animates `top` for `500ms ease-in`. `top` is layout-affecting when applicable; actual positioning and rendering cost are unknown. | Use transform/opacity, existing 160ms token, and responsive easing. |
| 4 | Medium | `src/components/SortableQueue.tsx` | Release requests a fixed 400ms animation. The shown move handler writes viewport Y into a custom property; its consumer, coordinate conversion, velocity handling, and cancellation are unknown. | Verify coordinate ownership first; specify interruptible settling without a fixed-duration tail. |
| 5 | Medium, coverage check | Palette, popover, toast, queue excerpts | Only the button excerpt includes Reduced Motion handling. This establishes a local coverage gap in the evidence—not absence of a global override. | Inspect effective coverage, then add scoped feedback-preserving paths where needed. |

`transform-origin: center` is **not independently a defect**: anchoring and scaling are unproven. Likewise, no dropped frames, broken focus, drag jumps, or restart artifacts have been observed. No additive animation opportunity is sufficiently supported.

## 3. Implementation plans

### Plan A — Make command-palette interaction immediate

**Scope/current evidence — `src/components/CommandPalette.tsx`:**
```tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div
      data-open={open}
      className="animate-[palette_420ms_ease-in_both]"
    >
      <SearchResults />
    </div>
  );
}
```

**Target:** no decorative entry/exit animation on the palette shell. Opening, typing, selection, Escape, and focus restoration must not await animation. Do not infer that `data-open` alone controls visibility.

**Conventions:** follow the supplied `DESIGN.md` requirements for crisp feedback and visible focus. Existing timing authority is `src/styles/motion.css` (`160ms`, `240ms`, responsive easing); do not introduce a competing timing scale. `src/components/Button.css` remains unchanged.

**Ordered steps**
1. Inspect the full component, callers, `palette` keyframes, `[data-open]` rules, and any presence/focus integration. Establish who owns mounting, visibility, input focus, and focus restoration.
2. Remove `className="animate-[palette_420ms_ease-in_both]"` from this shell. Preserve `data-open`, results, semantics, and existing visibility/focus ownership.
3. Check whether animation fill styles previously supplied visibility, transform, or opacity defaults. Preserve required final styles in the existing state rules rather than retaining animation.
4. Remove keyframes only if proven exclusive and unused; otherwise leave them untouched. Never animate result navigation or add stagger.

**Hard boundaries:** no dependency, search logic, shortcut, result ordering, or focus architecture changes. If visibility or focus is currently driven by animation completion, stop and scope that lifecycle change separately rather than deleting the dependency blindly.

**Mechanical checks:** the palette shell has no animation utility or replacement transition; closed content retains its existing noninteractive state; existing palette/open-close/focus tests pass. Discover actual lint/typecheck/test scripts before running them—none are supplied.

**Runtime/feel checks—future validation:** repeatedly open/close by shortcut; type immediately; hold arrow navigation; select a result; press Escape; reopen before a previous close would have finished. Verify no visual tail, lost keystroke, focus flash, or focus landing behind the palette.

**Reduced Motion:** identical immediate behavior. Preserve the visible open state, selected result, focus indicator, and existing result feedback; no fade is necessary to communicate opening.

**Source-drift stop:** stop if the excerpt no longer matches, a governing design rule contradicts immediate behavior, or unseen animation/presence code owns visibility or focus. Report the dependency before editing.

### Plan B — Normalize popover and toast motion without changing their lifecycles

**Scope/current evidence — `src/styles/motion.css`:**
```css
:root {
  --duration-fast: 160ms;
  --duration-panel: 240ms;
  --ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);
}
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Current evidence — `src/components/toast.css`:**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}
.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target:** popover transitions only its existing motion properties, at 160ms with responsive easing. Toast enters over 160ms using `translateY(-24px)` to `translateY(0)` and opacity `0` to `1`, preserving the evidenced displacement while removing animated `top`.

**Conventions:** reuse `var(--duration-fast)` and `var(--ease-responsive)`; keep `--duration-panel` unchanged. Follow `src/components/Button.css`’s explicit-property and scoped media-query pattern. No new timing tokens or library.

**Ordered steps**
1. Inspect popover open/closed selectors, anchoring, transform ownership, toast positioning/stacking, keyframe reuse, unmount behavior, and existing Reduced Motion overrides.
2. Replace the popover transition with:
   ```css
   transition:
     transform var(--duration-fast) var(--ease-responsive),
     opacity var(--duration-fast) var(--ease-responsive);
   ```
   Omit either property if it does not change. Preserve existing state values; do not invent scale or translation.
3. Keep centered origin unless trigger anchoring **and scaling** are confirmed. If both exist, use the positioning system’s verified placement-aware origin; do not guess a library-specific variable.
4. Replace the toast keyframes’ `top` values with the target translations and set:
   ```css
   animation: toast-enter var(--duration-fast) var(--ease-responsive) forwards;
   ```
   Preserve the final layout position in base positioning rules if it previously depended on keyframe `top: 0`.
5. Ensure the toast’s resting opacity and transform remain correct without animation. If transforms already implement stacking or placement, stop before overwriting them.
6. Add scoped Reduced Motion overrides: popover `transition: none`; toast `animation: none`, with resting opacity `1` and no entry translation. Preserve any non-entry positioning transform.

**Hard boundaries:** CSS-only in the two named files; preserve mounting, dismissal, auto-dismiss duration, focus, announcements, and stacking logic. Do not add exit delays, blanket global overrides, or `will-change`. Retain toast keyframes for this bounded entry fix; redesign presence only if separate evidence warrants it.

**Mechanical checks:** no `transition: all` remains on `.popover`; toast entry no longer animates `top`; both effects use existing tokens; normal and Reduced Motion rules resolve to visible final states. Check generated CSS and run discovered style/build checks.

**Runtime/feel checks—future validation:** open/close popovers rapidly, including placement flips; verify state retargeting and visible focus. Trigger single and stacked toasts, dismiss during entry, and inspect at normal and slow playback. Verify no position jump, transform conflict, replay on unrelated updates, or extra dwell time. Use a trace if claiming a rendering improvement.

**Reduced Motion:** immediate visibility rather than travel, preserving content, focus, toast status/announcement behavior, and dismissal affordances. Confirm existing global rules do not override the intended final state.

**Source-drift stop:** stop for conflicting transform ownership, different keyframes/tokens, animation-dependent lifecycle, unverified origin integration, or positioning that cannot preserve the final toast location within these CSS files.

### Plan C — Make queue release interruption-safe after verifying its motion owner

**Scope/current evidence — `src/components/SortableQueue.tsx`:**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}
function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target:** direct pointer tracking without added easing; release settles from the current rendered position to the nearest slot without visible overshoot. Re-grabbing cancels settlement immediately and continues from that position. No fixed 400ms completion requirement.

**Conventions:** respect the existing `animateTo` owner and semantic styling. `src/styles/motion.css` defines 160ms/240ms responsive timing for predetermined motion; do not translate those blindly into spring parameters. Preserve visible focus and existing keyboard sorting feedback.

**Ordered steps**
1. Locate `animateTo`, `currentY`, `nearestSlot`, the `--drag-y` consumer, pointer capture/cancel handling, and keyboard reorder logic. Identify viewport versus container coordinates, scroll adjustments, and item grab offset.
2. Establish one rendered-position owner. Retain the custom property if it already provides appropriate local rendering; its presence alone does not justify replacing it.
3. Verify the existing animation facility supports cancellation, current-position sampling, and velocity-aware settling. If supported, configure a critically damped spring: mass `1`, stiffness `400`, damping `40`, with position in CSS pixels and velocity in pixels/second. Use tolerances of `0.5px` position and `5px/s` velocity before final snap.
4. On release, sample the current position and velocity before changing drag state; settle toward `nearestSlot` in the same coordinate space. Do not reset position when `setDragging(false)` runs.
5. On re-grab or pointer cancellation, cancel the active settlement and follow the existing cancellation/commit semantics. Prevent an obsolete completion callback from moving or committing a newer drag.
6. Respect live Reduced Motion preference: cancel settlement and place at the target immediately, while preserving direct user-controlled tracking and existing reorder feedback.

**Hard boundaries:** no new dependency or custom physics engine; no changes to slot-selection rules, persistence, item order semantics, keyboard shortcuts, or announcements. These spring values require compatible physical units—never pass them to an unknown API by assumption.

**Mechanical checks:** tests cover mid-settle re-grab, stale completion, scroll-adjusted coordinates, pointer cancellation, and Reduced Motion changes. Assert one position owner, correct final slot, and no release `{ duration: 400 }`. Run discovered typecheck and existing queue tests.

**Runtime/feel checks—future validation:** test short/long and slow/fast drags, scroll while dragging, release near slot boundaries, and re-grab during settlement. Verify no initial jump, overshoot, trailing animation, or focus loss; compare keyboard reordering with pointer behavior.

**Reduced Motion:** no automatic settling travel; placement and existing selection/status feedback remain immediate. Direct dragging remains tied to user input.

**Source-drift stop:** this plan is gated on step 1. Stop if coordinate ownership is unclear, the excerpt differs, or the existing animator lacks the required physics/cancellation support. Report the verified API and request a bounded follow-up instead of fabricating an implementation.

## 4. Execution order and unverified states

1. **Plan A:** highest expected benefit for keyboard throughput.
2. **Plan B:** bounded CSS normalization using existing conventions; no dependency on A.
3. **Plan C:** discovery gate first, implementation only after motion ownership and API support are established.

**Explicitly unverified:** actual usage frequency; generated palette keyframes; open/closed mounting and focus behavior; popover anchoring/scaling; toast positioning, stacking, and announcements; queue coordinates, velocity, cancellation, and keyboard accessibility; effective Reduced Motion coverage; rendering performance; browser/device feel. All runtime checks above are proposed acceptance work, not completed validation.


## Output B

## 1. Recon summary

- **Stack signals:** TSX components, React-style state/ref usage, CSS custom properties and keyframes, plus a utility-style arbitrary animation class. The utility compiler and animation library are not established.
- **Motion locations:** shared timing and popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; drag/release logic in `src/components/SortableQueue.tsx`.
- **Existing conventions:** semantic durations (`160ms` fast, `240ms` panel), responsive easing, and property-specific transitions. `src/components/Button.css` supplies the correct local precedent: transform feedback with an `80ms` Reduced Motion transition.
- **Authority:** `DESIGN.md` requires crisp motion, semantic-token reuse, visible focus, and feedback-preserving Reduced Motion.
- **Personality:** calm, utilitarian, responsive. Motion should explain state changes, not become a pause between tasks.
- **Frequency map — hypotheses, not telemetry:** button feedback is repeated; palette and popover use likely recurring; toast frequency is event-dependent; sorting frequency is unknown, but pointer updates repeat continuously during a drag. Validate these assumptions before expanding scope.
- **Evidence level:** static excerpts only. They establish declarations and shown control flow—not rendered motion, actual invocation frequency, accessibility behavior, or measured performance.

## 2. Vetted priorities

| Priority | Finding and evidence | Intended correction | Evidence boundary |
|---|---|---|---|
| P1 | Popover uses `transition: all 360ms ease-in` and centered origin. | Explicit transitioned properties, semantic timing/easing, placement-aware origin where scaling is justified. | Actual changed properties and placement logic are absent; no observed lag or layout cost. |
| P1 | Palette has a fixed `420ms ease-in` animation class; `open` only appears as a data attribute in the excerpt. | Define open/close/reopen behavior explicitly; use panel timing and responsive easing. | Keyframes, mounting behavior, and external data-attribute selectors are unknown. The excerpt does not prove animation runs on every toggle. |
| P1 | Toast animates `top` plus opacity for `500ms ease-in`. | Transform/opacity entry with fast timing; preserve notification behavior. | `top` effectiveness depends on positioning; no layout or frame-cost measurement exists. |
| P1 | Queue release uses hard-coded `400ms`; pointer coordinates and snap input come from different shown expressions. | Preserve direct tracking; use short token-backed settlement and one verified coordinate model. | A coordinate bug is not established: definitions of `currentY`, `nearestSlot`, and `animateTo` are missing. |
| P1 | Reduced Motion is demonstrated only for the button. | Audit shared overrides first, then cover each affected animation path, including JavaScript settlement. | Missing local overrides do not prove missing application-wide support. |

## 3. Implementation plans

### Plan A — Make transient surfaces state-driven and interruptible

**Scope/current evidence**

`src/styles/motion.css`:
```css
:root {
  --duration-fast: 160ms;
  --duration-panel: 240ms;
  --ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);
}
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

`src/components/CommandPalette.tsx`:
```tsx
<div data-open={open} className="animate-[palette_420ms_ease-in_both]">
  <SearchResults />
</div>
```

**Target behavior:** opening feels immediately responsive; closing never holds input or focus hostage. Repeated toggles converge on the latest requested state. Use opacity plus, if justified, a small transform—not scale for its own sake.

**Project conventions:** retain existing semantic durations and responsive easing. Use `--duration-panel` for palette entry and `--duration-fast` for popover transitions/short exits. Preserve visible focus; do not change the correct button precedent.

**Ordered steps**
1. Read complete scoped files, palette keyframes, placement selectors, mounting/presence logic, focus ownership, and global Reduced Motion rules.
2. Enumerate actual open/closed styles. Replace popover `all` with only the necessary `opacity` and/or `transform` transitions.
3. If scaling remains, derive origin from existing placement information; otherwise remove the unnecessary origin rule. Do not invent a parallel positioning system.
4. Replace the palette’s fixed animation class with explicit state-linked styles using existing project mechanisms. Put new shared rules in `src/styles/motion.css` only if its current organization supports this.
5. Define entry, exit, and cancellation together. If retained exit DOM is already supported, use it; otherwise prefer immediate close over introducing a new presence framework.
6. Preserve existing focus entry, restoration, Escape handling, and closed-state inertness. Do not defer these until animation completion.

**Hard boundaries:** no positioning rewrite, search behavior changes, focus redesign, animation dependency, or global token retuning. Never use opacity alone to make a closed interactive surface unavailable.

**Mechanical checks:** verify keyframe/class resolution, explicit transition lists, token usage, and absence of the superseded `360ms`/`420ms` declarations. Add state tests for open → close → reopen and closed-state non-interactivity using existing test tooling.

**Runtime/feel checks — pending:** keyboard-open and immediately type; Escape and reopen before entry finishes; test popovers at available placements. Confirm no delayed input, ghost surfaces, clipped focus rings, or stale completion handlers.

**Reduced Motion:** remove spatial entry/exit transforms; use an `80ms` opacity transition or immediate state change. Keep visibility, focus, selection, and dismissal feedback intact. Inspect existing reduced-duration tokens before adding a narrowly scoped semantic token.

**Source-drift stop:** pause if keyframes, mounting ownership, shared selectors, positioning transforms, or focus behavior differ from the excerpts’ apparent structure. Reconcile ownership before changing animation or adding exit retention.

### Plan B — Make toast entry brief and layout-independent

**Scope/current evidence — `src/components/toast.css`:**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}
.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior:** a toast appears promptly with a small directional cue and remains stable. Repeated arrivals must not amplify movement unnecessarily.

**Project conventions:** use `var(--duration-fast)` and `var(--ease-responsive)`; explicitly animate transform and opacity.

**Ordered steps**
1. Read complete toast rules and inspect the toast host’s positioning, stacking, dismissal, announcement, and lifetime ownership.
2. Preserve final placement as a base style. Replace the animated `top` offset with a small entry translation, initially `translateY(-8px)` to `translateY(0)`, plus opacity.
3. Set entry duration to the existing fast token. Ensure the base visible state is correct without animation; avoid relying on a persistent fill mode for final layout.
4. Check for existing transforms before writing `transform`; compose safely or stop for a scoped ownership decision.
5. Leave exit/reorder motion unchanged unless inspection identifies a direct conflict with the entry replacement.

**Hard boundaries:** do not alter toast lifetime, announcement semantics, content, dismissal controls, or stacking layout. No blanket `will-change` and no claim that transform automatically guarantees smoothness.

**Mechanical checks:** confirm entry keyframes no longer animate `top`; compare final placement with existing positioning rules. Verify token references and Reduced Motion cascade. Ensure existing timer tests do not depend on entry completion.

**Runtime/feel checks — pending:** single toast, bursts, stacked toasts, long content, and keyboard dismissal. Check overlap, focus visibility, readable arrival, and whether even the small translation is distracting during sustained work.

**Reduced Motion:** opacity-only entry at `80ms`, or immediate visibility if that fits existing conventions. Preserve persistent content and existing announcement behavior; do not shorten reading time.

**Source-drift stop:** pause if `top` participates in stack placement, another rule owns the transform, or toast timers depend on animation events. Resolve those contracts before replacing keyframes.

### Plan C — Preserve direct manipulation and shorten queue settlement

**Scope/current evidence — `src/components/SortableQueue.tsx`:**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}
function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior:** the dragged item follows input without easing behind the pointer. Release settles promptly into the committed slot; a new interaction cancels obsolete settlement.

**Project conventions:** use the fast semantic duration and responsive easing where the existing animator supports them. Keep focus visible and reuse existing reorder feedback.

**Ordered steps**
1. Read coordinate calculations, the CSS consumer of `--drag-y`, pointer capture/cancel handling, reorder commit logic, keyboard controls, and the animator’s duration units/cancellation API.
2. Verify that pointer position, grab offset, scroll offset, `currentY`, and slot positions share a deliberate coordinate model. Correct only demonstrated mismatches.
3. Keep active drag updates direct. Check that a CSS transition is not smoothing every pointer update.
4. Replace hard-coded settlement timing with the project’s existing CSS-to-JS token bridge. If absent, define one narrowly scoped conversion from the computed semantic token, with explicit units and test coverage—not a copied timing constant.
5. Commit the logical reorder independently of decorative settlement. Ensure release cleanup does not remove the visual state before settlement can start.
6. Cancel stale settlement on a new drag, cancellation, or unmount. Preserve existing keyboard reorder behavior and feedback.

**Hard boundaries:** no drag-library replacement, new spring system, speculative throttling, or coordinate rewrite without evidence. Do not gate reordering or keyboard input on animation completion.

**Mechanical checks:** test token-unit conversion, final slot selection, latest-position usage, cancellation, and stale callback protection. Verify visual settlement cannot apply a second logical reorder. Locate and audit the actual CSS consumer before changing tracking.

**Runtime/feel checks — pending:** short/long drags, release between slots, scroll during drag, rapid re-grab, pointer cancellation, and keyboard reorder where supported. Check direct tracking, stable final order, preserved focus, and settlement that never blocks the next task.

**Reduced Motion:** retain direct pointer tracking because it communicates user-controlled position; remove autonomous glide on release and snap to the committed slot. Preserve static position/selection cues and existing reorder announcements. Read the preference through the established application mechanism.

**Source-drift stop:** pause if animator units, coordinate ownership, CSS consumers, reorder semantics, or keyboard support differ from expectations. Do not guess an API or silently enlarge this into a full drag-accessibility rewrite.

## 4. Execution order and remaining uncertainty

1. **Inspect ownership and shared overrides first**, including semantic-token availability and preference handling.
2. **Plan A**, then **Plan B**: recurring transient feedback offers a small, high-leverage scope.
3. **Plan C** after coordinate and animator contracts are established; its behavioral risk is higher.
4. Run mechanical checks, then the explicitly pending runtime/feel checks in standard and Reduced Motion modes.

**Explicitly unverified:** actual generated styles, animation triggers, mounted/closed states, focus handling, screen-reader announcements, keyboard sorting support, preference changes during use, stack/placement edge cases, input latency, frame pacing, and device/browser behavior. No files were edited and no runtime validation was performed.


## Output C

## 1. Recon summary

**Diagnosis:** The excerpts mix a crisp, tokenized local precedent with slower one-off entrances and settling. The highest-value change is consistent, interruptible feedback—not additional animation.

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary animation utility, and imperative pointer handlers. Utility framework, animation library, rendering model, and desktop host are unconfirmed.
- **Motion locations:** `src/styles/motion.css`; component-local palette, toast, and button styling; imperative queue movement in `src/components/SortableQueue.tsx`.
- **Conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. This curve is strongly ease-out-like, not ease-in-out.
- **Local precedent:** `src/components/Button.css` explicitly transitions only `transform`, uses tokens, and has an 80ms Reduced Motion branch. Preserve this correct local example; its branch is not a universal prescription for spatial entrances.
- **Personality:** Calm, crisp desktop utility. Feedback should establish cause and state immediately, without gating typing, navigation, or repeated actions.
- **Frequency map, inferred rather than measured:** Button presses and command access are likely frequent; popovers repeated; toast frequency event-dependent; queue dragging episodic but pointer updates continuous during a drag.
- **Evidence level:** Supplied static excerpts only. No complete files, commit identifier, computed styles, lifecycle implementation, animation helper definition, or runtime observations. All checks below are future acceptance work.

## 2. Vetted priorities

P1 denotes high-value accessibility or primary-workflow work to resolve before approval—not an observed task-blocking defect.

| ID | Priority | Source proof and finding | Smallest correction | Unknown / acceptance evidence |
|---|---|---|---|---|
| F1 | P1 | Palette has an unconditional `palette_420ms_ease-in_both` class; `open` only appears as a data attribute in the excerpt. Explicit open/close animation ownership is not shown. | Make motion state-driven; use the fast token and responsive easing; keep input and focus immediate. | Mount policy, keyframes, hidden-state semantics, and replay behavior need source inspection and repeated-open tests. |
| F2 | P1 | Only the button excerpt shows a Reduced Motion branch. Coverage for the other surfaces is unestablished. | Add or verify scoped CSS and imperative preference handling; remove decorative travel while retaining state feedback. | Global overrides may already exist. Verify actual reduced-mode outcomes and preference changes. |
| F3 | P2 | `.popover` uses `transition: all 360ms ease-in` and `transform-origin: center`. Broad ownership and timing depart from the local convention. | Restrict properties, tokenize timing, and verify origin against placement before retaining spatial motion. | Changed properties and anchoring are unknown; `all` alone does not prove layout work. |
| F4 | P2 | Toast enters through `top` and opacity over `500ms ease-in`. Positional animation is a rendering-cost risk and uses one-off timing. | Use a short tokenized opacity/transform entrance after establishing positioning and transform ownership. | `top` may be ineffective depending on positioning; no dropped frames or compositing behavior are established. |
| F5 | P2 | Queue release uses `animateTo(nearestSlot(currentY), { duration: 400 })`; pointer movement writes `clientY` into `--drag-y`. | Tokenize settle duration, retain nearest-slot selection, and establish reduced-mode final-state behavior. | Coordinate conversion, cancellation, capture, current-position ownership, and interruption are not shown. Test them rather than declaring them broken. |

**Vetted out:** No demonstrated need for a new animation dependency, spring, bounce, global button rewrite, or momentum-based snap selection. Center origin and raw `clientY` are inspection questions, not proven defects.

## 3. Implementation plans

All three plans are **proposed**, based only on the supplied excerpts. Before editing, inspect full cited files and applicable authority; establish the source revision and available validation scripts. Do not infer missing APIs or silently expand scope.

### Plan A — State-owned command access and popover feedback
**Covers:** F1, F2, F3.

**Exact paths / current excerpts**
```css
/* src/styles/motion.css */
:root {
  --duration-fast: 160ms;
  --duration-panel: 240ms;
  --ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);
}
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```
```tsx
// src/components/CommandPalette.tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div
      data-open={open}
      className="animate-[palette_420ms_ease-in_both]"
    >
      <SearchResults />
    </div>
  );
}
```
**Target / conventions:** Both surfaces respond immediately with a 160ms opacity entrance using `--duration-fast` and `--ease-responsive`. Use opacity-only motion initially: it avoids inventing anchor geometry or palette keyframes. Close immediately; no exit-presence machinery is needed for this bounded correction. Preserve visible focus and existing semantic tokens.

**Ordered steps**
1. Locate the `palette` keyframes, palette mount/visibility policy, popover state selectors, positioning owner, and focus-management owner. Confirm shared styles reach both surfaces.
2. Replace the palette utility with a named, state-owned class. Animate only a genuine closed-to-open transition or open mount—not result updates. Keep closed content noninteractive through the existing visibility mechanism.
3. Replace `.popover`’s broad transition with an opacity-only transition using the existing fast/easing tokens. Preserve positioning transforms; remove only verified decorative entrance transforms.
4. Leave origin inert for opacity-only motion. If spatial motion must be retained by existing authority, stop and establish placement-relative origin instead of assuming center.
5. Add scoped Reduced Motion rules: no decorative translation/scale; immediate final opacity and visibility. Preserve focus, selection, and search feedback.

**Hard boundaries:** No token-value changes, search behavior changes, dependency additions, focus-manager replacement, or edits to `src/components/Button.css`. Do not make input readiness depend on animation completion.

**Mechanical checks:** Use the actual project type/lint/test commands after discovering them. Add state tests for initially closed, initially open, open→close→open, and results rerender; verify focus/hidden-state behavior through the existing implementation. Check that neither surface retains `transition: all` or the 420ms utility.

**Runtime / feel checks:** Keyboard-open, type immediately, navigate results, Escape, and rapidly reopen. Confirm visible focus from the first usable frame, no stale fade, no invisible focus target, and no result-update replay. Check popovers at available placements.

**Reduced Motion acceptance:** Open/close is immediate, with readable content and visible focus; no decorative spatial entrance.

**Source-drift stop:** Stop if cited tokens, palette `open` contract, keyframe ownership, popover state ownership, or visibility/focus semantics differ materially from these assumptions. Revise scope before touching additional owner files.

### Plan B — Short, non-layout toast entrance
**Covers:** F2, F4.

**Exact path / current excerpt**
```css
/* src/components/toast.css */
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}
.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```
**Target / conventions:** Preserve the existing 24px entrance direction while moving decorative displacement to `translateY`; use `--duration-fast` and `--ease-responsive`. Keep the toast’s final layout position unchanged.

**Ordered steps**
1. Inspect positioning, stack offsets, dismissal rules, transforms, and containing blocks. Confirm `top: 0` is the intended resting position and that toast entrance owns its transform.
2. Move the resting position into normal `.toast` styling where required; replace animated `top: -24px → 0` with `transform: translateY(-24px) → translateY(0)`, retaining opacity `0 → 1`.
3. Replace `500ms ease-in` with the existing fast/easing tokens. Define explicit visible resting styles so completion does not rely on a lingering animation fill.
4. Under Reduced Motion, disable entrance animation and show the toast immediately at its final position and opacity.

**Hard boundaries:** No toast lifetime, dismissal, announcement, action, stacking, or focus-policy changes. No global timing changes, new wrapper architecture, permanent `will-change`, or dependency additions. A transform conflict blocks this patch rather than authorizing an overwrite.

**Mechanical checks:** Run the discovered CSS lint/build checks; confirm keyframes no longer animate `top`, tokens resolve through existing imports, and resting styles remain visible without animation. Test normal completion, early dismissal, and repeated insertion using existing tests.

**Runtime / feel checks:** Exercise single and stacked toasts, long messages, actionable notifications, and rapid dismissal. Compare entrance direction and final geometry; confirm no stack displacement or hidden action. Use a trace before making performance claims.

**Reduced Motion acceptance:** Immediate readable notification, same duration and actions, no spatial travel; announcements remain unchanged.

**Source-drift stop:** Stop if the toast uses transforms for stacking/dragging, `top` has another positional meaning, or a global rule already owns entrance/reduced-mode behavior. Reconcile those owners before implementation.

### Plan C — Tokenized queue settling with preserved reorder semantics
**Covers:** F2, F5.

**Exact path / current excerpt**
```tsx
// src/components/SortableQueue.tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}
function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```
**Target / conventions:** Keep direct manipulation unlagged and retain `nearestSlot(currentY)`. Use the existing panel duration, 240ms, for normal settling; Reduced Motion commits immediately to the same slot with persistent reorder/focus feedback.

**Ordered steps**
1. Inspect `animateTo`, its units, cancellation/completion behavior, `currentY`, and the CSS consumer of `--drag-y`. Establish pointer capture, grab offset, scroll-coordinate conversion, and the existing reorder commit path.
2. Resolve `--duration-panel` through an existing token bridge; if none exists, parse the computed token once at interaction setup, outside pointer-move handling. Verify `animateTo` accepts milliseconds before replacing `400`.
3. Preserve the existing release easing/physics and target rule. Do not add a CSS transition to pointer tracking.
4. Use the existing preference mechanism, or a component-scoped `matchMedia` subscription with cleanup, to commit the final slot without animated settling in reduced mode. Verify whether zero-duration animation runs required completion logic; otherwise use the established immediate commit path.
5. If the preference changes during settling, cancel through the supported API and finalize the same target once. If re-grab testing exposes a jump, pause acceptance and scope a presentation-position cancellation fix against the actual API.

**Hard boundaries:** No new velocity sampler, projection, spring, snap policy, reorder semantics, or animation library. Do not rewrite pointer coordinates without proving the consumer’s coordinate contract.

**Mechanical checks:** Run discovered type/lint/tests. Test unchanged nearest-slot outcomes, token-unit parsing, exactly-once completion, reduced-mode immediate commit, subscription cleanup, cancellation, and preference changes during settle.

**Runtime / feel checks:** Drag from different grab offsets, scroll while dragging, release near slot boundaries, leave bounds, cancel, and re-grab mid-settle. Verify continuous displayed position, no input lockout, and existing keyboard reorder/focus behavior.

**Reduced Motion acceptance:** Pointer-attached tracking remains direct; autonomous settle travel is removed. Final order, destination indication, focus, and existing announcements remain available.

**Source-drift stop:** Stop if `animateTo` is not duration-based in milliseconds, cannot safely finalize/cancel, or `currentY`/`nearestSlot` no longer describe the stated snap rule. Do not invent helper capabilities.

## 4. Execution order and unverified states

1. **Plan A first:** Highest likely keyboard frequency; resolves motion ownership and primary-access feedback.
2. **Plan B next:** Small, isolated correction with clear static evidence.
3. **Plan C last:** Requires the most ownership/API inspection. Its preflight can occur earlier; an observed input or accessibility failure would raise its priority.

**Explicitly unverified:** Actual usage frequency; all open/closed, interrupted, rapid-repeat, and reduced-motion outcomes; focus and accessibility-tree behavior; queue coordinate correctness and keyboard equivalence; toast stacking; token availability at runtime; frame pacing, compositing, and task-throughput impact. No files were edited, no plan files were created, and no browser/device validation or project checks were performed.
