---
name: blood-effects-architecture
description: Design capability-audited Blood modules using typed effects (needs/provide), MemFs, and Tasks.Deterministic. Use when isolating side effects, auditing package caps, or writing deterministic unit tests.
license: MIT
compatibility: Requires Blood toolchain v0.0.26+ (blood check, blood lint, blood test) on x86-64.
allowed-tools: Read Glob Grep Bash
metadata:
  author: LfJohnVo
  repository: https://github.com/LfJohnVo/type-o
  version: "0.1.0"
  verified-blood-version: "v0.0.26"
  token-budget: "1800"
  sig-anchors: "std.sys.Fs,std.sys.MemFs,std.sys.Clock,std.sys.Clock.Test,std.sys.Stdio,std.sys.Stdio.Capture,std.sys.Env.Test,std.tasks.Tasks,std.tasks.Tasks.Deterministic"
  examples: "examples/hexagonal-ledger,examples/middleware-layer-stack"
---

# Blood Effects Architecture

> Assumes baseline Blood syntax from `~/.blood/share/skill/SKILL.md`. Use this skill strictly to isolate side effects, enforce hexagonal layering, audit `package.blood` capabilities, and build deterministic test harnesses.

## When to Use & Prerequisite

- Splitting business logic (pure domain) from I/O adapters (`Fs`, `Net`, `Clock`, `Stdio`).
- Replacing flaky sleep/disk/wall-clock unit tests with `provide { std.sys.MemFs, std.sys.Clock.Test, std.sys.Stdio.Capture }` and `std.tasks.Tasks.Deterministic`.
- Auditing `package.blood` `caps` before shipping a new package or library dependency.
- **Prerequisite:** Verify exact provider names in your installed toolchain with `blood map --sig 'std.sys.*'` or `~/.blood/share/skill/std.sig`.

## Core Rules

1. **Keep the domain core effect-free.** Core pricing, validation, and state-transition functions must declare **no** `needs { ... }` clause.
2. **Push `needs` to thin boundary ports.** Only adapter functions or custom `layer`s that actually touch files, clocks, sockets, or stdio may declare `needs { std.sys.Fs }`, `needs { std.sys.Clock }`, or `needs { std.sys.Stdio }`.
3. **Prefer bare single-service `provide` entries.** Write `provide { std.sys.MemFs, std.sys.Clock.Test, std.sys.Stdio.Capture }`; reserve `S = L` only for disambiguation.
4. **Provide deterministic test doubles at the test boundary.** Use `std.sys.MemFs` for filesystem isolation, `Clock.Test` for fixed timestamps, and `std.tasks.Tasks.Deterministic` for reproducible `all`/`race` scheduling.
5. **Audit every dependency's FFI and callback flags.** Reject `allow_ffi: true` or broad `caps` on dependencies unless strictly justified at the composition root.

## Canonical Pattern

Pure balance calculation stays effect-free while persistence and audit output run behind `needs` / `layer` ports tested via `MemFs`, `Clock.Test`, and `Stdio.Capture`. See [examples/hexagonal-ledger/ledger_tests.blood](examples/hexagonal-ledger/ledger_tests.blood):

```blood
priv fn apply_delta(balance: i64, delta: i64) -> i64 { balance + delta }

priv fn save_balance(path: str, balance: i64) needs { std.sys.Fs, std.sys.Clock, AuditSink } fails { std.sys.IoError } {
    let ts = std.sys.Clock.now()
    std.sys.write_text(path, "$balance")?
    AuditSink.record("ts=$ts balance=$balance")?
}
```

## Agent Guardrails (Anti-Shortcuts)

- **Do not add `needs { std.sys.Fs }` to pure domain helpers** just to log debug strings; emit logs through a boundary `service` or `std.Log`.
- **Do not write temp files to real disk in unit tests** when `std.sys.MemFs` isolates the filesystem in memory.
- **Do not call real wall-clock sleep** inside unit tests; control time deterministically via `std.sys.Clock.Test` and `std.tasks.Tasks.Deterministic`.
- **Do not expand `package.blood` `caps`** to bypass a missing `provide` block in a test.

## Verification Loop

```bash
blood map --sig 'std.sys.*'
cd examples/hexagonal-ledger && blood check && blood lint && blood test
```

Inspect `package.blood` after every dependency change to confirm no unexpected host capability was granted.

## Progressive Disclosure Index

| File | Open When |
| :--- | :--- |
| [references/capability-auditing.md](references/capability-auditing.md) | Auditing `.Fs`, `.Net`, `.Clock`, `.Stdio`, and `allow_ffi` grants |
| [references/deterministic-test-harnesses.md](references/deterministic-test-harnesses.md) | Combining `MemFs`, `Clock.Test`, and `Tasks.Deterministic` |
| [examples/hexagonal-ledger/package.blood](examples/hexagonal-ledger/package.blood) | Checking minimal capability declarations for a layered package |
| [examples/hexagonal-ledger/ledger_tests.blood](examples/hexagonal-ledger/ledger_tests.blood) | Inspecting pure core + isolated `MemFs` / `AuditSink` adapter tests |
| [examples/middleware-layer-stack/middleware_tests.blood](examples/middleware-layer-stack/middleware_tests.blood) | Composing forwarding middleware stacks in a flat `provide` |
