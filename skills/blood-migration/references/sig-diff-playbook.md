# Signature Diff Playbook (`std.sig` and `pkg.sig`)

Blood ships version-matched interface summaries under `share/skill/std.sig` and `share/skill/pkg.sig`. Use them as the single source of truth during upgrades.

## Step 1: Locate Both Bundles

- **Previous toolchain:** e.g. `$HOME/.blood-prev/share/skill/`
- **Candidate toolchain:** e.g. `$HOME/.blood/share/skill/`
- **Fallback if `share/skill/` is absent:** generate matching `std.sig` and `pkg.sig` files in separate directories using each toolchain binary:

```bash
mkdir -p prev-sigs next-sigs
~/.blood-prev/blood map --sig 'std.*' > prev-sigs/std.sig
~/.blood-prev/blood pkg search '' > prev-sigs/pkg.sig
~/.blood/blood map --sig 'std.*' > next-sigs/std.sig
~/.blood/blood pkg search '' > next-sigs/pkg.sig

bash scripts/compare-sigs.sh prev-sigs next-sigs
python3 scripts/sig-diff.py --prev prev-sigs --next next-sigs --prev-version v0.0.25 --next-version v0.0.26
```

If an older fallback writes a single combined file via `blood map --sig`, compare the two combined files directly with `diff -u prev.sig next.sig` (note that `scripts/sig-diff.py` requires distinct baseline and candidate inputs and will never substitute the candidate binary for a missing baseline).

## Step 2: Interpret Diff Categories

| Change Category | Typical Signal in `.sig` | Required Action |
| :--- | :--- | :--- |
| Added symbol | `+ pub fn ...` | Safe; no migration required. |
| Renamed symbol | `- old_name` / `+ new_name` with identical parameter types | Author a typed `.Replace` rule and run `blood rewrite --to`. |
| Arity / parameter change | Same symbol name, changed argument order or type | Update call sites explicitly and confirm invariants hold. |
| New effect requirement | Function gains `needs { ... }` | Propagate effect upward to boundary or inject mock in tests; check `package.blood` `caps`. |
| Removed symbol | `- old_name` with no clear match | Inspect upstream changelog and implement minimal adapter preserving behavior. |

## Step 3: Reconciliation Checklist

1. Confirm every modified symbol used by your package appears in `blood map --sig <symbol>`.
2. Update `package.blood` `caps` only if a new host capability is genuinely required at runtime.
3. Run `blood check` across all workspace targets before running `blood lint` and `blood test`.
4. Commit the migration separately from feature work using `fix(compat): migrate to Blood v0.0.x`.
