# Motion-system audit & implementation roadmap

**Diagnosis:** The console already has a suitable motion vocabulary. The highest-leverage improvement is to bring repeated interactions back to that vocabulary, remove unnecessary waiting, and preserve state feedback without introducing a new animation system.

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | React-style TSX, CSS custom properties, CSS transitions/keyframes, utility-style arbitrary animation syntax, pointer-event handlers and an unidentified `animateTo` helper. Exact dependencies are unknown. |
| Motion ownership | Shared tokens and popover styling in `src/styles/motion.css`; component-local animation in TSX and CSS; imperative movement in `SortableQueue.tsx`. |
| Existing conventions | `--duration-fast: 160ms`, `--duration-panel: 240ms`, `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. The latter is a strong ease-out-like curve: quick initial response followed by deceleration. |
| Local precedent | `src/components/Button.css` explicitly transitions one property, consumes semantic tokens, provides restrained press feedback and includes a Reduced Motion branch. Preserve it. |
| Product personality | Calm, precise, utilitarian. Motion should explain a change, not demand attention or delay the next action. |
| Evidence level | Supplied static excerpts and stated design requirements only. No commit identifier, complete component lifecycle, generated CSS or runtime evidence. |

**Frequency map — inferred from interaction roles, not measured usage:**

- **High-frequency:** command palette invocation, keyboard navigation and button activation. Prefer immediate feedback.
- **Repeated, contextual:** popover opening and dismissal. Preserve the relationship to the invoking control.
- **Event-driven:** toast arrival. Communicate state without repeatedly pulling attention away from work.
- **Continuous while engaged:** queue dragging, followed by discrete release and settlement. Preserve direct manipulation and interruption.

## 2. Vetted priorities

Ranked by expected operator impact, frequency, evidence confidence and correction cost. These are planning priorities, not confirmed runtime severity.

| Priority | Location | Static finding | Smallest safe correction |
|---|---|---|---|
| P1 | `src/components/CommandPalette.tsx` | Declares a 420ms ease-in animation on a keyboard-oriented surface. The class itself is unconditional despite the `open` state. | Remove decorative entry animation; preserve immediate input and visible focus. |
| P2 | `src/components/toast.css` | Animates `top` over 500ms with ease-in. Positional animation presents a layout-work risk; the duration and easing diverge from local conventions. | Use a short tokenized opacity entrance with a static final state. |
| P2 | `src/styles/motion.css` | `transition: all 360ms ease-in` gives broad transition ownership and uses a slow-starting curve. | Restrict transition properties and use responsive timing after checking placement ownership. |
| P2 | All three surfaces above | No local Reduced Motion treatment is shown, unlike the button precedent. Global coverage is unknown. | Include explicit feedback-preserving behavior in each correction; check existing overrides first. |
| P2 — investigate | `src/components/SortableQueue.tsx` | Raw `clientY` is written during movement; release uses `nearestSlot(currentY)` and a literal `400`. Coordinate ownership and interruption handling are not shown. | Verify tracking, release and re-grab contracts before changing mechanics. |

**Vetted out or deferred**

- `transform-origin: center` is not independently a defect. Placement, trigger geometry and whether scaling occurs are unknown.
- `transition: all` does not establish that layout or paint occurs on every change.
- The drag excerpt does not prove a grab-offset bug, stale coordinates, missing capture or broken momentum. Its animation API and duration units are unconfirmed.
- Neither dropped frames nor GPU compositing can be inferred from these excerpts.
- No new spring system, animation dependency, duration-token migration or decorative success motion is justified.

## 3. Implementation plans

The three plans address the highest-confidence corrections. Each is independently scoped, proposed, and based on the supplied static snapshot; the commit is unavailable. Code below describes proposed replacements, not applied changes.

### Plan A — Make command access immediate

**Priority:** P1 · **File:** `src/components/CommandPalette.tsx`

**Current excerpt**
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

**Target:** Opening presents the usable palette immediately. Focus and search availability do not depend on animation completion. Closing and reopening do not replay decorative motion.

**Convention:** Crisp feedback and visible focus take precedence over adding motion. An immediate state change needs no new duration token.

**Ordered implementation**
1. Inspect the generated animation, `palette` keyframes, `data-open` selectors, mounting behavior, focus owner and dismissal lifecycle.
2. Confirm that visibility, resting presentation and interaction eligibility are independent of the animation and its `both` fill mode.
3. Remove only the animation class, retaining the existing state attribute and child structure.

**Proposed replacement**
```tsx
export function CommandPalette({ open }: { open: boolean }) {
  return (
    <div data-open={open}>
      <SearchResults />
    </div>
  );
}
```

**Hard boundaries:** Do not change search behavior, keyboard bindings, focus ownership, mounting policy, accessibility semantics or shared keyframes. Do not introduce a timer or exit delay.

**Reduced Motion:** No spatial or opacity animation in either preference mode. Preserve immediate content, selected-result styling and visible keyboard focus.

**Mechanical checks**
```sh
rg -n 'palette_|@keyframes palette|data-open|animationend' src
git diff --check
```
Run configured typecheck and relevant palette tests. Confirm the arbitrary animation class is removed and the existing open/closed contract remains intact.

**Runtime/feel checks:** Invoke by keyboard and type immediately; verify first-character capture, visible focus, arrow navigation, Enter, Escape and focus restoration. Rapidly close/reopen during result updates. Repeat with Reduced Motion enabled. No invisible interactive results or stale opening state should remain.

**Source-drift stop:** Stop if the quoted component, keyframe ownership or `data-open` contract has changed, or if the animation currently provides required visibility, focus sequencing or dismissal behavior. Resolve that lifecycle dependency before removal.

### Plan B — Make toast arrival brief and non-spatial

**Priority:** P2 · **File:** `src/components/toast.css`

**Current excerpt**
```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target:** Communicate notification arrival with a brief fade, without moving the toast through the surrounding workspace or changing its lifetime.

**Convention:** Reuse `--duration-fast` and `--ease-responsive` from `src/styles/motion.css`. Follow the button’s explicit property ownership and local accessibility override pattern.

**Ordered implementation**
1. Inspect toast positioning, stacking, keyframe consumers, dismissal styles and animation-event listeners. Establish that `top: 0` is the intended resting position.
2. Move the resting position into the base rule and remove positional interpolation. Keep the original keyframe identifier.
3. Apply tokenized opacity-only entry and an explicit Reduced Motion override.

**Proposed replacement**
```css
@keyframes toast-enter {
  from { opacity: 0; }
  to { opacity: 1; }
}

.toast {
  top: 0;
  opacity: 1;
  animation: toast-enter var(--duration-fast) var(--ease-responsive);
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    animation: none;
  }
}
```

**Hard boundaries:** Preserve notification content, announcement semantics, timeout, stacking order and dismissal behavior. Do not change positioning mode, introduce translation, add `will-change` or modify shared tokens.

**Reduced Motion:** Render immediately at the resting position with full opacity. Notification content and existing semantic feedback remain available.

**Mechanical checks**
```sh
rg -n 'toast-enter|\.toast|animationend|animationcancel' src
git diff --check
```
Run configured CSS lint and notification tests. Confirm no `top` interpolation, no literal entry duration, and no dependency on entry completion for dismissal or announcement.

**Runtime/feel checks:** Trigger single and successive notifications, long content, manual dismissal during entry and automatic dismissal. Verify stable resting positions, readable feedback and unchanged lifetime in both motion modes. Collect a performance trace before making any performance-improvement claim.

**Source-drift stop:** Stop if `toast-enter` is shared with another lifecycle, if resting `top` is dynamically calculated, if opacity is owned by another state, or if removing entry animation would suppress required completion callbacks.

### Plan C — Narrow popover motion ownership

**Priority:** P2 · **File:** `src/styles/motion.css`

**Current excerpt**
```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target:** Existing opacity changes respond quickly; placement, size and unrelated style changes do not inherit an indiscriminate transition. Preserve the relationship between trigger and surface.

**Convention:** Use the existing fast interaction duration and responsive easing. Reserve panel timing for confirmed panel-scale transitions, not every floating surface.

**Ordered implementation**
1. Identify `.popover` consumers, open/closed selectors, actual changing properties, trigger placement, origin metadata, positioning transforms and unmount policy.
2. Confirm opacity is an existing visibility signal and that transform interpolation is not required for placement or state continuity.
3. Replace the broad transition with opacity-only timing. Retain the existing origin without introducing scaling; origin is irrelevant to the proposed fade.
4. Disable interpolation under Reduced Motion while retaining the existing endpoint styles.

**Proposed replacement**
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

**Hard boundaries:** Do not invent placement selectors, overwrite positioning transforms, add scale, modify portal behavior, change focus management or introduce delayed unmounting. No new tokens or dependencies.

**Reduced Motion:** Show and hide immediately at the correct placement. Preserve visible focus, selected state and existing trigger-expanded feedback.

**Mechanical checks**
```sh
rg -n '\.popover|transform-origin|transitionend|data-placement|data-side' src
git diff --check
```
Run configured CSS lint and overlay tests. Confirm the rule no longer transitions `all`, position, dimensions or transforms. Verify no lifecycle logic depends on a removed transition event.

**Runtime/feel checks:** Exercise keyboard and pointer opening, Escape, outside dismissal, rapid reversal, viewport-edge placement and scrolling. Verify no unexpected movement, focus loss, invisible hit targets or delayed keyboard access. Repeat with Reduced Motion enabled.

**Source-drift stop:** Stop if opacity is not an existing state signal, if the selector covers incompatible overlay types, if transforms carry intentional anchored motion, or if placement/dismissal depends on the current transition contract. Establish actual ownership before revising the replacement.

## 4. Execution order and remaining evidence

1. **Command palette:** highest expected throughput benefit; establish the immediate keyboard-response baseline.
2. **Toast:** isolated correction to timing and positional interpolation.
3. **Popover:** apply after confirming shared-selector and placement contracts.
4. **Queue investigation:** independently verify direct manipulation before authorizing any behavioral change.

For the queue, check pointer capture, grab offset, coordinate conversion, one-to-one tracking, release position, edge slots, cancellation and re-grab during settlement. A re-grab should continue from the displayed position, not the previous target. Preserve `nearestSlot(currentY)` and existing release semantics unless observed evidence warrants a separate correction. Verify that Reduced Motion retains direct tracking and communicates the final slot without unnecessary settlement travel.

**Explicitly unverified:** generated styles, global overrides, mounting and exit lifecycles, actual interaction frequency, keyboard and accessibility behavior, Reduced Motion outcomes, placement geometry, gesture continuity, frame pacing and perceived responsiveness.

**Status:** Static audit and proposed roadmap only. No files changed, plans written to disk, commands executed against the project, or browser/device validation performed.
