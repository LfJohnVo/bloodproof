# Shrinking Property-Based Tests (`std.Tape`)

`std.Tape` drives deterministic random generation with automatic shrinking so failing properties collapse to the smallest reproducible counterexample.

## Pattern Guidelines

1. **Declare both seed and tape:** Use `test "property name" (seed: u64, mut random: std.Tape)`.
2. **Validate refined types via `.check(...)`:** Draw raw primitives from `random.pick(...)` and pass them through `Type.check(...)` instead of bypassing refinement constraints.
3. **Test algebraic invariants rather than duplicating formulas:**
   - Round-trip: `decode(encode(x)) == x`
   - Idempotence: `normalize(normalize(x)) == normalize(x)`
   - Conservation: `sum(after) == sum(before)`
   - Bounds: `0 <= queue.len && queue.len <= queue.cap`
4. **Replay failures faithfully:** Re-run with the exact replay token emitted by `blood test`, fix the bug, and confirm the full random sweep passes.

## Common Mistakes

- Mirroring the implementation logic verbatim inside the test assertion (tautological test).
- Discarding almost all generated inputs with overly strict early returns (starved property).
- Hardcoding a single seed to avoid flaky failures instead of fixing the underlying bug.
