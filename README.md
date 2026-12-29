# `LfJohnVo/type-o` — Verified Agent Skills for Blood

![Verified Blood Toolchain](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/LfJohnVo/type-o/main/badges/blood-compat.json)
[![Blood Drift Watch](https://github.com/LfJohnVo/type-o/actions/workflows/blood-drift-watch.yml/badge.svg)](https://github.com/LfJohnVo/type-o/actions/workflows/blood-drift-watch.yml)
[![CI](https://github.com/LfJohnVo/type-o/actions/workflows/ci.yml/badge.svg)](https://github.com/LfJohnVo/type-o/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Spec-driven, CI-verified [Agent Skills](https://agentskills.io/) for the **Blood** programming language ([`anomalyco/blood`](https://github.com/anomalyco/blood)). Every skill is anchored to real `std.sig` / `pkg.sig` symbols, bounded by strict token budgets, and backed by deterministic `.blood` test packages verified continuously by GitHub Actions.

## Live Blood Compatibility Matrix

<!-- BLOOD_COMPAT_MATRIX:START -->
| Skill | Status | Verified Blood | `.blood` Examples | `SKILL.md` Budget | `.sig` Anchors |
| :--- | :--- | :--- | :---: | :---: | :---: |
| [`blood-backend-api`](skills/blood-backend-api/SKILL.md) | ✅ Baseline | `v0.0.26` | 2 | 1329 / 1800 tok | 8 |
| [`blood-effects-architecture`](skills/blood-effects-architecture/SKILL.md) | ✅ Baseline | `v0.0.26` | 2 | 1334 / 1800 tok | 9 |
| [`blood-migration`](skills/blood-migration/SKILL.md) | ✅ Baseline | `v0.0.26` | 2 | 1338 / 1800 tok | 7 |
| [`blood-verification`](skills/blood-verification/SKILL.md) | ✅ Baseline | `v0.0.26` | 2 | 1285 / 1800 tok | 4 |

> **Pinned baseline:** `v0.0.26` · **Last matrix sync (UTC):** `2026-12-29T01:56:26Z` · [Drift Watch Workflow](https://github.com/LfJohnVo/type-o/actions/workflows/blood-drift-watch.yml)
<!-- BLOOD_COMPAT_MATRIX:END -->

> **Note:** Local baseline metadata is verified statically with `validate-skills.py`, `sig-diff.py --self-test`, and `tests/test_tooling.py`. Full `blood check` + `blood test` verification executes automatically on `ubuntu-24.04` runners in [ci.yml](.github/workflows/ci.yml) and [blood-drift-watch.yml](.github/workflows/blood-drift-watch.yml).

## Quick Install (1 Command)

### Universal (`npx skills`)

```bash
# Install all 4 skills from https://github.com/LfJohnVo/type-o
npx skills add LfJohnVo/type-o

# Install a single skill
npx skills add LfJohnVo/type-o --skill blood-effects-architecture
```

### Zero-Dependency POSIX Installer (Linux / macOS)

```bash
curl -fsSL https://raw.githubusercontent.com/LfJohnVo/type-o/main/scripts/install.sh | bash -s -- --client all
```

### Zero-Dependency PowerShell Installer (Windows)

```powershell
$tmp = Join-Path ([IO.Path]::GetTempPath()) ("type-o-install-" + [Guid]::NewGuid().ToString("N") + ".ps1"); try { irm https://raw.githubusercontent.com/LfJohnVo/type-o/main/scripts/install.ps1 -OutFile $tmp -ErrorAction Stop; & $tmp -Client all } finally { Remove-Item $tmp -Force -ErrorAction SilentlyContinue }
```

### Supported Agent Clients & Destinations

| Client Flag | Destination Directory |
| :--- | :--- |
| `antigravity` | `.gemini/antigravity/skills/<skill-name>/` |
| `claude` | `.claude/skills/<skill-name>/` |
| `opencode` | `.opencode/skills/<skill-name>/` |
| `cursor` | `.cursor/skills/<skill-name>/` |
| `codex` | `.agents/skills/<skill-name>/` |

## Skill Catalog

`type-o` intentionally **does not duplicate** basic Blood syntax covered by `anomalyco/blood`'s built-in `skills/blood/SKILL.md`. It targets the four high-leverage workflows where coding agents repeatedly stall:

| Skill | Focus | Key Anchors |
| :--- | :--- | :--- |
| [`blood-migration`](skills/blood-migration/SKILL.md) | Deterministic `v0.0.x` upgrades via `std.sig`/`pkg.sig` diffs & `blood rewrite --to` | `std.sys.Fs`, `std.sys.MemFs`, `std.sys.IoError`, `std.Malformed`, `std.Overflow`, `std.num.parse_u64`, `std.num.clamp` |
| [`blood-effects-architecture`](skills/blood-effects-architecture/SKILL.md) | Hexagonal layering with `needs`/`provide`, `MemFs`, `Tasks.Deterministic` & `caps` audits | `std.sys.Fs`, `std.sys.MemFs`, `std.sys.Clock.Test`, `std.sys.Stdio.Capture`, `std.sys.Env.Test`, `std.tasks.Tasks.Deterministic` |
| [`blood-verification`](skills/blood-verification/SKILL.md) | Finite-state model checking (`pkg/verify`), `std.Tape` shrinking, `where` & contracts | `verify`, `std.Tape`, `std.Option`, `std.Vec` |
| [`blood-backend-api`](skills/blood-backend-api/SKILL.md) | Observable services with `pkg/http`, `pkg/sql`, `pkg/pg`, `pkg/otel` & `std.json` | `http`, `sql`, `pg`, `otel`, `std.json`, `std.json.Cursor`, `std.SecureMap`, `std.sys.Clock` |

## How Live Drift Detection Works

`.github/workflows/blood-drift-watch.yml` runs daily (`17 6 * * *` UTC) and on `workflow_dispatch`:

1. Queries the latest release tag of `anomalyco/blood` and compares it against [`BLOOD_VERSION`](BLOOD_VERSION).
2. Exits early in `< 10s` when no new release exists.
3. Downloads baseline and candidate toolchains, runs [`scripts/sig-diff.py`](scripts/sig-diff.py) across `share/skill/{std,pkg}.sig`, validates all `metadata.sig-anchors`, and runs `blood check` + `blood test` across all example packages.
4. **Green path:** Updates `BLOOD_VERSION`, [`compatibility.json`](compatibility.json), [`badges/blood-compat.json`](badges/blood-compat.json), [`skills-manifest.json`](skills-manifest.json), and the matrix above, opening an automated PR (`chore/blood-compat-<tag>`).
5. **Red path:** Keeps `main` pinned to the last 100% green `BLOOD_VERSION` and updates a single idempotent Issue + Draft PR labeled `blood-drift` / `breaking-change` containing the `.sig` diff, impacted skills, compiler logs, and a ready-to-use agent migration prompt.

## OpenSpec Governance

All contracts live under [`openspec/project.md`](openspec/project.md):

- [`openspec/project.md`](openspec/project.md) — identity, non-duplication boundary, token budgets, and Blood version policy.
- [`openspec/specs/skill-authoring-standard/spec.md`](openspec/specs/skill-authoring-standard/spec.md) — normative RFC 2119 specifications for authoring, executable verification, drift tracking, distribution, and DevOps hardening.
- [`openspec/changes/001-bootstrap-blood-skills/proposal.md`](openspec/changes/001-bootstrap-blood-skills/proposal.md) — proposal, design ADRs, and atomic task checklist.

## Local Verification

Run every Python governance, token, drift, manifest, and unit check with one command (`scripts/doctor.py` does not invoke the Blood compiler):

```bash
python3 scripts/doctor.py
```

When the Blood toolchain is installed, run the executable example suite separately:

```bash
bash scripts/run-blood-examples.sh
```

Or run individual checks directly:

```bash
python3 scripts/validate-openspec.py
python3 scripts/validate-skills.py --check-tokens --check-structure
python3 scripts/sig-diff.py --self-test
python3 scripts/update-compat-matrix.py --check
python3 -m unittest discover -s tests -v
```

*(On Windows, invoke `python` instead of `python3`.)*

## Contributing & Security

See [CONTRIBUTING.md](CONTRIBUTING.md) for the Spec-First contribution flow and [SECURITY.md](SECURITY.md) for supply-chain controls and vulnerability reporting.

## License

MIT — Copyright (c) 2026 John Vo (`LfJohnVo`). See [LICENSE](LICENSE).
