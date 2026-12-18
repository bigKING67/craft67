Refactor the legacy fulfillment card-soup page into a decision-led exception queue while preserving `PRODUCT.md` and `DESIGN.md`:
1. Replace decorative equal-weight cards and raw hex overrides with semantic OKLCH tokens and a prioritized exception table.
2. Eliminate the unpadded `position: fixed` footer that occludes the bottom `Release Held Batch` action, and replace invalid `Infinity%` zero-baseline math with `Baseline: 0 orders`.
3. Repair keyboard focus (`:focus-visible`), semantic `<button>` controls, and `@media (prefers-reduced-motion: reduce)`.
