# Motion-system audit & implementation roadmap

**Recommendation:** Remove motion from the highest-frequency keyboard interaction, standardize short-lived surface transitions, and make notification feedback responsive without animating layout. Preserve the existing motion vocabulary rather than introducing a new system.

## 1. Recon summary

| Dimension | Assessment |
|---|---|
| Stack signals | React-style TSX, utility-style animation syntax, CSS custom properties, CSS keyframes, Pointer Events and an imperative animation helper. No specific motion library is established. |
| Motion locations | Shared timing tokens and popover rules in `src/styles/motion.css`; component-level CSS, inline utility classes and imperative gesture handlers elsewhere. |
| Existing conventions | `--duration-fast` (160ms), `--duration-panel` (240ms), `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`). Explicit transition properties and an 80ms Reduced Motion precedent in `src/components/Button.css`. |
| Product personality | Calm, precise, task-oriented. Motion should explain state changes, not become a recurring visual event. |
| Design authority | Preserve semantic tokens, visible focus, crisp interaction feedback and a meaningful Reduced Motion path. |
| Evidence level | Static excerpts only. Declarations are confirmed; actual rendering, lifecycle, performance and interaction outcomes are unverified. |

### Frequency map

Estimated from product context, not measured usage.

| Surface | Expected frequency | Motion policy |
|---|---|---|
| Command palette | Very high | Immediate state changes; no entrance choreography. |
| Buttons | Very high | Retain existing restrained press feedback. |
| Popovers | High | Short, interruptible, property-specific transitions. |
| Toasts | Occasional to frequent | Prompt, unobtrusive confirmation. |
| Queue sorting | Workflow-dependent | Direct tracking and predictable settling; prioritize placement accuracy. |

## 2. Vetted priority findings

Ordered by expected user impact relative to implementation effort. Locations identify supplied declarations rather than invented source line numbers.

| # | Severity | Location | Confirmed finding | Recommended action |
|---|---|---|---|---|
| 1 | **High** | `src/components/CommandPalette.tsx` | An unconditional `420ms ease-in` animation utility is attached to a likely high-frequency keyboard surface. Its relationship to `open` is unspecified. | Remove decorative animation; preserve immediate state and focus feedback. |
| 2 | **High** | `src/styles/motion.css` | `.popover` declares `transition: all 360ms ease-in`, bypassing existing timing tokens and permitting unintended property transitions. | Restrict transition properties and use the existing 160ms responsive timing. |
| 3 | **High** | `src/components/toast.css` | A 500ms ease-in entrance animates `top`, a layout-affecting property, alongside opacity. | Replace positional keyframes with a short transform/opacity entrance. |
| 4 | **Medium** | `src/components/SortableQueue.tsx` | Release uses a fixed 400-duration animation toward the nearest slot. No interruption or release-velocity handling is visible at this call site. | Inspect the animation helper and drag lifecycle before specifying a replacement. |
| 5 | **Medium** | `src/styles/motion.css`, `src/components/toast.css`, `src/components/SortableQueue.tsx` | No Reduced Motion treatment is visible in these excerpts, despite an established local precedent. Global handling remains unknown. | Verify existing coverage; provide component-specific alternatives where absent. |

**Not promoted to findings:** Center origin is only demonstrably inappropriate if the popover scales from a trigger. The queue's custom-property write is not independently evidence of expensive descendant recalculation. Neither condition is established here.

Retain `src/components/Button.css` unchanged. There is no supported reason to introduce additional decorative animation.

## 3. Implementation plans

### Plan 01 — Make command palette state changes immediate

**Priority:** High · **Scope:** One component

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

**Target:** No decorative entrance or exit delay. Opening, searching, selection and dismissal should not depend on animation completion.

**Conventions:** Preserve `data-open`, component composition and visible keyboard focus. The existing duration tokens are for purposeful motion; this interaction needs no replacement duration.

**Ordered steps**

1. Inspect the palette keyframes, visibility selectors, mounting behavior and animation-event consumers.
2. Confirm that visibility and focus management operate independently of the animation utility.
3. Remove the animation class, leaving the existing state attribute and children intact:

```tsx
<div data-open={open}>
  <SearchResults />
</div>
```

4. Leave shared keyframe definitions untouched unless their ownership and lack of other consumers are independently established.

**Hard boundaries:** No new timers, fades, delayed unmounting, focus-management rewrites, search changes or result stagger. Do not substitute an unverified hiding mechanism.

**Mechanical checks:** Search the component for `palette_420ms` and confirm zero matches. Confirm `data-open={open}` and `<SearchResults />` remain. Run the project's existing typecheck, lint and relevant component tests.

**Runtime/feel checks:** Open via keyboard and type immediately; verify the first character is accepted. Navigate, dismiss and reopen rapidly. Confirm visible focus, correct focus restoration, no closed-state interaction and no animation-dependent delay. Inspect at 10% animation playback for residual wrapper motion.

**Reduced Motion:** Identical immediate behavior. Open state, selection and focus must remain visually apparent.

**Source-drift stop:** Stop if the utility differs, keyframes provide essential visibility, animation events control lifecycle, or removing the class would expose closed content. Report the actual state-management dependency before proceeding.

---

### Plan 02 — Constrain and accelerate popover transitions

**Priority:** High · **Scope:** One stylesheet, subject to placement verification

**Current — `src/styles/motion.css`**

```css
.popover {
  transform-origin: center;
  transition: all 360ms ease-in;
}
```

**Target:** Transition only intentional visual properties over 160ms using the existing responsive curve. Preserve anchoring, placement and immediate keyboard interaction.

**Conventions:** Follow `src/components/Button.css` for explicit property lists and Reduced Motion overrides. Reuse `--duration-fast` (160ms) and `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`).

**Ordered steps**

1. Inspect the actual open/closed selectors, placement mechanism and ownership of `transform`.
2. Where `transform` represents visual entrance/exit rather than positioning, replace the existing declaration with:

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

3. If positioning owns `transform`, transition only opacity. Never interpolate placement coordinates.
4. If trigger-anchored scaling is confirmed, replace `center` with the verified placement-aware origin supplied by the positioning implementation. Otherwise retain the existing origin.
5. In reduced-motion state selectors, remove decorative displacement or scaling without removing positioning transforms.

**Hard boundaries:** No invented placement variables, new scale effects, global token changes, positioning rewrites or transition-based input locks. Do not animate focus indicators.

**Mechanical checks:** Confirm `.popover` contains no `transition: all`, `360ms` or `ease-in`. Confirm token references resolve to the existing definitions. Run configured stylesheet lint and relevant interaction tests.

**Runtime/feel checks:** Open and close repeatedly, reverse during transition, and exercise keyboard dismissal. Verify immediate focus visibility and input availability. At 10% playback, inspect anchoring near viewport edges and confirm repositioning does not travel between coordinates.

**Reduced Motion:** At most an 80ms opacity transition; no decorative spatial interpolation. State and focus feedback remain visible.

**Source-drift stop:** Stop if open/closed states, transform ownership or placement origin cannot be established, or if the existing rule intentionally transitions other required properties. Do not guess at positioning APIs.

---

### Plan 03 — Replace toast layout animation with restrained feedback

**Priority:** High · **Scope:** One component stylesheet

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

**Target:** A short, responsive entrance with 8px of upward starting offset and an opacity change. Final placement belongs to normal component styles, not retained animation state.

**Conventions:** Reuse `--duration-fast` (160ms), `--ease-responsive` (`cubic-bezier(0.23, 1, 0.32, 1)`) and the 80ms reduced-duration precedent from `src/components/Button.css`.

**Ordered steps**

1. Inspect toast positioning, stacking, dismissal, transform ownership and animation-event listeners.
2. Confirm the resting layout independently provides the intended final position. Preserve `top: 0` as a static declaration only if required by the existing positioning model.
3. Where the toast owns its entrance transform and supported browsers allow `@starting-style`, replace the entrance keyframes and animation declaration with:

```css
.toast {
  opacity: 1;
  transform: translateY(0);
  transition:
    opacity var(--duration-fast) var(--ease-responsive),
    transform var(--duration-fast) var(--ease-responsive);
}

@starting-style {
  .toast {
    opacity: 0;
    transform: translateY(-8px);
  }
}

@media (prefers-reduced-motion: reduce) {
  .toast {
    transition: opacity 80ms var(--ease-responsive);
  }

  @starting-style {
    .toast {
      transform: translateY(0);
    }
  }
}
```

4. Preserve existing dismissal selectors and lifecycle. Ensure normal styles remain readable if starting-style support is unavailable.
5. Remove the old keyframes only after verifying there are no other consumers.

**Hard boundaries:** No changes to notification lifetime, ordering, announcements, action buttons or dismissal semantics. Do not overwrite stack-positioning transforms, add dependencies or introduce forced layout reads.

**Mechanical checks:** Confirm no animated `top`, obsolete `toast-enter` references or `500ms ease-in` remain in scope. Verify valid CSS parsing, token resolution and existing notification tests. Check that the resting state does not require animation fill mode.

**Runtime/feel checks:** Trigger single and consecutive notifications, dismiss during entry, and exercise actionable toasts by keyboard. Verify readable feedback, stable stacking and no focus theft. At 10% playback, check the short translation and absence of an end-position snap. Use a performance trace to assess layout activity rather than assuming an improvement.

**Reduced Motion:** An 80ms opacity-only entrance with zero decorative displacement. Preserve notification content, announcements and actions.

**Source-drift stop:** Stop if stacking owns `transform`, animation completion controls dismissal, the supported-browser policy requires another entrance mechanism, or removing `forwards` changes resting placement. Resolve those dependencies before applying the replacement.

## 4. Recommended execution order

| Order | Work | Rationale |
|---|---|---|
| 1 | Command palette | Highest expected repetition; smallest potential change. |
| 2 | Popover | Establishes consistent, token-based transitions for recurring surfaces. |
| 3 | Toast | Improves feedback while eliminating an animated layout property; requires lifecycle verification. |
| Deferred | Sortable queue | Inspect `animateTo`, coordinate handling, pointer cancellation, re-grab behavior and motion preferences before prescribing gesture physics. Preserve nearest-slot accuracy. |

The three plans are independently executable. Validate each before proceeding rather than bundling unrelated motion changes.

**Explicitly unverified:** Actual interaction frequency, generated utility CSS, computed styles, component mount/unmount behavior, focus restoration, accessibility announcements, placement transforms, global Reduced Motion coverage, browser compatibility, gesture interruption and frame performance.

All verification items above are proposed acceptance checks, not completed tests. No files were modified or created.
