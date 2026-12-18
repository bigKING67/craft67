# Motion-system audit and implementation roadmap

**Diagnosis:** The existing motion vocabulary suits a calm operations console, but several component-level implementations bypass it. The highest-value improvement is to remove unnecessary motion from repeated keyboard interactions, then standardize transient feedback and overlay transitions without changing interaction semantics.

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | React-style TSX, CSS custom properties, CSS transitions and keyframes, an arbitrary-value animation utility, and imperative pointer handling. The animation engine behind `animateTo` is unknown. |
| Motion ownership | Shared tokens and popover rules in `src/styles/motion.css`; component-local CSS for buttons and toasts; inline animation configuration in the palette; pointer-driven updates in the queue. |
| Existing conventions | `--duration-fast` (160ms), `--duration-panel` (240ms), and `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`), a strong ease-out-like response. |
| Local precedent | `src/components/Button.css` explicitly scopes transition properties, consumes semantic tokens, provides press feedback, and includes a Reduced Motion override. Preserve it. |
| Product personality | Quiet, precise, workday utility. Motion should explain state changes, not demand attention. Keyboard input and visible focus take precedence over animation. |
| Evidence level | Supplied static excerpts only. No complete component lifecycle, dependency inventory, commit identifier, computed styles, or runtime evidence. |

**Frequency map — inferred from the product context, not measured usage:**

- **High frequency:** command palette invocation, keyboard navigation, button presses. Prefer immediate feedback without travel.
- **Repeated:** popovers and contextual controls. Use narrowly scoped, interruptible transitions.
- **Event-driven:** toast notifications. Keep feedback readable and restrained, including during bursts.
- **Task-dependent:** queue reordering. Prioritize direct tracking, interruption, and predictable placement over decorative settling.

## 2. Vetted priorities

Ranked by expected user impact, frequency, confidence in the static evidence, and implementation cost. Priorities describe remediation urgency, not observed runtime failures.

| Priority | Location | Static finding and associated risk | Smallest safe correction |
|---|---|---|---|
| **P1** | `src/components/CommandPalette.tsx` | An unconditional 420ms `ease-in` animation utility is attached to a likely high-frequency keyboard surface. Its relationship to `open` is not established. | Remove decorative wrapper animation; preserve immediate input, focus, and state changes. |
| **P2** | `src/components/toast.css` | A 500ms accelerating entrance animates `top` and opacity. `top` can incur layout work; no local reduced-motion branch is shown. | Replace positional keyframes with a short, tokenized opacity transition. |
| **P2** | `src/styles/motion.css` | `transition: all 360ms ease-in` grants broad transition ownership and bypasses existing timing conventions. | Restrict transitions to confirmed visual properties and use semantic tokens. |
| **P2 · investigate** | `src/components/SortableQueue.tsx` | Pointer movement writes raw `clientY`; release requests a fixed 400ms settle. The excerpts do not establish grab-offset preservation, cancellation, or presentation-value continuity. | Verify gesture ownership and interruption before changing physics or release behavior. |

`ease-in` starts slowly and accelerates; the existing responsive token starts quickly and decelerates. That distinction matters for operator-triggered feedback.

**Candidates deliberately set aside:**

- Popover `transform-origin: center` is not independently a defect. Trigger anchoring and actual scale behavior are unknown.
- `transition: all` does not prove layout work or dropped frames; the changing properties determine the cost.
- The palette keyframes are unavailable. Travel, opacity changes, replay behavior, and input blocking cannot be inferred.
- A CSS variable write during dragging does not establish expensive style recalculation; its consumer and inheritance scope are unknown.
- No global Reduced Motion coverage can be inferred from the presence or absence of component-local overrides.

## 3. Implementation plans

The three plans below address the strongest actionable findings. Each is independently proposed against the supplied static snapshot; no commit identifier was provided. All checks are **planned, not performed**.

### Plan 1 — Make command palette activation immediate

**Priority:** P1 · **Scope:** keyboard throughput and state continuity

**File:** `src/components/CommandPalette.tsx`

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

**Target:** Opening the palette should immediately expose its usable state, accept typing, and display keyboard focus. Closing and reopening should require no animation completion.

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

**Ordered implementation**

1. Inspect the `palette` keyframes, generated utility, `[data-open]` selectors, parent mounting behavior, and existing focus management.
2. Confirm that the animation does not supply essential visibility, closed-state exclusion, mounting, or completion callbacks.
3. Remove the animation utility using the replacement above. Retain the existing state attribute and component structure.
4. Confirm that visibility and focus remain owned by the existing state lifecycle, independently of animation.

**Conventions and boundaries:** Immediate state feedback is preferable to adding another timing token for this interaction. Do not alter search behavior, shortcut handling, result rendering, focus ownership, or shared keyframes. Do not introduce a dependency.

**Reduced Motion:** Use the same immediate behavior in both preference modes. Preserve visible focus and the open/closed state distinction; introduce no spatial movement.

**Mechanical checks**
- Search for `palette_420ms`, `@keyframes palette`, and animation completion listeners; verify no lifecycle dependency remains.
- Run the established type, lint, and palette interaction checks. Confirm the wrapper retains `data-open` and contains no replacement animation delay.

**Runtime/feel acceptance**
- Invoke the shortcut and type immediately: the first character must reach the intended input, with visible focus.
- Exercise Escape, rapid reopen, repeated shortcut invocation, and result selection. No stale entrance, hidden focus target, or animation-dependent wait should occur.
- Repeat with Reduced Motion enabled; verify equivalent task completion and focus restoration.

**Source-drift stop:** Stop before editing if the wrapper, animation utility, keyframes, or `open` lifecycle differs materially, or if the animation currently supplies essential visibility or dismissal behavior. Resolve that ownership before removal.

---

### Plan 2 — Replace the toast entrance with restrained feedback

**Priority:** P2 · **Scope:** transient notification motion and layout-risk reduction

**File:** `src/components/toast.css`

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

**Target:** A toast should appear at its final location with a brief fade, without animating layout coordinates. Notification content must remain available even when entry motion is unsupported or disabled.

**Proposed replacement**
```css
.toast {
  opacity: 1;
  transition: opacity var(--duration-fast) var(--ease-responsive);
}

@starting-style {
  .toast {
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    transition: none;
  }
}
```

**Ordered implementation**

1. Inspect toast positioning, insertion and removal, stacking, existing opacity rules, animation listeners, and the supported browser matrix.
2. Confirm the resting layout already produces the intended final position without the keyframe's `top: 0`. Confirm entry occurs through a compatible rendered-state change.
3. Replace the shown block with the opacity-only transition. Use the existing 160ms responsive timing; unsupported entry-transition behavior falls back to immediate visibility.
4. Verify that dismissal, lifetime management, notification announcements, and stacking remain independent of animation completion.

**Conventions and boundaries:** Follow the button's explicit-property and semantic-token pattern. Do not animate `top`, add a permanent transform, create an exit lifecycle, change notification timers, or introduce dependencies.

**Reduced Motion:** Remove the transition entirely. The toast appears immediately at full opacity, retaining its message, status styling, actions, and existing announcement behavior.

**Mechanical checks**
- Search for `toast-enter`, `animationend`, and references to `.toast`; ensure removing the keyframes leaves no dependent lifecycle.
- Run established CSS lint, build, and notification tests. Verify the replacement contains no animated layout property or persistent hidden base state.

**Runtime/feel acceptance**
- Trigger single, consecutive, and stacked notifications; dismiss during entry and retrigger. Messages should occupy their intended positions without replaying unrelated entries.
- Verify actionable toasts remain keyboard-accessible with visible focus, and announcements and dismissal timing remain intact.
- Test Reduced Motion and the immediate fallback. Capture a before/after performance trace if claiming layout-cost improvements.

**Source-drift stop:** Stop if another rule owns toast opacity, the final position depends on keyframe fill, the lifecycle waits for `animationend`, or the supported rendering lifecycle requires a different entry mechanism.

---

### Plan 3 — Constrain popover transitions to intentional state changes

**Priority:** P2 · **Scope:** shared overlay timing and property ownership

**File:** `src/styles/motion.css`

**Current excerpt**
```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target:** A small contextual overlay should respond promptly without inadvertently animating placement, dimensions, or unrelated style changes. Preserve positioning and keyboard behavior.

**Proposed replacement** — for a confirmed opacity-driven popover with no required animated transform:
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

**Ordered implementation**

1. Locate all `.popover` consumers and state selectors. Identify which properties actually change, whether positioning uses transforms, and whether the overlay is centered or trigger-anchored.
2. Confirm opacity is the intended visual transition and that no required scale or translation depends on the existing broad declaration.
3. Apply the replacement. Preserve the existing origin declaration as unrelated to opacity; do not add a new scale effect.
4. Verify the existing open/closed lifecycle handles visibility, interaction exclusion, and focus without waiting for the old duration.

**Conventions and boundaries:** Use `--duration-fast` and `--ease-responsive` for a small overlay. Leave `--duration-panel`, token definitions, placement logic, and component APIs untouched. Do not invent positioning-library variables or state selectors.

**Reduced Motion:** Disable the transition. Preserve immediate visibility changes, trigger state, dismissal, and focus indication. Confirm no separate spatial animation remains active.

**Mechanical checks**
- Search all `.popover` rules and associated transition listeners. Confirm the scoped declaration no longer uses `all` or the 360ms literal.
- Run established CSS lint, build, and overlay interaction tests. Verify no positioning or focus styles were removed.

**Runtime/feel acceptance**
- Open, close, and reverse mid-transition with pointer and keyboard. Verify prompt response, Escape dismissal, and visible focus restoration.
- Inspect computed transitions and placement near viewport boundaries. Repositioning must not interpolate unintended coordinates or dimensions.
- Repeat with Reduced Motion enabled. Check the open state remains legible and the closed state is not focusable.

**Source-drift stop:** Stop if opacity is not a confirmed state property, consumers require different transition contracts, or a scale animation is essential. For an anchored scaling surface, establish its actual trigger-relative origin before proposing a separate transform change.

## 4. Execution order and remaining uncertainty

1. **Command palette first:** highest expected repetition and direct relevance to keyboard throughput.
2. **Toast second:** bounded correction with clear property-level evidence and a straightforward accessible fallback.
3. **Popover third:** shared-selector changes require a consumer inventory before implementation.

Keep the queue as a separate, evidence-gated follow-up. Verify pointer capture, grab offset, coordinate conversion, cancellation, and re-grabbing during the 400ms settle. A re-grab must start from the displayed position rather than the previous logical target. Preserve `nearestSlot(currentY)` and existing release semantics unless evidence establishes a different requirement. Do not introduce momentum projection or a new animation engine based on these excerpts alone.

**Explicitly unverified:** actual usage frequency, generated animation CSS, mounting and dismissal lifecycles, computed styles, focus behavior, assistive-technology announcements, Reduced Motion coverage, rapid interruption, drag tracking, frame pacing, layout cost, browser compatibility, and perceived responsiveness.

**Delivery status:** Static audit complete; three implementation plans proposed. No files changed, no on-disk plans created, and no runtime validation performed.
