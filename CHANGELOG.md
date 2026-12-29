# Changelog

All notable changes to `LfJohnVo/type-o` are documented in this file.
Releases follow [Conventional Commits](https://www.conventionalcommits.org/) and are managed automatically by Release Please.

## 1.0.0 (2026-12-29)


### Skills & Features

* bootstrap OpenSpec-governed Blood v0.0.26 agent skills catalog ([3c53f21](https://github.com/LfJohnVo/type-o/commit/3c53f2121412b2167c102244fdb50e1dc099cc85))

## [0.1.0] - 2026-12-28

### Skills & Features

- Bootstrap OpenSpec governance under `openspec/` (`project.md`, 5 base specs, and `changes/001-bootstrap-blood-skills/`).
- Add four executable Blood skills verified against baseline `v0.0.26`: `blood-migration`, `blood-effects-architecture`, `blood-verification`, and `blood-backend-api`.
- Add pure stdlib validation, `.sig` drift diffing, live compatibility matrix generation, and multi-agent installers (`scripts/install.sh`, `scripts/install.ps1`).
- Add hardened GitHub Actions workflows: `ci.yml`, `blood-drift-watch.yml`, and `release.yml`.
