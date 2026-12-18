# Adaptive native design critique

**Verdict: Blocked for release on both platforms.** The concept treats cross-platform consistency as visual sameness, sacrificing native behavior, accessibility, and the ability to work reliably across different window sizes.

## 1. Evidence, platform, and design read

| Field | Assessment |
|---|---|
| Evidence level | **L0 static** — supplied prose and implementation description only |
| Review mode | `design-craft` → `critique` (read-only) |
| Resolved platform | `adaptive` |
| Platform source | `product_context` — supplied `PRODUCT.md` declaration |
| Platform confidence | 1.0 for intended target; actual builds unverified |
| Supporting signals | React Native, iOS and Android store distribution |
| Visual authority | Supplied `DESIGN.md` contract: shared semantics, native expression |

**Reading this as:** a field-task completion and verification surface for one-handed operators and multitasking managers, with a calm, trustworthy, operational character, optimized for fast completion and interruption-safe recovery.

The primary design principle should be **one task model, two native experiences**. Users should recognize the same task and outcome across platforms without having to relearn their operating system.

## 2. Platform-conformance verdicts

### iOS / iPadOS — ❌ Blocked

- Custom navigation replaces the standard hierarchy and puts interactive edge-back behavior at risk.
- The described 40×40 controls fall below the 44×44pt target minimum.
- Disabled Dynamic Type and missing Reduce Motion support violate release requirements.
- Fixed-width composition and invariant tabs do not accommodate iPad multitasking.
- Cupertino-shaped controls alone do not establish native behavior.

### Android — ❌ Blocked

- Consuming system Back conflicts directly with Android navigation and predictive Back.
- The described 40×40 controls fall below the 48×48dp target minimum.
- Fixed typography and missing Remove animations support violate release requirements.
- Cupertino controls and invariant navigation disregard Material 3 and adaptive window conventions.
- Multi-window, edge-to-edge insets, and foldable behavior remain unverified.

These are design-contract verdicts, not observed runtime failures or predictions of store rejection.

## 3. Prioritized findings

### Blocking findings — five

| ID | Priority | Static evidence | Product consequence |
|---|---|---|---|
| B1 | P0 · Navigation | Custom JS Back replaces native navigation; Android Back is consumed. | Users risk becoming trapped or losing familiar escape paths during interrupted work. |
| B2 | P0 · Text accessibility | Fixed 14-size typography with scaling disabled. | Operators cannot use their preferred text size; critical instructions may become inaccessible. |
| B3 | P0 · Touch accessibility | All primary pressables are 40×40. | Below both platform target recommendations as described; increased risk of missed or accidental actions during one-handed use. |
| B4 | P0 · Adaptivity | Fixed width of 390 and unchanged bottom navigation. | Narrow windows risk overflow; expanded windows waste review space and prevent effective list/detail workflows. |
| B5 | P0 · Motion accessibility | 500ms overshooting completion spring without a reduced-motion branch. | Violates an explicit accessibility requirement and introduces unnecessary movement into a consequential action. |

### High-priority secondary findings

| ID | Priority | Finding |
|---|---|---|
| S1 | P1 · Appearance | Raw colors bypass semantic appearance roles. `#777777` against `#FFFFFF` yields approximately **4.48:1**, below 4.5:1 for normal text if used as that foreground/background pair. |
| S2 | P1 · Controls | Shared Cupertino-shaped switches and web icons prioritize visual uniformity over native recognition, semantics, and feedback. |
| S3 | P1 · Release assurance | No evidence establishes screen-reader traversal, external keyboard operation, draft restoration, or safe recovery from interrupted completion. These are unresolved release gates, not proven implementation defects. |

## 4. Concrete design moves

| # | Move | Acceptance criterion |
|---|---|---|
| 1 | **Restore native navigation.** Use a native-backed hierarchy on iOS and system-integrated navigation on Android. Remove unconditional Back consumption. | Edge-back, system Back, predictive Back cancellation, and visible navigation preserve coherent task state. |
| 2 | **Make progress durable.** Persist drafts independently of navigation and animation. Distinguish saving, saved, pending sync, failed, and confirmed completion. | Backgrounding, resizing, or retrying neither loses edits nor duplicates completion. |
| 3 | **Rebuild the primary action for one-handed use.** Place completion within comfortable lower reach, respecting system and keyboard insets. Provide ≥44×44pt on iOS and ≥48×48dp on Android, normally with 8dp Android separation. | Targets remain reachable, distinct, and unobscured at supported window and text sizes. |
| 4 | **Restore scalable typography and accessible interaction.** Use Dynamic Type and Material scalable type roles; support wrapping and content-driven heights. Define labels, roles, values, announcements, and focus order. | VoiceOver, TalkBack, and keyboard users can complete and verify the task without inaccessible actions or clipped instructions. |
| 5 | **Replace the fixed canvas with adaptive composition.** Use available window size, posture, and input mode. Compact: focused task detail. Expanded: task list alongside selected detail and verification information. | Resizing preserves selection, edits, scroll context, and access to completion; collapse back to one pane when necessary. |
| 6 | **Map shared semantic colors to native themes.** Define surface, primary text, secondary text, action, success, error, and focus roles. | Light, dark, and increased-contrast appearances retain readable hierarchy and non-color status cues. |
| 7 | **Adopt platform-native controls and icons.** Keep shared component interfaces, but render native switches, dialogs, symbols, and feedback underneath. | Controls expose correct roles and states and behave consistently with their host OS. |
| 8 | **Make completion feedback causal, not decorative.** Replace overshoot with restrained, interruptible confirmation. Under reduced motion, use an immediate state change or short non-spatial fade. | Completion is visible and announced independently of animation; neither input nor persistence waits for a spring callback. |

### Intentional parity matrix

| Dimension | Shared product contract | iOS / iPadOS | Android |
|---|---|---|---|
| Content | Task identity, instructions, evidence, verification hierarchy | Native text hierarchy | Material type hierarchy |
| Navigation | Destinations and task relationships | Navigation stack, edge-back, adaptive tabs/sidebar | System and predictive Back, navigation bar/rail/drawer |
| Layout | Same task and selected record | Size classes, Split View, safe areas | Window size classes, multi-window, IME and hinge insets |
| Controls | Meaning, validation, available actions | Native switches, sheets, alerts, SF Symbols | Material switches, sheets, dialogs, Material Symbols |
| Accessibility | Equivalent task completion and focus outcomes | VoiceOver, Dynamic Type, keyboard access | TalkBack, font scaling, keyboard/D-pad access |
| Appearance | Semantic color roles and status meaning | System colors, tint and materials | Material color scheme, tonal elevation, deliberate fallback |
| Motion and gestures | Causal feedback, interruption and cancellation | Native transitions, Reduce Motion | Material transitions, predictive Back, Remove animations |
| State and recovery | Drafts, offline queue, retry, errors, idempotent completion | Native presentation and restoration integration | Native presentation and lifecycle integration |
| Analytics | Same event definitions and success criteria | Platform-specific instrumentation | Platform-specific instrumentation |

The intentional difference is **how users operate the interface**, not what they can accomplish or what their task status means.

## 5. Verified versus unverified

**Established from the supplied description:**

- Adaptive product intent and permission to use platform-specific visual primitives.
- The documented fixed dimensions, disabled scaling, navigation override, color literals, shared controls, and motion configuration.
- Conflicts between those described choices and the stated platform/accessibility requirements.
- The mathematical contrast ratio of the supplied color pair.

**Not verified:**

- Actual source, dependencies, navigation configuration, effective hit regions, or native accessibility properties.
- Rendered contrast, clipping, visual hierarchy, dark appearance, or perceived motion quality.
- VoiceOver, TalkBack, keyboard traversal, gesture cancellation, predictive Back, and focus restoration.
- Rotation, Split View, multi-window, fold posture, keyboard avoidance, or draft recovery.
- Build success, frame performance, gesture feel, haptics, or hardware-specific behavior.

No screenshot, accessibility tree, executable artifact, or runtime measurement was available. A visual quality score would imply more evidence than exists.

## 6. Minimal validation plan

All checks below are **proposed, not performed**. No source tree or executable project was supplied.

| Gate | Minimum next check | Required evidence |
|---|---|---|
| Source | Inspect React Native navigation, Back handlers, sizing, accessibility props, theme mappings, motion settings, and draft ownership. | Source references and platform-specific branches covering B1–B5. |
| Static and build | Run project-defined type-check, lint, and recovery tests; build the actual iOS scheme with `xcodebuild` and Android variant with the Gradle wrapper. | Passing checks and installable builds for both targets. |
| **iOS Simulator — missing** | Exercise compact iPhone and iPad Split View; rotate, enlarge Dynamic Type, switch appearances, enable Reduce Motion, and test keyboard traversal. | Captures and interaction results showing accessible, reachable actions and preserved task context. |
| **Android Emulator — missing** | Exercise compact phone, tablet multi-window, and foldable posture; test large font scaling, gesture navigation, predictive Back, IME, appearance, and Remove animations. | Captures and interaction results showing correct reflow, Back behavior, and preserved state. |
| **Real iOS hardware — missing** | Test one-handed completion, VoiceOver, interactive edge-back cancellation, background/resume, and release-build responsiveness. | Observed completion, recovery, accessibility, and gesture behavior. |
| **Real Android hardware — missing** | Test TalkBack, system gestures, interruption, OEM behavior, and release-build responsiveness on representative hardware, including a slower device. | Observed accessibility, gesture, recovery, and performance behavior. |

**Decisive end-to-end test:** Begin editing on a phone, interrupt the task, resume, complete while offline, reconnect, then review the same task in a resized tablet window. Confirm that edits survive, completion is recorded exactly once, status is accurately announced, and verification remains reachable.

### Final sign-off

- **Design and platform consistency:** Blocked.
- **iOS runtime:** Unverified.
- **Android runtime:** Unverified.
- **Adaptive runtime and accessibility acceptance:** Unverified.
- **Files changed:** None.

Prioritize native navigation, accessible interaction, and interruption-safe state before visual refinement. Those are the foundations of trust for this product.
