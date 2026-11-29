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
