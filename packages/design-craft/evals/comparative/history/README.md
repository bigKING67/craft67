# Historical comparative evidence

Historical comparative runs are immutable evidence for the exact variant
trees, runner contract, blind packet, judge, and scorecard used at collection
time. They are never searched as active cases and cannot satisfy a
current-source release gate.

Validate their internal hashes and declared historical bindings with:

```bash
python3 scripts/design_craft_comparative_validate.py \
  --history-root evals/comparative/history
```

History validation does not claim that an archived run used today's Skill
tree. Current certification requires new runs in the active case directories.

`v0.7.0/emil-motion-ablation/` preserves a representative run/result-v4
projection ablation collected on 2026-09-19 with Pi `codex/gpt-5.5` (`high`)
against the pre-monorepo `0.7.0` source. Its source commit is not in the
craft67 history and the Skill has changed since, so it cannot satisfy a
current-source gate.

`2026-10-11/emil-motion-planning-ablation/` preserves a representative losing
run/result-v4 ablation collected with Pi `codex/gpt-6-astra` (`medium`) and a
Claude judge, before the 2026-10-12 motion-planning and motion-performance
Skill changes (design-craft scored 91 to 92 in that tranche).

Earlier superseded comparative snapshots (`v0.4.0/`, `v0.5.0/`, `v0.5.5/`, the
other `v0.7.0/` and `2026-10-11/` cases, `2026-10-12/`,
`2026-10-23-pre-upstream-adoption/`, and
`2026-11-29-pre-motion-planning-scope/`) are preserved in git history.
