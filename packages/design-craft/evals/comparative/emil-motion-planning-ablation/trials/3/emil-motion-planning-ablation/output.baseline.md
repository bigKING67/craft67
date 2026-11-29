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
