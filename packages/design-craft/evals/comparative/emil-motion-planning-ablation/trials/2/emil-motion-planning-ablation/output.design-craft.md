# Motion-system audit and implementation roadmap

**Diagnosis:** The project already has an appropriate motion vocabulary for a calm operations console. The highest-value improvement is to apply it selectively, remove unnecessary motion from frequent keyboard interactions, and preserve continuity where movement communicates state.

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | Web UI, React-style TSX, utility-class animation syntax, CSS custom properties, transitions, keyframes, and imperative pointer handlers. The animation engine behind `animateTo` is unknown. |
| Motion locations | Shared tokens and popover rules in `src/styles/motion.css`; component-local animation in `CommandPalette.tsx`, `toast.css`, and `Button.css`; gesture-driven motion in `SortableQueue.tsx`. |
| Existing conventions | `--duration-fast` (160ms), `--duration-panel` (240ms), and `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`, a strong ease-out response). |
| Local precedent | `src/components/Button.css` demonstrates property-specific transitions, semantic tokens, restrained press feedback, and a local Reduced Motion override. Preserve it. |
| Product personality | Quiet, precise, workday-oriented. Motion should acknowledge actions and explain state changes, not demand attention. |
| Evidence level | Static excerpts and supplied design requirements only. No commit identifier, complete component lifecycle, computed styles, runtime observations, or performance measurements. |

**Frequency map — inferred from interaction purpose, not measured usage:**

- **Highest:** keyboard command access and button presses. Prefer immediate response without decorative travel.
- **Repeated:** popovers and contextual controls. Preserve the relationship between trigger and content.
- **Event-driven:** toast notifications. Communicate arrival without competing with the active task.
- **Task-dependent, continuous during use:** queue dragging. Prioritize direct tracking, interruption, and predictable placement.

## 2. Vetted priorities

Ranked by likely user impact, interaction frequency, evidence confidence, and correction cost. Priorities are prospective, not observed incident severities.

| Priority | Location | Static finding | Smallest safe correction |
|---|---|---|---|
| **P1** | `src/components/CommandPalette.tsx` | A 420ms ease-in animation is declared unconditionally on a keyboard-oriented surface. Its actual playback and effect on input are unknown. | Remove decorative wrapper animation; preserve immediate input and visible focus. |
| **P2** | `src/styles/motion.css` | `.popover` owns every transitioning property for 360ms with slow-start easing, outside the semantic timing system. | Restrict transition ownership and use fast, responsive tokens. |
| **P2** | `src/components/toast.css` | Entrance animates `top` over 500ms with ease-in and forwards fill. Positional animation presents a potential layout cost; actual cost is unmeasured. | Eliminate animated `top`; use a short, interruptible opacity entrance. |
| **P2** | Palette, popover, toast, queue excerpts | No explicit Reduced Motion handling is visible in these excerpts. Global coverage is unknown. | Verify existing coverage and provide explicit feedback-preserving behavior within each correction. |
| **P2 — investigate** | `src/components/SortableQueue.tsx` | Raw `clientY` is written during movement; release requests a 400ms nearest-slot animation. Grab-offset handling and interruption ownership are not shown. | Verify coordinate mapping, capture, and mid-settle re-grab before changing gesture mechanics. |

**Candidates deliberately set aside**

- **Popover origin:** `center` is not inherently incorrect. Trigger anchoring, scaling, placement and collision behavior must be established first.
- **Queue momentum:** nearest-slot selection may be intentional. A fling model would change reorder semantics, not merely improve animation.
- **Queue rendering cost:** writing a CSS variable does not establish expensive recalculation or dropped frames.
- **Button retuning:** the existing local precedent does not justify another timing system or a broad button migration.

## 3. Implementation plans

The following three plans cover the highest-confidence corrections. Each is independently scoped and proposed against the supplied excerpts; commit and original line numbers are unavailable. All commands and runtime checks below are **planned, not executed**.

### Plan 1 — Make command access immediate

**Priority:** P1 · **File:** `src/components/CommandPalette.tsx`

**Current block**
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

**Target:** Opening the palette must not require waiting for decorative motion. The search interaction and its visible focus should be available immediately.

**Convention:** For frequent keyboard access, no animation is preferable to introducing another duration. Preserve the existing state contract.

**Ordered implementation**

1. Inspect the `palette` keyframes, generated utility, surrounding mount logic, `data-open` selectors, focus ownership, and animation-event consumers.
2. Confirm that removal will not eliminate required visibility, positioning, dismissal, or lifecycle behavior.
3. Replace the component block with:
```tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div data-open={open}>
      <SearchResults />
    </div>
  );
}
```
4. Leave unrelated keyframe definitions intact unless their ownership and lack of other consumers are independently confirmed.

**Hard boundaries:** No new dependency, replacement entrance effect, timer, focus-management rewrite, search behavior change, or modification to shared motion tokens.

**Reduced Motion:** The same immediate, non-spatial presentation applies in both preference modes. Visible content, focus indication, and result-selection feedback remain required.

**Mechanical checks**
- `rg -n 'palette_420ms|@keyframes palette|animationend|onAnimationEnd|data-open' src`
- Confirm the arbitrary animation class is absent from the component and its state attribute remains.
- Run the existing typecheck, lint, and command-palette tests identified from project scripts.

**Runtime/feel checks**
- Invoke the shortcut and type immediately; verify the first character is accepted and focus is visible.
- Exercise arrow navigation, selection, Escape, focus restoration, and rapid close/reopen.
- Verify the closed palette cannot intercept keyboard or pointer input. Repeat with Reduced Motion enabled.

**Source-drift stop:** Stop before editing if the wrapper animation now controls visibility, required positioning, focus timing, or unmount completion, or if the supplied state contract has changed.

### Plan 2 — Narrow popover transitions to intentional feedback

**Priority:** P2 · **File:** `src/styles/motion.css`

**Current block**
```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target:** Contextual surfaces respond promptly without accidentally animating unrelated style changes.

**Convention:** Use `--duration-fast` and `--ease-responsive`, following the property's explicit ownership pattern in `src/components/Button.css`.

**Ordered implementation**

1. Inspect all `.popover` consumers, open/closed rules, positioning transforms, and placement-dependent origin values. Establish which properties actually change.
2. Confirm opacity is an intentional state property and that no transform transition is required for the existing interaction.
3. Replace the block with this deliberately narrow transition:
```css
.popover {
  transform-origin: center;
  transition: opacity var(--duration-fast) var(--ease-responsive);
}

@media (prefers-reduced-motion: reduce) {
  .popover {
    transition: none;
  }
}
```
4. Preserve the existing origin declaration as an unchanged geometry setting, not as an endorsement of centered scaling. Do not introduce scale or translation.

**Hard boundaries:** No invented state selectors or positioning variables. Do not change placement, focus traps, dismissal, collision handling, shared tokens, or unrelated component styles. If anchored scaling is required, resolve its trigger-relative origin separately before implementation.

**Reduced Motion:** Transition directly between the existing visual states without animated travel or fading. Open content and focus indication remain visible.

**Mechanical checks**
- `rg -n '\.popover|transform-origin|--duration-fast|--ease-responsive' src`
- Confirm the scoped `transition: all` and hard-coded timing are removed.
- Verify positioning declarations are unchanged; run existing CSS lint and relevant component tests.

**Runtime/feel checks**
- Inspect computed transition properties and confirm unrelated geometry and focus styles do not interpolate.
- Open, dismiss, and reopen during entry using both keyboard and pointer.
- Check available placements near viewport edges, focus visibility, Escape, and focus restoration.
- Repeat with Reduced Motion; confirm immediate state feedback without residual spatial animation.

**Source-drift stop:** Stop if the token definitions changed, `.popover` has materially different consumers, opacity is not part of its state contract, or existing transform animation is required for anchored presentation.

### Plan 3 — Replace the toast’s positional entrance with a restrained fade

**Priority:** P2 · **File:** `src/components/toast.css`

**Current block**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target:** Make notification arrival clear without moving content across the operator’s workspace or coupling visibility to animation completion.

**Convention:** Reuse the fast duration and responsive easing. Prefer a CSS transition that can retarget an existing element rather than replaying fixed entrance keyframes.

**Ordered implementation**

1. Inspect toast positioning, mounting, stacking, dismissal, timer ownership, announcement semantics, and all consumers of `toast-enter`.
2. Confirm `top: 0` is the intended resting value, opacity belongs to this entrance, and supported browsers accept `@starting-style` or an immediate visible fallback.
3. Replace the supplied block with:
```css
.toast {
  top: 0;
  opacity: 1;
  transition: opacity var(--duration-fast) var(--ease-responsive);
}

@starting-style {
  .toast {
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    transition: none;
  }
}
```
4. Keep the resting state independently visible. Browsers without starting-style support should present the notification immediately rather than waiting for JavaScript.

**Hard boundaries:** No new animation library, JavaScript entrance timer, speculative transform, stack redesign, changed notification duration, announcement change, or new exit lifecycle. Do not override independently owned positioning.

**Reduced Motion:** Show the notification immediately at its resting position. Preserve message content, existing status styling, announcement behavior, and actionable controls.

**Mechanical checks**
- `rg -n 'toast-enter|\.toast|animationend|onAnimationEnd|@starting-style' src`
- Confirm no remaining references depend on the removed keyframes, no animated `top` remains, and the resting state does not require animation fill.
- Run existing CSS lint, toast tests, and the supported CSS build pipeline.

**Runtime/feel checks**
- Test single, consecutive, stacked, and long-message notifications while typing elsewhere.
- Dismiss during entry and trigger another notification; check for flashes, stale visibility, layout displacement, or focus theft.
- Verify action availability, announcement behavior, and unchanged dismissal timing in both motion modes.
- Inspect a performance trace before making any claim about layout savings or frame pacing.

**Source-drift stop:** Stop if `top` is controlled by stacking or placement logic, the keyframes have other consumers, animation completion drives lifecycle events, or the existing CSS pipeline cannot safely support the proposed progressive enhancement.

## 4. Execution order and remaining uncertainty

1. **Command palette:** highest likely repetition and smallest corrective change.
2. **Popover:** establish consistent transition ownership using existing tokens.
3. **Toast:** remove positional entrance animation after confirming lifecycle and positioning ownership.

Apply and validate each change independently. Keep rollback local to its original block; do not combine these corrections with a token migration.

**Queue follow-up — evidence required before implementation:** Inspect pointer-down capture, grab offset, coordinate conversion, cancellation, the `--drag-y` consumer, and `animateTo`’s interruption API. Test off-center grabs, movement outside bounds, rapid reversals, and re-grabbing mid-settle. A correction must start from the displayed position, retain direct tracking, and preserve `nearestSlot(currentY)` and the existing release response unless evidence authorizes a change. Reduced Motion should retain direct dragging and communicate the final slot without unnecessary settling travel.

**Explicitly unverified:** actual interaction frequency, animation playback, computed styles, perceived responsiveness, keyboard focus behavior, assistive-technology announcements, interruption continuity, global Reduced Motion coverage, browser compatibility, and rendering performance.

**Status:** Static audit complete; all implementation and runtime acceptance checks remain pending. No files changed.
