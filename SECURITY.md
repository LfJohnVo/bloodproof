# Security Policy

## Supported Versions

Only the latest state of `main` and the most recent tagged release on [LfJohnVo/bloodproof releases](https://github.com/LfJohnVo/bloodproof/releases) receive security updates.

## Reporting a Vulnerability

If you discover a security vulnerability in any installer script (`scripts/install.sh`, `scripts/install.ps1`), GitHub Actions workflow, validator script, or skill instruction (such as unsafe tool permissions, supply-chain drift, or shell injection):

1. **Do not** open a public issue with exploit details.
2. Report it privately via [GitHub Security Advisories](https://github.com/LfJohnVo/bloodproof/security/advisories/new).
3. Include affected file paths, commit SHA or release tag, reproduction steps, and potential impact.

## Supply-Chain Controls

- Every GitHub Action in `.github/workflows/*.yml` is pinned to an immutable 40-character commit SHA.
- All workflows declare top-level `permissions: {}` and grant only job-scoped permissions.
- `scripts/install-blood-ci.sh` refuses a Blood release that has no checksum file or doesn't match it.
- The job that downloads and runs a new Blood release has a read-only token. A separate job opens the pull request or issue.
- Release archives include `SHA256SUMS.txt` and GitHub build provenance attestations (`actions/attest-build-provenance`).
- `scripts/validate-openspec.py` automatically rejects unpinned actions and over-privileged workflows in CI.
