# Upstream adoption review for 2026-12-09

| Upstream | Reviewed range | Commits | Changed paths | Latest disposition |
| --- | --- | ---: | ---: | --- |
| Emil Kowalski Skills | [64eb3de to fba220c](https://github.com/emilkowalski/skills/compare/64eb3deb9a5fbfa041faf783e0bc3fd635872e9c...fba220cc17cf5699e925e6b7eac006c36eed0d00) | 5 | 12 | `deferred` |
| Jakub Krehel Skills | [672ae44 to 185cb53](https://github.com/jakubkrehel/skills/compare/672ae44ace6aaed65b86cbb1e2fd6fbea0e79578...185cb53a3035d48212cb9b553770400c89e249f3) | 19 | 21 | `deferred` |
| Impeccable | [89dd7ea to 7235f2e](https://github.com/pbakaus/impeccable/compare/89dd7ea1627fa5a68fc528212293fa9e46ee8972...7235f2e420637801cb7a7ef210f51448f467e88c) | 966 | 1,072 | `deferred` |

Filtered bare clones outside the repository recovered the complete forward
ranges without truncation (GitHub's compare API truncated Impeccable at 300
files). Git counted changed paths with `--no-renames`. The SHA-256 digests of
the sorted path lists, with one item per line and a trailing newline, are:

- Emil Kowalski Skills: `bc367086bf80abb06c764b959bffc3770aea7f3730f5e472cd10f8987d7b4659`
- Jakub Krehel Skills: `ed7c8a5fd809a1d58aa56cbef7f2c773cc035195ef01360f3201bc25f95f07bb`
- Impeccable: `9626ca5eb57af5a920210ea120f361e8d80aee446180e60332eb43fde6590c33`

`taste-skill` remains at `952435f63acece7d2fcb4b4d3c1786c1c43603e0` with no new
remote commits (`reviewed_remote_drift: false`). No compatibility submodule pin
or `skills/design-craft/` runtime file changed in this review.

## Emil Kowalski Skills (`64eb3de..fba220c`)

Twelve paths changed across five commits: eight under `skills/`, three under
`.claude-plugin/`, and root `README.md`.

- `fix-layout-shift` (`SKILL.md`, `CATALOG.md`, `scripts/shifts.cjs`, plus an
  empty `Untitled` file) adds a standalone CLS hunting workflow with a Node
  Playwright before/after video capture script. Deferred: `design-craft` keeps
  runtime browser capture under project/browser67 authority rather than
  bundling a second Playwright recording harness.
- `interrupt-ui` (`SKILL.md`) adds a standalone mid-animation interruption
  testing workflow. Deferred: `design-craft` already encodes interruptible
  motion and continuous spring redirection in `interaction-physics.md` and
  `motion-quality.md`; the upstream initial-response ritual and standalone
  entrypoint are not imported.
- `pick-ui-library` and `gestures` switch their default drawer recommendation
  from Vaul to Base UI Drawer, and `ask-emil` links the two new skills.
  `design-craft` already supports Base UI when chosen by the project and
  intentionally rejects universal primitive-library prescriptions.

The review boundary advances to `fba220cc17cf5699e925e6b7eac006c36eed0d00`;
the selected behavior boundary stays at
`0f2e23b32bb1265e84cff8d3e75785fec953fb1b`.

## Jakub Krehel Skills (`672ae44..185cb53`)

Twenty-one paths changed across nineteen commits: fourteen under `skills/`,
three root repository files (`AGENTS.md`, `CLAUDE.md`, `README.md`), two
repository linter files (`scripts/lint.mjs`, `scripts/lint.test.mjs`),
`.github/workflows/lint.yml`, and `.claude-plugin/plugin.json`.

- `viewport-audit` (9 paths including `measure.js` and `sweep.mjs`) adds a new
  standalone multi-width Playwright/`agent-browser` sweep and desktop
  screenshot reporting workflow. Deferred: browser67 and `validation-contract.md`
  already own responsive viewport capture and evidence reporting without adding
  a separate desktop-output Playwright workflow.
- `better-accessibility` (`SKILL.md`, `focus-and-keyboard.md`) adds guidance on
  making non-focusable scroll containers keyboard-reachable (`tabindex="0"`,
  `role="region"`, accessible name), and `better-layout` (`SKILL.md`,
  `spacing-and-adaptivity.md`) consolidates `flex-shrink: 0` / `min-width: 0` /
  `minmax(0, 1fr)` rules. Both entrypoints remain `deferred` in this baseline.
- `break/SKILL.md` adds a single cross-reference to `viewport-audit`, and the
  linter/CI changes are repository operations only.

The review boundary advances to `185cb53a3035d48212cb9b553770400c89e249f3`;
the selected behavior boundary remains
`672ae44ace6aaed65b86cbb1e2fd6fbea0e79578`.

## Impeccable (`89dd7ea..7235f2e`)

Nine hundred sixty-six commits touched 1,072 paths: 386 under `tests/`, 243
under `crates/`, 74 under `extension/`, ~240 across generated host mirrors
(`.agent`, `.claude`, `.cursor`, etc.), 23 under `scripts/`, 18 under
`.github/`, 14 under `plugin/`, 13 under `cursor-plugin/`, and 27 under
`skill/` (engine `0.1.32` → `0.1.35`).

- Canonical `skill/` changes tighten prose across `SKILL.src.md`,
  `craft-floor.md`, `critique.md`, `document.md`, and `polish.md`, remove
  `skill/reference/foundations.md`, pass `audit-storage` metadata via a
  `--meta <meta-file>` temporary file instead of an inline shell variable, and
  wire new `impeccable` launcher instruments (`measure align`, Loop, Antigravity
  MCP, and extension hooks).
- Deferred: none of the canonical `skill/` deltas identify a missing baseline
  design-system requirement in `skills/design-craft/`. The Rust launcher,
  extension/Loop/MCP hooks, and generated host bundles remain outside the
  package boundary behind compatibility pin
  `80e4dd0d581fcdb42be62252b7bc07dcd2238330`.

The review boundary advances to `7235f2e420637801cb7a7ef210f51448f467e88c`;
the selected behavior boundary remains
`b49c65bca8925476cb28fafb64c91f9c7adcf756`.
