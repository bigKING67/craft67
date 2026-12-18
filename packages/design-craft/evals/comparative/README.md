# Comparative skill evals

`scorecard.json` is the machine authority for criterion IDs and weights.
`scorecard.md` is deterministically generated from the machine-authoritative
`scorecard.json`; the validator rejects any drift. It is hashed into
run provenance, but validators never parse Markdown tables as score data.

These cases compare a no-skill baseline, one focused upstream variant, and
`design-craft` under the same host, model, reasoning profile, and prompt. They
complement cross-host portability tests; they do not replace browser or native
implementation evidence.

Use Pi for the initial ablation because it can explicitly disable all discovered
skills and load only the named variant. Preserve raw outputs and run manifests,
then grade anonymized outputs against the case scorecard.

Active cases:

- `emil-motion-ablation`: concise gesture-sheet critique and interaction physics.
- `emil-motion-planning-ablation`: codebase recon, vetted prioritization, and
  self-contained implementation plans using the current `improve-animations`
  upstream alongside Apple and review guidance.
- `taste-visual-critique-ablation`: product hierarchy, anti-generic judgment,
  typography/surface craft, product fit, and concrete redesign moves.
- `impeccable-production-ablation`: audit sequencing, hostile-data hardening,
  responsive/accessibility quality, detector reconciliation, and measured
  performance planning.

Representative historical snapshots are retained under `history/` (earlier
tranches remain in git history). Current-source verification uses the
active case definitions and their bound trials.

## 0.10.0 candidate comparison

The two motion cases (`emil-motion-ablation` and `emil-motion-planning-ablation`)
use the December 18 trials of `d3c5244af1b2c49ec8c12cd7feb5b3cc91d62d3c` (their
`skill-motion-review` behavior domain is unchanged at
`4bca7132e6a63a0307c7c1022ff4eb139adb6b7b`). Taste critique uses the December 18
trials of `5e24fda201bdfa68dc4c1939ebf8ab5416a873c4` (its `skill-visual-critique`
behavior domain is unchanged at `4bca7132e6a63a0307c7c1022ff4eb139adb6b7b`).
Production audit uses the December 18 trials of
`4bca7132e6a63a0307c7c1022ff4eb139adb6b7b`. Each case uses three independent
trials and the registered compatibility snapshot for its focused upstream. Pi
1.10.0 ran `openai/gpt-6.3-astra` at medium reasoning for all generation arms.
Codex 0.178.0 with `gpt-6.2-sol` at medium reasoning graded the anonymized
outputs in isolation. Gaps use the unrounded trial means.

| Case | No skill | Focused upstream | Design Craft | Gap to focused upstream |
| --- | ---: | ---: | ---: | ---: |
| [Motion critique](emil-motion-ablation/aggregate.json) | 91.33 | 98.67 | 99.67 | +1.00 |
| [Motion planning](emil-motion-planning-ablation/aggregate.json) | 90.00 | 91.33 | 93.67 | +2.33 |
| [Taste critique](taste-visual-critique-ablation/aggregate.json) | 94.00 | 96.00 | 97.33 | +1.33 |
| [Production audit](impeccable-production-ablation/aggregate.json) | 95.00 | 94.00 | 96.33 | +2.33 |

All four cases pass the highest-mean comparison and all 12 trials passed
evidence validation (`make comparative-observed-check`). Empirical ablation runs
drove three targeted reference refinements before retesting: velocity-projected
sheet snap calibration and pointer-down grab-offset preservation in
`references/interaction-physics.md` (`772e470`, `d3c5244`), incumbent
business-rule/state-acceptance anchoring in
`references/product-ui-taste-review.md` (`5e24fda`), and explicit line-budget
compression plus dual-end upload/permission hardening in
`references/engineering-quality.md` (`4bca713`). The superseded `0.8.1`
comparative tranche remains in git history.

Current evidence uses repeated trials. A single judged run moved by 2-3
points on an unchanged Skill domain, so certification compares means across at
least three independent trials instead of one winner. Each trial lives at
`<case>/trials/<n>/<case-id>/`: an exact copy of the case definition plus its
own generation, blind packet (with its own seed), judge and result. The parent
`aggregate.json` (`design-craft.comparative-aggregate.v1`) binds every trial
result by hash and records per-variant mean scores. `make
comparative-observed-check` requires design-craft to have the highest mean;
individual trials may lose.

```bash
python3 scripts/design_craft_comparative_trials.py prepare \
  --case-dir evals/comparative/<case-id> --trial <n>
# then run, blind (seed unique per trial), judge and record against
# evals/comparative/<case-id>/trials/<n>/<case-id>
python3 scripts/design_craft_comparative_trials.py aggregate \
  --case-dir evals/comparative/<case-id>
```

Each trial uses the single-run workflow below:

```bash
python3 scripts/design_craft_comparative_run.py \
  --case-dir evals/comparative/<case-id> \
  --model <pi-model> --thinking high

python3 scripts/design_craft_comparative_blind.py \
  --case-dir evals/comparative/<case-id> \
  --seed <release-specific-seed>

python3 scripts/design_craft_comparative_judge.py \
  --case-dir evals/comparative/<case-id> \
  --host <codex|cursor|claude> \
  --model <judge-model> \
  --reasoning-profile <profile>

python3 scripts/design_craft_comparative_record.py \
  --case-dir evals/comparative/<case-id>

make comparative-observed-check
```

The Pi runner copies focused upstreams as exact full trees and materializes the
case-specific `design-craft` Evidence Graph v2 projection in a repo-external
isolated workspace. It records full source trees for provenance, projected
execution trees for causal identity, and fingerprints the source worktree
before and after each run. It publishes no repository evidence unless all three
variants succeed. Outputs may not reveal a skill/source brand. The independent
judge receives only the blind packet in an empty repo-external workspace; its
raw output, canonical judgment, host metadata, and worktree fingerprints are
bound by `run.judge.json`.

Active evidence uses comparative run/result schema v4. Run/result v3 remains
read-only history because a previous full-tree run cannot be transcribed into a
causal projection without a new model execution.

Source validation checks active case definitions without treating stale or
missing recorded outputs as a source failure:

```bash
python3 scripts/design_craft_comparative_validate.py --definitions-only
```

`make comparative-observed-check` remains the evidence gate and requires the
current run/result schema plus current-source fingerprints. This separation
allows a clean source commit to exist before projection evidence is recorded.

Each `variants.json` declares its focused upstream with
`focused_variant`. Certified comparison requires `design-craft` to score above
both the no-skill baseline and that focused upstream in every active case. If
it does not, fix the Skill or narrow the claim; do not edit the judgment
headline or hand-author judge metadata.

Validate archived internal hashes separately with:

```bash
python3 scripts/design_craft_comparative_validate.py \
  --history-root evals/comparative/history
```
