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
