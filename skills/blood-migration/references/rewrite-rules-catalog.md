# Rewrite Rules Catalog (`blood rewrite`)

`blood rewrite` (since `v0.0.24`) applies mechanical API renames and module moves with knowledge of Blood names and types. It runs on Linux and macOS only: on Windows it exits with status 2, so migrate in WSL or a container.

## Official Upgrade Order

1. `blood toolchain install X.Y.Z`, then `blood toolchain use X.Y.Z` to pin the project.
2. Read `UPGRADE.md` and `api-diff.txt` in `~/.blood/toolchains/vX.Y.Z/share/migrations/`.
3. `blood pkg update`. Blood's own packages lock to the compiler's tag, and a stale lock fails every later step.
4. `blood rewrite --to X.Y.Z --from A.B.C` previews the bundled rules. `--apply` refuses a dirty Git tree, and steps 1 and 3 have just changed `package.blood` and `package.lock`. Check that `git status` lists nothing else, then repeat with `--apply --allow-dirty`.
5. `blood lint --fix --dry-run`, then `blood check`, `blood lint`, and `blood test`.

Pass `--from` when the project has no `toolchain:` pin or the pin was already raised: the rewriter reads the starting version from there.

## Which Rule to Use

| Rule | Use it for | Limits |
| :--- | :--- | :--- |
| `.Rename { from, to }` | A symbol that moved or changed name | Lists `x.method()` calls as notes instead of editing them |
| `.Replace { pattern, to }` | A call whose arguments change shape | Matches only the exact public path in the pattern |
| `.Note { symbol, message }` | A change that needs a human decision | Reports; edits nothing |
| `.Pass { name }` | A built-in syntax pass from `blood rewrite --list` | No custom logic |

Upstream's own migrations consist of `.Rename` and `.Note` rules. Start there, and reach for `.Replace` only when a rename cannot express the change.

```text
Migration { schema_version: 1, rules: [
    .Rename { from: "cache.Old", to: "cache.New", origin: .Workspace }
    .Note { symbol: "cache.gone", message: "use cache.New", origin: .Workspace }
] }
```

## Rule Design Workflow

1. **Isolate a single rename** from the `std.sig` / `pkg.sig` diff (one old symbol -> one new symbol).
2. **Write the rule in a file outside the package** and preview it with `blood rewrite ../rules/RULES.blood`. Inside the package, `blood check` and `blood lint` reject the file with `syntax_error: unsupported item` until you delete it.
3. **Read the preview**, then repeat with `--apply` under the same clean-tree rule and inspect `git diff`.
4. **Fix what the preview lists under `notes`:** method calls, declarations whose new name already exists, and every `.Note`.
5. **Delete obsolete compatibility shims** after confirming zero remaining references with `grep`.

## Safety Checks

- Always verify the target signature exists in the candidate `std.sig` or `pkg.sig`.
- Never combine incompatible semantic changes (e.g., changing error defaults or timeout units) into a mechanical rename rule.
- `blood rewrite` does not edit dependencies, `caps`, or `grants`. Reconcile `package.blood` by hand.
- Re-run `blood test` immediately after each batch of rewrite rules.
