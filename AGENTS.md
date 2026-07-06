# Finance Skills Marketplace

This repository is a multi-platform skill marketplace for AI coding tools.

## Key Files

- `.Codex-plugin/marketplace.json` — Marketplace manifest (edit when adding skills)
- `skills/_index/skills.json` — Machine-readable skills index (regenerate after changes)
- `skills/<domain>/<name>/SKILL.md` — Individual skill definitions

## Workflows

- **Add a new skill**: Create `skills/<domain>/<name>/SKILL.md`, update `marketplace.json`, run `python scripts/generate-index.py`
- **Validate**: `python scripts/validate-skills.py`
- **Install locally**: `python scripts/install.py`

## Format

Every SKILL.md must have YAML frontmatter with at minimum `name` and `description`. The description should include trigger phrases in natural language, written in third person.

## Domain Directories

- `trading/` — Trading strategies, execution, market data
- `data/` — Data management and preprocessing
- `analysis/` — Reporting, visualization, metrics
- `development/` — Code review, docs, dev workflows
- `_query/` — Meta-skill for skill discovery (system domain)
- `_templates/` — Templates for new skills
- `_index/` — Auto-generated index (do not edit manually)

## Cross-Platform Support

Skills are defined in Codex's `SKILL.md` format. The `skills/_index/skills.json` file provides a platform-agnostic index. Platform adapters in `platform/` document how to consume skills on other tools.
