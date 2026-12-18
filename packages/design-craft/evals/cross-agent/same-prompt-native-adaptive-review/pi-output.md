# Design-craft critique — Adaptive field operations

**Verdict: Block release on both platforms.** The concept shares implementation and appearance where it should share product semantics. It sacrifices native behavior, accessibility, and workspace adaptability in pursuit of visual uniformity.

## 1. Evidence, platform, and design read

| Field | Assessment |
|---|---|
| Review mode | `critique` — read-only |
| Evidence level | **L0 static** — supplied prose and implementation description only |
| Resolved platform | `adaptive` — iOS/iPadOS and Android |
| Platform source | `product_context`, confidence 1.0; explicitly declared in the supplied `PRODUCT.md` context and supported by React Native store targets |
| Visual authority | Supplied `DESIGN.md` contract: shared semantic roles and hierarchy, platform-native expression |
| Validation status | Static critique complete; visual and runtime sign-off unavailable |

**Reading this as:** a field-task workspace for one-handed operators and tablet-based reviewers, with a calm, dependable character, optimized for completing, interrupting, resuming, and verifying work without losing progress.

The design should feel familiar to someone fluent in either operating system. Trust comes from predictable navigation, legible information, reachable actions, and reliable state recovery—not matching pixels.

## 2. Platform-conformance verdicts

### iOS / iPadOS — Fail

The replacement navigation model does not establish the native hierarchy and interactive Back contract. The 40×40 pressables fall below the 44×44 pt target baseline, and disabled text scaling contradicts Dynamic Type requirements.

The fixed-width composition treats iPad as a phone display rather than a resizable workspace. The Cupertino-shaped switch alone does not establish native control behavior, accessibility, or appearance support.

### Android — Fail

Consuming system Back without performing navigation is the most serious Android-specific defect. It undermines expected navigation and predictive Back integration.

The 40×40 pressables fall below the 48×48 dp baseline. Cupertino controls, fixed typography, unchanged tablet navigation, and absent Remove animations handling conflict with Android's interaction and adaptive-layout conventions.

**Cross-platform conclusion:** Neither experience satisfies the product's operational-native positioning. This is a structural issue, not a styling polish pass.

## 3. Prioritized findings

| Priority | Finding | Product impact |
|---|---|---|
| **B1 · P0** | **Navigation and interruption:** custom Back replaces native behavior; Android Back is consumed. | Operators may be unable to leave predictably. Draft retention and recovery are not established. |
| **B2 · P0** | **Accessibility and input:** undersized primary targets and disabled font scaling. | One-handed accuracy and readable task completion are compromised. Screen-reader and keyboard conformance remain unknown. |
| **B3 · P0** | **Structural adaptivity:** fixed `width: 390` and invariant bottom navigation. | Narrow windows risk overflow; wider windows cannot use available space for efficient review. |
| **B4 · P0** | **Motion accessibility:** 500 ms overshooting spring without an alternative. | Explicit accessibility requirement is unmet. The animation also risks making routine completion feel unnecessarily ceremonial. |
| **B5 · P1** | **Theming and native controls:** raw appearance-independent colors, Cupertino switch everywhere, and web icons. | Semantic theme adaptation is bypassed; platform familiarity, contrast resilience, and state recognition are weakened. |

B5 includes a measurable conditional concern: `#777777` against `#FFFFFF` is approximately **4.48:1**, just below the conventional 4.5:1 normal-text threshold **if these colors form a foreground/background pair**. Their actual rendered pairing is unverified.

## 4. Eight concrete design moves

1. **Restore native navigation ownership.** Use an iOS navigation stack with interactive edge-pop and Android navigation integrated with system and predictive Back. Remove unconditional Back consumption. Preserve cancellation and dismissal semantics.

2. **Make progress interruption-safe.** Persist drafts independently of screen lifetime. Restore task identity, entered values, and relevant review context after interruption. Distinguish saved, pending, failed, and confirmed completion; prevent duplicate submission.

3. **Recompose around available space.** Replace fixed width with window-aware layouts. Use a single task column in compact widths, then list–detail panes when space permits. Adapt navigation to sidebar, rail, or drawer where appropriate. Preserve selection through resizing.

4. **Rebuild the primary action area.** Keep a clearly labeled **Complete task** action within comfortable thumb reach, above safe-area and keyboard/IME insets. Provide at least 44×44 pt on iOS and 48×48 dp on Android, with adequate separation.

5. **Restore accessible typography and traversal.** Use Dynamic Type and Android scalable text roles. Allow wrapping and vertical expansion. Expose names, roles, values, state changes, logical reading order, visible keyboard focus, and predictable focus restoration.

6. **Replace visual imitations with native controls.** Use platform-native switch behavior, buttons, dialogs, and appropriate symbols. Reserve switches for immediate binary settings; use an explicit action for consequential task completion.

7. **Reconnect appearance to semantic tokens.** Map shared roles such as `surface`, `onSurface`, `secondaryText`, `success`, and `error` to platform-aware light, dark, and increased-contrast treatments. Communicate status through text or icons as well as color.

8. **Make completion immediate and calm.** Replace the overshooting spring with restrained, interruptible feedback. Honor Reduce Motion and Remove animations with reduced travel, a short fade where appropriate, or an immediate state change. Never make persistence depend on animation completion.

## 5. Intentional parity matrix

| Dimension | Shared contract | iOS / iPadOS | Android |
|---|---|---|---|
| Content and hierarchy | Task identity, instructions, evidence, status, primary action | Native list/detail hierarchy | Material list/detail hierarchy |
| Navigation | Destinations and task flow | Navigation stack, tabs, adaptive sidebar | System Back, navigation bar, rail/drawer |
| Workspace | Compact execution; expanded review | Size classes, Split View, safe areas | Window size classes, multi-window, hinge and IME insets |
| Controls and icons | Intent, labels, enabled and selected states | Native controls, SF Symbols | Material controls and symbols |
| Typography | Information hierarchy and readable scaling | Dynamic Type text styles | Material type roles and scalable `sp` |
| Accessibility | Equivalent task access and outcomes | VoiceOver traits, values, focus; 44 pt targets | TalkBack roles, state descriptions, traversal; 48 dp targets |
| Appearance | Semantic colors, status meaning, contrast outcomes | Dynamic system colors and materials | Material color roles, tonal elevation, deliberate fallback |
| Motion and gestures | Immediate feedback, interruptibility, accessible alternatives | Interactive pop, Reduce Motion | Predictive Back, Remove animations |
| State and recovery | Drafts, validation, pending sync, errors, retry, completion integrity | Native lifecycle restoration and feedback | Lifecycle/process restoration and feedback |
| Analytics | Identical task-event meaning and completion criteria | Native navigation event integration | Native navigation event integration |

**Parity means equivalent user outcomes.** Navigation geometry, gestures, typography mechanics, control rendering, and feedback should intentionally differ.

## 6. Verified versus unverified

**Established by the supplied description:**

- The declared adaptive target and shared design-system contract.
- Fixed width, disabled font scaling, 40×40 pressables, custom navigation, and Android Back consumption.
- Raw colors, cross-platform control styling, unchanged tab navigation, and the motion implementation without an accessibility alternative.
- Static conflicts between those decisions and the stated product requirements.

**Not verified:**

- Actual rendered appearance, clipping, effective hit regions, contrast pairings, or dark-mode legibility.
- VoiceOver and TalkBack accessibility trees, announcements, focus order, and external keyboard traversal.
- Gesture behavior, predictive Back previews, rotation, split-screen, multi-window, fold posture, or keyboard avoidance.
- Draft persistence, process-death recovery, offline behavior, synchronization, and duplicate-submission prevention.
- Animation smoothness, perceived latency, haptics, or sustained performance.

Missing evidence is not proof that these behaviors fail. It prevents a release-readiness claim.

## 7. Minimal validation plan

All checks below are **planned, not executed**.

| Gate | Required checks and evidence |
|---|---|
| **Source** | Inspect actual product/design authorities, native targets, navigation dependencies, Back handlers, dimensions, typography, tokens, accessibility props, motion preference branches, and draft ownership. Run the design-craft platform scan against the real repository. |
| **Build** | Run project-defined type-check, lint, unit and integration tests; build both native targets using the project's Xcode and Gradle configurations. Test restoration, cancellation, retry, and submission integrity. |
| **iOS Simulator — missing** | Exercise compact iPhone and expanded/resized iPad Split View. Check rotation, safe areas, keyboard, accessibility text sizes, appearance, reduced motion, navigation, and restoration. Capture screenshots and accessibility inspection evidence. |
| **Android Emulator — missing** | Exercise phone, tablet, multi-window and foldable profiles. Check font scaling, IME/insets, light/dark themes, predictive Back commit/cancel, Remove animations, and process recreation. Capture screenshots and accessibility evidence. |
| **Real devices — missing** | Test representative iPhone and Android hardware with VoiceOver/TalkBack, one-handed reach, native gestures, interruption/resume, and release-build responsiveness. Include tablet hardware and external keyboard traversal for the manager workflow. |

**Critical acceptance scenario:** Start a task, enter evidence, interrupt it, navigate away, resume, complete it once, and verify the same task in a resized tablet window. Repeat with enlarged text, assistive technology, reduced motion, and keyboard input.

Pass only when progress survives interruption, every essential action remains reachable, completion is unambiguous, and native navigation behaves predictably.

---

**Final sign-off:** Release blocked by five static findings. Adaptive runtime validation remains incomplete on both platforms. No files edited, builds executed, screenshots inspected, or simulator, emulator, or hardware results claimed.
