## 1. Recon summary

- **Stack signals:** TSX components, CSS custom properties, CSS transitions/keyframes, an arbitrary-value animation utility, and imperative pointer-driven animation. The animation utility’s implementation and `animateTo` API are not supplied.
- **Motion locations:** shared values and popover styles in `src/styles/motion.css`; component-local palette, toast, queue, and button behavior.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. The button demonstrates an explicit-property transition, subtle press feedback, and an 80ms Reduced Motion override.
- **Product personality:** calm, crisp, workday-oriented. Motion should connect actions to results, not delay input, focus, dismissal, or the next task.
- **Frequency map — planning assumptions, not measurements:** button presses and command invocation are likely high-frequency; popovers recur during navigation; toasts are event-driven and may burst; sorting is episodic, with continuous pointer updates during each drag.
- **Evidence level:** static excerpts only. Declarations and visible control flow are established; effective styles, mounting behavior, interaction correctness, rendering cost, and perceived quality are not.

## 2. Vetted priorities

| Priority | Finding and static evidence | Recommended disposition |
|---|---|---|
| P1 | Palette declares an unconditional `420ms ease-in` animation class; `open` only appears as a data attribute in the excerpt. Keyframes and visibility rules are absent. | Make animation state-driven and interruptible; keep input/focus readiness independent of animation. Do not infer that closing currently fails. |
| P1 | Queue release requests `400` duration; pointer updates write `clientY` to `--drag-y`. Coordinate conversion, final-sample synchronization, and cancellation are not shown. | Establish coordinate/state ownership before shortening the settle animation; ensure re-grab and cancellation are deterministic. |
| P1 | No Reduced Motion path is shown for palette, popover, toast, or queue; only the button supplies one. | Add explicit paths preserving state feedback. This is a coverage gap in the evidence, not proof that global handling is absent. |
| P2 | Popover uses `transition: all 360ms ease-in` and a centered transform origin. | Restrict transitioned properties, reuse tokens, and use anchor-aware origin only if scaling is retained. |
| P2 | Toast animates `top` and opacity for `500ms ease-in`, retaining the final animation state. | Use a short, explicit entrance without positional-property animation; inspect stacking and transform ownership first. `top` is a layout-related risk, not a measured bottleneck. |

## 3. Implementation plans

### Plan A — Consistent, state-driven palette and popover motion

**Exact files/current excerpts**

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
- Palette entrance: opacity plus at most a small translation, using `--duration-panel` and `--ease-responsive`; exit uses `--duration-fast`.
- Popover: explicit opacity/transform transitions using `--duration-fast` and `--ease-responsive`; avoid scale unless it communicates an anchored expansion.
- Both accept input and dismiss immediately. Animation must not serve as the clock for focus changes or task availability.
- Preserve semantic tokens and visible focus. Keep the button’s existing behavior unchanged.

**Ordered steps**
1. Locate palette keyframes, utility generation, popover positioning, open/closed selectors, mount ownership, focus handling, and existing reduced-motion overrides.
2. Confirm who owns each element’s transform and who controls removal. Document the actual state sequence before changing animation declarations.
3. Replace the palette’s literal animation utility with a local class and explicit open/closed rules in `src/styles/motion.css`, following the existing selector convention.
4. Use reversible transitions where compatible with current presence handling. On close, immediately end interaction and restore focus; retain a visual exit only if presence infrastructure already supports it safely.
5. Replace popover `all` with explicit properties. If scaling remains, derive origin from actual placement rather than assuming an anchor direction.
6. Add scoped Reduced Motion rules and tests for rapid open → close → open.

**Hard boundaries**
- Do not rewrite search, selection, positioning, modal semantics, or keyboard bindings.
- Do not introduce animation-duration timers for focus or unmounting. Do not animate positioning transforms owned by another system.
- Do not add a presence library solely to obtain an exit animation; immediate removal is acceptable.

**Mechanical checks**
- Inspect the diff for removed `all`, `360ms`, `420ms`, and `ease-in` in the targeted rules.
- Verify each state has an explicit final opacity/transform and that generated CSS includes the new selectors.
- Test closed content’s focusability, focus restoration, interruption, and cleanup through the project’s existing test infrastructure.

**Runtime/feel checks — to perform**
- Keyboard invoke, type immediately, navigate results, press Escape, and reopen rapidly.
- Check anchored placement, clipped content, focus visibility, and absence of delayed input or a flash on initial render.

**Reduced Motion**
- Remove translation/scale; use an opacity-only transition capped at 80ms, matching the local precedent’s reduced duration.
- Preserve immediate visibility, dismissal, focus transfer, and open-state feedback; do not override unrelated positioning transforms.

**Source-drift stop**
- Stop and revise if actual keyframes, presence ownership, positioning transforms, or global overrides differ from these assumptions. Do not layer competing state machines or transforms.

### Plan B — Short, stable toast entrances

**Exact file/current excerpt**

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
- Establish the toast’s final position through layout; animate only opacity and a small visual offset, initially 6px.
- Use `--duration-fast` and `--ease-responsive`. Toast text, actions, and announcement must not wait for entrance completion.

**Ordered steps**
1. Inspect positioning, stacking/reorder behavior, transform ownership, dismissal styles, and announcement lifecycle.
2. Set the nonanimated base to the intended final visible state. Translate the current `top: 0` endpoint into base styling only if positioning rules require it.
3. Replace the keyframes with `opacity: 0; transform: translateY(-6px)` → `opacity: 1; transform: translateY(0)`, only if the toast owns its transform.
4. Replace `500ms ease-in` with the existing fast/responsive tokens. Remove `forwards` once the base style supplies the final state; retain the keyframe name.
5. Add a scoped opacity-only Reduced Motion entrance; ensure animation never controls announcement or expiration timing.

**Hard boundaries**
- Do not alter toast lifetime, live-region policy, content, action semantics, or stack ordering.
- Do not overwrite a stacking transform. If a separate animation surface is necessary, stop for a scoped structural revision rather than modifying unknown markup.

**Mechanical checks**
- Confirm entrance keyframes no longer animate `top`; verify the base remains visible with animation disabled.
- Check token resolution, reduced-rule precedence, action focus styling, and existing lifecycle tests.
- Confirm rerenders do not unintentionally restart entrance or announcement behavior.

**Runtime/feel checks — to perform**
- Exercise one toast, rapid arrivals, long text, focused actions, dismissal during entrance, and stack movement.
- Check that final placement stays stable and entrances remain noticeable without competing with work.

**Reduced Motion**
- Use opacity only, at 80ms; no translated entrance. Preserve content, actions, and existing announcements.

**Source-drift stop**
- Stop if additional keyframes, stack transforms, inherited positioning, or animation-event lifecycle dependencies change the meaning of this replacement.

### Plan C — Direct manipulation with a short, interruptible settle

**Exact file/current excerpt**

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
- Maintain direct pointer tracking during drag; do not ease pointer movement.
- On release, commit ordering independently of a short visual settle, targeting `--duration-fast` and the responsive easing.
- New input interrupts an active settle without snapping back to an obsolete position.

**Ordered steps**
1. Trace `--drag-y` consumption, `currentY` updates, slot coordinates, scrolling, pointer capture/cancel, and `animateTo` implementation.
2. Establish one coordinate contract for pointer position, drag offset, and slot targets. Keep the latest drag sample synchronously available to release logic.
3. Confirm duration units and cancellation support. Bridge the existing CSS motion tokens through the project’s established JS-token mechanism; do not assume `160` means milliseconds.
4. Cancel any active settle on a new drag. Start from the current rendered position and settle to the current valid slot.
5. Commit logical order once, independent of completion; clean up on pointer cancellation and unmount. Treat cancellation according to existing reorder semantics.
6. Apply Reduced Motion preference to the imperative path, including preference changes during an active settle.

**Hard boundaries**
- Do not change sorting rules, persistence, selection, or supported keyboard commands.
- Do not add spring physics, continuous easing, or arbitrary frame throttling without evidence.
- Preserve existing keyboard reorder and focus feedback; report missing keyboard support separately rather than silently expanding scope.

**Mechanical checks**
- Test coordinate conversion with a nonzero container origin and scrolling; test release using the latest pointer sample.
- Test re-grab, pointer cancel, unmount, reduced preference, and exactly-once order commitment.
- Verify `animateTo` units, token resolution, cancellation, and cleanup; check that stale completion callbacks cannot overwrite newer state.

**Runtime/feel checks — to perform**
- Test slow/fast drags, release near slot boundaries, scrolling, immediate re-grab, and existing keyboard reorder.
- Check pointer attachment, no release jump, stable focus, and readiness for the next operation.

**Reduced Motion**
- Preserve direct manipulation while dragging; make post-release settling immediate.
- Retain the destination indicator and existing reorder/status feedback. Do not introduce color-only feedback.

**Source-drift stop**
- Stop if `animateTo` controls logical ordering, cannot be cancelled, uses different units, or the coordinate pipeline differs from the assumed model. Resolve ownership before changing timing.

## 4. Execution order and verification limits

1. Confirm shared token scope, state ownership, and Reduced Motion handling; implement **Plan A** first.
2. Implement **Plan B** as a small, independently reviewable change.
3. Implement **Plan C** after resolving its coordinate and animation contracts; it carries the most interaction risk.

**Explicitly unverified:** effective CSS, animation utility generation, keyframes, mounting and exit behavior, focus/accessibility semantics, announcement timing, transform composition, drag coordinates, keyboard reorder support, rendering performance, and perceived timing. All runtime/feel checks above are proposed validation—not completed browser, device, or user testing.
