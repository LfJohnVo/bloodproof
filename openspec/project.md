# `LfJohnVo/type-o` — Project Context

## Identity

- **Owner / Maintainer:** John Vo (`LfJohnVo`)
- **Repository:** `type-o`
- **Canonical URL:** `https://github.com/LfJohnVo/type-o`
- **License:** MIT
- **Upstream Target:** `anomalyco/blood` (pre-alpha `v0.0.x`, rolling latest verified)

## Mission

`type-o` is a spec-driven, CI-verified catalog of Agent Skills for the **Blood** systems programming language (`anomalyco/blood`). Unlike static Markdown prompt collections that go stale within days of pre-alpha compiler changes, every skill in `type-o` is anchored to real `share/skill/std.sig` and `share/skill/pkg.sig` symbols and backed by executable `.blood` packages verified continuously against a pinned Blood release in `BLOOD_VERSION`.

## Non-Duplication Boundary

`type-o` **MUST NOT** duplicate basic Blood syntax, primitive types, error operators (`?`, `??`), ownership fundamentals, or introductory CLI usage covered by the official `skills/blood/SKILL.md` shipped with `anomalyco/blood`.

Every skill in `type-o` focuses strictly on high-leverage failure modes where coding agents repeatedly stall:

1. `blood-migration`: Deterministic upgrades between `v0.0.x` releases using `std.sig`/`pkg.sig` diffs and `blood rewrite --to`.
2. `blood-effects-architecture`: Hexagonal/clean architecture isolating typed effects (`needs` / `provide`), `std.sys.MemFs`, `Tasks.Deterministic`, and capability auditing (`.Fs`, `.Net`, `.Clock`, `.Stdio`).
3. `blood-verification`: Finite-state model checking (`pkg/verify`), shrinking property-based tests (`std.Tape`), refinement types (`where`), and anti-shortcut guardrails.
4. `blood-backend-api`: Observable HTTP/DB services with `pkg/http`, `pkg/sql`, `pkg/pg`, `pkg/otel`, and `@derive`.

## Tech Stack

- **Target Language:** Blood `v0.0.26` (`x86-64-v3` with automatic `BLOOD_CPU=generic` fallback, `glibc >= 2.27`, `Clang >= 16`)
- **Tooling Runtime:** Python 3.12+ (100% standard library, zero `pip` dependencies), POSIX Bash, and PowerShell 5.1+
- **CI/CD Platform:** GitHub Actions on `ubuntu-24.04` x86-64 with 40-char commit SHA pinning and minimal permissions
- **Release Automation:** Conventional Commits + Release Please + SLSA build provenance attestations
- **Spec-Driven Governance:** OpenSpec under `openspec/`

## Supported Agent Clients & Install Destinations

| Client | Target Path |
| :--- | :--- |
| Universal / Codex / `npx skills` | `.agents/skills/<skill-name>/` |
| Antigravity | `.gemini/antigravity/skills/<skill-name>/` (or `.agents/skills/<skill-name>/`) |
| Claude Code | `.claude/skills/<skill-name>/` |
| OpenCode | `.opencode/skills/<skill-name>/` |
| Cursor | `.cursor/skills/<skill-name>/` |

## Blood Version Support Policy

- Policy: **Rolling Latest Verified** pinned in root `BLOOD_VERSION` (baseline: `v0.0.26`).
- `main` only advances `BLOOD_VERSION` when **all** skills pass signature anchor checks, `blood check`, and `blood test`.
- On breaking upstream releases, `main` remains pinned to the last green version while `blood-drift-watch.yml` opens or updates a single idempotent `blood-drift` Issue and Draft PR.
- Historical compatibility is preserved via Git release tags on `https://github.com/LfJohnVo/type-o/releases`.

## Context & Token Budget Policy

- Frontmatter discovery (`name` + `description`): `<= 80` tokens (`<= 320` characters).
- Core `SKILL.md`: target `1,100–1,500` tokens; CI warning above `1,500` tokens; hard CI failure above `1,800` tokens or `220` lines.
- Deep-dive files (`references/*.md`): hard CI failure above `2,500` tokens per file.

## Contribution Rules

1. Every new capability, skill, or workflow change begins with an OpenSpec spec/change update under `openspec/`.
2. Every symbol referenced by a skill must be listed in `metadata.sig-anchors` and exist in `std.sig` or `pkg.sig`.
3. Every skill must link to executable `.blood` packages passing `blood check` and `blood test` in headless CI without GPU, UI, or external daemons.
4. All URLs and metadata must resolve directly to `https://github.com/LfJohnVo/type-o`.
5. All commits follow Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `chore:`, `ci:`).
