# Shrinking Property-Based Tests (`std.Tape`)

`std.Tape` records every random choice a test makes. When an assertion fails, `blood test` shrinks that recording to a smaller counterexample and prints the command that replays it. A complete property is in [queue_verify_tests.blood](../examples/bounded-queue-verified/queue_verify_tests.blood).

## Pattern Guidelines

1. **Declare both seed and tape:** `test "property name" (seed: u64, mut t: std.Tape) { ... }`. The runner supplies both and tries seeds 0-7.
2. **Draw every random choice from the tape:** `t.pick(n)` for `0` up to but not including `n`, `t.uint_span(lo, hi)` and `t.int_span(lo, hi)` with both ends included, `t.bool()`, or `t.draw<T>()`. Shrinking moves toward choice `0`, so map `0` to the simplest alternative.
3. **Validate refined types via `Type.check(...)`:** Draw a raw primitive and pass it through `check` instead of bypassing the refinement.
4. **Test algebraic invariants rather than duplicating formulas:**
   - Round-trip: `decode(encode(x)) == x`
   - Idempotence: `normalize(normalize(x)) == normalize(x)`
   - Conservation: `sum(after) == sum(before)`
   - Bounds: `queue.len <= queue.cap`
5. **Search wider before a release:** `blood test --seeds 0:200` sweeps more seeds, and `blood test --fuzz 30s` searches for that long.

## Replaying a Failure

A failing property prints `original:`, `reduced:`, and a `rerun:` line such as `blood test --replay 'bt1_...' --engine vm`. Run that line, fix the bug, then run the whole suite without `--replay`.

`blood test --replay` accepts only tests that take `(seed: u64)` or `(seed: u64, mut t: std.Tape)`. Tokens printed by `verify.property` or `verify.compare` go back into their `replay:` or `regress:` option instead.

## Common Mistakes

- Mirroring the implementation logic verbatim inside the test assertion (tautological test).
- Discarding almost all generated inputs with overly strict early returns (starved property).
- Hardcoding a single seed to avoid flaky failures instead of fixing the underlying bug.
- Drawing values so large that a run never reaches the interesting state, such as a full queue.
