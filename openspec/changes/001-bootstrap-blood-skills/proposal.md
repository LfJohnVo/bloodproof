# Proposal: `001-bootstrap-blood-skills`

## Motivation

`anomalyco/blood` (`v0.0.26+`) ships pre-alpha releases almost daily with breaking changes across `std.sig` and `pkg.sig`. Although Blood ships a baseline `skills/blood/SKILL.md`, coding agents (Antigravity, Claude Code, OpenCode, Cursor, Codex) repeatedly fail at:

1. Migrating existing projects cleanly between `v0.0.x` releases.
2. Designing deterministic, capability-audited architectures using `needs` / `provide`, `std.sys.MemFs`, and `Tasks.Deterministic`.
3. Writing sound finite-state models (`pkg/verify`), shrinking property tests (`std.Tape`), and refinement invariants (`where`) without relaxing assertions.
4. Composing observable backend services with `pkg/http`, `pkg/sql`, `pkg/pg`, `pkg/otel`, and `@derive`.

## Scope

Bootstrap the complete `LfJohnVo/type-o` repository (`https://github.com/LfJohnVo/type-o`, MIT license) including:

- Complete OpenSpec governance (`openspec/project.md`, 5 base `spec.md` documents, and this change package).
- Open-source hygiene (`LICENSE`, `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `SECURITY.md`, `CODEOWNERS`, Issue/PR templates, linter configs).
- Pure Python stdlib + Bash/PowerShell tooling for OpenSpec validation, skill schema/token/anchor validation, `.sig` drift diffing, compatibility matrix generation, Blood CI installation, and multi-agent installation.
- Hardened GitHub Actions workflows (`ci.yml`, `blood-drift-watch.yml`, `release.yml`) with `permissions: {}` and 40-char SHA pinning.
- All **4** executable Blood skills (`blood-migration`, `blood-effects-architecture`, `blood-verification`, `blood-backend-api`) with `references/`, `examples/`, and `scripts/` where needed.
- Root `README.md`, `compatibility.json`, `badges/blood-compat.json`, and `skills-manifest.json`.

## Non-Goals

- Duplicating Blood's official basic syntax reference (`skills/blood/SKILL.md`).
- Running GPU/UI applications or external managed PostgreSQL instances inside GitHub Actions CI.
- Pushing changes or creating GitHub Releases remotely without explicit user action.

## Success Metrics

- `python scripts/validate-openspec.py` exits `0` with zero unresolved placeholders or unpinned actions.
- `python scripts/validate-skills.py --check-tokens --check-structure` exits `0` with all 4 `SKILL.md` files under the 1,500-token target.
- `python scripts/sig-diff.py --self-test` exits `0` confirming clean anchor checks and breaking-change drift mapping.
- `python scripts/update-compat-matrix.py --check` exits `0` confirming sync across `README.md`, `compatibility.json`, `badges/blood-compat.json`, and `skills-manifest.json`.
- Target CI runtime `< 90s` on `ubuntu-24.04` with warm Blood cache.
