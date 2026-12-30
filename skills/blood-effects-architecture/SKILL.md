---
name: blood-effects-architecture
description: Design capability-audited Blood modules using typed effects (needs/provide), MemFs, and Tasks.Deterministic. Use when isolating side effects, auditing package caps, or writing deterministic unit tests.
license: MIT
compatibility: Requires Blood toolchain v0.0.26+ (blood check, blood lint, blood test). CI verifies on Linux x86-64.
allowed-tools: Read Glob Grep Bash
metadata:
  author: LfJohnVo
  repository: https://github.com/LfJohnVo/bloodproof
  version: "0.2.0"
  verified-blood-version: "v0.0.27"
  token-budget: "1800"
  sig-anchors: "std.Log,std.sys.Clock,std.sys.Clock.Test,std.sys.Env,std.sys.Env.Test,std.sys.Fs,std.sys.Host,std.sys.IoError,std.sys.MemFs,std.sys.Net,std.sys.Random.Fixed,std.sys.Stdio,std.sys.Stdio.Capture,std.sys.write_text,std.tasks.Tasks,std.tasks.Tasks.Deterministic,std.time.nanos"
  examples: "examples/hexagonal-ledger,examples/middleware-layer-stack"
---

# Blood Effects Architecture

> Assumes baseline Blood syntax from the official skill (`~/.blood/default/share/skill/SKILL.md` or `blood guide language`). Use this skill strictly to isolate side effects, enforce hexagonal layering, audit `package.blood` capabilities, and build deterministic test harnesses.

## When to Use & Prerequisite

- Splitting business logic (pure domain) from I/O adapters (`Fs`, `Net`, `Clock`, `Stdio`).
- Replacing flaky sleep/disk/wall-clock unit tests with `provide { std.sys.MemFs, std.sys.Clock.Test, std.sys.Stdio.Capture }` and `std.tasks.Tasks.Deterministic`.
- Auditing `package.blood` `caps` before shipping a new package or library dependency.
- **Prerequisite:** Verify exact provider names with `blood map --sig 'std.sys.*'` from inside a package, or in `~/.blood/default/share/skill/std.sig`.

## Core Rules

1. **Keep the domain core effect-free.** Core pricing, validation, and state-transition functions must declare **no** `needs { ... }` clause.
2. **Push `needs` to thin boundary ports.** Only adapter functions or custom `layer`s that actually touch files, clocks, sockets, or stdio may declare `needs { std.sys.Fs }`, `needs { std.sys.Clock }`, or `needs { std.sys.Stdio }`.
3. **Prefer bare single-service `provide` entries.** Write `provide { std.sys.MemFs, std.sys.Clock.Test, std.sys.Stdio.Capture }`; reserve `S = L` only for disambiguation.
4. **Provide deterministic test doubles at the test boundary.** Use `std.sys.MemFs` for filesystem isolation, `Clock.Test` for fixed timestamps, and `std.tasks.Tasks.Deterministic` for reproducible `all`/`race` scheduling.
5. **Declare `caps` in every `package.blood`.** Omitted `caps` allow everything in your own workspace and nothing once another project fetches the package. Start at `caps: []` and add only what `blood check` asks for.
6. **Audit every dependency's FFI and callback flags.** Reject `allow_ffi: true` or broad `caps` on dependencies unless strictly justified at the composition root.

## Canonical Pattern

Pure balance calculation stays effect-free while persistence and audit output run behind `needs` / `layer` ports tested via `MemFs`, `Clock.Test`, and `Stdio.Capture`. See [examples/hexagonal-ledger/ledger_tests.blood](examples/hexagonal-ledger/ledger_tests.blood):

```blood
priv fn apply_delta(balance: i64, delta: i64) -> i64 {
    balance + delta
}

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
- **Do not expand `package.blood` `caps`** to bypass a missing `provide` block in a test. In-memory doubles need no capability; only a layer of yours that `needs` a host service does.

## Verification Loop

```bash
cd examples/hexagonal-ledger
blood map --sig 'std.sys.*'
blood check && blood lint && blood test
```

Inspect `package.blood` after every dependency change to confirm no unexpected host capability was granted.

## Progressive Disclosure Index

| File | Open When |
| :--- | :--- |
| [references/capability-auditing.md](references/capability-auditing.md) | Choosing `caps`, `test_caps`, `Dep` flags, and `Grant` entries |
| [references/deterministic-test-harnesses.md](references/deterministic-test-harnesses.md) | Picking an in-memory double, including ones that fail on purpose |
| [examples/hexagonal-ledger/package.blood](examples/hexagonal-ledger/package.blood) | Seeing why a layered package declares only `.Stdio` |
| [examples/hexagonal-ledger/ledger_tests.blood](examples/hexagonal-ledger/ledger_tests.blood) | Inspecting pure core + isolated `MemFs` / `AuditSink` adapter tests |
| [examples/middleware-layer-stack/middleware_tests.blood](examples/middleware-layer-stack/middleware_tests.blood) | Composing forwarding middleware stacks in a flat `provide` |
