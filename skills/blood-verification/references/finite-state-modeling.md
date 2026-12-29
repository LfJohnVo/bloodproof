# Finite-State Modeling (`pkg/verify`)

Blood's `pkg/verify` library runs exhaustive state-space exploration inside `blood test`, exposing subtle ordering, lock, and overflow bugs before code ships.

## Modeling Blueprint

1. **Minimize the state struct:** Include only protocol-relevant fields (counters, flags, bounded queue depth) so state exploration remains fast and deterministic on CI runners.
2. **Enumerate atomic actions:** Represent every step (e.g., `Enqueue`, `Dequeue`, `Close`) as a small enum variant.
3. **Keep transitions pure:** `fn step(state: State, action: Action) -> State` must never touch host I/O or clocks.
4. **Assert safety invariants at every reachable state:** Check bounds (`len <= cap`), monotonicity, and terminal-state rules (e.g., closed queues never grow).

## Controlling State Explosion

- Pick the smallest representative bound that exercises wrap-around, full, empty, and concurrent contention cases (e.g., capacity `3` or `4`).
- Derive `verify.Spec` bounds explicitly so CI finishes within seconds without sacrificing transition coverage.
- Symmetry-reduce redundant identifiers (e.g., 2 producers rather than 100 identical producers).
