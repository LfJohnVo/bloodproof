# Agent Instructions — `LfJohnVo/bloodproof`

This repository hosts spec-driven, CI-verified Agent Skills for the **Blood** programming language (`anomalyco/blood`).

## Mandatory Workflow

1. **Read OpenSpec first:** Before adding or changing skills, scripts, or workflows, read `openspec/project.md` and the relevant specification under `openspec/specs/*/spec.md`.
2. **Never duplicate upstream basics:** Do not copy basic Blood syntax from `anomalyco/blood`'s `skills/blood/SKILL.md`.
3. **Ground every symbol:** Every `std` / `pkg` symbol cited in a skill must be declared in `metadata.sig-anchors` and match `share/skill/{std,pkg}.sig`.
4. **Keep `SKILL.md` lean:** Target `<= 1,500` tokens (hard CI limit `1,800` tokens / `220` lines). Move tables and deep playbooks into `references/*.md` (`<= 2,500` tokens each).
5. **Back every skill with executable `.blood` tests:** Never weaken `where` refinements, remove assertions, or write vacuous `assert true` tests. Copy every ` ```blood ` snippet from an example that CI compiles.
6. **Keep manifests synced:** Run `python scripts/update-compat-matrix.py` (or `python3` on Linux) after changing any file under `skills/` or `BLOOD_VERSION`.

## Verification Commands

- OpenSpec & workflow security audit: `python scripts/validate-openspec.py`
- Skill frontmatter, tokens, links & examples: `python scripts/validate-skills.py --check-tokens --check-structure`
- Drift detector self-test: `python scripts/sig-diff.py --self-test`
- Matrix/badge/manifest sync check: `python scripts/update-compat-matrix.py --check`
- Blood compiler verification (Linux/toolchain installed): `bash scripts/run-blood-examples.sh`

## Repository Conventions

- Canonical URL: `https://github.com/LfJohnVo/bloodproof`
- License: MIT (`Copyright (c) 2026 John Vo (LfJohnVo)`)
- Commit style: Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `ci:`, `chore:`)
- Attribution: never add AI-assistant signatures (co-author trailers, "generated with" lines) to commits, pull requests, releases, or files.
- GitHub Actions: always keep top-level `permissions: {}` and pin every external action to a 40-char commit SHA.
