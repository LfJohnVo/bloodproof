---
name: blood-verification
description: Verify Blood invariants with pkg/verify model checking, std.Tape property tests, where refinements, and requires/ensures contracts. Use when writing formal specs or guarding invariants.
license: MIT
compatibility: Requires Blood toolchain v0.0.26+ (blood check, blood lint, blood test, blood pkg). CI verifies on Linux x86-64.
allowed-tools: Read Glob Grep Bash
metadata:
  author: LfJohnVo
  repository: https://github.com/LfJohnVo/bloodproof
  version: "0.2.0"
  verified-blood-version: "v0.0.30"
  token-budget: "1800"
  sig-anchors: "verify,verify.Model,verify.Proof,verify.breaks,std.Tape,std.Option,std.Vec"
  examples: "examples/lease-model-checked,examples/bounded-queue-verified,examples/lease-lock-protocol"
---

# Blood Verification (`pkg/verify`, `std.Tape`, `where` & Contracts)

> Assumes baseline Blood syntax from the official skill (`~/.blood/default/share/skill/SKILL.md` or `blood guide language`). Use this skill strictly for finite-state model checking, property-based testing, refinement types, runtime contracts, and anti-shortcut verification guardrails.

## When to Use & Prerequisite

- Proving safety invariants across every reachable state of a finite protocol or bounded data structure.
- Encoding hard domain bounds with `where` refinement types and `requires`/`ensures` contracts on free functions.
- Writing property tests whose failures shrink to a replayable counterexample (`std.Tape`).
- **Prerequisite:** Look up signatures before writing code: `blood map --sig 'verify.*'` from inside a package that depends on `verify`, or `~/.blood/default/share/skill/{std,pkg}.sig`.

## Core Rules

1. **Encode hard domain bounds with `where`.** Define refinement types (`pub type Capacity = u64 where self >= 1 && self <= 64`) and validate untrusted inputs via `Capacity.check(n)`, which returns `Option<Capacity>`.
2. **Add `requires` / `ensures { r => ... }` on pure transition leaves.** Contracts run at runtime, so a test must execute them. Keep predicates pure and total.
3. **Prove finite protocols with `pkg/verify`.** Implement `verify.Model<S, A>` over a small `@derive(Eq, Hash, Copy)` state and require `verify.Proof.Proved`. `.Bounded` (stopped by `max_states` or `max_depth`) and `.Sampled` are evidence, never proofs.
4. **Show that the check can fail.** Plant the bug in a mutant model and require `verify.breaks(...).assert_caught()`.
5. **Separate state transitions from I/O.** Models and properties run purely in memory: no disk, clock, or sockets.
6. **Preserve failing counterexamples as regression cases.** Fix the implementation; never narrow the generator or weaken a `where` clause to hide a bug.

## Canonical Pattern

One helper explores both the real model and the mutant. The model itself is in [examples/lease-model-checked/lease_model_tests.blood](examples/lease-model-checked/lease_model_tests.blood):

```blood
priv fn explore(guarded: bool, max_depth: Option<u64>) -> verify.Proof<LeaseAct> {
    verify.spec<LeaseSpec, Lease, LeaseAct>(LeaseSpec { max_epoch: 3, guarded: guarded })
        .try_explore(.{ name: "lease", max_depth: max_depth })
        .verdict
}

test "two clients never hold the lease at once" {
    assert explore(true, .None) is verify.Proof.Proved { .. }
}

test "the invariant catches a client that skips the guard" {
    let mutant = explore(false, .None)
    let two_holders = verify.FailureKind.Custom("two_holders")
    verify.breaks("unguarded_acquire", mutant, op: .Some("lease"), kind: .Some(two_holders)).assert_caught()
}
```

## Agent Guardrails (Anti-Shortcuts)

- **Never delete or widen `where` refinements** to make an invalid literal or parser test compile.
- **Never replace failing assertions with `assert true`** or remove invariant checks to achieve green CI.
- **Never drop `ensures { r => ... }` contracts** when fixing a trapped call site.
- **Never accept `.Bounded`, lower a limit, or delete the mutant test** to get past a discovered violation.

## Verification Loop

```bash
blood pkg add verify --test   # in your own package
cd examples/lease-model-checked && blood pkg fetch && blood check && blood lint && blood test
```

On another Blood release, run `blood pkg update` first: a lock belongs to one release.

Read the reported trace or `rerun:` command, then fix the transition or guard at its root cause.

## Progressive Disclosure Index

| File | Open When |
| :--- | :--- |
| [references/finite-state-modeling.md](references/finite-state-modeling.md) | Implementing `verify.Model`, reading verdicts, controlling state explosion |
| [references/tape-shrinking-patterns.md](references/tape-shrinking-patterns.md) | Writing `std.Tape` properties and replaying failures |
| [references/anti-shortcut-guardrails.md](references/anti-shortcut-guardrails.md) | Reviewing agent PRs for weakened `where` clauses or tests |
| [examples/lease-model-checked/package.blood](examples/lease-model-checked/package.blood) | Adding `verify` as a test dependency with `caps: []` |
| [examples/bounded-queue-verified/queue_verify_tests.blood](examples/bounded-queue-verified/queue_verify_tests.blood) | Refinement type, contract, and shrinking `std.Tape` property in one file |
| [examples/lease-lock-protocol/lease_lock_tests.blood](examples/lease-lock-protocol/lease_lock_tests.blood) | Dependency-free reachability walk with `@budget(max_heap_allocs: 0)` |
