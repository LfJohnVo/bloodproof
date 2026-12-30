# Rewrite Rules Catalog (`blood rewrite`)

`blood rewrite` applies mechanical API renames and module moves with knowledge of Blood names and types. Migrations (`--to` and rule files) exist since `v0.0.24`; `v0.0.23` only had the syntax passes. It runs on Linux and macOS only: on Windows it exits with status 2, so migrate in WSL or a container.

## Upgrade Order

1. `blood toolchain install X.Y.Z`. Don't switch to it yet.
2. Read `UPGRADE.md` and `api-diff.txt` in `~/.blood/toolchains/vX.Y.Z/share/migrations/`.
3. Only if you need a `.Replace` rule of your own: run it now, on the old toolchain, the old lock, and a clean Git tree. Preview it, repeat with `--apply`, review `git diff`, and commit it on the upgrade branch. If the new symbol exists only in the new release, `blood check` fails until step 5. That is expected.
4. `blood toolchain use X.Y.Z` pins the project.
5. `blood pkg update`. Blood's own packages lock to the compiler's tag, and a stale lock fails every later step. If it stops on `package.blood`, see [Safety Checks](#safety-checks).
6. `blood rewrite --to X.Y.Z --from A.B.C` previews the bundled rules. `--apply` refuses a dirty Git tree, and steps 4 and 5 have just changed `package.blood` and `package.lock`. Check that `git status` lists nothing else, then repeat with `--apply --allow-dirty`.
7. `blood lint --fix --dry-run`, then `blood check`, `blood lint`, and `blood test`.

Pass `--from` when the project has no `toolchain:` pin or the pin was already raised: the rewriter reads the starting version from there.

## Which Rule to Use

| Rule | Use it for | Limits |
| :--- | :--- | :--- |
| `.Rename { from, to }` | A symbol that moved or changed name | Never edits `x.method()` calls: it lists them under `notes`, or stops the run if the rule renames your own type or method |
| `.Replace { pattern, to }` | A call whose arguments change shape, or a renamed method: `cache.Box.cap($x)` also matches `x.cap()` | The pattern must give the full path of a `pub` symbol that still exists. If not, the rule is skipped: only a note says so, and the exit status is 0 |
| `.Note { symbol, message }` | A change that needs a human decision | Reports; edits nothing |
| `.Pass { name }` | A built-in syntax pass from `blood rewrite --list` | No custom logic |

Upstream's own migrations consist of `.Rename` and `.Note` rules. Start there, and reach for `.Replace` only when a rename cannot express the change. It matches calls by type, so run it while the old symbol still exists: step 3 above. After the update, a call to a removed symbol keeps the project from loading, and `blood rewrite` stops with exit status 1 before it tries your rule.

```text
Migration { schema_version: 1, rules: [
    .Rename { from: "cache.Old", to: "cache.New", origin: .Workspace }
    .Rename { from: "cache.Old.size", to: "cache.New.size", origin: .Workspace }
    .Replace { pattern: r#"cache.put($key, $value)"#, to: r#"cache.store($value, $key)"# }
    .Note { symbol: "cache.gone", message: "use cache.New", origin: .Workspace }
] }
```

- **Rename a type together with its methods,** one `.Rename` each. With the first rule alone, the run stops: exit status 1, nothing written.
- **Write patterns as raw strings** (`r#"..."#`). A plain string reads `$key` as interpolation, which a rule file does not allow.

## Rule Design Workflow

1. **Isolate a single rename** from the `std.sig` / `pkg.sig` diff (one old symbol -> one new symbol).
2. **Write the rule in a file outside the package** and preview it with `blood rewrite ../rules/RULES.blood`. Inside the package, `blood check` and `blood lint` reject the file with `syntax_error: unsupported item` until you delete it.
3. **Read the preview**, then repeat with `--apply` under the same clean-tree rule and inspect `git diff`.
4. **Fix what the preview lists under `notes`:** method calls, declarations whose new name already exists, and every `.Note`.
5. **Delete obsolete compatibility shims** after confirming zero remaining references with `grep`.

## Safety Checks

- Always verify the target signature exists in the candidate `std.sig` or `pkg.sig`.
- Never combine incompatible semantic changes (e.g., changing error defaults or timeout units) into a mechanical rename rule.
- `blood rewrite` does not edit dependencies, `caps`, or `grants`. Reconcile `package.blood` by hand. Two kinds of change must be in the manifest before `blood pkg update`, because until then `blood pkg update`, `blood rewrite`, and `blood check` all stop:
  - **A new manifest format.** `v0.0.27` began to require `source:` in every root `Grant`.
  - **A removed package.** `v0.0.28` replaced `pkg/tls/openssl` and `pkg/crypto/openssl` with `pkg/tls/awslc` and `pkg/crypto/awslc`, so `blood pkg update` answers `official package ... not found`. Swap the `Dep`, and any root `Grant` whose `via` goes through it. Then change the names in your code by hand: `blood rewrite --to 0.0.28` only lists them under `notes`.
- If the manifest pins the old `toolchain:`, run the new release's own `blood` with `BLOOD_TOOLCHAIN=local`, which stops the pin from handing the command to the old one.
- Re-run `blood test` immediately after each batch of rewrite rules.
