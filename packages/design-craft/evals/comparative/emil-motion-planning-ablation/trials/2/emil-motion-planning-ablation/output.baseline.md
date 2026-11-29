## 1. Recon summary

- **Stack signals:** React/TSX, CSS custom properties and keyframes, a utility-style arbitrary animation class, and an imperative `animateTo` call. The animation engine and utility compiler are not established.
- **Motion locations:** shared timing in `src/styles/motion.css`; palette entry in `src/components/CommandPalette.tsx`; toast entry in `src/components/toast.css`; pointer tracking and release settling in `src/components/SortableQueue.tsx`.
- **Existing conventions:** `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive`. `src/components/Button.css` demonstrates property-specific transitions, token reuse, and an explicit Reduced Motion override. Preserve this local precedent; its 80ms value is not automatically a global policy.
- **Authority and personality:** `DESIGN.md` calls for crisp motion, semantic tokens, visible focus, and feedback-preserving Reduced Motion. For this calm, all-day console, motion should explain state changes, not delay input or decorate routine work.
- **Expected frequency map, not measured:** button feedback is pervasive; palette/popover interactions are likely frequent; toast frequency depends on operational events; queue dragging is episodic but pointer updates are continuous during a gesture.
- **Evidence level:** static snippets only. No files were inspected beyond the supplied excerpts; no checks or runtime validation were performed. Unshown styles, keyframes, lifecycle logic, and global accessibility rules remain unknown.

## 2. Vetted priorities

| Priority | Finding and static evidence | Intended improvement | Confidence / limitation |
|---|---|---|---|
| P1 | Palette declares `420ms ease-in`; `open` is exposed only through `data-open` in the excerpt. | Fast, state-driven opening with immediate input readiness; explicit close and interruption behavior. | Timing is certain; keyframes, visibility rules, mounting, and replay behavior are unknown. |
| P1 | Popover uses `transition: all 360ms ease-in` and a central origin. | Transition only necessary properties using existing timing/easing; preserve anchor continuity if scaling. | Declaration is certain; actual transitioning properties and placement logic are unknown. |
| P1 | Toast animates `top` and opacity for `500ms ease-in`. | Short transform/opacity entry without moving layout geometry. | `top` is a layout-position property; whether it currently has an effect or causes costly work is unverified. |
| P1 | No Reduced Motion handling is visible for palette, popover, toast, or queue. | Add or confirm explicit, feedback-preserving paths for each. | Coverage gap in evidence, **not proof** that the project lacks global handling. |
| P2 | Queue release uses `animateTo(..., { duration: 400 })`; pointer tracking writes `clientY` directly. | Keep direct manipulation immediate; use short, interruptible settling to the resolved slot. | Duration units, coordinate conversion, cancellation, and animation implementation are unknown. |

## 3. Implementation plans

These are bounded implementation proposals, not completed changes. Inspect the actual files and related definitions before applying them.

### Plan A — Normalize palette and popover state motion

**Files and current excerpts**
- `src/styles/motion.css`:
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
- `src/components/CommandPalette.tsx`:
  ```tsx
  <div data-open={open} className="animate-[palette_420ms_ease-in_both]">
    <SearchResults />
  </div>
  ```

**Target behavior and conventions**
- Start palette opening at `--duration-panel` and popover opening at `--duration-fast`, both with `--ease-responsive`; these are initial tuning choices, not measured optima.
- Prefer opacity plus a small translation if spatial explanation is useful; omit scale by default. If existing scale is retained, derive origin from actual placement rather than assuming an anchor.
- Opening must not defer focus or typing until an animation ends. Closing must preserve the existing dismissal and focus-restoration contract.

**Ordered steps**
1. Locate palette keyframes, `data-open` selectors, utility generation, popover placement, and mount/unmount ownership. Confirm how hidden content leaves the tab order.
2. Replace `transition: all` with an explicit property list. Retain positioning transforms by composing with them or using an existing inner motion wrapper; do not overwrite anchor placement.
3. Remove the palette’s literal 420ms animation in favor of state-bound CSS using existing tokens. Animate only genuine open/close changes, not search-result updates.
4. Define terminal open/closed styles independently of animation fill modes. Preserve the current lifecycle; use immediate close if an exit phase would require redesigning it.
5. Make reopen/close interruptions resolve to the latest requested state without delayed focus work or stale completion callbacks.
6. Add a Reduced Motion override: remove translation/scale; use an optional opacity-only transition capped at 80ms, or immediate visibility. Keep state and focus feedback intact.

**Hard boundaries**
- No focus-trap, keyboard shortcut, search, semantic-role, stacking, or placement redesign.
- Do not delay interactivity, introduce new timing tokens, or change shared token values for this patch.
- Leave `src/components/Button.css` unchanged.

**Mechanical checks — to run**
- Type-check/build; verify the utility class is removed and token-based replacement CSS is included.
- Check for remaining `transition: all` on the affected selector and literal palette timing.
- Add state tests for open, close, repeated toggles, result rerenders, and hidden-content focusability; assert lifecycle completion without requiring motion.

**Runtime/feel checks — to perform**
- Open from keyboard, type immediately, dismiss, and reopen rapidly. Confirm visible focus, correct restoration, no result-update replay, and no residual invisible input blocker.
- Check popovers at each supported placement for anchor stability; compare normal and Reduced Motion behavior.

**Source-drift stop condition**
- Stop if selectors, keyframes, mounting, or placement ownership differ from the excerpt, or if the declarations serve unrelated surfaces. Re-establish the actual state contract before editing.

### Plan B — Make toast entry brief and geometry-safe

**File and current excerpt**
- `src/components/toast.css`:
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
- Enter using opacity and a small translation toward the resting position, initially 8px rather than 24px.
- Use `--duration-fast` and `--ease-responsive`. The toast should become readable promptly without changing notification delivery or lifetime.

**Ordered steps**
1. Inspect positioning, stack layout, existing transforms, dismissal rules, and any other consumers of `toast-enter`.
2. Preserve the intended resting position in base CSS; do not simply delete `top: 0` if it currently establishes that position.
3. Replace animated `top` with `translateY(-8px)` to zero, provided entry direction matches actual placement. Compose safely with existing transforms.
4. Set duration/easing through existing tokens. Establish visible resting styles outside the keyframe so content does not depend on `forwards` to remain visible.
5. For Reduced Motion, remove translation and use opacity only for at most 80ms, or show immediately. Preserve announcements, status text, and dismiss controls.

**Hard boundaries**
- No changes to toast lifetime, announcement semantics, action availability, notification ordering, or dismissal behavior.
- No bounce, scale, stagger, persistent `will-change`, or speculative layer promotion.

**Mechanical checks — to run**
- Confirm `toast-enter` no longer animates geometry properties and that resting opacity/position are explicit.
- Check all keyframe consumers and transform composition; build CSS and test visible output when animation is disabled.
- Verify existing notification/lifetime tests still pass; add coverage only where behavior is affected.

**Runtime/feel checks — to perform**
- Trigger single and burst arrivals; inspect entry, stack stability, long content, action focus, and dismissal during entry.
- Verify normal and Reduced Motion paths remain readable and do not obscure focus. Use profiling if performance claims are needed; do not infer them from property choice alone.

**Source-drift stop condition**
- Stop if `top` drives shared positioning, the toast has an existing transform controller, or the keyframe is shared with other notification types. Resolve ownership before replacing properties.

### Plan C — Keep queue tracking direct; shorten release settling

**File and current excerpt**
- `src/components/SortableQueue.tsx`:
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
- Preserve immediate pointer tracking; add no tween or easing to each pointer move.
- Settle to the resolved slot using the equivalent of `--duration-fast` and `--ease-responsive`, with interruption support.
- Logical reorder, focus, and success feedback must not depend on animation completion.

**Ordered steps**
1. Inspect `animateTo`, duration units, easing support, `--drag-y` consumers, `currentY` updates, coordinate conversion, pointer capture, and cancellation.
2. Confirm release uses the latest position in the same coordinate space as `nearestSlot`. Change coordinate logic only if a concrete mismatch is found.
3. Replace the fixed release duration through an existing token-to-JS bridge. If none exists, add a narrowly scoped conversion at gesture setup—not a computed-style read on every move.
4. Use a single owner for settle transforms. Cancel/retarget settling on a new drag and clean up on cancellation/unmount.
5. Under Reduced Motion, snap to the resolved slot without spatial settling. Preserve slot indication, final order feedback, focus, and any existing announcement.
6. Keep any existing keyboard reorder immediate and compatible with the same terminal state; do not add keyboard dragging as an incidental motion refactor.

**Hard boundaries**
- No spring/bounce, per-move animation, speculative throttling, sorting algorithm change, or animation-dependent data commit.
- Do not assume `{ duration: 400 }` means milliseconds until the API is verified.

**Mechanical checks — to run**
- Test token conversion, latest-position release, cancellation, interruption, cleanup, and final-state equality across motion preferences.
- Confirm there are no new per-move layout reads and no stale callback that can overwrite a later reorder.

**Runtime/feel checks — to perform**
- Test release between slots, rapid re-grab, scrolling during drag, pointer cancellation, and any existing keyboard reorder.
- Confirm the item tracks without added lag, settles without overshoot, and reaches the same order under Reduced Motion.

**Source-drift stop condition**
- Stop if animation units, coordinate ownership, or state commitment differ from assumptions, or if `animateTo` is shared. Establish its contract and consumers before changing release behavior.

## 4. Execution order and unverified states

1. **Plan A first:** highest expected keyboard-workflow leverage; establish token and Reduced Motion patterns without changing shared values.
2. **Plan B next:** contained CSS improvement, conditional on positioning ownership.
3. **Plan C last:** more state, coordinate, and animation-engine dependencies.

**Explicitly unverified:** actual animation playback and duration, hidden-state semantics, focus management, global Reduced Motion coverage, transform conflicts, toast positioning and lifetime, drag coordinate correctness, cancellation support, keyboard reordering, browser/device behavior, performance, and user-perceived feel. All checks above are proposed acceptance work—not reported results.
