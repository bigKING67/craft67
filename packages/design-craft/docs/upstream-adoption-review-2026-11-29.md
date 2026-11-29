# Upstream adoption review for 2026-11-29

## Selected changes

- Review all 32 changed paths and 12 commits in
  [Emil's range](https://github.com/emilkowalski/skills/compare/2d228630ba1446365f614a108cb8252f1feda202...64eb3deb9a5fbfa041faf783e0bc3fd635872e9c)
  at inventory level. Adapt the React Motion API corrections in
  [PR 51](https://github.com/emilkowalski/skills/pull/51) into
  the existing motion patterns. The other added entrypoints, native and
  provider recipes, and disputed acceleration claims stay deferred.
- Review all 88 file records and 57 commits in
  [Jakub's range](https://github.com/jakubkrehel/skills/compare/4c66b1fa86e9ab70187b43d7da9b6fdb29f2ef63...672ae44ace6aaed65b86cbb1e2fd6fbea0e79578)
  at inventory level. Read
  [the drag guidance](https://github.com/jakubkrehel/skills/blob/672ae44ace6aaed65b86cbb1e2fd6fbea0e79578/skills/better-motion/drag.md)
  in detail and adapt the concealed-action lifecycle. Defer the other
  motion, design review, and automation instructions. The technical drawing
  tool was removed in this range.
- Use the narrow-screen and focus checks from
  [Taste 2.5.1](https://github.com/Leonxlnx/taste-skill/pull/196) as a
  candidate for targeted validation. Apply the verified fixed-overlay
  check to the existing browser validation flow. Taste and Impeccable's
  wider ranges remain pending.

The lock records the Emil and Jakub review decisions and retains the four
compatibility pins. The root scheduled workflow checks the upstream heads
without requiring a local submodule checkout. If a comparison is truncated,
the run summary keeps the range in manual review.

## Controlled browser comparison

Browser67 ran a baseline and a candidate in the same Chrome tab. Both
dashboard frames measured 390 by 600 CSS pixels, with the same content and
controls. The measurements use the browser's focus and hit-testing APIs and
dispatch pointer events to exercise the reveal and close logic.

| Scenario | Baseline | Candidate |
| --- | --- | --- |
| Concealed row action | The transparent archive button accepted focus and its hit area received the action. | The visible row kept focus and the hidden action was inert. Revealing it restored focusability and activation. Closing it returned focus to the trigger. |
| Fixed dashboard footer | The footer covered 39 of the 40 CSS pixels of the focused action and intercepted its center hit. | Reserved space left zero pixels covered and the intended action received the hit. |

These observations cover the controlled Web cases. The React Motion guidance
was checked against its published API specifications. Current-source
comparative model results and release certification are pending.
