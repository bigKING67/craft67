# agent-context-craft

- `skills/agent-context-craft/` is the installable Skill product; keep it self-contained and pure Python 3.11+ stdlib (zero third-party runtime dependencies).
- Keep `SKILL.md` concise (`<= 140` lines); keep detailed rubric and scoring templates in `references/ablation-rubric.md`.
- Keep `VERSION`, `skills/agent-context-craft/VERSION`, and `SKILL.md` `metadata.version` synchronized.
- Keep `agent-context-craft` strictly separate from `review-craft` (code review stays read-only and provider-free in `packages/review-craft`; prose-to-code pruning and blinded ablation evals live here).
- Run `python3 scripts/check.py` before committing; sync `~/.agents/skills/agent-context-craft` (excluding `__pycache__`) when Skill contents change and verify with `diff -rq`.
- Never commit `__pycache__`, temporary ablation runs, worktrees, or absolute local user paths.
