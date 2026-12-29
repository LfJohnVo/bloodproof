# Tasks: `001-bootstrap-blood-skills`

## Block A — OSS Hygiene & Configuration Base

- [x] `T01` Create `BLOOD_VERSION` (`v0.0.26`), `LICENSE` (MIT, John Vo / `LfJohnVo`), `.gitignore`, and `.gitattributes` (LF line endings).
- [x] `T02` Create `.markdownlint-cli2.jsonc`, `.lychee.toml`, `.release-please-manifest.json`, `release-please-config.json`, and `CHANGELOG.md`.
- [x] `T03` Create `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `SECURITY.md`, `.github/CODEOWNERS`, `.github/PULL_REQUEST_TEMPLATE.md`, and `.github/ISSUE_TEMPLATE/*.yml`.

## Block B — Validation, Drift, Matrix & Installer Scripts

- [x] `T04` Implement `scripts/validate-openspec.py` (OpenSpec structure, RFC 2119 checks, zero-placeholder check, workflow `permissions: {}` & SHA-pinning audit).
- [x] `T05` Implement `scripts/validate-skills.py` (YAML frontmatter parser, conservative token estimator, 6-section check, internal link check, `metadata.examples` check, `--sig-dir` verification).
- [x] `T06` Implement `scripts/install-blood-ci.sh` and `scripts/run-blood-examples.sh`.
- [x] `T07` Implement `scripts/sig-diff.py` (with `--self-test` mode validating clean & breaking `.sig` diffs across all 4 skills).
- [x] `T08` Implement `scripts/update-compat-matrix.py` (generates/checks `compatibility.json`, `badges/blood-compat.json`, `skills-manifest.json`, and `README.md` matrix block).
- [x] `T09` Implement `scripts/install.sh` and `scripts/install.ps1` targeting `https://github.com/LfJohnVo/type-o` for all 5 agent clients.

## Block C — Four Executable Blood Skills

- [x] `T10` Implement `skills/blood-migration/` (`SKILL.md`, `references/`, `scripts/compare-sigs.sh`, `examples/api-upgrade-fixture/`).
- [x] `T11` Implement `skills/blood-effects-architecture/` (`SKILL.md`, `references/`, `examples/hexagonal-ledger/`).
- [x] `T12` Implement `skills/blood-verification/` (`SKILL.md`, `references/`, `examples/bounded-queue-verified/`).
- [x] `T13` Implement `skills/blood-backend-api/` (`SKILL.md`, `references/`, `examples/observable-order-api/`).

## Block D — Documentation, Manifests & Hardened Workflows

- [x] `T14` Create `README.md` with badges, live matrix markers, 1-command install instructions, catalog guide, and drift overview; generate `compatibility.json`, `badges/blood-compat.json`, and `skills-manifest.json`.
- [x] `T15` Create `.github/workflows/ci.yml`, `.github/workflows/blood-drift-watch.yml`, and `.github/workflows/release.yml` with `permissions: {}` and 40-char commit SHA pinning.

## Block E — Verification & Git Initialization

- [x] `T16` Initialize Git repository (`main` branch, `origin` -> `https://github.com/LfJohnVo/type-o.git`), run full local validation suite (`update-compat-matrix.py --check`, `validate-skills.py`, `sig-diff.py --self-test`, `install.ps1 -Local` smoke test, `validate-openspec.py`), and mark tasks complete.
