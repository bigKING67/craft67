# Generative UI implementation benchmarks

End-to-end `0->1` and `1->N` implementation benchmarks that evaluate actual
built HTML/CSS/JS surfaces rather than prose-only audit outputs.

Each case pairs:

- `PRODUCT.md` and `DESIGN.md` (project and OKLCH light/dark visual authority)
- `prompt.md` and `contract.json` (machine-verifiable DOM, state, token, and accessibility invariants)
- `baseline-slop/index.html` (red-test fixture proving generic AI-slop / unhardened output fails deterministic gates)
- `reference-solution/index.html` (green-test reference implementation satisfying authority, static structural checks, and live-browser `browser67` physical/a11y telemetry across desktop `1440x900` and mobile `390x844`)

Validate definitions, red/green static & contract separation, and captured live-browser physical telemetry:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/design_craft_generative_eval.py --check
```
