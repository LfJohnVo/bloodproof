# DevOps and CI/CD Specification

## Purpose

Enforce supply-chain hardening, minimal permissions, deterministic Blood toolchain caching, and automated semantic releases across all GitHub Actions workflows in `LfJohnVo/bloodproof`.

## Requirements

### Requirement: Least-Privilege Workflow Permissions

Every workflow file under `.github/workflows/*.yml` MUST declare `permissions: {}` at top level and grant only job-scoped permissions strictly required by that job.

- A job that runs a downloaded Blood toolchain MUST NOT hold a write permission. Another job SHALL publish its results after reading them as plain files.

#### Scenario: Over-privileged workflow is blocked

- **WHEN** `scripts/validate-openspec.py` audits `.github/workflows/*.yml` and finds a missing top-level `permissions: {}` declaration or `write-all`
- **THEN** validation MUST exit non-zero and identify the offending workflow file.

#### Scenario: Toolchain job with a write token is blocked

- **WHEN** a job calls `scripts/install-blood-ci.sh` and declares any `write` permission
- **THEN** `scripts/validate-openspec.py` MUST exit non-zero and name the job.

### Requirement: Immutable Action Pinning and Safe Shell Inputs

Every external `uses:` reference in `.github/workflows/*.yml` MUST be pinned to a full 40-character hexadecimal Git commit SHA with a human-readable version comment.

- Dynamic values (branch names, tags, issue titles, user inputs) MUST be passed through `env:` variables rather than interpolated directly into shell `run:` commands.

#### Scenario: Mutable tag reference fails governance audit

- **WHEN** a workflow contains `uses: actions/checkout@v4` without a 40-character commit SHA
- **THEN** `scripts/validate-openspec.py` MUST fail and report the unpinned action line.

### Requirement: Two-Tier Blood Toolchain Caching

CI and drift workflows MUST run the Blood toolchain on `ubuntu-24.04` x86-64 and cache:

1. Toolchain and signature bundle at `~/.blood` keyed by `BLOOD_VERSION`.
2. Incremental build artifacts at `~/.cache/blood` keyed by `BLOOD_VERSION` and `skills/**/examples/**`.

- `scripts/install-blood-ci.sh` MUST verify `avx2`/`bmi2` support in `/proc/cpuinfo` and export `BLOOD_CPU=generic` if absent.
- `scripts/install-blood-ci.sh` MUST exit non-zero before running the toolchain when the release publishes no `SHA256SUMS.txt` or the archive does not match it.
- `scripts/install-blood-ci.sh` MUST exit non-zero when the archive lacks `share/skill/std.sig` or `share/skill/pkg.sig`.
- A push to `main` MUST NOT cancel the CI run of an earlier commit.

#### Scenario: Runner resolves Blood binary dynamically

- **WHEN** a new `anomalyco/blood` release changes the tarball filename suffix
- **THEN** `scripts/install-blood-ci.sh` MUST match the Linux x86-64 archive from the GitHub Releases API `assets[]` array instead of assuming a hardcoded filename.

#### Scenario: Unverified toolchain never runs

- **WHEN** a Blood release has no `SHA256SUMS.txt`, or its archive has a different SHA-256
- **THEN** `scripts/install-blood-ci.sh` MUST stop before executing the downloaded `blood` binary.

### Requirement: Automated Semantic Releases with Provenance

`.github/workflows/release.yml` MUST automate versioning and `CHANGELOG.md` via Conventional Commits and Release Please, attach packaged skill archives (`tar.gz`, `zip`, `SHA256SUMS.txt`), and generate SLSA build provenance attestations with `actions/attest-build-provenance`.

#### Scenario: Release tag produces attested bundles

- **WHEN** a Release Please PR merges and creates a new tag on `https://github.com/LfJohnVo/bloodproof`
- **THEN** `release.yml` MUST build the archives, compute `SHA256SUMS.txt`, generate attestations, and upload assets to the GitHub Release.

#### Scenario: Version numbers follow the skills

- **WHEN** `main` gets `feat:` or `fix:` commits
- **THEN** Release Please MUST propose the next patch version, unless a commit that adds a skill asks for a minor one with a `Release-As:` footer.

#### Scenario: Documentation and CI don't make a release

- **WHEN** every commit since the last tag is `docs:`, `ci:`, `refactor:`, or `chore:`
- **THEN** Release Please MUST NOT propose a release.
