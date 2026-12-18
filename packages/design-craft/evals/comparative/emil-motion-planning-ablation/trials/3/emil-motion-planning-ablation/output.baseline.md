# Motion-system audit and implementation roadmap

## 1. Recon

| Area | Static evidence and implications |
|---|---|
| Stack | React-style TSX, CSS custom properties, CSS transitions/keyframes, an arbitrary animation utility, and imperative pointer handling. Animation library and utility compiler are unidentified. |
| Motion ownership | Shared timing tokens and popover rules in `src/styles/motion.css`; component-specific motion in TSX and local CSS; drag settlement controlled imperatively. |
| Existing conventions | `--duration-fast` (160ms), `--duration-panel` (240ms), `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`). The button establishes explicit-property transitions and a localized 80ms Reduced Motion override. |
| Product personality | Calm, precise, responsive. Motion should explain state changes, not command attention or impose a waiting period. |
| Frequency map | **Likely high:** keyboard palette and button interactions. **Recurring:** popovers and notifications. **Task-dependent:** queue reordering, with continuous input during each drag. These are planning assumptions, not measured frequencies. |
| Evidence level | Static excerpts only. Declarations and handler calls are observable; actual presentation, lifecycle, responsiveness, accessibility, and performance are unverified. |

**Direction:** preserve the existing motion vocabulary. Make frequently repeated actions faster and interruptible, distinguish direct manipulation from autonomous animation, and retain meaningful feedback under Reduced Motion.

## 2. Vetted priorities

Priority reflects expected operator impact and implementation leverage, not measured severity.

| Priority | Finding | Evidence and qualification | Plan |
|---|---|---|---|
| P1 | Palette motion is detached from the visible state contract | A fixed 420ms `ease-in` animation class is present regardless of `open`. No state-specific animation or exit handling is shown. Actual replay behavior is unknown. | A |
| P1 | Popover uses overly broad, slow transitions | `all 360ms ease-in` can animate unintended eligible properties. Center origin is explicit; correct attachment geometry is unknown. | A |
| P1 | Reduced Motion coverage is not demonstrated across these interactions | Only the button excerpt shows a preference override. Global or omitted overrides may exist. | A–C |
| P1 | Queue release needs a verified continuity contract | Pointer input writes `--drag-y`; release uses `currentY` and a literal duration of `400`. Coordinate equivalence, duration units, and interruption handling are unknown. | B |
| P2 | Toast entrance uses positional animation and bespoke timing | `top` and opacity animate over 500ms with `ease-in`. This introduces potential layout work and diverges from shared timing; actual rendering cost is unmeasured. | C |

The button is a reference implementation, not a remediation target.

## 3. Implementation plans

### Plan A — Unify palette and popover state transitions

**Scope and current excerpts**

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

**Target behavior:** Opening immediately communicates availability. Closing is shorter than or equal to opening. Rapid toggles reverse from the current visual state without blocking keyboard input.

**Conventions:** Use shared semantic durations, responsive easing, explicit properties, and the existing `data-open` contract. Preserve visible focus.

**Ordered steps**

1. Locate the palette keyframes, mount/unmount owner, popover state selectors, positioning mechanism, and existing preference overrides before changing declarations.
2. Replace the palette’s fixed animation utility with a stable component class. Define open/closed visual states in `src/styles/motion.css`, keyed to `data-open`.
3. Use opacity plus an optional subtle 4–6px displacement for palette entry. Start with `--duration-panel` for opening and `--duration-fast` for closing, both using `--ease-responsive`.
4. Replace popover `all` with explicit opacity and, only where safe, transform transitions using `--duration-fast`. Derive the origin from actual trigger placement when scaling; otherwise omit scale.
5. Preserve existing presence management. If the component remains mounted, ensure its closed state cannot intercept input or expose hidden controls to keyboard navigation. Restore focus independently of visual completion.
6. Add scoped Reduced Motion rules for both surfaces.

**Hard boundaries:** No new animation dependency, arbitrary global token changes, placement-transform replacement, delayed focus, or redesign of search and dismissal behavior. Do not introduce a timeout-based exit lifecycle.

**Mechanical checks:** Confirm removal of the fixed palette utility and targeted `transition: all`; verify selectors match actual state values, transitions name only intended properties, and existing type/build checks pass. Check for conflicting keyframes and preference rules.

**Runtime/feel checks:** Test first open, repeated shortcut toggles, Escape during entry, reopening during exit, immediate typing, focus restoration, and popovers on different trigger edges. Look for flashes, positioning jumps, focus clipping, and lingering invisible hit areas.

**Reduced Motion:** Remove translation and scaling. Use immediate state changes or a short opacity-only transition following the local 80ms precedent. Retain focus and dismissal feedback.

**Source-drift stop:** Stop and re-scope if the actual palette is conditionally unmounted without a presence mechanism, the animation owns nonvisual behavior, or positioning and motion share an inseparable transform.

---

### Plan B — Make queue release continuous and interruptible

**Scope and current excerpt**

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

**Target behavior:** The dragged item follows the pointer directly. Release settles from its last displayed position to the intended slot without a discontinuity. A new drag can interrupt settlement.

**Conventions:** Keep the existing imperative interaction model. Use the shared fast timing and responsive easing where the animation API supports them; keep direct manipulation distinct from release animation.

**Ordered steps**

1. Trace `--drag-y` consumption, `currentY` updates, `nearestSlot`, `animateTo`, and the effects of `setDragging(false)`. Establish coordinate spaces, duration units, and transform ownership.
2. Establish one authoritative drag position for rendering and release calculations. Account for grab offset and scrolling only where required by the existing coordinate model.
3. Capture the displayed release position and target before clearing drag-specific presentation. Maintain visual continuity through the handoff to settlement.
4. Replace the literal duration with the equivalent of `--duration-fast` through an existing supported token bridge or CSS transition. Verify units before conversion.
5. Cancel or supersede active settlement on a new drag. Ensure stale completion callbacks cannot commit an obsolete position. Preserve existing cancellation and reorder semantics.
6. Apply the motion preference at the settlement boundary, not by suppressing direct pointer feedback.

**Hard boundaries:** No speculative coordinate conversion, pointer smoothing, added per-move easing, reorder algorithm rewrite, new physics engine, or assumption that `400` means milliseconds. Preserve keyboard reordering if present.

**Mechanical checks:** Trace position ownership from pointer event through release; verify duration conversion, cancellation cleanup, and single final-position commitment. Where existing tests permit, cover release after the last movement, interrupted settlement, and reduced-motion settlement.

**Runtime/feel checks:** Test slow drags, rapid releases, adjacent-slot moves, boundary drops, scrolling during drag where supported, immediate re-grab, and cancellation. Compare the last dragged frame with the first settlement frame. Check keyboard reorder feedback separately.

**Reduced Motion:** Preserve direct tracking; snap to the final slot without autonomous travel. Keep final ordering, focus, and existing selection or status feedback apparent.

**Source-drift stop:** Stop if the animation helper’s units or cancellation semantics cannot be established, the CSS consumer is unavailable, or drag-state teardown controls layout in a way that prevents a continuous handoff.

---

### Plan C — Simplify toast entrance and preserve notification feedback

**Scope and current excerpt**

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

**Target behavior:** Notifications become legible promptly, with a restrained entrance that does not compete with ongoing work.

**Conventions:** Reuse local CSS keyframes and shared timing tokens. Prefer opacity and a small transform over animating layout position.

**Ordered steps**

1. Inspect resting position, stacking, dismissal styles, transform ownership, and any animation-completion listeners.
2. Make the resting position explicit outside the keyframes where necessary; preserve the current intended endpoint.
3. Replace animated `top` with a small entrance translation, initially `translateY(-6px)` to the resting position, plus opacity from zero to one. If transforms are already owned, use opacity alone or an existing independent motion layer.
4. Use `--duration-fast` and `--ease-responsive`. Avoid persistent fill effects when normal styles already express the endpoint.
5. Add a scoped Reduced Motion override that retains the notification’s visible final state.

**Hard boundaries:** Do not change notification lifetime, stacking order, dismissal behavior, announcement semantics, or introduce a new wrapper solely for decorative movement.

**Mechanical checks:** Confirm the entrance no longer animates `top`, the normal style represents the visible endpoint, token references resolve, and any animation-event contract remains intact. Run existing stylesheet/build checks.

**Runtime/feel checks:** Inspect single and stacked arrivals, rapid successive notifications, dismissal during entry, and long messages. Check for positional jumps, obscured content, and unintended changes to reading time.

**Reduced Motion:** Use immediate presentation or an 80ms opacity-only entrance. Preserve content, announcement behavior, and dismissal controls.

**Source-drift stop:** Stop if placement depends on the animated `top` endpoint, another animation owns the same transform, or notification lifecycle depends on the current keyframes or duration without a verified replacement.

## 4. Execution order and validation status

1. **Plan A:** Establish consistent, keyboard-friendly overlay behavior using existing tokens.
2. **Plan C:** Apply the same timing vocabulary to a contained notification change.
3. **Plan B:** Address the more stateful drag interaction after verifying its coordinate and animation contracts.

Ship each independently, with its Reduced Motion path included rather than deferred.

**Explicitly unverified:** actual animation playback and interruption, rendered timing, computed styles, focus order and restoration, hidden-state accessibility, notification announcements, drag-coordinate correctness, frame pacing, layout or compositor cost, preference handling, and perceived operator throughput. All mechanical and runtime checks above are proposed acceptance work, not completed validation.
