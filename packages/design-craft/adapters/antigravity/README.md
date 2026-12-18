# Antigravity adapter

Install the canonical `skills/design-craft/` directory into Antigravity's
Agent Skills discovery path without forking the runtime payload.

## Install

User scope (`~/.agents/skills/design-craft`):

```bash
bash scripts/design_craft_init_agent.sh --agent antigravity --scope user --dry-run
```

Project scope (`<project>/.agents/skills/design-craft`):

```bash
bash scripts/design_craft_init_agent.sh --agent antigravity --target /path/to/project --scope project --dry-run
```

For canonical maintainer sync with atomic lock, rollback, and provenance metadata
(`.design-craft-install.json`), prefer `bash scripts/install_local.sh` (`make publish-local`).

## Runtime and authority contract

- **Routing:** invoke `bash "$DESIGN_CRAFT_RUNTIME/scripts/design_craft_route.sh" --target <repo> ... --json-only`. It resolves platform, `PRODUCT.md`, and `DESIGN.md` deterministically without requiring `~/.codex` state.
- **Browser verification (`browser67`):** use the `browser67`-backed `tmwd_browser` MCP server with dedicated background managed tabs (`browser_tab_lifecycle` `select_or_create`, `window_policy: "dedicated"`, `focus_policy: "background_preferred"`, `active: false`). Inject `python3 "$DESIGN_CRAFT_RUNTIME/scripts/design_craft_browser_evidence.py" --print-js` via `browser_execute_js` to verify composited WCAG 2.2 + APCA contrast, `<24x24px` / `<44x44px` hit targets, sticky occlusion, clipping, accessible names, and CLS before `finalize_task`.
- **Global rule arbitration:** if a host-level global aesthetic rule (such as a global macOS Sequoia/HIG persona rule) coexists with an explicit user brief or target-project `DESIGN.md` / live runtime visual world, surface the conflict explicitly and honor the current-turn brief or established project authority rather than mixing two incompatible visual languages.
