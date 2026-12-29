---
name: blood-verification
description: Verify Blood invariants with pkg/verify model checking, std.Tape property tests, where refinements, and requires/ensures contracts. Use when writing formal specs or guarding invariants.
license: MIT
compatibility: Requires Blood toolchain v0.0.26+ (blood check, blood lint, blood test) on x86-64.
allowed-tools: Read Glob Grep Bash
metadata:
  author: LfJohnVo
  repository: https://github.com/LfJohnVo/type-o
  version: "0.1.0"
  verified-blood-version: "v0.0.26"
  token-budget: "1800"
  sig-anchors: "verify,std.Tape,std.Option,std.Vec"
  examples: "examples/bounded-queue-verified,examples/lease-lock-protocol"
---

# Blood Verification (`pkg/verify`, `std.Tape`, `where` & Contracts)

> Assumes baseline Blood syntax from `~/.blood/share/skill/SKILL.md`. Use this skill strictly for finite-state model checking, property-based testing, refinement types, runtime contracts, and anti-shortcut verification guardrails.

## When to Use & Prerequisite

- Proving safety invariants across every reachable state of a finite protocol or bounded data structure.
- Encoding hard domain bounds with `where` refinement types and `requires`/`ensures` contracts on free functions.
- Writing deterministic sequence sweeps and shrinking property-based tests (with `std.Tape` when fuzzing via `blood test --fuzz`).
- **Prerequisite:** Verify available signatures locally with `blood map --sig 'std.*'` or `blood pkg search verify` and inspect `~/.blood/share/skill/{std,pkg}.sig`.

## Core Rules

1. **Encode hard domain bounds with `where`.** Define refinement types (`pub type Capacity = u64 where self >= 1 && self <= 64`) and validate untrusted inputs via `Capacity.check(n)` returning `Option<Capacity>`.
2. **Add `requires` / `ensures { r => ... }` on pure transition leaves.** Keep contract predicates pure and total `bool` expressions.
3. **Model finite protocols with pure state transitions.** Keep state structs small with `@derive(Copy, Eq)` and exhaustively walk reachable states in `blood test` (or integrate `pkg/verify` when adding external packages).
4. **Separate state transitions from I/O.** Model-checked and property-based tests must execute purely in memory without disk, clock, or socket side effects.
5. **Preserve failing counterexamples as regression cases.** Fix the implementation—never narrow the generator or weaken `where` clauses to hide a bug.

## Canonical Pattern

Combine a `where` refinement type, `requires`/`ensures { r => ... }` contract, and exhaustive reachable-state verification. See [examples/bounded-queue-verified/queue_verify_tests.blood](examples/bounded-queue-verified/queue_verify_tests.blood):

```blood
pub type Capacity = u64 where self >= 1 && self <= 64

priv fn step_len(len: u64, cap: u64, closed: bool, action: QueueAction) -> u64
    requires cap >= 1 && cap <= 64 && len <= cap
    ensures { r => r <= cap }
{ ... }
```

## Agent Guardrails (Anti-Shortcuts)

- **Never delete or widen `where` refinements** to make an invalid literal or parser test compile.
- **Never replace failing assertions with `assert true`** or remove invariant checks to achieve green CI.
- **Never drop `ensures { r => ... }` contracts** when fixing a trapped call site.
- **Never shrink a finite model to 1 trivial state** just to bypass a discovered transition violation.

## Verification Loop

```bash
blood pkg search verify
blood map --sig 'std.Vec*'
cd examples/bounded-queue-verified && blood check && blood lint && blood test
```

Inspect every reported counterexample and fix the transition or invariant guard at its root cause.

## Progressive Disclosure Index

| File | Open When |
| :--- | :--- |
| [references/finite-state-modeling.md](references/finite-state-modeling.md) | Designing bounded state spaces and actions with `pkg/verify` |
| [references/tape-shrinking-patterns.md](references/tape-shrinking-patterns.md) | Writing generators and replay workflows with `std.Tape` |
| [references/anti-shortcut-guardrails.md](references/anti-shortcut-guardrails.md) | Reviewing agent PRs for weakened `where` clauses or tests |
| [examples/bounded-queue-verified/package.blood](examples/bounded-queue-verified/package.blood) | Checking zero-capability verification package manifest |
| [examples/bounded-queue-verified/queue_verify_tests.blood](examples/bounded-queue-verified/queue_verify_tests.blood) | Inspecting the full refinement + contract + model-check example |
| [examples/lease-lock-protocol/lease_lock_tests.blood](examples/lease-lock-protocol/lease_lock_tests.blood) | Exhaustive mutex lease model with `@budget(max_heap_allocs: 0)` |
