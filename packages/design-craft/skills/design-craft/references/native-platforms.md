# Native iOS, Android, and adaptive platform boundaries

Load ONLY when `PRODUCT.md`, native project targets (`*.xcodeproj`, `Package.swift`, `build.gradle`, `app.json`), or explicit user scope establishes `platform=ios`, `android`, or `adaptive`.

## Core adaptive rule

Share product semantics, data integrity, and semantic token names (`surface`, `onSurface`, `secondaryText`, `statusCritical`); adapt navigation, gestures, controls, iconography, typography scaling, and materials per platform. Visual pixel-cloning across iOS and Android breaks native trust and accessibility.

## iOS and iPadOS conformance

- **Navigation & gestures:** use native navigation stacks with interactive edge-pop (`NavigationStack` / `UINavigationController`), native sheets/popovers, and tab bars that adapt to iPad sidebars (`UISplitViewController` / size classes). Never replace native Back with a JS-only top bar that breaks edge swipe.
- **Touch targets & reachability:** `>= 44x44 pt` minimum interactive target; place primary actions within thumb reach above safe-area and keyboard insets.
- **Typography & accessibility:** use Dynamic Type text styles allowing wrapping and vertical growth (never disable font scaling or force fixed `width: 390` on iPad). Expose VoiceOver labels, traits, values, focus order, external keyboard traversal, and Reduce Motion / Increase Contrast / Reduce Transparency branches.
- **Controls & appearance:** prefer native controls, SF Symbols, and dynamic system colors/materials with light/dark/high-contrast parity.

## Android and Material conformance

- **Navigation & system Back:** integrate with system Back and **predictive Back** commit/cancel gestures. Never mount an empty `BackHandler` that swallows system Back without performing navigation or explicit discard confirmation. Adapt bottom navigation to navigation rail or drawer across window size classes, multi-window, and foldables (respecting hinge and IME insets).
- **Touch targets & typography:** `>= 48x48 dp` minimum interactive target; use Material type roles with scalable `sp` (never lock `fontSize` with scaling disabled).
- **Controls, theming & accessibility:** use Material controls/symbols, semantic Material color roles with tonal elevation and light/dark parity, TalkBack roles/state descriptions/traversal order, external keyboard focus, and **Remove animations** (`Animator` scale `0`) compliance.

## Intentional parity matrix

| Dimension | Shared contract | iOS / iPadOS | Android |
| --- | --- | --- | --- |
| Navigation | Destinations, dismissal, draft safety | Navigation stack, interactive edge-pop, adaptive sidebar | System/predictive Back, nav bar → rail/drawer |
| Workspace | Compact single-column; expanded list–detail | Size classes, Split View, safe areas | Window size classes, multi-window, fold/IME insets |
| Targets & type | Equivalent legibility and reachability | `>= 44x44 pt`, Dynamic Type | `>= 48x48 dp`, scalable `sp` |
| Controls & theme | Semantic roles, status text+color, contrast | Native controls, SF Symbols, system materials | Material controls/symbols, tonal elevation |
| Motion & recovery | Immediate, interruptible, draft-safe completion | Reduce Motion, native lifecycle restoration | Remove animations, process-death restoration |

## Native validation boundary

Static source review can flag concrete violations (fixed width, `40x40` targets, disabled font scaling, empty `BackHandler`, hardcoded hex, missing reduced-motion branch, conditional calculated contrast such as `#777777` on `#FFFFFF` ≈ `4.48:1` only if paired). Never claim build, accessibility-tree, gesture, process-death recovery, or smoothness verification without actual **iOS Simulator**, **Android Emulator**, and **real-device** runs—explicitly mark missing simulator/emulator/hardware gates as unverified.
