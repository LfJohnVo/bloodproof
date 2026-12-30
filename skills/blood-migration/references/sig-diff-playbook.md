# Signature Diff Playbook (`std.sig` and `pkg.sig`)

Blood ships version-matched interface summaries, `std.sig` and `pkg.sig`, in `share/skill/`. Use them as the single source of truth during upgrades.

## Step 1: Locate Both Bundles

| Platform | Directory with `std.sig` and `pkg.sig` |
| :--- | :--- |
| Linux, macOS | `~/.blood/toolchains/v<X.Y.Z>/share/skill/` (`~/.blood/default` points at the active version) |
| Windows | `%LOCALAPPDATA%\Programs\Blood\share\blood\skill\` |

`blood toolchain install 0.0.28` downloads a second version beside the first, so both bundles stay on disk:

```bash
blood toolchain list
bash scripts/compare-sigs.sh ~/.blood/toolchains/v0.0.27/share/skill ~/.blood/toolchains/v0.0.28/share/skill > /tmp/sig.diff
grep -E '^[-+].*(std\.num|http\.Status)' /tmp/sig.diff
```

Search the result for the names your project uses instead of reading it whole: every definition is one line, often hundreds of characters long, and a single release changes more than a thousand of them.

Each release also publishes `api-diff.txt`, already sorted by change. Read it first, then use the diff to confirm the exact types.

## Step 2: Interpret Diff Categories

| Change Category | Typical Signal in `.sig` | Required Action |
| :--- | :--- | :--- |
| Added symbol | `+ fn ...` | Safe; no migration required. |
| Renamed symbol | `- old_name` / `+ new_name` with identical parameter types | Run `blood rewrite --to`; for your own symbols, write a `.Rename` rule. |
| Arity / parameter change | Same symbol name, changed argument order or type | Update call sites explicitly and confirm invariants hold. |
| New effect requirement | Function gains `needs { ... }` | Propagate effect upward to boundary or inject a double in tests; check `package.blood` `caps`. |
| Moved to another package | `- old_pkg.Name` / `+ new_pkg.Name`, as when `v0.0.26` split the OTLP exporters out of `otel` | Add the `Dep` and its `Grant` entries, then run `blood pkg lock`. |
| Replaced package | `- old_pkg.Name` / `+ new_pkg.Name`, and `old_pkg` is gone, as when `v0.0.28` swapped `pkg/tls/openssl` for `pkg/tls/awslc` | Swap the `Dep`, and any `Grant` that goes through it, before `blood pkg update`. Then change the names in your code by hand. |
| Removed symbol | `- old_name` with no clear match | Read `UPGRADE.md` and implement a minimal adapter preserving behavior. |

## Step 3: Reconciliation Checklist

1. From inside the package, confirm every modified symbol you use appears in `blood map --sig <symbol>`.
2. Update `package.blood` `caps` only if a new host capability is genuinely required at runtime.
3. Run `blood pkg update` and commit the new `package.lock` together with the version bump.
4. Run `blood check` across all workspace targets before running `blood lint` and `blood test`.
5. Commit the migration separately from feature work using `fix(compat): migrate to Blood v0.0.x`.
