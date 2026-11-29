## 1. Recon summary

- **Stack signals:** TSX components, CSS custom properties and keyframes, plus utility-style arbitrary animation syntax. The snippets do not establish the framework version or animation library.
- **Motion locations:** shared motion styles, component CSS, a command-palette class, and imperative pointer/release handling.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive`. The button demonstrates explicit-property transitions, restrained movement, and an 80ms Reduced Motion override.
- **Authority:** `DESIGN.md` requires crisp motion, semantic tokens, visible focus, and Reduced Motion feedback.
- **Product personality:** calm, precise, interruption-light. Motion should explain changes, not delay commands or compete with sustained keyboard work.
- **Frequency map — planning assumptions, not measurements:** palette and popovers are recurring interactions; toasts are event-driven and potentially bursty; dragging updates continuously during a gesture, with one settle per release.
- **Evidence level:** static excerpts only. Timing and property declarations are observable; rendered effects, interaction correctness, performance, and accessibility outcomes are unverified.

## 2. Vetted priorities

| Priority | Finding supported by excerpts | Why address it | Scope |
|---|---|---|---|
| P1 | Palette declares `420ms ease-in`; `open` sets an attribute but does not visibly gate animation in this excerpt. | The timing diverges from shared conventions. Opening/reopening and closed-state behavior need explicit contracts. No claim that these currently fail. | Plan 1 |
| P1 | Popover uses `transition: all 360ms ease-in` and a centered origin. | `all` permits unintended properties to animate; timing is outside the existing tokens. Origin should reflect the actual anchor if scaling remains. | Plan 1 |
| P1 | Drag release requests a fixed 400ms settle; pointer movement writes raw `clientY`. | Release timing diverges from tokens. Coordinate consumption, interruption, and keyboard equivalence require inspection before changing behavior. | Plan 3 |
| P2 | Toast animates `top` and opacity for 500ms with `ease-in`. | Replace positional-property animation with bounded transform motion and faster feedback. Actual layout/paint cost is not established. | Plan 2 |
| P1, cross-cutting | Only the button excerpt shows Reduced Motion handling. | Each changed surface needs an explicit reduced path. This is an evidence gap, not proof that global coverage is absent. | All plans |

## 3. Implementation plans

### Plan 1 — Normalize palette and popover state transitions

**Files and exact current excerpts**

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

**Target behavior and conventions**
- Palette entrance: opacity plus at most 4px vertical translation, using `--duration-fast` and `--ease-responsive`.
- Popover entrance: opacity plus at most 4px translation from the anchored direction; avoid adding scale. Transition only the intended properties.
- Closing must disable interaction immediately; any retained visual exit must not delay focus restoration or subsequent commands.
- Preserve semantic tokens, existing positioning ownership, and visible keyboard focus.

**Ordered steps**
1. Read the full files and trace palette keyframes, `data-open` selectors, mounting, portal/overlay logic, focus management, and popover positioning.
2. Establish which layer owns presence and closed-state semantics. Keep a single owner; do not introduce a second visibility system.
3. Replace the palette’s literal animation class with state-driven motion in the established styling system. Animate entry only when opening; do not replay on result updates.
4. Replace the popover’s `all` transition with explicit opacity/transform transitions using the existing fast/easing tokens.
5. Preserve any positioning transform: use an existing inner visual layer or another supported composition mechanism rather than overwrite it.
6. Add Reduced Motion overrides and focused state-transition tests.

**Hard boundaries:** no token-value changes, search debounce, command execution delay, overlay redesign, or speculative focus rewrite. Do not add exit-presence infrastructure solely for decoration.

**Mechanical checks:** existing lint/type/build checks; verify the old palette literal and popover `all` declaration are gone; inspect generated CSS and selector precedence; test open → close → reopen and result updates without animation replay. Assert closed content is not keyboard-interactive under the established presence model.

**Runtime/feel checks — future:** rapid keyboard invocation, Escape, focus return, command activation during entrance, anchored placement, and reopen during an unfinished transition. Confirm motion does not gate input.

**Reduced Motion:** remove translation; use an 80ms opacity-only change or immediate visibility when required by presence handling. Keep focus and open/closed feedback; follow an existing reduced-duration token if one is found.

**Source-drift stop:** stop and re-scope if full-file inspection reveals different motion definitions, competing visibility owners, positioning-transform conflicts, or missing focus/closed-state infrastructure that cannot be preserved with a local change.

### Plan 2 — Make toast arrival short and non-displacing

**File and exact current excerpt**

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

**Target behavior and conventions**
- Enter from `translateY(-8px)` and opacity 0 to the established resting transform and opacity 1.
- Use `--duration-fast` and `--ease-responsive`; final placement must come from base layout, not animation fill.
- Keep notification feedback legible without extending display lifetime or stealing focus.

**Ordered steps**
1. Inspect the complete toast styles and rendering owner for positioning, transform usage, stacking, entrance triggers, dismissal, and existing reduced rules.
2. Establish the current resting position in base styles; do not assume removing the animated `top: 0` preserves it.
3. Replace `top` keyframes with transform/opacity keyframes. If transform already has an owner, use the established composition or inner-layer pattern.
4. Replace literal duration/easing with the shared tokens. Ensure base styles represent the fully visible state so animation completion is not required for visibility.
5. Add reduced keyframes and tests for insertion, rerender, and removal behavior.

**Hard boundaries:** no changes to notification order, dwell timers, live-region semantics, dismissal actions, or stack-reflow policy. Do not add reflow animation or assert compositor execution.

**Mechanical checks:** confirm entrance keyframes no longer animate `top`; verify resting positioning and transform composition; run existing style/build checks; test that ordinary rerenders do not restart arrival.

**Runtime/feel checks — future:** single arrival, bursts, multiline content, dismissal during arrival, and action-button focus. Inspect for flashes, overlap, or obscured controls without assuming those defects currently exist.

**Reduced Motion:** opacity-only entrance at 80ms, with no translated start position. Preserve message visibility, announcements, and existing timers.

**Source-drift stop:** stop if `top` controls essential placement, transforms drive stack positioning, or another renderer owns entrance timing; revise the change around that ownership before implementation.

### Plan 3 — Preserve direct drag tracking; shorten and interrupt release settling

**File and exact current excerpt**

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

**Target behavior and conventions**
- Pointer tracking remains immediate, without easing or added smoothing.
- Release settles to the chosen slot using `--duration-fast` and the responsive easing, translated through the actual animation API.
- A new gesture cancels or retargets settling from the current visual position without a jump.
- Logical order and keyboard feedback must not wait for decorative animation completion.

**Ordered steps**
1. Trace `--drag-y`, `currentY`, coordinate conversion, slot calculation, `animateTo` units/easing/cancellation, and reorder commit ownership.
2. Verify how the latest pointer position reaches release logic. Preserve the existing coordinate contract; raw `clientY` alone does not establish a defect.
3. Locate an existing JS token bridge. Reuse it; otherwise introduce the smallest local resolver for the existing CSS tokens, converting units for the confirmed API rather than duplicating a literal 160.
4. Replace the fixed release duration and map the easing correctly. Ensure no transition smooths active pointer tracking.
5. Add interruption handling using the existing controller API. Preserve commit ordering, pointer cancellation, and cleanup.
6. Audit the existing keyboard reorder path and preserve equivalent destination feedback. If absent, scope that accessibility work explicitly rather than inventing shortcuts in this motion patch.

**Hard boundaries:** no changes to sorting rules, slot thresholds, pointer coordinates, autoscroll, persistence, or gesture activation without separate evidence. No new animation dependency.

**Mechanical checks:** existing type/lint/tests; token-unit and easing conversion tests; release uses the latest position; cancel/re-grab leaves no stale completion callback; reorder commits once; cleanup prevents animation updates after teardown.

**Runtime/feel checks — future:** short/long moves, scrolling while dragging, release outside the queue, cancellation, immediate re-grab, and keyboard reorder with visible focus. Confirm direct tracking and no post-release input lock.

**Reduced Motion:** keep direct pointer-following feedback; snap to the destination without animated settling. Preserve insertion indicators, logical-order feedback, focus, and existing announcements. Test preference changes during an active settle.

**Source-drift stop:** stop if animation units, coordinate ownership, cancellation, or commit timing differ from the assumed contract; do not patch `400` in isolation.

## 4. Recommended execution order and unverified states

1. **Inspect ownership and existing reduced rules first**, without broadening the implementation scope.
2. **Plan 1:** normalize the highest-frequency command surfaces and their state contracts.
3. **Plan 2:** apply the small, isolated toast improvement.
4. **Plan 3:** implement after coordinate, animation, and reorder ownership are understood.
5. Run mechanical checks, then the proposed runtime checks in normal and Reduced Motion modes.

**Explicitly unverified:** actual animation playback, palette keyframes, generated utility CSS, mounting/presence behavior, focus trapping/restoration, announcement behavior, popover anchoring, toast positioning/stacking, drag coordinate correctness, keyboard sorting, animation-library semantics, frame performance, and device/browser feel. No files were edited and no runtime validation was performed.
