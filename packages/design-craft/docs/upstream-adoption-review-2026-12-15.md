# Upstream adoption review for 2026-12-15

| Upstream | Reviewed range | Commits | Changed paths | Latest disposition |
| --- | --- | ---: | ---: | --- |
| Emil Kowalski Skills | [fba220c to 8660ace](https://github.com/emilkowalski/skills/compare/fba220cc17cf5699e925e6b7eac006c36eed0d00...8660acef2380863cd8a6f40febd208e4f396d0d2) | 9 | 26 | `deferred` |
| Jakub Krehel Skills | [185cb53 to f8457b0](https://github.com/jakubkrehel/skills/compare/185cb53a3035d48212cb9b553770400c89e249f3...f8457b0f6c786ae1342d20ecd85ef8e332d652a2) | 3 | 48 | `deferred` |
| Impeccable | [7235f2e to a5e8518](https://github.com/pbakaus/impeccable/compare/7235f2e420637801cb7a7ef210f51448f467e88c...a5e851836e762f73cd00282c20e4311ac059303f) | 705 | 1,366 | `deferred` |

Emil Kowalski Skills and Jakub Krehel Skills fell below GitHub's 300-file
compare cap; Impeccable was recovered without truncation via a filtered bare
clone outside the repository (`--no-renames`). The SHA-256 digests of the
sorted path lists (one item per line with a trailing newline) are:

- Emil Kowalski Skills: `78b67758b34089429c78e8e3c7053b3ce4e8ec73d996252229698cd2445c280d`
- Jakub Krehel Skills: `9f58d663a0548d4eb7a244afe24ab7a18816eaedac7c0697f35c75d193e7fb6e`
- Impeccable: `c084d937f255949d3bb09984eb8bc25b0787b3a2eb62bd5f82496266222d2e84`

`taste-skill` remains at `952435f63acece7d2fcb4b4d3c1786c1c43603e0` with no new
remote commits (`reviewed_remote_drift: false`). No compatibility submodule pin
changed in this review.

## Emil Kowalski Skills (`fba220c..8660ace`)

Twenty-six paths changed across nine commits:

- `c81f8e8` drops the bundled Playwright script (`scripts/shifts.cjs`) and
  empty `Untitled` file from `fix-layout-shift`, aligning with `design-craft`'s
  earlier decision not to bundle a second browser capture harness.
- `17a3441` ("Unhobble skill prompts per Anthropic's prompt-audit") softens
  imperative shouting across skills and makes subagent fan-out optional in
  `improve-animations`, matching `design-craft`'s existing non-mandatory
  delegation posture and informing `0.9.0` context pruning.
- Remaining commits (`1251a9d`, `5feb474`, `5eb02f7`, `6b8c891`, `afa942f`)
  adjust Claude plugin directory compliance, stop greeting-only auto-load
  replies, and link skills to `aiforui.dev`.

The review boundary advances to `8660acef2380863cd8a6f40febd208e4f396d0d2`;
the selected behavior boundary remains `0f2e23b32bb1265e84cff8d3e75785fec953fb1b`.

## Jakub Krehel Skills (`185cb53..f8457b0`)

Forty-eight paths changed across three commits (`94a1b1f`, `db4bc36`,
`f8457b0`): two Dependabot workflow additions plus repository-wide prose
tightening across existing skills. The standalone `state-machine` throwaway
workbench entrypoint remains `deferred` (keeping `latest_range_status:
deferred` and `behavior_absorbed_through_commit: 672ae44`); its general
principle to enumerate only code-reachable component states rather than an
unreachable cross-product aligns with `design-craft` `0.9.0` state-audit
guidance in `engineering-quality.md`.

The review boundary advances to `f8457b0f6c786ae1342d20ecd85ef8e332d652a2`;
the selected behavior boundary remains `672ae44ace6aaed65b86cbb1e2fd6fbea0e79578`.

## Impeccable (`7235f2e..a5e8518`)

Seven hundred five commits touched 1,366 paths: 289 under `tests/`, 196 under
`crates/`, 38 under `extension/`, ~700 across generated host mirrors and
plugins, 24 under `scripts/`, and 22 under `skill/` (engine `0.1.35` → `0.1.51`
beta). All 22 canonical `skill/` paths were screened directly:

- Seventeen Markdown files (`SKILL.src.md`, `impeccable-manual-edit-applier.md`,
  and fifteen `skill/reference/*.md` files) adjust Impeccable-specific CLI
  hooks, named-world catalog prompts, MCP browser bridge hints, and context
  directive removals. None adds a missing baseline requirement beyond
  `design-craft`'s existing authority and `browser67` contracts.
- Five runtime files (`skill/scripts/impeccable`, `impeccable.cmd`,
  `live-browser.js`, `VERSION`, `engine-checksums.txt`) update the Rust/Loop
  launcher and remain outside the package boundary.

The review boundary advances to `a5e851836e762f73cd00282c20e4311ac059303f`;
the selected behavior boundary remains
`b49c65bca8925476cb28fafb64c91f9c7adcf756` and the compatibility pin remains
`80e4dd0d581fcdb42be62252b7bc07dcd2238330`.

## External inspiration note (`aiforui.dev/prompts`, updated 2026-12-14)

Review of Emil Kowalski's curated prompt list on `https://aiforui.dev/prompts`
identified five concrete workflow gaps addressed independently in `design-craft`
`0.9.0` without vendoring external prose or adding new standalone skills:

1. Cold-cache, throttled-network, and post-interaction CLS diagnosis plus
   measured-UI `Skeleton` sizing (`validation-contract.md`,
   `performance-quality.md`, `design_craft_css_smell_scan.py`,
   `design_craft_browser_evidence.py`).
2. Keyboard-only end-to-end traversal plus deterministic static detection for
   clickable non-interactive elements, positive `tabindex`, and unlabeled icon
   buttons (`validation-contract.md`, `design_craft_focus_audit.py`).
3. Production first-load gzip JS + LCP optimization loop and web-font byte
   subsetting (`performance-quality.md`, `design_craft_browser_evidence.py`).
4. Implicit state-machine auditing for clustered boolean hooks
   (`engineering-quality.md`, `design_craft_css_smell_scan.py`).
5. Copy-subtraction anti-slop rule (cut gratuitous taglines/helper text before
   adding explanation) and optional scale-constrained reset heuristic
   (`visual-judgment.md`, `impeccable-workflow.md`).
