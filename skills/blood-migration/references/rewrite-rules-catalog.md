# Rewrite Rules Catalog (`blood rewrite --to`)

Use Blood's semantic rewriter (`blood rewrite --to`, introduced in `v0.0.24`) whenever an upgrade introduces mechanical API renames or module moves.

## Why Typed `.Replace` Rules Beat Text Substitution

- Aware of Blood scopes, types, and imports rather than raw substrings.
- Preserves comments, formatting, and non-matching overloads.
- Produces reproducible diffs suitable for automated CI drift checks.

## Rule Design Workflow

1. **Isolate a single rename** from the `std.sig` / `pkg.sig` diff (one old symbol -> one new symbol).
2. **Declare a `.Replace` rule** matching the exact qualified receiver and parameter arity.
3. **Preview before applying:** run the rewrite on one fixture package first (e.g., `examples/api-upgrade-fixture`) and inspect `git diff`.
4. **Apply workspace-wide** once the preview compiles cleanly with `blood check`.
5. **Delete obsolete compatibility shims** after confirming zero remaining references via `grep` or `blood map --sig`.

## Safety Checks

- Always verify the target signature exists in the candidate `std.sig` or `pkg.sig`.
- Never combine incompatible semantic changes (e.g., changing error defaults or timeout units) into a mechanical rename rule.
- Re-run `blood test` immediately after each batch of rewrite rules.
