# Design: `001-bootstrap-blood-skills`

## Architectural Decision Records (ADRs)

### ADR-01: Pure Python 3.12+ Stdlib + Bash + PowerShell Tooling

- **Decision:** Implement all validators, `.sig` diffing, and compatibility matrix generators in Python standard library only (`encoding="utf-8"`, `newline="\n"`), paired with POSIX Bash (`scripts/*.sh`) and Windows PowerShell (`scripts/install.ps1`).
- **Rationale:** Zero `pip install` or `npm install` overhead on `ubuntu-24.04` runners, minimal supply-chain attack surface, and reliable cross-platform execution on both Windows (`python`) and Linux (`python3`).

### ADR-02: Single Source of Truth for Live Compatibility Matrix

- **Decision:** `scripts/update-compat-matrix.py` derives `compatibility.json`, `badges/blood-compat.json` (Shields.io endpoint JSON), `skills-manifest.json`, and the bounded section `<!-- BLOOD_COMPAT_MATRIX:START -->` .. `<!-- BLOOD_COMPAT_MATRIX:END -->` in `README.md` from `BLOOD_VERSION`, skill frontmatters, and optional `verification-results.json`.
- **Rationale:** Prevents drift between README claims, badge endpoints, and actual CI outcomes.

### ADR-03: Rolling Latest Verified + Idempotent Drift Reporting

- **Decision:** Keep `main` pinned to the last 100% verified `BLOOD_VERSION` (`v0.0.26`). On green upstream releases, `blood-drift-watch.yml` opens or updates a PR (`chore/blood-compat-<tag>`). On breaking drift, it keeps `main` green and updates a single open `blood-drift` Issue + Draft PR with `.sig` diffs and compiler logs.
- **Rationale:** Guarantees users installing from `main` always receive a tested toolchain baseline while avoiding daily issue spam.

### ADR-04: Dynamic Blood Asset Resolution & CPU Fallback

- **Decision:** `scripts/install-blood-ci.sh` resolves Linux x86-64 release tarballs via the GitHub Releases API `assets[]` array rather than a hardcoded filename, extracts `share/skill/{std,pkg}.sig`, checks `/proc/cpuinfo` for `avx2`/`bmi2`, and sets `BLOOD_CPU=generic` when missing.
- **Rationale:** Protects CI against pre-alpha archive renaming and virtualized runner CPU variance.

## Validation & Drift Pipeline

```mermaid
flowchart LR
    OpenSpec["openspec/"] --> VO["validate-openspec.py"]
    Skills["skills/*/SKILL.md"] --> VS["validate-skills.py"]
    Sigs["std.sig / pkg.sig"] --> VS
    Sigs --> SD["sig-diff.py"]
    Examples["skills/*/examples/*"] --> RE["run-blood-examples.sh"]
    RE --> UCM["update-compat-matrix.py"]
    VS --> UCM
    UCM --> Outputs["compatibility.json + badges/ + skills-manifest.json + README.md"]
```

## File Ownership Map

- `openspec/`: Normative contracts and change records.
- `scripts/`: Executable governance, CI, drift, matrix, and install scripts.
- `skills/<name>/`: Portable Agent Skill bundles (`SKILL.md`, `references/`, `scripts/`, `examples/`).
- `.github/workflows/`: Automated gates (`ci.yml`, `blood-drift-watch.yml`, `release.yml`).
- Root artifacts: `BLOOD_VERSION`, `compatibility.json`, `badges/blood-compat.json`, `skills-manifest.json`, `README.md`.
