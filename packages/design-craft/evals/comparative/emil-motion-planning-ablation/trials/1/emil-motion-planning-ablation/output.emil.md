# Motion-system audit and implementation roadmap

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | React-style TSX, CSS custom properties, CSS transitions and keyframes, utility-style arbitrary animation classes, and imperative pointer handling. No specific animation or positioning library is confirmed. |
| Motion ownership | Shared timing tokens in `src/styles/motion.css`; component-local CSS; inline animation utilities in TSX; imperative gesture logic in `SortableQueue.tsx`. |
| Existing conventions | `--duration-fast: 160ms`, `--duration-panel: 240ms`, `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. `src/components/Button.css` demonstrates explicit transition properties and an 80ms Reduced Motion override. |
| Product personality | Calm, precise, task-oriented. Immediate keyboard response takes precedence over decorative entrances. Spatial motion should explain a transition, not embellish it. |
| Design authority | `DESIGN.md` requires crisp motion, semantic tokens, visible focus, and Reduced Motion feedback. Preserve these decisions. |
| Evidence level | Static excerpts only. Declarations and handler calls are confirmed; rendered behavior, cascade, lifecycle, performance, and actual interaction frequency are not. |

**Frequency map — inferred from the product context, not measured:**

- **Very frequent:** command palette invocation, keyboard navigation, button actions.
- **Frequent:** contextual popovers; pointer updates during an active drag.
- **Event-driven:** toast arrivals and queue reorder completion. Daily volume is unknown.

The strongest intervention is removing unnecessary motion from repeated keyboard actions, followed by correcting shared overlay timing and notification feedback.

## 2. Vetted priority table

Ordered by expected user impact relative to implementation effort. Severity reflects design risk, not measured runtime defects.

| # | Severity | Category | Location | Confirmed evidence and risk | Recommendation |
|---|---|---|---|---|---|
| 1 | High | Purpose / frequency | `src/components/CommandPalette.tsx` | An unconditional 420ms `ease-in` animation utility accompanies a high-frequency keyboard surface. Its relationship to `open` is not shown. | Remove the animation; retain immediate state and focus feedback. |
| 2 | High | Responsiveness / scope | `src/styles/motion.css` | `.popover` declares `transition: all 360ms ease-in`. This permits unintended property transitions and uses a slow-starting curve. | Restrict properties and adopt the existing 160ms responsive tokens. |
| 3 | High | Performance / timing | `src/components/toast.css` | A 500ms `ease-in` entrance animates `top`, a layout-affecting property, alongside opacity. | Replace animated positioning with a short transform/opacity entrance. |
| 4 | Medium | Accessibility | Popover, palette, toast and queue excerpts | No local Reduced Motion handling is visible for these effects. Global coverage is unknown. | Resolve within each applicable change; preserve non-spatial feedback. |
| 5 | Medium | Gesture continuity | `src/components/SortableQueue.tsx` | Release requests a fixed `duration: 400` animation. Its units, cancellation behavior, and velocity handling are undisclosed. | Inspect the animation contract before specifying a release implementation. |
| 6 | Medium | Spatial causality | `src/styles/motion.css` | `.popover` explicitly uses a centered transform origin. This may be inappropriate **if** it scales from an anchored trigger. | Verify placement and transform ownership before changing the origin. |

**Intentionally excluded:** the existing button feedback is a valid local precedent. The queue's CSS variable write alone does not establish expensive descendant recalculation, and the excerpts do not establish dropped frames, focus loss, or failed interruptions.

## 3. Implementation plans

### Plan 01 — Make command palette invocation immediate

**Priority:** High · **Scope:** One TSX file · **Status:** Proposed

#### Current evidence — `src/components/CommandPalette.tsx`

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

#### Target behavior

Opening and closing the palette introduces no deliberate animation delay. Search, navigation, and selection remain immediately available through the existing interaction lifecycle. Visible focus and the change of state provide feedback.

#### Conventions and ordered steps

1. Inspect the `palette` keyframes, `data-open` selectors, and surrounding mount logic to establish how visibility is controlled.
2. Confirm that the animation class is not responsible for essential final-state visibility or positioning.
3. Remove the arbitrary animation utility. The intended wrapper is:

```tsx
<div data-open={open}>
  <SearchResults />
</div>
```

4. Preserve existing open-state semantics, keyboard handlers, focus management, and result rendering. Do not replace the animation with another timed effect.

**Reduced Motion:** The same immediate behavior applies in both preference modes. Preserve the visible focus indicator and immediate open/closed state change.

**Hard boundaries:** No new dependencies, timeouts, remount keys, search changes, focus deferral, or unrelated keyframe cleanup. Do not introduce a global animation reset.

**Mechanical checks:**
- Confirm `animate-[palette_420ms_ease-in_both]` is absent from this component.
- Confirm `data-open={open}` and `<SearchResults />` remain intact.
- Run the project's existing typecheck and component tests; require no new failures.

**Runtime / feel checks — to perform:**
- Repeatedly open, type, navigate, select, dismiss with Escape, and reopen.
- Confirm the first keystroke is accepted without waiting for visual completion.
- Check focus visibility and restoration across keyboard and pointer invocation.
- Inspect at 10% animation playback: no palette entrance, exit, or residual animation should appear.
- Repeat with Reduced Motion enabled.

**Source-drift stop condition:** Stop if the wrapper differs materially, the animation supplies essential visibility or positioning, or animation completion controls focus or unmounting. Establish a separate lifecycle-safe change rather than deleting the class blindly.

---

### Plan 02 — Constrain popover motion to responsive state changes

**Priority:** High · **Scope:** One shared CSS file · **Status:** Proposed

#### Current evidence — `src/styles/motion.css`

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

#### Target behavior

Existing popover state changes respond promptly, animate only intentional visual properties, and remain reversible during rapid toggling. Positioning must remain correct when placement changes.

#### Conventions and ordered steps

1. Inventory `.popover` consumers, state selectors, positioning transforms, and existing Reduced Motion overrides. Establish whether `transform` belongs to presentation or placement.
2. Follow `src/components/Button.css`: explicitly enumerate transition properties and reuse `--duration-fast` and `--ease-responsive`.
3. Where the element owns visual transforms, replace the transition declaration with:

```css
.popover {
  transform-origin: center;
  transition:
    opacity var(--duration-fast) var(--ease-responsive),
    transform var(--duration-fast) var(--ease-responsive);
}
```

4. If the same element's transform controls positioning, transition **opacity only**. Never interpolate placement updates.
5. For confirmed trigger-anchored scaling, replace `center` with the existing placement system's resolved origin value. If no reliable origin is available, retain the existing origin and defer geometry changes. Do not invent a positioning-library variable.
6. Add the local Reduced Motion override:

```css
@media (prefers-reduced-motion: reduce) {
  .popover {
    transition: opacity 80ms var(--ease-responsive);
  }
}
```

**Reduced Motion:** Retain brief opacity feedback. Where existing state selectors introduce decorative scaling or translation, neutralize only those visual offsets under the preference; preserve placement transforms.

**Hard boundaries:** Do not alter root token values, invent new easing curves, introduce scale keyframes, change portal placement, or modify focus and dismissal behavior. Do not add transforms solely to justify a transition.

**Mechanical checks:**
- Confirm `.popover` no longer contains `transition: all`, `360ms`, or `ease-in`.
- Confirm every transitioned property is explicitly named and the existing token definitions are unchanged.
- Run existing CSS lint and styling build checks; inspect the resulting cascade for competing rules.

**Runtime / feel checks — to perform:**
- Open and close representative popovers by keyboard and pointer; reverse direction before completion.
- At 10% playback, verify continuous reversal without restarting from an unrelated state.
- Check viewport-edge placement, scrolling, resizing, and any placement flips.
- Confirm focus remains visible throughout and placement changes do not glide across the screen.
- Enable Reduced Motion; verify immediate positioning with only brief opacity feedback.

**Source-drift stop condition:** Stop if `.popover` is shared with unrelated surfaces, essential properties depend on `all`, or presentation and positioning cannot be safely separated. Do not guess at transform ownership.

---

### Plan 03 — Replace the toast's layout-based entrance

**Priority:** High · **Scope:** One component stylesheet · **Status:** Proposed

#### Current evidence — `src/components/toast.css`

```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

#### Target behavior

A newly presented notification becomes readable promptly, with a restrained 8px entrance indicating arrival. Its resting position is established by layout, not by an animation's retained final frame.

#### Conventions and ordered steps

1. Inspect toast mounting, dismissal, stacking, positioning, existing transforms, and any `animationend` dependencies.
2. Confirm the resting layout establishes the equivalent of `top: 0` independently of animation. Preserve that resting position in base styles where necessary.
3. If this is a mount-only entrance with independent dismissal, replace the shown keyframes and animation declaration with:

```css
@keyframes toast-enter {
  from { transform: translateY(-8px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

.toast {
  animation: toast-enter var(--duration-fast)
    var(--ease-responsive) backwards;
}
```

4. Use the existing 160ms duration and `cubic-bezier(0.23, 1, 0.32, 1)` through their semantic tokens. Ensure the base state is fully visible after animation completion.
5. Add an opacity-only alternative following the local 80ms Reduced Motion precedent:

```css
@keyframes toast-enter-reduced {
  from { opacity: 0; }
  to { opacity: 1; }
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    animation: toast-enter-reduced 80ms
      var(--ease-responsive) backwards;
  }
}
```

**Reduced Motion:** Remove entrance travel completely while retaining notification arrival feedback. Preserve existing announcement behavior and reading time.

**Hard boundaries:** No changes to notification content, live-region semantics, dismissal timers, stacking order, or dependencies. Do not overwrite transforms owned by stacking or swipe interactions. Do not add persistent `will-change`.

**Mechanical checks:**
- Confirm neither entrance keyframe animates `top`, `left`, margins, or dimensions.
- Confirm the original 500ms timing and `forwards` dependency are removed.
- Verify token availability, keyframe references, resting styles, and existing stylesheet checks.

**Runtime / feel checks — to perform:**
- Trigger individual notifications, rapid arrivals, and dismissal during entry.
- At 10% playback, check for a single short approach without a terminal position jump.
- Confirm existing notifications do not replay their entrance when another arrives.
- Inspect a performance recording for layout attributable to the entrance; distinguish initial insertion and stack layout from per-frame animation work.
- Enable Reduced Motion and verify opacity-only arrival, readable content, and unchanged dismissal behavior.

**Source-drift stop condition:** Stop if stacking, swiping, or dismissal owns `transform`; if animation completion controls lifecycle; or if arrivals require reversible state transitions rather than mount-only keyframes. Specify a state-driven transition after inspecting that contract instead.

## 4. Execution order and verification gaps

| Order | Work | Dependency |
|---|---|---|
| 1 | Plan 01 — immediate command palette | Confirm visibility and focus ownership. |
| 2 | Plan 02 — responsive popovers | Confirm shared selector consumers and placement ownership. |
| 3 | Plan 03 — toast entrance | Confirm resting layout and animation lifecycle. |
| Follow-up | Queue gesture investigation | Obtain `animateTo`, `currentY`, `--drag-y` consumers, pointer cancellation, and Reduced Motion handling before planning changes. |

For the queue, the eventual acceptance criteria should be direct pointer tracking, continuous release from the displayed position, interruption by a new drag without snapping, and immediate slot settlement under Reduced Motion. A spring configuration or replacement duration is premature without the animation API contract.

**Explicitly unverified:** actual invocation frequency, generated utility CSS, computed styles, keyframe definitions outside the excerpts, focus behavior, accessibility announcements, transform ownership, interruption behavior, frame timing, browser compatibility, and effective Reduced Motion coverage.

All verification steps above are prospective. No files were changed, plans written to disk, or runtime checks performed.
