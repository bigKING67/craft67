# Write Craft repository guidance

This repository ships exactly one installable product: `skills/write-craft/` (including its zero-dependency Python 3.10+ runtime scripts under `skills/write-craft/scripts/`).
Root-level files under `packages/write-craft/` (`scripts/`, `tests/`, `evals/`, `docs/`, `upstreams/`) exist for source governance, evaluation, validation, and packaging; they must not become runtime requirements for the installed Skill.

## Current boundary

- **Core architecture**: a lean, Chinese-native layered writing Skill covering four task modes (**Draft**, **Rewrite**, **Proofread**, **Diagnose**), target-project override discovery, and four on-demand document scenarios:
  1. **Decision and project communication** (default): proposals, approvals, progress updates, option comparisons, versions for different readers, technical-to-business explanations (`references/decision-documents.md`).
  2. **Project README**: audit, rewrite, translation, and bilingual parity for repository entry documents (`references/readme.md`).
  3. **Product and engineering docs**: product overviews, concept notes, task-based how-to guides, FAQs, engineering proposals (RFCs), operational procedures, deployment guides, troubleshooting, and changelogs (`references/technical-docs.md`).
  4. **Tech blogs and engineering notes**: war stories, post-incident/debugging write-ups, architecture evolution, and technical trade-off essays in a practical engineering-note voice (`references/tech-blog.md`).
- Preserve evidence, uncertainty, constraints, trade-offs, machine-readable literals, and the difference between planned, implemented, and verified behavior.
- Offload deterministic copy, typography, paragraph-unwrapping, Han budget, and local-link checks to `skills/write-craft/scripts/` (`lint_copy.py`, `unwrap_paragraphs.py`, `doc_check.py`) rather than inflating prose rules.
- Do not absorb advertising copy, promotional advertorials, product UI microcopy, complete API reference manuals, document-platform write operations (Feishu/Word), or pure visual formatting into the trigger surface.
- Prefer a useful complete draft when the supplied material is sufficient. Ask only for missing information that can change the decision, scope, cost, acceptance, or material risk.

## Adding a scenario

`SKILL.md` holds only rules that apply to every scenario, plus the scenario routing table and runtime script pointers. Everything specific to one document type lives in that scenario's reference under `skills/write-craft/references/` (flat; `validate.py` matches links to top-level files). A new scenario needs:

- a concise Chinese reference that states its reader, reading order, the commitments that **preserve** protects, any delivery companion, and every core rule it overrides (such as allowing labeled hypotheses in troubleshooting/postmortems);
- one row in the routing table and, when it widens triggering, a description update that keeps the existing routing phrases checked by `validate.py`;
- behavior cases for the scenario and a routing case that separates it from neighboring exclusions.

Keep `SKILL.md` well within 200 lines (`validate.py` enforces it) and keep all installed Markdown files passing `lint_copy.py --strict`, `unwrap_paragraphs.py --check`, and `doc_check.py --check-links`.

## Source and change discipline

- Keep `upstreams/` pristine. Review pinned sources, then write independent behavior into `skills/write-craft/`.
- Treat licenses per source path. Do not copy text from a source whose reuse terms are absent or unclear.
- Run runtime scripts with `python3 -B` (or `PYTHONDONTWRITEBYTECODE=1`) so `__pycache__` never leaks into `skills/write-craft/`.
- Follow craft67's root `AGENTS.md` for maintenance delivery authorization. Keep source validation, offline tests, installation consistency, live behavior evaluation, versioning, tagging, and release as separate evidence states.
