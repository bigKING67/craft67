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

- **Stack signals:** React/TSX, CSS custom properties, CSS keyframes/transitions, and an arbitrary-value animation class. The utility framework and `animateTo` implementation are not established.
- **Motion locations:** shared motion CSS; component-local palette animation, toast CSS, and queue pointer/release handlers.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. The button demonstrates explicit property targeting, token reuse, and an 80ms Reduced Motion override.
- **Authority:** `DESIGN.md` requires crisp motion, semantic tokens, visible focus, and Reduced Motion feedback. Its full contents are not supplied.
- **Product personality:** quiet, responsive, workday-long utility. Motion should explain changes rather than decorate them; input and focus must not wait for animation.
- **Frequency map — planning assumptions, not measurements:** palette and buttons are likely frequent; popovers recur during contextual work; toasts are event-driven; queue reordering is task-dependent, with pointer updates occurring continuously during a drag.
- **Evidence level:** static excerpts only. Declared timing and properties are observable; actual animation playback, performance, focus behavior, and user impact are not.

## 2. Vetted priorities

| Priority | Finding supported by excerpts | Recommended disposition |
|---|---|---|
| P1 | `.popover` uses `transition: all 360ms ease-in`, bypassing shared timing/easing tokens and permitting unintended property transitions. | Use an explicit property list, shared tokens, and an anchor-aware origin where scaling is actually used. |
| P1 | Palette declares `420ms ease-in`; `data-open` is present but no open/close animation binding is shown. | Establish lifecycle and state gating before replacing timing. Do not assume the class responds to `open`. |
| P1 | Toast animates `top` for 500ms with `ease-in`. Whether `top` affects its layout depends on positioning not supplied. | Use a short transform/opacity entry after checking placement and transform ownership. |
| P1 | No Reduced Motion handling is shown for the popover, palette, toast, or queue. The button has a local override. | Add explicit coverage; absence in these snippets does **not** prove absence project-wide. |
| P2 | Queue release passes a fixed `duration: 400`; pointer handling writes raw `clientY`, but its consumer and coordinate conversion are absent. | Audit coordinate ownership and cancellation, then shorten the release settle without filtering direct manipulation. |

P1/P2 indicate implementation priority, not verified severity.

## 3. Implementation plans

### Plan A — Shared timing and popover state transitions

**Files and current excerpts**

`src/styles/motion.css`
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

**Target behavior:** a popover opens promptly from its trigger relationship and closes without delaying the next action. Initial candidate: 160ms responsive entry, opacity plus at most a small translation or scale—not all three by default.

**Project conventions:** retain existing token names and values. Follow the explicit-property precedent in `src/components/Button.css`:
```css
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

**Ordered steps**
1. Inspect full shared CSS, token overrides, popover consumers, placement metadata, and existing state selectors before changing declarations.
2. Identify positioning transforms and mount/unmount behavior. Reuse existing open/closed selectors; do not invent a second state owner.
3. Replace `all` with only the properties whose endpoints are intentionally defined. Use `--duration-fast` and `--ease-responsive`.
4. If scaling is retained, derive origin from existing placement metadata. Otherwise remove the irrelevant origin rather than adding placement infrastructure.
5. Add scoped Reduced Motion rules and verify that closed content cannot retain keyboard interaction.

**Hard boundaries:** no global token retiming, positioning rewrite, focus-style changes, or broad shared-selector changes without checking all consumers. Do not overwrite a positioning transform.

**Mechanical checks:** shared tokens resolve through the actual import chain; `.popover` no longer transitions `all`; state endpoints and Reduced Motion overrides survive the cascade; tests cover rapid open/close and closed-state interaction.

**Runtime/feel checks — to perform:** open at each supported placement; reverse mid-transition; dismiss with Escape and outside interaction; confirm focus return and visible focus immediately. Check that content feels attached to its trigger, not floating in late.

**Reduced Motion:** remove animated spatial travel; use an opacity-only transition of at most 80ms or immediate visibility. Preserve final positioning, focus, and state feedback.

**Source-drift stop:** stop if the full stylesheet changes token meaning, `.popover` serves unrelated surfaces, or placement/state ownership differs from these assumptions. Re-scope before editing.

### Plan B — Palette lifecycle and toast entry

**Files and current excerpts**

`src/components/CommandPalette.tsx`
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

`src/components/toast.css`
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior:** palette entry establishes context without delaying typing; toast entry signals a new event without a long slide. Starting candidates: palette 160ms, with the existing 240ms panel token reserved for a demonstrably larger transition; toast 160ms with 4–8px translation and opacity.

**Project conventions:** reuse existing timing/easing tokens and the established stylesheet/utility mechanism. Avoid replacing one hard-coded utility with another. Palette keyframe location and animation styling ownership must be discovered, not assumed.

**Ordered steps**
1. Locate `palette` keyframes, animation utilities, palette mounting/closing logic, and toast positioning/stacking styles. Check existing Reduced Motion coverage.
2. Bind palette entry to the actual opening lifecycle. Keep results updates from replaying entry; ensure initially closed content is not exposed.
3. Replace palette timing/easing with token-based styling. Preserve its existing spatial pattern only if it supports continuity; remove large travel or overshoot if found.
4. In toast CSS, retain static placement and replace animated `top` endpoints with transform/opacity endpoints. Resolve any transform conflict before proceeding.
5. Check whether `forwards` is needed; prefer explicit stable resting styles where compatible with the existing lifecycle.
6. Add state and Reduced Motion tests without changing announcement or dismissal semantics.

**Hard boundaries:** do not add an exit animation merely for symmetry; do not delay focus, typing, toast actions, or dismissal. Do not change toast lifetime, live-region behavior, or stacking ownership as part of motion cleanup.

**Mechanical checks:** palette keyframes resolve in the built CSS; animation is state/lifecycle-gated; rerendering results does not retrigger entry; toast keyframes no longer animate `top`; resting styles remain correct when animation is disabled.

**Runtime/feel checks — to perform:** invoke palette by keyboard, type immediately, update results, close, and reopen rapidly. Check focus containment/return against existing behavior. Trigger stacked toasts and act on or dismiss one during entry; inspect placement and readability.

**Reduced Motion:** remove entry translation/scale; use opacity at most 80ms or immediate display. Keep palette focus and toast feedback intact; disabling animation must not leave either surface transparent.

**Source-drift stop:** stop if palette keyframes are shared, opening is controlled elsewhere, toast transforms own stacking, or a motion library already orchestrates these elements. Update the ownership plan before replacing styles.

### Plan C — Direct queue manipulation and release settling

**File and current excerpt**

`src/components/SortableQueue.tsx`
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior:** direct movement tracks input without decorative easing; release makes the selected slot clear and settles promptly. Starting settle candidate: 160ms responsive interpolation, with no bounce. This is a tuning proposal, not a measured optimum.

**Project conventions:** reuse semantic timing rather than adding a second JS timing vocabulary. First verify `animateTo` units and easing support; use the project's existing CSS-to-JS token mechanism if available.

**Ordered steps**
1. Inspect `--drag-y` consumers, `currentY` updates, coordinate conversions, `nearestSlot`, `animateTo`, pointer capture/cancel handling, and keyboard reorder behavior.
2. Verify pointer and slot coordinates share an explicit space, including scrolling and grab offset. Do not treat raw `clientY` as a proven bug.
3. Preserve unfiltered direct manipulation. Avoid transitions on the actively dragged position.
4. Replace the fixed settle duration through the established token bridge. Ensure slot selection and committed order are consistent with the endpoint.
5. Cancel or retarget an in-flight settle when a new drag begins; prevent stale completion callbacks from overwriting newer state.
6. Implement Reduced Motion at the animation invocation boundary, including safe interruption if the preference changes during settling.

**Hard boundaries:** no speculative throttling, spring system, reorder-algorithm rewrite, or coordinate rewrite without evidence. Do not invent keyboard reordering semantics; any missing keyboard path is a separate accessibility task.

**Mechanical checks:** test coordinate conversion, destination selection, interrupted settles, pointer cancellation, and stale callbacks. Verify duration units, token resolution, preference handling, and identical final order in normal/reduced modes.

**Runtime/feel checks — to perform:** drag short and long distances, scroll while dragging, release between slots, cancel, and immediately re-grab. Verify no release jump or lingering animation; test existing keyboard reorder and focus retention.

**Reduced Motion:** retain input-driven movement so dragging remains understandable; remove post-release spatial interpolation and snap to the chosen slot. Preserve selection, focus, and existing completion feedback.

**Source-drift stop:** stop if `animateTo` uses different units, owns state commits, already handles preferences, or the supplied handlers omit a separate drag controller. Resolve that contract before altering release behavior.

## 4. Execution order and unverified states

1. **Confirm full-file ownership and authority**, then implement Plan A without changing global token values.
2. **Implement Plan B**, palette first for keyboard-heavy workflows, then toast entry.
3. **Implement Plan C** after resolving coordinates, animation contracts, and interruption semantics.

**Explicitly unverified:** actual animation playback, computed styles and cascade, mounted/hidden states, focus behavior, accessibility exposure and announcements, Reduced Motion coverage outside these excerpts, layout/paint cost, frame pacing, pointer/touch behavior, frequency of use, and perceived responsiveness. All runtime/feel checks above are proposed acceptance work—not completed validation.


## Output B

## 1. Recon summary

- **Stack signals:** React-style TSX, CSS transitions/keyframes, an arbitrary animation utility, and imperative pointer handlers. Utility framework and `animateTo` implementation are unidentified.
- **Motion locations:** shared tokens and popover rules in `src/styles/motion.css`; local palette, toast, queue, and button code.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `src/components/Button.css` correctly uses explicit properties and semantic tokens, with an 80ms Reduced Motion override. Preserve it.
- **Product personality:** quiet, crisp, workday tooling. Favor immediate keyboard response, restrained transient feedback, and continuous direct manipulation—not decorative entrances.
- **Frequency map, inferred rather than measured:** palette and buttons likely frequent; popovers recurring; toasts event-dependent; sorting workflow-dependent. No daily counts are available.
- **Evidence level:** static excerpts only. Findings establish declarations and missing local evidence, not actual latency, dropped frames, broken focus, or globally absent accessibility support.

## 2. Vetted priorities

Priority reflects expected leverage for this product, not measured runtime severity.

| Priority | Location | Supported finding | Recommended action |
|---|---|---|---|
| P1 | `src/components/CommandPalette.tsx` | Unconditional `palette_420ms_ease-in_both` declaration on a keyboard-oriented surface; no animation binding to `open` is shown. Keyframes and mounting behavior are unknown. | Remove wrapper animation; preserve immediate visibility and focus behavior. |
| P1 | `src/styles/motion.css` | `.popover` uses `transition: all 360ms ease-in`, bypassing existing timing conventions and potentially transitioning unrelated properties. | Explicit opacity/transform transitions using fast/responsive tokens. |
| P1 | `src/components/toast.css` | Entry animates `top` over 500ms with `ease-in`. Positional animation can incur layout work; actual cost is unmeasured. | Use a short transform/opacity entry with existing tokens. |
| P2 | `src/components/SortableQueue.tsx` | Release requests a fixed `duration: 400`; cancellation, current-position handoff, and velocity handling are not shown. | Verify the helper, then establish interruption-safe release behavior without changing slot selection. |
| P2 | Palette, popover, toast, queue excerpts | No local Reduced Motion path is shown for these surfaces; only the button demonstrates one. Global coverage is unknown. | Verify the cascade and JS preference handling; add explicit, feedback-preserving paths where needed. |

`transform-origin: center` is **not independently a defect** without evidence of scaling and trigger anchoring. Likewise, `--drag-y` alone does not establish expensive descendant invalidation. Neither warrants a speculative rewrite.

## 3. Implementation plans

### Plan 1 — Make command access immediate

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

**Target:** no timed entrance or exit on the palette wrapper, regardless of input modality. Search, selection, and focus respond without waiting for motion.

**Project conventions:** honor `DESIGN.md`’s crisp motion and visible focus requirements. Existing tokens are 160ms/240ms with `cubic-bezier(0.23, 1, 0.32, 1)`, but this high-frequency surface needs no replacement animation. Leave `src/components/Button.css` unchanged.

**Ordered steps:**
1. Inspect the `palette` keyframes, `data-open` styles, mounting owner, and focus lifecycle before editing. Determine whether animation fill currently supplies essential visibility.
2. Remove `className="animate-[palette_420ms_ease-in_both]"`; retain `data-open`, markup, and `SearchResults`.
3. Preserve the existing open/closed state mechanism. If removing animation exposes a dependency on its final frame, stop and specify the required static state rules before proceeding.
4. Remove a keyframe definition only if its exact location and lack of other consumers are established; otherwise leave it alone.

**Hard boundaries:** no focus-system rewrite, search changes, result stagger, replacement fade, new dependency, or global animation override. Do not assume `data-open` itself hides content.

**Mechanical checks:** confirm the utility is absent; inspect all palette animation selectors and event callbacks; use existing declared typecheck/lint/test scripts. Add or run lifecycle tests proving removal does not alter visibility or focus behavior.

**Runtime/feel checks — future work:** repeatedly open, type, select, Escape, and reopen using the keyboard. Confirm immediate interaction, visible focus, correct return focus, and no closed palette in the tab sequence. Check pointer opening too.

**Reduced Motion:** the same instant state changes apply; feedback remains through visibility, focus, selected-result styling, and content.

**Source-drift stop:** stop if the utility differs, keyframes implement essential state, animation callbacks drive lifecycle, or the visibility/focus owner cannot be established from source.

### Plan 2 — Normalize lightweight overlay feedback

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

**Target:** popover transitions limited to `transform` and `opacity`, at 160ms with the responsive token. Toast entry preserves its existing 24px direction using `translateY(-24px)` → `translateY(0)` plus opacity, at 160ms. No new exit choreography.

**Project conventions:** reuse `--duration-fast` and `--ease-responsive`; retain `--duration-panel` unchanged. Follow `src/components/Button.css`’s explicit-property approach and 80ms Reduced Motion precedent.

**Ordered steps:**
1. Inspect popover state selectors, positioning transforms, toast base positioning, stacking transforms, dismissal behavior, and existing media-query overrides. Confirm token availability.
2. Replace the popover transition with:
   ```css
   transition:
     transform var(--duration-fast) var(--ease-responsive),
     opacity var(--duration-fast) var(--ease-responsive);
   ```
3. Preserve current popover endpoints. Keep center origin unless existing scaling is demonstrably trigger-anchored; then use the positioning system’s documented origin value, not a guessed library variable.
4. Replace toast keyframes with opacity `0` → `1` and transform `translateY(-24px)` → `translateY(0)`; set animation to `toast-enter var(--duration-fast) var(--ease-responsive) both`.
5. Preserve the intended final static `top: 0` where positioning requires it. Do not overwrite a transform used for stacking or placement; a separate motion layer requires an explicit scope update.
6. Add Reduced Motion overrides: popover transitions **opacity only, 80ms**, with its open-state transform applied immediately; toast uses a separate opacity-only `0` → `1` keyframe, **80ms**, with the responsive token. Preserve final geometry.

**Hard boundaries:** no token renaming, `transition: all`, new dependencies, global disable rule, arbitrary scale introduction, focus changes, or toast lifetime changes. Keep a one-shot toast entry; do not invent a mounting system to replace it.

**Mechanical checks:** verify no animated `top` remains in `toast-enter`; no broad popover transition remains; both use existing tokens. Confirm Reduced Motion selectors win in the cascade. Run declared style/build checks and overlay lifecycle tests, especially animation-event-dependent code.

**Runtime/feel checks — future work:** open and reverse popovers rapidly; check immediate interaction and continuity from the current state. Trigger, stack, and dismiss toasts during entry. At normal and slowed playback, inspect placement, clipping, stacking, and fill-mode conflicts. Profile layout/paint if performance is in question; do not infer compositor execution from property choice alone.

**Reduced Motion:** no interpolated spatial movement; brief opacity feedback remains. Focus, toast content, announcements, and dismissal must not depend on animation completion.

**Source-drift stop:** stop if tokens differ, transforms have another owner, `top` has a different final layout role, lifecycle depends on 500ms/360ms completion, or source requires edits outside the two named files.

### Plan 3 — Make queue release interruptible, with a discovery gate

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

**Target:** preserve pointer-relative tracking and nearest-slot semantics. Release begins at the current displayed position; a new grab immediately cancels or retargets settling without jumping. Do not delay reorder commitment or subsequent input until animation ends.

**Project conventions:** respect crisp, restrained feedback and existing semantic timing. Use `--duration-panel: 240ms` and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)` for an interruption-safe tween if that is the existing mechanism. Do not assume a spring API or add a motion dependency.

**Ordered steps:**
1. In `src/components/SortableQueue.tsx`, trace `animateTo`, `currentY`, pointer-down/cancel handlers, and every `--drag-y` consumer. Establish coordinate units, scroll handling, transform ownership, preference handling, and cancellation support.
2. **Gate:** if those definitions are external or the helper cannot retarget from its displayed value, stop and propose a precisely scoped helper change. Do not paste invented options into `animateTo`.
3. Preserve existing direct tracking if correct. Verify that release uses the latest drag position, not a stale state snapshot; retain grab offset and existing pointer capture.
4. For an existing cancellable tween, replace the literal 400ms budget with the resolved 240ms panel token and responsive curve using the helper’s actual API. Keep a single animation owner.
5. On a new grab, capture the displayed position before cancelling the old motion and use it as the new drag baseline. Cancel pending work on pointer cancellation and unmount, preserving existing reorder policy.
6. If the helper is already a velocity-aware spring, retain its interruption mechanism rather than forcing tween semantics; stop for a spring-specific parameter review.
7. Add a Reduced Motion branch: retain direct pointer tracking, but apply the final slot immediately on release and cancel settling if the preference changes during it.

**Hard boundaries:** no momentum-projected slot selection, bounce, reorder algorithm change, new keyboard model, or parent-variable rewrite without inspecting consumers. Do not overwrite unrelated transforms or treat shortening duration as proof of interruptibility.

**Mechanical checks:** test latest-position release, cancellation, unmount cleanup, and one active animation owner. Test re-grab from the displayed intermediate position and Reduced Motion final placement. Run existing declared TypeScript/lint/tests; resolve token units explicitly rather than passing CSS strings to an unknown numeric API.

**Runtime/feel checks — future work:** drag slowly, release quickly, grab mid-settle, reverse direction, scroll while dragging, and leave the element bounds. Confirm no jump, delayed input, or stale slot selection. Verify existing keyboard reorder and visible focus remain intact.

**Reduced Motion:** direct manipulation stays coupled to the pointer; autonomous settling is removed. Preserve the drop indicator, final order, focus, and existing reorder announcements.

**Source-drift stop:** stop on unknown helper behavior, external implementation ownership, ambiguous coordinate systems, conflicting transform writers, or absent preference integration. This plan is deliberately gated—not an executable helper patch from the excerpt alone.

## 4. Execution order and unverified states

1. **Plan 1:** highest likely throughput benefit, smallest intended change.
2. **Plan 2:** align overlay timing and remove positional keyframes; verify lifecycle dependencies first.
3. **Plan 3:** complete the discovery gate before committing to a release implementation.

No files were edited or plans written to disk. No runtime checks were performed. Still unverified: actual usage frequency, keyframe definitions, mounting and focus behavior, computed styles, global Reduced Motion coverage, stacking and transform ownership, helper semantics, pointer capture, keyboard reorder accessibility, browser compatibility, frame cost, and perceived feel.


## Output C

## 1. Recon summary

**Diagnosis:** The excerpts mix an existing crisp, token-driven convention with slower, hard-coded entrances and settling. The highest-leverage work is to standardize transient feedback and verify drag continuity—not add more animation.

- **Stack signals:** React-style TSX, CSS transitions/keyframes, a utility-style arbitrary animation class, and imperative pointer handling. The utility compiler and `animateTo` implementation are unknown.
- **Motion locations:** Shared tokens/popover rules in `src/styles/motion.css`; palette animation in `src/components/CommandPalette.tsx`; toast keyframes in `src/components/toast.css`; drag/release logic in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. That curve is strongly ease-out-like, not ease-in-out.
- **Local precedent:** `src/components/Button.css` explicitly transitions `transform`, uses semantic tokens, and supplies an 80ms Reduced Motion override. Preserve this correct local precedent; it does not automatically define the appropriate fallback for larger movement.
- **Personality:** Calm, crisp utility for keyboard-heavy operators. Feedback should explain state changes without delaying typing, selection, dismissal, or reordering.
- **Frequency map—hypotheses, not measured usage:** Palette and buttons likely recur frequently; popovers recur contextually; toasts are event-driven and potentially bursty; reorder frequency is unknown, but pointer updates are continuous during dragging.
- **Evidence level:** Supplied static excerpts only. No full-file inspection, commit identifier, runtime validation, or measured performance. `DESIGN.md` authority is known only through the supplied description.

## 2. Vetted priorities

P1 denotes an early verification/remediation priority, not a proven release blocker. No P0 failure is established.

| ID / priority | Static proof | Finding and runtime unknown | Smallest correction / acceptance |
|---|---|---|---|
| F1 / P1 | Palette: unconditional `animate-[palette_420ms_ease-in_both]`; `open` only appears as `data-open` in the excerpt | Slow-starting, hard-coded animation conflicts with the crisp convention. Opening, closing, mounting, and keyframe behavior are unknown. | State-owned, tokenized feedback; typing/focus must not wait for animation; rapid reopen must not replay stale motion. |
| F2 / P2 | Popover: `transition: all 360ms ease-in`; `transform-origin: center` | Broad property ownership and timing inconsistency. Origin is questionable only if anchored and transformed; actual changed properties are unknown. | Explicit property list, responsive easing, placement-derived origin where applicable; verify no positioning conflict. |
| F3 / P2 | Toast: animated `top: -24px → 0`, 500ms `ease-in`, `forwards` | Positional-property animation is a performance risk, not proof of layout cost or dropped frames; effectiveness depends on positioning. | Short tokenized entrance using opacity and, where appropriate, transform; confirm final geometry and retained styles. |
| F4 / P1 verification | Drag writes `event.clientY`; release calls `animateTo(nearestSlot(currentY), { duration: 400 })` | Coordinate conversion, grab offset, freshness of `currentY`, cancellation, and interruption are not shown. A 400ms settle is hard-coded. | Verify those contracts first; preserve nearest-slot semantics and ensure retargeting from the visible position. |
| F5 / P1 verification | Only the button excerpt includes `prefers-reduced-motion` | Other surfaces’ Reduced Motion coverage is unestablished, not proven absent. | Explicit component coverage that removes autonomous spatial travel while retaining focus, state, and completion feedback. |

**Set aside:** No evidence justifies a library migration, a global token retune, a button redesign, a GPU-compositing claim, or momentum-based reorder targeting.

## 3. Implementation plans

These are proposed work packages, not completed changes. All checks below are future acceptance work. Full-source inspection is a prerequisite; missing contracts must be resolved before editing.

### Plan A — Unify palette and popover state feedback
**Covers:** F1, F2, F5.

**Exact paths/current excerpts**
- `src/styles/motion.css`: `--duration-fast: 160ms;`, `--duration-panel: 240ms;`, `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);`
- Same file: `.popover { transform-origin: center; transition: all 360ms ease-in; }`
- `src/components/CommandPalette.tsx`: `export function CommandPalette({ open }: { open: boolean })` and `<div data-open={open} className="animate-[palette_420ms_ease-in_both]">`.
- Convention reference, unchanged: `src/components/Button.css`, `transition: transform var(--duration-fast) var(--ease-responsive);`.

**Target behavior and conventions**
- Palette: opacity-only 160ms feedback; open state, focus, and search input become actionable immediately.
- Popover: explicitly transition opacity and only a verified, owned transform at 160ms with `--ease-responsive`; no bounce or new spatial effects.
- Use existing semantic tokens and visible focus as required by `DESIGN.md`; leave token definitions unchanged.

**Ordered steps**
1. Locate `palette` keyframes, overlay mounting/visibility rules, positioning ownership, and existing focus/dismissal handling. Determine whether popovers are anchored or centered.
2. Replace the palette’s unconditional arbitrary animation with class-based, `data-open`-driven opacity rules in `src/styles/motion.css`; ensure the stylesheet is actually loaded.
3. Keep the existing semantic open/closed lifecycle authoritative. Hidden content must not remain focusable or clickable; do not postpone focus transfer or dismissal for a fade.
4. Replace popover `transition: all` with the verified property list. If a positioning engine owns `transform`, do not animate that transform.
5. For anchored scale effects, derive origin from existing placement metadata, including flipped placement. Retain center for genuinely centered surfaces; if placement data is unavailable, use opacity only.
6. Allow rapid state reversal without queued entrances or stale completion callbacks. Do not add an exit-presence system solely to obtain a fade.

**Hard boundaries:** Only the two target files above unless inspection establishes a required lifecycle owner; pause for scope approval then. No dependency additions, positioning rewrite, result animation, focus-ring transition, or button/token changes.

**Reduced Motion:** Disable overlay spatial animation and transitions; show the final visible state immediately. Preserve focus visibility, selection feedback, and semantic dismissal.

**Mechanical checks:** Verify class generation/imports, explicit transitioned properties, token references, and reduced-motion cascade; add state tests for closed/open/reopened and hidden tab stops. Run the project’s discovered typecheck, lint, and targeted test scripts—script names are not supplied.

**Runtime/feel checks:** Repeated shortcut invocation, immediate typing, Escape, outside dismissal, rapid reopen, and focus return; check anchored placement flips and Reduced Motion toggling. Acceptance: no input lock, focus disappearance, positioning jump, or replay during result updates.

**Source-drift stop:** Stop if the cited class, token meanings, `open` contract, positioning ownership, or `DESIGN.md` requirements differ materially. Do not override an unseen overlay primitive.

### Plan B — Make toast entrance brief and spatially optional
**Covers:** F3, F5.

**Exact path/current excerpt — `src/components/toast.css`**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}
.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target behavior and conventions**
- Use `--duration-fast` and `--ease-responsive` for entrance.
- Where translation ownership is safe, replace the 24px positional travel with a restrained `translateY(-8px) → translateY(0)` plus opacity.
- Final toast geometry must be owned by normal styles, not an indefinitely retained entrance animation.

**Ordered steps**
1. Inspect positioning, stacking/reflow, existing transforms, mount timing, dismissal, and auto-dismiss ownership. Establish whether `top` currently affects geometry.
2. Preserve final layout explicitly; do not assume `top: 0` is safe for every toast position.
3. Replace keyframes with the translation/opacity entrance. If transforms already belong to stack positioning, use opacity-only entrance rather than overwrite them.
4. Set `.toast` to `animation: toast-enter var(--duration-fast) var(--ease-responsive) both;`; establish visible base styles and remove the entrance animation after completion through the existing lifecycle if needed.
5. Ensure arrival animation does not restart on content updates or alter announcement and dismissal timing.

**Hard boundaries:** `src/components/toast.css` only for the initial patch. If lifecycle changes are necessary, identify the owner and obtain scope approval. No toast timer changes, stack redesign, new dependencies, global token changes, or `will-change` blanket rules.

**Reduced Motion:** Override with a dedicated opacity-only entrance using `--duration-fast`; remove entrance translation entirely. Final content, dismissal controls, and announcements remain available.

**Mechanical checks:** Verify no positional properties remain in entrance keyframes, safe transform ownership, explicit base opacity/geometry, token resolution, and Reduced Motion specificity. Run discovered CSS lint/build checks and existing toast tests.

**Runtime/feel checks:** Single toast, bursts, replacement, dismissal during entry, long text, and all supported placements; inspect stacking and focus. Compare traces only if making a performance claim; transform use alone proves no compositing outcome.

**Source-drift stop:** Stop if keyframes, positioning contract, stack transform ownership, global animation policy, or toast lifetime differs from these prerequisites.

### Plan C — Establish interruptible, token-consistent reorder settling
**Covers:** F4, F5.

**Exact path/current excerpt — `src/components/SortableQueue.tsx`**
```tsx
function onPointerMove(event: PointerEvent) {
  queueRef.current?.style.setProperty("--drag-y", `${event.clientY}px`);
}

function onPointerUp() {
  setDragging(false);
  animateTo(nearestSlot(currentY), { duration: 400 });
}
```

**Target behavior and conventions**
- Direct manipulation remains 1:1 without easing under the pointer; release settles without bounce or input lock.
- Preserve `nearestSlot(currentY)` semantics. Use `--duration-panel`’s 240ms and `--ease-responsive` through the existing supported JS token bridge/API, not new duplicated literals.

**Ordered steps**
1. Inspect `--drag-y` consumption, `currentY` ownership, coordinate conversion, pointer-down/cancel handlers, slot geometry, and the complete `animateTo` signature and cancellation API.
2. Confirm pointer capture and release, preserve the initial grab offset, and convert viewport CSS-pixel coordinates into the queue’s existing coordinate system, including scrolling. Repair only demonstrated gaps.
3. Make release read the latest drag position. Ensure `setDragging(false)` cannot reset visible translation before settle takes ownership.
4. Cancel an active settle on re-grab; initialize the new drag from its current presentation position, not its old target. Use one transform owner.
5. Tokenize settling only through supported API options. Measure recent velocity in CSS px/s if the existing primitive supports velocity handoff; convert units explicitly. If required continuity cannot be implemented with that primitive, stop for a scoped API decision.
6. Preserve existing keyboard reordering and cancellation behavior; if no keyboard equivalent exists, record a separate accessibility prerequisite rather than silently broadening this motion patch.

**Target-selection boundary:** A future momentum experiment would compute `clamp(position + velocity × horizonSeconds, validBounds)` and then select a slot. Neither projection-based targeting nor a new spring is authorized here; measured velocity handoff must not change nearest-current-position semantics.

**Hard boundaries:** No data-ordering redesign, new drag library, speculative frame batching, artificial gesture threshold, or new momentum behavior. Supporting CSS/API edits require identified paths and separate scope confirmation.

**Reduced Motion:** Retain pointer-attached movement needed for control; remove autonomous release travel and neighbor reorder animation. Commit directly to the chosen slot with persistent focus, selected/drop-state feedback, and existing completion announcements.

**Mechanical checks:** Test coordinate conversion, grab offsets, stale-position prevention, nearest-slot boundaries, cancellation, rapid re-grab, and preference changes during settle. Verify token units and animation cleanup; run discovered typecheck/lint/targeted tests.

**Runtime/feel checks:** Drag from different row offsets, scroll during drag, leave bounds, cancel, release near slot boundaries, and re-grab mid-settle. Exercise keyboard reorder and Reduced Motion. Acceptance: no jump, lagging attachment, stale target, lost focus, or locked input; feel remains unverified until exercised.

**Source-drift stop:** Stop if the handlers, coordinate contract, nearest-slot semantics, token bridge, or `animateTo` capabilities differ materially—or cannot be established from full source.

## 4. Execution order and remaining uncertainty

1. **Reconcile prerequisites first:** Full source, motion authority, state ownership, and animation API; verify Reduced Motion coverage across all three plans.
2. **Plan A:** Highest expected value for keyboard-heavy repeated work.
3. **Plan C:** Resolve direct-manipulation continuity before treating duration as the fix.
4. **Plan B:** Small, isolated entrance correction. Leave the button precedent unchanged.

**Explicitly unverified:** Actual usage frequency; computed styles and cascade; palette keyframes and visibility; focus/assistive-technology behavior; popover anchoring; toast layout and announcement timing; drag geometry, velocity and cancellation; Reduced Motion outside the button excerpt; build compatibility; frame pacing; and perceived responsiveness. No files were edited and no browser/device validation was performed.
