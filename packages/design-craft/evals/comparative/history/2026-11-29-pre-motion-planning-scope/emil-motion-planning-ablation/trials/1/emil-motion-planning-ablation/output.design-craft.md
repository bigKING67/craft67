## 1. Recon summary

**Reading this as a calm desktop operations console for keyboard-heavy operators: motion should explain state changes, never gate the next action.**

- **Stack signals:** React-style TSX, CSS transitions/keyframes/custom properties, a utility-style arbitrary animation class, and an imperative `animateTo` call. The utility compiler and animation library are unknown.
- **Motion locations:** shared tokens and popovers in `src/styles/motion.css`; palette entry in `src/components/CommandPalette.tsx`; toast entry in `src/components/toast.css`; drag/release logic in `src/components/SortableQueue.tsx`.
- **Conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. That curve is strongly ease-out-like, not ease-in-out.
- **Correct local precedent:** `src/components/Button.css` scopes its transition to `transform`, uses existing tokens, and provides an 80ms Reduced Motion branch. Preserve it; do not interpret its small press response as approval for shortened large-travel animations.
- **Personality:** crisp, restrained, causal; no decorative bounce, stagger, or delayed interactivity.
- **Frequency map—inferred, not measured:** button presses and palette use are likely frequent; popovers recur during work; toast frequency is event-dependent; queue dragging is episodic but continuous while active.
- **Evidence level:** supplied static excerpts only. No full-file inspection, commit identity, runtime behavior, computed styles, performance measurements, or accessibility validation.

## 2. Vetted priorities

Priorities indicate implementation attention, not demonstrated runtime severity. No P0 is established.

| ID / priority | Static evidence | Finding and smallest safe correction | Unknown / required acceptance |
|---|---|---|---|
| F1 / P1 | Palette: `animate-[palette_420ms_ease-in_both]`; `open` appears only as `data-open` | High-frequency entry uses a long, slow-starting local animation. Bind motion explicitly to open/close state and use the fast token without delaying input. | Keyframes, external selectors, mounting, and focus ownership unknown; verify immediate typing, Escape, and rapid reversal. |
| F2 / P1 investigation | Queue writes raw `event.clientY`; release calls `animateTo(nearestSlot(currentY), { duration: 400 })` | Coordinate continuity, latest release position, and interruption cannot be established. Audit ownership before reducing settle duration. | Capture, grab offset, CSS consumer, velocity support, and cancellation unknown; demonstrate 1:1 tracking and jump-free re-grab. |
| F3 / P2 | Popover: `transform-origin: center; transition: all 360ms ease-in` | Broad property ownership and off-token slow-start timing. Restrict properties and use fast/responsive tokens; derive origin from placement if anchored. | Actual changed properties and placement unknown; inspect computed transitions and every supported placement. |
| F4 / P2 | Toast animates `top: -24px → 0` over `500ms ease-in forwards` | Layout-property animation is a risk, not proof of dropped frames. Preserve the final position using transform/opacity and panel/responsive tokens. | Positioning mode, transform ownership, stacking, and measured cost unknown; verify stable layout and repeated arrivals. |
| F5 / P2 | Only the button excerpt includes Reduced Motion handling | Coverage for the other surfaces is not demonstrated. Add explicit local branches where absent, preserving feedback and lifecycle completion. | Global overrides may already exist; verify effective styles and JS preference handling, not just source matches. |

**Vetted out:** center origin is not inherently wrong for a centered surface; `transition: all` does not prove layout work; transforms do not guarantee compositing; raw pointer coordinates do not prove a jump without the consuming CSS. No library migration or momentum-based reorder change is justified.

## 3. Implementation plans

All plans are proposed, not executed. Before each, inspect the complete cited files and applicable authority; use established test scripts rather than guessing package-manager commands.

### Plan A — State-owned palette and popover motion
**Covers:** F1, F3, relevant F5. **Evidence:** static excerpts; baseline commit unavailable.

**Exact paths/current excerpts**
- `src/styles/motion.css`: `--duration-fast: 160ms;`, `--duration-panel: 240ms;`, `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1);`
- Same file: `.popover { transform-origin: center; transition: all 360ms ease-in; }`
- `src/components/CommandPalette.tsx`:
  ```tsx
  <div
    data-open={open}
    className="animate-[palette_420ms_ease-in_both]"
  >
    <SearchResults />
  </div>
  ```

**Target and conventions:** explicit state-driven, interruptible feedback; 160ms normal transitions using `--ease-responsive`. Input and focus become available immediately, not after animation. Keep existing semantic tokens and visible focus.

**Ordered steps**
1. Locate `palette` keyframes, all `data-open` selectors, palette presence/focus ownership, and popover placement metadata. Record which properties change and who owns transforms.
2. Replace the palette’s unconditional animation class with a stable component selector; define its state styles in `src/styles/motion.css`. Use opacity-only entry/exit to minimize repeated keyboard-use motion.
3. Use CSS transitions between current presentation and target state; avoid remounting solely to replay entry. Retain the existing presence owner; if none supports exit, close immediately rather than introducing an animation-dependent unmount system.
4. Scope popover transitions to opacity and, only where existing states require it, transform. Use fast/responsive tokens; leave layout, dimensions, and positioning unanimated.
5. For anchored popovers, obtain origin from the existing placement mechanism; retain center for genuinely centered surfaces. If placement information is unavailable, use opacity-only motion rather than inventing a trigger relationship.
6. Keep closed content out of hit testing and keyboard navigation through the existing visibility/presence contract. On close, preserve existing focus restoration without waiting for visual exit.

**Reduced Motion:** remove popover scale/translation interpolation; palette and popover use opacity-only feedback at 80ms, following the local short-feedback precedent. Final positioning remains intact. Do not disable state updates or focus cues.

**Hard boundaries:** edit only these two files unless an additional state owner is explicitly approved. No dependency changes, token redefinition, new animation framework, search behavior changes, or edits to `src/components/Button.css`.

**Mechanical checks:** targeted type/lint/tests; assert state transitions and hidden-state interactivity; verify removal of the arbitrary 420ms animation and popover `transition: all`; check both preference branches and cleanup without relying exclusively on transition events.

**Runtime/feel checks:** repeated open/close/reopen, immediate typing, Enter selection, Escape, focus return, visible focus, placement flips, and Reduced Motion. Accept only if transitions never gate input and reversals do not visibly jump.

**Source-drift stop:** stop if token values/meaning, cited class or selector, `open` contract, placement API, or presence/focus ownership differs materially from these assumptions. Reconcile scope before editing.

### Plan B — Toast entry without layout-property interpolation
**Covers:** F4 and relevant F5. **Evidence:** static excerpt; baseline commit unavailable.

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

**Target and conventions:** preserve the toast’s final geometry and immediate message/action availability; normal entry uses `translateY(-24px) → translateY(0)` plus opacity over `--duration-panel` with `--ease-responsive`.

**Ordered steps**
1. Inspect positioning, stack layout, existing transforms, entrance ownership, dismissal, and announcement timing. Determine whether the current `top` values actually affect positioning.
2. Move the final positioned value into the static style only if necessary to preserve current geometry; do not add positioning or indiscriminately set `top: 0`.
3. Replace keyframe `top` interpolation with translation and opacity, retaining the existing 24px travel. Confirm no competing transform owner; stop for a composition decision if there is one.
4. Replace 500ms/ease-in with panel/responsive tokens. Put final opacity/transform in the base state so correctness does not depend on `forwards`.
5. Add a separate opacity-only Reduced Motion entry. Keep arrival, dismissal, and stack mutation logically independent of animation completion.

**Reduced Motion:** no entrance translation; use an 80ms fade, with static final position and unchanged message/action feedback.

**Hard boundaries:** edit only `src/components/toast.css`; no queue policy, auto-dismiss duration, announcement semantics, DOM restructuring, dependency changes, or changes to button behavior. Expand scope explicitly if lifecycle code requires repair.

**Mechanical checks:** CSS lint/build through existing scripts; confirm keyframes no longer animate `top`; verify token resolution, final-state styles, Reduced Motion override precedence, and absence of transform collisions.

**Runtime/feel checks:** single and burst arrivals, long messages, actionable toasts, dismissal during entry, stack reflow, and preference changes. Check announcement timing and focus visibility; measure layout/frame behavior before claiming a performance improvement.

**Source-drift stop:** stop if the keyframe is shared unexpectedly, positioning differs from the inspected contract, another transform/animation owns the toast, or lifecycle logic depends on the current name/duration/fill mode.

### Plan C — Queue continuity first, release tuning second
**Covers:** F2 and relevant F5. **Evidence:** static excerpt; implementation is gated on animation API inspection.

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

**Target and conventions:** direct 1:1 manipulation, preserved grab offset, immediate interruption, and restrained settling. Preserve `nearestSlot(currentY)` target semantics; do not replace nearest-position reorder with momentum targeting.

**Ordered steps**
1. Trace `--drag-y`, `currentY`, pointer-down/cancel handlers, scroll coordinates, ordering commits, and `animateTo` implementation. Establish one presentation-position owner and document CSS-pixel coordinate space.
2. Ensure pointer capture and grab-offset preservation; convert viewport coordinates consistently if the consumer expects local translation. Store the latest position synchronously so release cannot use stale render state.
3. On re-grab, read the current displayed position before cancelling the settle. Continue from there; handle pointer cancellation, capture loss, and unmount without leaving a stuck dragging state.
4. Sample a short position/time history using monotonic timestamps; compute release velocity in CSS px/s. Preserve nearest-current-position selection and valid slot bounds.
5. Inspect API support for current position, cancellation, and initial velocity. Where supported, pass bounded measured velocity in its documented units and use a non-bouncing settle. If unsupported, stop for an explicit API adaptation decision—do not invent options or silently substitute a library.
6. For a duration-based API that satisfies continuity, start with the existing panel token’s 240ms through the established JS token bridge; do not duplicate a magic number. Validate before replacing the current 400ms behavior.

**Projection checkpoint:** a candidate endpoint is `clamp(position + velocity × horizonSeconds, validBounds)`, with a bounded, explicitly approved horizon. It is **not** a production target selector here; momentum-based slot selection requires separate authorization. Velocity handoff does not require changing slot semantics.

**Reduced Motion:** retain essential direct tracking; remove autonomous release travel and overshoot by committing immediately to the nearest slot. Preserve static insertion/selection feedback and existing reorder announcements. Preference changes during settling cancel motion and commit coherently.

**Hard boundaries:** start in `src/components/SortableQueue.tsx`; no reorder algorithm, persistence, keyboard command, threshold, or dependency changes. Approve any CSS-consumer or animation-helper edits separately. No spring migration or momentum targeting by default.

**Mechanical checks:** targeted types/lint/tests; cover coordinate conversion, latest-position release, slot bounds, cancellation, rapid re-grab, cleanup, preference changes, and unchanged keyboard reorder results.

**Runtime/feel checks:** grab at different offsets, drag beyond bounds, scroll during drag, release between slots, reverse quickly, re-grab mid-settle, and cancel. Check existing keyboard reorder/focus behavior; report pointer feel and frame pacing only after observation.

**Source-drift stop:** stop if `--drag-y` units/consumer, `currentY` ownership, `nearestSlot` semantics, or `animateTo` signature differs from the inspected baseline; missing presentation/cancellation/velocity capabilities also block the proposed continuity implementation.

## 4. Execution order and unverified states

1. **Plan A first:** highest likely keyboard-use leverage and shared timing consistency.
2. **Plan C investigation next:** resolve coordinate and animation ownership before cosmetic duration edits.
3. **Plan B:** bounded CSS correction; then finish Plan C once its API gate is resolved.

**Explicitly unverified:** effective global overrides; actual open/closed and mount behavior; focus restoration and hidden-state accessibility; toast positioning/announcements; drag capture, cancellation, velocity, and keyboard parity; Reduced Motion at startup and during interaction; smoothness, frame pacing, and measured performance. No files were changed, no plans were written to disk, and no browser/device validation was performed.
