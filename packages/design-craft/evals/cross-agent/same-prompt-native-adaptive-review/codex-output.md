**The concept does not yet meet either platform’s release requirements.** Its shared implementation overrides native behavior and several explicit accessibility requirements.

**1. Evidence, platform, and design read**

Evidence level: **L0 static—prose only**, with product context. No source or screenshot was inspected; contextual detail does not constitute runtime evidence.

Resolved platform: **adaptive**, based on the supplied `PRODUCT.md` declaration and iOS/Android distribution intent. Confidence is high in the intended target; native build configuration remains unverified.

Reading this as: a field-task interface for one-handed operators and tablet reviewers, with a calm, trustworthy character, optimized for fast completion and interruption-safe verification.

The supplied `DESIGN.md` supports shared meaning with native expression. Identical navigation, controls, and geometry are not required for consistency.

**2. Separate platform verdicts**

| Platform | Verdict from supplied description |
|---|---|
| **iOS/iPadOS** | **Does not conform as described.** Disabled text scaling and missing Reduce Motion support contradict release requirements. Custom navigation lacks evidence of stack and interactive-back behavior. Fixed geometry does not support the manager’s adaptive workflow. Cupertino-shaped controls alone do not establish native behavior. |
| **Android** | **Does not conform as described.** Consuming system Back is a direct navigation defect. Disabled font scaling, missing Remove animations support, Cupertino controls, and fixed tablet geometry compound the mismatch. Predictive Back behavior remains untested. |

These are design-contract verdicts, not observed device failures or store-review predictions.

**3–4. Prioritized findings and concrete moves**

Five blocking findings and two secondary findings follow. Each row contains one concrete move, for seven moves total. “Blocking” means unresolved before release sign-off.

| ID / priority | Supplied evidence and implication | Concrete design move | Acceptance evidence still needed |
|---|---|---|---|
| **F1 · Blocker — Navigation and recovery** | Custom top bar/JavaScript back replace native navigation; Android Back is described as consumed. This conflicts with expected escape paths. Lost progress is a risk, not an observed fact. | Restore native-backed iOS stack/interactive Back and Android system/predictive Back integration. Persist task drafts independently of navigation and animation; restore the task context after interruption. | Back completion/cancellation, root exit, sheet dismissal, backgrounding and process recreation preserve committed data and drafts according to an explicit recovery contract. |
| **F2 · Blocker — Text accessibility** | Fixed `fontSize: 14` with scaling disabled directly prevents the requested text-size adaptation. Screen-reader semantics and keyboard support are unknown. | Enable platform text scaling and semantic type roles; allow wrapping and flexible heights. Define labels, roles, values, completion announcements, logical traversal and visible keyboard focus. | VoiceOver/TalkBack and keyboard completion of the task; iOS accessibility text sizes and Android large font/display scales without clipped text or unreachable actions. |
| **F3 · Blocker — Action targets** | All primary pressables are `40×40`. Effective hit regions are unknown; without expansion, these fall below the proposed platform target floors and undermine one-handed operation. | Provide effective targets of at least **44×44 pt on iOS** and **48×48 dp on Android**, without overlap. Place the principal task action within comfortable phone reach and above keyboard/system insets. | Inspect actual hit bounds, spacing and edge taps; verify reach and accidental activation on hardware. Platform guidance: [Apple buttons](https://developer.apple.com/design/human-interface-guidelines/buttons), [Android targets](https://support.google.com/accessibility/android/answer/7101858?hl=en). |
| **F4 · Blocker — Adaptivity** | Forced `width: 390`, tablet centering and unchanged bottom tabs substitute a phone canvas for structural adaptation. Narrow-window overflow and expanded-space underuse are risks; neither was observed. | Replace fixed width with available-window layout: compact task flow; expanded task-list/detail or evidence/review panes. Adapt navigation to available width, posture and input mode; retain selected task, draft and focus when panes collapse. | Rotation, live resizing, iPad split-screen, Android multi-window and foldable posture checks retain context and expose every core action. An unchanged tab bar alone is not proof of failure; the combined fixed structure is the issue. |
| **F5 · Blocker — Motion accessibility** | Completion uses a **500 ms overshooting spring** with no accessibility alternative. Missing preference support is established; perceived slowness or jank is not. | Use restrained, interruptible completion feedback. Remove overshoot/travel under Reduce Motion; use immediate feedback under Remove animations. Commit task state independently of animation completion. | Toggle both OS preferences, interrupt/repeat completion, and confirm durable state plus accessible feedback. Assess timing and feel in release builds. |
| **F6 · P1 — Theming** | Raw `#777777` and `#FFFFFF` in both appearances bypass semantic roles. Actual foreground/background pairings are unknown, so a contrast failure cannot be asserted from these values alone. | Map shared text, surface, action and status roles to platform light/dark and increased-contrast variants. Preserve status meaning with text/icons as well as color. | Audit rendered pairings and enabled, disabled, error, focus and success states in each appearance; verify contrast and readable system surfaces. |
| **F7 · P1 — Controls and icons** | A Cupertino-shaped switch and web icon set ship everywhere. Android expression is mismatched; neither shape nor icon provenance proves accessible semantics. | Use platform-backed switches and appropriate native controls; map shared action meanings to SF Symbols/iOS conventions and Material/Android conventions. Keep custom domain icons only where useful and accessible. | Verify toggle roles, state announcements, activation, focus, press feedback and legibility on each platform. |

**Intentional parity matrix**

| Concern | Stays shared | iOS/iPadOS adapts | Android adapts |
|---|---|---|---|
| Content and task states | Task model, hierarchy, validation, completion/verification rules | Native presentation of those states | Native presentation of those states |
| Navigation and gestures | Destinations, selected task, recovery semantics | Stack, interactive Back, appropriate tabs/sidebar and split panes | System/predictive Back, compact navigation bar and appropriate rail/drawer |
| Controls and icons | Action meaning, labels, enabled states | Native controls and iOS symbols | Material controls and Android symbols |
| Accessibility | Equivalent task outcomes and information | VoiceOver, Dynamic Type, Full Keyboard Access | TalkBack, font/display scaling, keyboard traversal |
| Appearance | Semantic color roles and status meaning | System colors/materials and appearance settings | Material color roles/elevation and appearance settings |
| Motion and feedback | Causal completion feedback; state independent of animation | Native transitions, Reduce Motion | Native transitions, Remove animations |
| Layout and input | Task context and priority | Safe areas, keyboard, available split-window size | System/IME insets, window size and hinge/posture |
| Recovery and analytics | Drafts, offline/error/conflict rules, retry semantics and event meanings | Native lifecycle integration | Native lifecycle integration |

**5. Verified versus unverified**

- **Established from the prompt:** the specified dimensions, disabled scaling, navigation replacement, color literals, shared control treatment, tab structure and motion configuration. These are supplied facts, not independently verified source findings.
- **Verified activity:** design-craft references were consulted; the review remained read-only. No files were edited.
- **Unverified:** actual render, effective hit areas, contrast pairings, assistive-technology tree, focus order, safe areas, Back behavior, persistence, offline recovery, gesture quality and performance.
- No screenshot, source scan, build, simulator/emulator session or hardware validation was performed. Automated project checks were skipped because the benchmark supplies no implementation tree.

**6. Minimal validation plan — proposed, not executed**

1. **Source:** inspect native targets and dependency versions, navigation/Back registration, effective hit bounds, scaling props, accessibility semantics, theme mappings, window sizing, motion preferences and draft ownership. Resolve F1–F7 against actual code.
2. **Build:** run established project type/lint checks, focused tests for draft restoration and completion/retry behavior, then both native build pipelines. Record configurations and results; build success does not prove usability.
3. **iOS Simulator: unverified locally.** Exercise iPhone and iPad, compact and expanded split-window states, rotation, light/dark appearance, accessibility text sizes, Reduce Motion and keyboard traversal. Capture representative screens and navigation/recovery results.
4. **Android Emulator: unverified locally.** Exercise phone, tablet and foldable profiles, multi-window resizing, font/display scaling, TalkBack, Remove animations, IME insets and supported system/predictive Back paths. Capture equivalent evidence.
5. **Real devices: unverified.** Validate VoiceOver on iPhone/iPad and TalkBack on representative Android hardware, one-handed reach, gesture cancellation, external keyboard use, background/process recovery and release-build motion. Use hardware evidence before claiming gesture, haptic or sustained-performance quality.

Release sign-off remains pending correction of the five blockers and evidence from both native platforms.