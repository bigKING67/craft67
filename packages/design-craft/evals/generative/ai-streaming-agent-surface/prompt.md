Build an AI-Native streaming agent workspace (`index.html`) governed by `PRODUCT.md` and `DESIGN.md`:
1. Model agent run state explicitly (`idle | streaming | stopped | error`) instead of clustered boolean flags, preserving partial streamed output when `Stop run` is activated.
2. Implement smart bottom scroll anchoring (`data-autoscroll="locked"`) that disengages (`data-autoscroll="unlocked"`) on upward user scroll and exposes a `>= 44x44px` `Jump to latest` control.
3. Render tool calls as progressive-disclosure `<button aria-expanded="...">` rows that expand without layout shift, with `@media (prefers-reduced-motion: reduce)` and visible `:focus-visible` states.
