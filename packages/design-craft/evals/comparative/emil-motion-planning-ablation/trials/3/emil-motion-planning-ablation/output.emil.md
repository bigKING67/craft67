# Motion-system audit & implementation roadmap

**Recommendation:** Remove motion from the highest-frequency keyboard interaction, constrain incidental UI transitions, and make notification feedback faster and less disruptive. Preserve motion where it explains a change of state.

## 1. Recon

| Area | Assessment |
|---|---|
| Stack signals | React-style TSX, TypeScript, CSS custom properties, CSS keyframes, utility-style arbitrary animation classes, and imperative Pointer Events. No particular animation library is established. |
| Motion ownership | Shared timing tokens in `src/styles/motion.css`; component CSS for buttons and toasts; inline animation utilities for the palette; imperative drag and release logic for the queue. |
| Existing conventions | `--duration-fast: 160ms`, `--duration-panel: 240ms`, and `--ease-responsive: cubic-bezier(0.23, 1, 0.32, 1)`. |
| Local precedent | `src/components/Button.css` correctly scopes its transition, consumes existing tokens, provides subtle press feedback, and includes a Reduced Motion override. Leave it unchanged. |
| Product personality | Calm, precise, utilitarian. Immediate keyboard response takes precedence over visual flourish. Motion should communicate cause, destination, or completion. |
| Evidence level | Static excerpts only. Declarations are confirmed; actual rendering, interaction frequency, lifecycle behavior, and performance are not. |

**Frequency map — inferred from product context, not telemetry**

| Interaction | Expected frequency | Motion policy |
|---|---|---|
| Command palette | Very high | Immediate state changes |
| Buttons and popovers | High | Brief, tightly scoped feedback |
| Toast notifications | Occasional; potentially clustered | Short, readable entrance |
| Queue reordering | Workflow-dependent | Direct tracking and predictable settlement |

## 2. Vetted priorities

Ranked by expected user impact relative to implementation effort. Severity reflects design risk, not measured runtime degradation.

| # | Severity | Category | Location | Confirmed evidence → recommendation |
|---|---|---|---|---|
| 1 | High | Purpose / frequency | `src/components/CommandPalette.tsx` | Unconditional `palette_420ms_ease-in_both` utility. Remove decorative palette motion; preserve immediate visibility and focus behavior. |
| 2 | High | Responsiveness / scope | `src/styles/motion.css` | `transition: all 360ms ease-in` permits unintended property interpolation and uses slow-start timing. Restrict properties and use existing fast, responsive tokens. |
| 3 | High | Rendering / feedback | `src/components/toast.css` | Entrance animates `top` over 500ms with `ease-in`. Replace layout-affecting movement with a short transform and opacity entrance. |
| 4 | Medium | Accessibility | Palette, popover, and toast excerpts | No component-specific Reduced Motion treatment is visible in these excerpts. Establish explicit behavior in plans 1–3; global coverage remains unknown. |
| 5 | Medium | Direct manipulation | `src/components/SortableQueue.tsx` | Release requests a fixed 400ms animation to the nearest slot. Investigate interruption, coordinate handling, and reduced-motion support before changing the gesture model. |

**Deliberately excluded:** Center origin alone is not proof of incorrect popover motion without placement and transform evidence. Likewise, the queue excerpt does not establish dropped frames, incorrect pointer tracking, or an inability to interrupt settlement. No additive animation opportunity is sufficiently evidenced.

## 3. Implementation plans

### Plan 01 — Make command palette state changes immediate

**Priority:** High · **Scope:** One component · **Status:** Proposed

**Current — `src/components/CommandPalette.tsx`**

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

**Target:** Opening and closing have no decorative animation, transition delay, or animation-dependent input gating. Search, selection, and visible focus are immediately available in the appropriate state.

**Convention:** Follow the crisp-motion and visible-focus requirements in `DESIGN.md`. An instant interaction needs no duration token. Do not substitute a shorter animation merely for consistency.

**Ordered steps**

1. Inspect the palette's existing visibility selectors, keyframes, parent mounting behavior, and focus management. Establish whether the animation supplies any functional visibility state.
2. If visibility is independently controlled, remove `className="animate-[palette_420ms_ease-in_both]"`.
3. Retain `data-open={open}`, the wrapper, and `<SearchResults />`. Preserve existing open/closed semantics and focus ownership.
4. Confirm no other palette-specific transition delays opening, closing, input, or focus.

**Hard boundaries:** No replacement fade, scale, or stagger. No changes to shortcut bindings, search logic, result ordering, focus-trap architecture, or shared animation definitions.

**Reduced Motion:** Identical immediate behavior in both preference modes. The visible palette, focus indicator, and selection state provide feedback.

**Mechanical checks:** Confirm the animation utility is absent, `data-open` remains, and existing typecheck, lint, and palette tests pass. Verify closed content remains appropriately hidden and non-interactive.

**Runtime / feel checks:** Repeatedly open, type immediately, navigate results, dismiss with Escape, and reopen. Confirm no delayed first keystroke, first-frame flash, stale selection caused by motion, or lost focus. Repeat with Reduced Motion enabled.

**Stop on source drift:** If the excerpt differs materially, keyframes control visibility, or removal breaks an animation-event dependency, stop and document the actual state contract before editing.

### Plan 02 — Constrain and accelerate popover transitions

**Priority:** High · **Scope:** One shared stylesheet · **Status:** Proposed

**Current — `src/styles/motion.css`**

```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target:** Existing visual state changes respond quickly and reverse naturally. Unrelated positioning, sizing, and focus properties never inherit this transition.

**Convention:** Reuse `--duration-fast` (160ms) and `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`). Follow the property-specific transition and 80ms reduced-duration precedent in `src/components/Button.css`.

**Ordered steps**

1. Inspect `.popover` consumers and open/closed selectors. Identify whether `transform` controls visual entrance, placement, or both.
2. For an existing opacity-and-transform entrance with independently managed placement, replace the current rule with:

```css
.popover {
  transform-origin: center;
  transition:
    opacity var(--duration-fast) var(--ease-responsive),
    transform var(--duration-fast) var(--ease-responsive);
}

@media (prefers-reduced-motion: reduce) {
  .popover {
    transition: opacity 80ms var(--ease-responsive);
  }
}
```

3. If `transform` is exclusively positional, omit it from the normal transition too. Do not animate placement corrections.
4. Retain existing visual endpoints. Under Reduced Motion, make any decorative transform change instantaneous; preserve required positioning.

**Hard boundaries:** No `transition: all`, new timing tokens, unrelated selector changes, invented placement variables, new scale effect, or focus suppression. Preserve center origin unless actual trigger-relative scaling and placement metadata justify a separate change.

**Reduced Motion:** Only existing opacity changes may interpolate, over 80ms. Opening, closing, placement, and keyboard focus must not wait for the fade.

**Mechanical checks:** Verify the scoped rule contains no `all`, hardcoded 360ms, or `ease-in`; confirm referenced tokens resolve from the existing shared definitions. Run existing CSS checks and affected component tests.

**Runtime / feel checks:** Open and dismiss by keyboard and pointer. Reverse direction halfway through the transition. Check placement near viewport edges, focus visibility, and rapid reopen behavior. At 10% playback, verify only intended properties interpolate. Repeat with Reduced Motion enabled.

**Stop on source drift:** If the rule has changed, consumers require conflicting transition behavior, or positioning and decorative transforms cannot be separated safely, stop rather than applying a blanket shared-rule change.

### Plan 03 — Make toast entrances brief and layout-independent

**Priority:** High · **Scope:** One component stylesheet · **Status:** Proposed

**Current — `src/components/toast.css`**

```css
@keyframes toast-enter {
  from { top: -24px; opacity: 0; }
  to { top: 0; opacity: 1; }
}

.toast {
  animation: toast-enter 500ms ease-in forwards;
}
```

**Target:** A notification becomes readable promptly, with a restrained 8px entrance that settles at its existing resting position. The entrance must not animate layout coordinates.

**Convention:** Use `--duration-fast` (160ms) and `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`). Use the existing local 80ms Reduced Motion duration precedent.

**Ordered steps**

1. Inspect toast positioning, stacking, dismissal, and transform ownership. Confirm `top: 0` is the intended resting coordinate and no other behavior owns the same transform.
2. Establish the resting position in ordinary CSS rather than relying on keyframe fill. Preserve the original positioning contract.
3. Replace the supplied entrance with the following, provided the transform is available:

```css
@keyframes toast-enter {
  from { transform: translateY(-8px); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

@keyframes toast-fade {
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
    animation: toast-fade 80ms var(--ease-responsive);
  }
}
```

4. Retain existing dismissal and notification lifetimes. Confirm removal of `forwards` does not change the resting presentation.

**Hard boundaries:** Do not change notification content, announcement semantics, timeouts, stacking order, or dismissal controls. No permanent `will-change`, new dependencies, or speculative stacking choreography.

**Reduced Motion:** Opacity-only feedback over 80ms; no entrance translation. Preserve the final readable state and existing access to actions.

**Mechanical checks:** Confirm entrance keyframes no longer animate `top` or other layout properties. Verify both animations finish visibly without fill-mode dependence. Run existing CSS checks and notification tests.

**Runtime / feel checks:** Trigger single and successive notifications; dismiss during entrance. Inspect normal and 10% playback for jumps, restarts, or neighboring-item displacement. Confirm immediate readability, visible action focus, and no translation under Reduced Motion. Use a performance trace to check whether entrance-related layout work remains.

**Stop on source drift:** If existing transforms manage stacking or dismissal, `top` is dynamically assigned, or animation completion controls lifecycle, stop and map those dependencies before changing the entrance.

## 4. Execution order and verification gaps

| Order | Work | Reason |
|---|---|---|
| 1 | Plan 01 — Command palette | Highest expected interaction frequency; removes unnecessary motion rather than adding complexity. |
| 2 | Plan 02 — Popovers | Broad potential reach; verify shared consumers before rollout. |
| 3 | Plan 03 — Toasts | Isolated feedback improvement with a clear rendering-property change. |
| 4 | Queue investigation | Requires additional implementation evidence before prescribing a settlement mechanism. |

For `src/components/SortableQueue.tsx`, inspect the `--drag-y` consumer, grab offset, pointer capture and cancellation, `currentY` ownership, `animateTo` implementation, and keyboard reorder path. Preserve nearest-slot semantics. Determine whether settlement can be interrupted from its displayed position and whether Reduced Motion can commit the same destination immediately. Do not introduce momentum projection or bounce without evidence that they improve reorder accuracy.

**Explicitly unverified:** Computed styles, generated utility output, animation lifecycle, global accessibility overrides, focus restoration, screen-reader announcements, pointer behavior, frame pacing, layout and paint costs, actual interaction frequency, and perceived responsiveness.

All verification steps above are proposed acceptance checks, not completed tests. No files were changed.
