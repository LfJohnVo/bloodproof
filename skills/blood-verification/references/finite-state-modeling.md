# Finite-State Modeling (`pkg/verify`)

`pkg/verify` explores every reachable state of a model inside `blood test`, so ordering, locking, and overflow bugs surface before the code ships. The complete program behind this page is [lease_model_tests.blood](../examples/lease-model-checked/lease_model_tests.blood).

## Add the Package

Run `blood pkg add verify --test` and commit the `package.lock` it writes. The package declares `caps: []`, so it gets no host access, and projects that depend on yours never fetch your `test_deps`.

## Modeling Blueprint

1. **Minimize the state struct.** Keep only protocol fields (holders, counters, flags) and derive `Eq`, `Hash`, and `Copy`: the explorer stores and compares every state it visits.
2. **Enumerate atomic actions** as a small enum with one variant per step that can interleave with another.
3. **Implement `verify.Model<S, A>`:**
   - `init(m, mut out: Vec<S>)` pushes the start states.
   - `actions(m, s, mut out: Vec<A>)` pushes the actions that are legal in `s`.
   - `step(m, s, a) -> Option<S>` returns the next state, or `.None` when `a` is illegal in `s`. No I/O and no clock.
   - `check(m, s, mut broken: Vec<verify.FailureId>)` pushes one id per broken invariant: bounds, mutual exclusion, terminal-state rules.
4. **Bind and explore.** `verify.spec<M, S, A>(model).explore(.{ name: "lease" })` fails the test unless the verdict is `Proved`. `try_explore` returns the verdict and asserts nothing, so the test must check `.verdict` itself.

## Reading the Verdict

| `verify.Proof<A>` | Meaning | A proof? |
| :--- | :--- | :---: |
| `.Proved` | Every reachable state was visited and passed | Yes |
| `.Bounded` | Stopped at `max_states` or `max_depth`; unvisited states remain | No |
| `.Sampled` | Random trials passed | No |
| `.Violated` | An invariant broke; the witness lists the steps that reach it | Fix it |
| `.Unknown` | Inconclusive, for example a budget ran out | No |

## Prove That the Invariant Can Fail

A `check` that never pushes an id passes every model. Add a flag that plants the bug, explore that mutant, and require `verify.breaks(name, mutant_verdict, op: ..., kind: ...).assert_caught()`. It fails unless the mutant is `Violated` with exactly that failure id. Use `verify.assert_all_break([...])` for several mutants.

## Controlling State Explosion

- Pick the smallest bound that still reaches full, empty, wrap-around, and contention: two clients, or a capacity of `3`.
- Set `max_states` or `max_depth` in the explore options to cap a runaway model, and treat the result as `.Bounded`.
- When identities are interchangeable, implement `verify.Symmetric<S>` (`canonical`) and explore `spec.fold()`.
- Pass `deadlock: true` to report a state that has no legal action.
