# Verification protocol and evidence boundaries

Load for command-ladder execution, combined production audits (`audit → harden → optimize → polish`), L0–L4 evidence classification, and browser/static sign-off gates.

## Minimal command ladder

Run helpers from `DESIGN_CRAFT_RUNTIME` (the loaded `design-craft` skill root) targeting the project directory:

1. **Route & platform check (L1+ or ambiguous platform):**
   ```bash
   bash "$DESIGN_CRAFT_RUNTIME/scripts/design_craft_route.sh" \
     --target <project-dir> --surface <surface> --intent <intent> --scope <scope> --json-only
   ```
   Pass fixed enum flags only (never free-form prose). Report `selected_skills` only for skills actually opened and applied.
2. **Zero-dependency structural static scan (run before and after edits):**
   ```bash
   bash "$DESIGN_CRAFT_RUNTIME/scripts/design_craft_detect.sh" --target <project-dir> --full-json
   ```
   Reconcile signals honestly: distinguish decisive static defects (e.g., `outline: none` without `:focus-visible`, `<div onclick>`, positive `tabindex`, unlabeled icon buttons, `transition: all`, raw hex bypassing active tokens) from context-dependent heuristics requiring rendered runtime evidence (actual contrast, clipping, layout reflow, keyboard trap).
3. **Live browser physical & accessibility probe (required for L2–L4 visual claims):**
   - Print the redacted sampler JS via:
     `python3 "$DESIGN_CRAFT_RUNTIME/scripts/design_craft_browser_evidence.py" --print-js`
   - Run it in a real browser (`browser67` / Chrome) on desktop (`1440x900`) and mobile (`390x844`) viewports, testing both light and dark themes (when supported) plus interactive states (filter, empty, modal/drawer, keyboard Tab walk).
   - Validate collected DOM telemetry and audit physical defects:
     `python3 "$DESIGN_CRAFT_RUNTIME/scripts/design_craft_browser_evidence.py" --audit-physical-defects <evidence.json>`
   - Check zero horizontal overflow (`scrollWidth <= clientWidth`), zero WCAG/APCA body contrast failures, zero `<24x24px` interactive controls (`<44x44px` on mobile), zero sticky/fixed occlusion of interactive/focused controls, zero empty accessible names, zero unhandled clipping, and `CLS <= 0.1`.

## Evidence levels and score anti-inflation

Label the evidence level before giving any score or verdict:

| Level | What actually ran | Allowed claims |
| --- | --- | --- |
| **L0 Static** | Prompt prose, static code, or single screenshot only | Structural/hierarchy diagnosis & provisional score band only; never claim runtime, contrast pairing, keyboard, or mobile pass |
| **L1 Contextual** | L0 + verified `PRODUCT.md` / `DESIGN.md` / repo source | Authority conformance & static scanner findings; runtime still unverified |
| **L2 Browser** | Real browser render + DOM/computed telemetry + screenshot | Visible hierarchy, rendered contrast, initial layout & token compliance on captured viewport |
| **L3 Resilient** | L2 + desktop & mobile viewports + real state/keyboard/theme exercise | Responsive geometry, touch targets, focus order, state recovery, reduced-motion behavior |
| **L4 Before/After** | L3 on both baseline and updated build + diff + passing static/build checks | Verified end-to-end improvement |

**Hard anti-inflation cap:** On L3/L4 reviews, any unwaived body contrast failure, empty accessible name, horizontal overflow, occlusion defect, or `<24x24px` interactive dead zone caps quality scores at `<= 88`. Never hide a P0/P1 defect behind visual polish.

## Combined production workflow sequencing

When auditing or hardening an existing production surface, follow one causal sequence:

1. **Audit (read-only baseline):** separate source-proven defects from runtime hypotheses; rank `P0` (blocks task/a11y/safety) → `P1` (hurts hierarchy/trust/usability) → `P2` (consistency/polish) → `P3` (optional).
2. **Harden:** fix hostile data, async/error/conflict recovery, keyboard focus traps, permissions, and responsive breakage first.
3. **Optimize (measured only):** profile before changing virtualization, memoization, bundle split, or font subsetting; define rollback criteria.
4. **Polish:** refine spacing rhythm, typography hierarchy, and semantic tokens within incumbent project authority.
5. **Validate:** re-run static scanners + browser/native checks and report verified vs unverified boundaries explicitly.
