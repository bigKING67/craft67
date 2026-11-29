## 1. Evidence, platform, and design read

- **Method:** design-craft, read-only critique.
- **Evidence level: L0 static/prose**, with product context. No screenshot, source inspection, build, accessibility tree, or runtime evidence; context alone does not establish rendered quality.
- **Resolved platform: `adaptive`**, based on the supplied `PRODUCT.md` declaration and React Native product shipping to both stores—not merely its mobile form factor.
- **Authority:** the supplied `DESIGN.md` shares semantic roles and hierarchy while explicitly permitting native differences. Pixel-identical controls are not required.
- **Reading this as:** a field-task workflow for one-handed operators and tablet-based managers, with a calm, trustworthy character, optimized for fast completion, verification, and interruption-safe progress.

**Diagnosis:** this is a shared phone skin rather than an adaptive native experience. The supplied implementation contradicts several explicit release requirements.

## 2. Platform-conformance verdicts

| Platform | Verdict from supplied evidence |
|---|---|
| **iOS / iPadOS** | **Not conformant as described.** Replaced stack navigation, undersized targets, disabled Dynamic Type, fixed phone geometry, and missing Reduce Motion behavior undermine native expectations. A Cupertino-shaped switch alone does not establish native behavior. |
| **Android** | **Not conformant as described.** Consumed system Back, displaced predictive Back, undersized targets, disabled font scaling, Cupertino controls, and unchanged tablet navigation undermine Android conventions. |
| **Adaptive release** | **Blocked on the described requirements; runtime acceptance unverified on both platforms.** This is a design/conformance assessment, not a store-rejection prediction. |

## 3. Prioritized finding ledger

Five blocking findings maximum; repairs are specified once below.

| ID / priority | Supplied evidence and consequence | Runtime unknown | Repair / acceptance evidence |
|---|---|---|---|
| **F1 — P1 blocking: accessibility and input** | All primary pressables are **40×40**; text is fixed at **14** with scaling disabled. Targets fall below iOS **44×44 pt** and Android **48×48 dp** baselines; scaling contradicts a release requirement. | Effective hit regions, labels, roles, state announcements, focus order, and keyboard operability are not supplied. | **M1–M2.** Verify hit regions and complete the task using screen readers, largest supported text settings, and an external keyboard without lost content/actions. |
| **F2 — P1 blocking: navigation** | Custom top bar/JS Back replaces platform navigation; Android Back is described as consumed. This removes expected escape and return behavior. | Actual handler return value, stack integration, edge gestures, predictive previews, and draft survival are uninspected. | **M3.** Verify push/pop, dismissal, interrupted gestures, root Back behavior, and preservation of task context on both platforms. |
| **F3 — P1 blocking: adaptivity** | Screen is forced to **width: 390**, centered on tablets; bottom tabs never change. This does not structurally support manager review in split-screen/multi-window. | Actual clipping at narrow widths, safe-area/IME handling, focus continuity, and fold behavior are unknown. Bottom tabs are not inherently wrong on every tablet width. | **M4.** Resize continuously through compact/expanded windows; retain selection, progress, and reachable actions without inappropriate horizontal overflow. |
| **F4 — P1 blocking: motion accessibility** | Completion uses a **500 ms overshooting spring**, with no Reduced Motion/Remove animations alternative. The missing alternative directly violates the stated requirement; overshoot also conflicts with calm operational feedback. | Perceived delay, frame pacing, interruptibility, and whether completion waits for animation are unknown. | **M7.** Test both system settings, interruption, and immediate state feedback; completion must not depend on animation finishing. |
| **F5 — P1 blocking: appearance contract** | Raw **`#777777` / `#FFFFFF`** values are reused in both appearances rather than semantic roles. This contradicts the supplied theme contract. If paired as normal text/background, contrast is approximately **4.48:1**, below 4.5:1. | Actual foreground/background assignments, opacity, dark-mode rendering, and state contrast are unknown; universal contrast failure is not established. | **M5.** Inspect actual role pairs and verify light/dark/high-contrast states, including text, controls, errors, and focus. |
| **F6 — P2: control and icon authenticity** | Both platforms receive one Cupertino-shaped switch and a web icon set. Shared silhouette is being prioritized over native recognition. | Switch semantics and behavior are unknown; a web-origin icon set is not automatically inaccessible. | **M6.** Validate platform roles, state changes, recognizable symbols, labels, and consistent icon weight. |
| **F7 — release-critical evidence gap: resilience** | Purpose requires progress to survive interruption, but no persistence/recovery evidence is supplied. This is **not proof of data loss**. | Backgrounding, process death, offline completion, retries, conflicts, and duplicate submission remain unverified. | **M8.** Demonstrate restored drafts and truthful completion status through interruption and recovery tests. |

## 4. Concrete moves — eight maximum

1. **M1 — Make the primary action easy to reach and hit.** Use a labeled completion action near the phone’s reachable lower region, clear of home/system navigation and IME insets. Provide effective targets ≥44×44 pt on iOS and ≥48×48 dp on Android, normally with ≥8 dp Android separation; avoid overlapping hit slop.
2. **M2 — Restore accessible typography and interaction.** Enable scaling, map shared text hierarchy to platform text roles, allow wrapping/reflow, and expose labels, roles, values, errors, and completion announcements. Define logical keyboard traversal, visible focus, and focus restoration after navigation.
3. **M3 — Restore native navigation ownership.** Use a native-backed iOS stack with interactive edge Back and Android navigation integrated with system/predictive Back. Remove unconditional Back consumption; reserve interception for a genuine recoverable decision, not routine draft protection.
4. **M4 — Replace the 390-wide canvas with window-driven composition.** Compact: single task pane with reachable actions. Expanded: task list plus review/detail pane. Use appropriate iPad sidebar/tab adaptation and Android rail/drawer patterns; collapse gracefully in narrow windows and account for insets, IME, and hinges.
5. **M5 — Implement semantic appearance mappings.** Keep shared roles such as `surface`, `onSurface`, `secondaryText`, `action`, and `error`; resolve them through iOS semantic colors/materials and Android Material roles/tonal elevation, with deliberate light/dark and contrast variants.
6. **M6 — Adapt controls and symbols.** Use native iOS switches and suitable SF Symbols; use Android-native/Material switches and Material symbols. Share meaning and accessible naming, not forced geometry. Use switches only for immediate binary settings, not task submission.
7. **M7 — Make completion restrained and accessible.** Remove celebratory overshoot; use brief platform-consistent feedback. Reduce Motion gets reduced travel or a cross-fade; Remove animations can use an immediate state change. Communicate completion through persistent status and accessible announcement, not motion alone.
8. **M8 — Design interruption-safe state explicitly.** Persist draft progress and task identity, distinguish locally saved/pending sync/verified completion, provide retry without duplicate completion, and retain manager selection through resizing. Offer undo where domain rules permit.

### Intentional parity matrix

| Contract | Shared | iOS / iPadOS adaptation | Android adaptation |
|---|---|---|---|
| Task/content | Domain rules, content hierarchy, task identity, completion criteria | Native presentation | Native presentation |
| Navigation/gestures | Destinations and return intent | Stack, edge Back, native sheets; sidebar where appropriate | System/predictive Back; adaptive navigation bar/rail/drawer |
| Controls/icons | Meaning, labels, states | Native controls, SF Symbols | Native/Material controls, Material symbols |
| Appearance | Semantic roles and status meaning | System colors/materials | Material roles, tonal elevation; Dynamic Color only if suitable |
| Accessibility/input | Equivalent task access, traversal intent, announcements | VoiceOver, Dynamic Type, keyboard conventions | TalkBack, font scaling, keyboard/D-pad conventions |
| Layout | Information priority and selected task | Available-window/size-class adaptation | Window classes, multi-window and fold posture |
| Motion | Causal feedback and reduced-motion outcomes | iOS transitions and Reduce Motion | Android transitions and Remove animations |
| Recovery/analytics | Draft, offline/error/conflict states; event meanings and completion truth | OS lifecycle integration | OS lifecycle integration |

## 5. Verified versus unverified

**Established from the supplied description:** the numerical implementation choices and missing branches above conflict with the stated accessibility/adaptive requirements. Design-craft references were read and applied; no files were edited.

**Not independently verified:** source implementation, actual colors/hit regions, rendered hierarchy, screen-reader semantics, keyboard traversal, persistence, gestures, responsiveness, animation feel, or performance. No visual-quality score or runtime pass is justified.

No project scanner, route automation, build, or runtime command was run: this benchmark supplies prose only and requests read-only review. Toolchain availability was not tested.

## 6. Minimal validation plan — not performed

1. **Source:** inspect actual `PRODUCT.md`, `DESIGN.md`, native targets/dependencies, screen styles, navigator/`BackHandler`, accessibility props, theme mappings, motion-setting listeners, and persistence ownership. Resolve whether any compensating hit regions or native integrations exist.
2. **Static/build:** run established project type-check/lint and focused tests for Back, scaling configuration, appearance mappings, draft restoration, and duplicate completion. Compile/test both native targets using project-defined Xcode and Gradle workflows; choose exact commands only after inspecting schemes, variants, and scripts.
3. **iOS Simulator:** exercise iPhone compact width and iPad expanded/narrow Split View, rotation, keyboard, both appearances, accessibility text sizes, and Reduce Motion. Capture screenshots and inspect accessibility semantics; do not substitute screenshots for interaction tests.
4. **Android Emulator:** exercise compact phone, expanded tablet, multi-window and a foldable posture, IME/insets, font scaling, TalkBack, keyboard traversal, Remove animations, and gesture/predictive Back on supported API levels.
5. **Representative real devices:** complete the task one-handed on iPhone and Android with VoiceOver/TalkBack; verify actual gestures, reach, focus, and any haptics. Include tablet keyboard/split-window review and a representative Android OEM.
6. **Recovery acceptance:** interrupt during editing and submission; background, terminate/relaunch, disconnect/reconnect, and resize. Record what survives, what status renders, and which recovery action is available. Retest F1–F7 with build/device/settings and evidence artifacts attached.

**Missing evidence:** **iOS Simulator: unverified locally. Android Emulator: unverified locally. Real-device iOS/iPadOS and Android: unverified.** Both native builds, screenshots, accessibility trees, and all runtime checks remain missing—not failed tests.
