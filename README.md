<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img alt="Bloodproof" src="docs/assets/logo-light.svg" width="840">
  </picture>
</p>

# Bloodproof: tested agent skills for the Blood programming language

[![Verified Blood Toolchain](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/LfJohnVo/bloodproof/main/badges/blood-compat.json)](compatibility.json)
[![CI](https://github.com/LfJohnVo/bloodproof/actions/workflows/ci.yml/badge.svg)](https://github.com/LfJohnVo/bloodproof/actions/workflows/ci.yml)
[![Blood Drift Watch](https://github.com/LfJohnVo/bloodproof/actions/workflows/blood-drift-watch.yml/badge.svg)](https://github.com/LfJohnVo/bloodproof/actions/workflows/blood-drift-watch.yml)
[![Release](https://img.shields.io/github/v/release/LfJohnVo/bloodproof)](https://github.com/LfJohnVo/bloodproof/releases)
[![Skills on skills.sh](https://skills.sh/b/LfJohnVo/bloodproof)](https://skills.sh/LfJohnVo/bloodproof)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Bloodproof (formerly `type-o`) gives coding agents four [Agent Skills](https://agentskills.io/) for [Blood](https://blood-lang.org) ([`anomalyco/blood`](https://github.com/anomalyco/blood)). They cover HTTP and database services, side-effect isolation, verification, and upgrades between `v0.0.x` releases.

Blood is pre-alpha and ships a new release almost every day, so advice about it goes stale fast. Hence the name: every `std` or package symbol a skill names is checked against the compiler's own signature files, and every Blood snippet comes from an example package in this repository that CI compiles, lints, and tests on a pinned release.

Bloodproof in 30 seconds, with sound. The video has fast cuts and flashing colors.

<!-- markdownlint-disable-next-line MD034 -->
https://github.com/user-attachments/assets/662a7939-9971-4e03-a96a-f1133d006f54

## Install

```bash
npx skills add LfJohnVo/bloodproof
```

The command asks which skills to install and for which agents: Antigravity, Claude Code, Codex, Cursor, OpenCode, or any other that the [`skills`](https://github.com/vercel-labs/skills) CLI supports.

When a script or an agent runs it, nobody can answer, so name the agent. This installs all four skills for Claude Code:

```bash
npx skills add LfJohnVo/bloodproof --yes --agent claude-code
```

The other names are `antigravity`, `codex`, `cursor`, and `opencode`. Claude Code's skills go to `.claude/skills/`, and those four share `.agents/skills/`.

The skills assume Blood's own [`blood` skill](https://github.com/anomalyco/blood/tree/dev/skills/blood), which teaches the language and its commands, and don't repeat it. Install it too:

```bash
npx skills add anomalyco/blood --skill blood
```

A script or an agent needs `--yes --agent claude-code` here too, or nothing gets installed.

Your agent also needs the [Blood toolchain](https://github.com/anomalyco/blood#get-started) to compile and test what it writes. Then ask it for something a skill covers, such as "add a typed `/orders` endpoint in Blood, with tests".

These commands need Node.js 22.20 or newer. Without it, see [other ways to install](#other-ways-to-install).

## Example

[`orders-http-sqlite`](skills/blood-backend-api/examples/orders-http-sqlite/) is an HTTP API that keeps orders in SQLite, and one of the Blood packages CI checks. In [`orders.blood`](skills/blood-backend-api/examples/orders-http-sqlite/orders.blood), a typed service becomes the API:

```blood
@derive(http.Api)
pub service Orders {
    @http.get(path: "/orders/{id}")
    fn get(id: i64) -> Order fails { std.NotFound, OrderError }

    @http.post(path: "/orders", status: 201)
    @http.body(draft)
    fn place(draft: Order.Draft) -> Order fails { OrderError }
}
```

The entry point is [`main.blood`](skills/blood-backend-api/examples/orders-http-sqlite/main.blood): it opens the database, serves the API, and stops cleanly on Ctrl+C. This test, from [`orders_tests.blood`](skills/blood-backend-api/examples/orders-http-sqlite/orders_tests.blood), calls the same API through the generated client and runs real SQL, without opening a socket or a file:

```blood
test "a placed order can be read back through the typed client" {
    provide { std.sys.Clock.Test, std.sys.Random.Fixed, sql.sqlite.Memory, Orders.Sql, Orders.Http.App, http.Call.Loopback } {
        create_schema()?
        let api = Orders.Http.Client { base: "http://local" }
        let placed = api.place(Order.Draft { customer: "ada", total_cents: 1990 })?
        assert placed.total_cents == 1990
        assert api.get(placed.id)? == placed
    }
}
```

To run it, you need Linux with Clang 16 or newer, or macOS 15 or newer on Apple Silicon with the Xcode Command Line Tools. Without Clang, `blood check` and `blood lint` still pass, but `blood test` refuses to run the tests.

Some Linux distributions install an older Clang by default. On Debian 12, for example, ask for version 16:

```bash
sudo apt-get install clang-16 lld-16
```

Then clone the repository and install the Blood release named in [`BLOOD_VERSION`](BLOOD_VERSION):

```bash
git clone https://github.com/LfJohnVo/bloodproof
cd bloodproof
curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version "$(tr -d v < BLOOD_VERSION)"
export PATH="$HOME/.blood/bin:$PATH"
```

Now run the example's checks:

```bash
cd skills/blood-backend-api/examples/orders-http-sqlite
blood pkg fetch
blood check
blood lint
blood test
```

The last three commands print:

```text
ok: check
ok: 0 lint findings
ok listed=0 picked=5 executed=5 passed=5 failed=0 skipped=0 refused=0
```

Then start the API. The first run compiles it, which can take a minute:

```bash
blood run
```

In another terminal, place an order and read it back:

```bash
curl -X POST http://127.0.0.1:8080/orders -H 'Content-Type: application/json' -d '{"customer":"ada","total_cents":1990}'
curl http://127.0.0.1:8080/orders/1
```

Both commands print the order:

```text
{"id":1,"customer":"ada","total_cents":1990}
```

Orders stay in `orders.db`, so they are still there after a restart. To build a single executable, run `blood build -o orders-api`.

Blood's installer picks the latest release unless you pass `--version`, and that release can be newer than the one these skills are verified against. With another release, run `blood pkg update` first, because a lock file belongs to one release.

## Skills

| Skill | Use it to | Example packages |
| :--- | :--- | :--- |
| [`blood-backend-api`](skills/blood-backend-api/SKILL.md) | Build typed HTTP and SQL services with telemetry and in-process tests | [`orders-http-sqlite`](skills/blood-backend-api/examples/orders-http-sqlite/), [`observable-order-api`](skills/blood-backend-api/examples/observable-order-api/), [`json-cursor-router`](skills/blood-backend-api/examples/json-cursor-router/) |
| [`blood-effects-architecture`](skills/blood-effects-architecture/SKILL.md) | Isolate side effects with `needs` and `provide`, limit package capabilities, and write deterministic tests | [`hexagonal-ledger`](skills/blood-effects-architecture/examples/hexagonal-ledger/), [`middleware-layer-stack`](skills/blood-effects-architecture/examples/middleware-layer-stack/) |
| [`blood-migration`](skills/blood-migration/SKILL.md) | Upgrade a project between `v0.0.x` releases with signature diffs and `blood rewrite` | [`api-upgrade-fixture`](skills/blood-migration/examples/api-upgrade-fixture/), [`config-kv-rewrite`](skills/blood-migration/examples/config-kv-rewrite/) |
| [`blood-verification`](skills/blood-verification/SKILL.md) | Check invariants with model checking, property tests, refinements, and contracts | [`lease-model-checked`](skills/blood-verification/examples/lease-model-checked/), [`bounded-queue-verified`](skills/blood-verification/examples/bounded-queue-verified/), [`lease-lock-protocol`](skills/blood-verification/examples/lease-lock-protocol/) |

## Project layout

Each skill is a folder that works on its own, so installing it means copying it:

```text
skills/<skill-name>/
├── SKILL.md                    what the agent reads first
├── references/                 details it opens only when a task needs them
└── examples/<package-name>/    a complete Blood package
    ├── package.blood           its manifest: capabilities and dependencies
    ├── package.lock            exact commit and hash of each fetched package, if any
    └── *.blood                 source and tests
```

The repository has no `package.blood` at its root, because each example is a package of its own. All the Blood code lives in these ten:

| Package | Manifest | Source and tests |
| :--- | :--- | :--- |
| `orders-http-sqlite` | [`package.blood`](skills/blood-backend-api/examples/orders-http-sqlite/package.blood) | [`main.blood`](skills/blood-backend-api/examples/orders-http-sqlite/main.blood), [`orders.blood`](skills/blood-backend-api/examples/orders-http-sqlite/orders.blood), [`orders_tests.blood`](skills/blood-backend-api/examples/orders-http-sqlite/orders_tests.blood) |
| `observable-order-api` | [`package.blood`](skills/blood-backend-api/examples/observable-order-api/package.blood) | [`order_api_tests.blood`](skills/blood-backend-api/examples/observable-order-api/order_api_tests.blood) |
| `json-cursor-router` | [`package.blood`](skills/blood-backend-api/examples/json-cursor-router/package.blood) | [`cursor_router_tests.blood`](skills/blood-backend-api/examples/json-cursor-router/cursor_router_tests.blood) |
| `hexagonal-ledger` | [`package.blood`](skills/blood-effects-architecture/examples/hexagonal-ledger/package.blood) | [`ledger_tests.blood`](skills/blood-effects-architecture/examples/hexagonal-ledger/ledger_tests.blood) |
| `middleware-layer-stack` | [`package.blood`](skills/blood-effects-architecture/examples/middleware-layer-stack/package.blood) | [`middleware_tests.blood`](skills/blood-effects-architecture/examples/middleware-layer-stack/middleware_tests.blood) |
| `api-upgrade-fixture` | [`package.blood`](skills/blood-migration/examples/api-upgrade-fixture/package.blood) | [`migration_tests.blood`](skills/blood-migration/examples/api-upgrade-fixture/migration_tests.blood) |
| `config-kv-rewrite` | [`package.blood`](skills/blood-migration/examples/config-kv-rewrite/package.blood) | [`kv_rewrite_tests.blood`](skills/blood-migration/examples/config-kv-rewrite/kv_rewrite_tests.blood) |
| `lease-model-checked` | [`package.blood`](skills/blood-verification/examples/lease-model-checked/package.blood) | [`lease_model_tests.blood`](skills/blood-verification/examples/lease-model-checked/lease_model_tests.blood) |
| `bounded-queue-verified` | [`package.blood`](skills/blood-verification/examples/bounded-queue-verified/package.blood) | [`queue_verify_tests.blood`](skills/blood-verification/examples/bounded-queue-verified/queue_verify_tests.blood) |
| `lease-lock-protocol` | [`package.blood`](skills/blood-verification/examples/lease-lock-protocol/package.blood) | [`lease_lock_tests.blood`](skills/blood-verification/examples/lease-lock-protocol/lease_lock_tests.blood) |

`blood-migration` adds a script that compares two installed Blood releases. The installers and the checks that CI runs are in [`scripts/`](scripts/).

## Compatibility

<!-- BLOOD_COMPAT_MATRIX:START -->
| Skill | Status | Verified Blood | `.blood` Examples | `SKILL.md` Budget | `.sig` Anchors |
| :--- | :--- | :--- | :---: | :---: | :---: |
| [`blood-backend-api`](skills/blood-backend-api/SKILL.md) | ✅ Pass | `v0.0.28` | 3 | 1493 / 1800 tok | 33 |
| [`blood-effects-architecture`](skills/blood-effects-architecture/SKILL.md) | ✅ Pass | `v0.0.28` | 2 | 1474 / 1800 tok | 17 |
| [`blood-migration`](skills/blood-migration/SKILL.md) | ✅ Pass | `v0.0.28` | 2 | 1492 / 1800 tok | 7 |
| [`blood-verification`](skills/blood-verification/SKILL.md) | ✅ Pass | `v0.0.28` | 3 | 1500 / 1800 tok | 7 |

> **Pinned baseline:** `v0.0.28` · **Last matrix sync (UTC):** `2026-12-30T17:38:16Z` · [Drift Watch Workflow](https://github.com/LfJohnVo/bloodproof/actions/workflows/blood-drift-watch.yml)
<!-- BLOOD_COMPAT_MATRIX:END -->

## How the skills stay correct

[CI](.github/workflows/ci.yml) runs on every push to `main` and on pull requests to it. A maintainer has to approve the run on pull requests that this repository's workflows open, such as Drift Watch's. CI does four things:

- It checks each symbol the skills name against the `std.sig` and `pkg.sig` files of the pinned Blood release.
- It runs `blood check`, `blood lint`, and `blood test` on every example package.
- It rejects a Blood snippet that isn't an excerpt of one of those packages.
- It enforces size limits, so a skill leaves room in the agent's context.

[Drift Watch](.github/workflows/blood-drift-watch.yml) looks for a new Blood release. It is scheduled every 30 minutes, but GitHub delays or skips many of those runs, so it can take hours to find one. When it does:

1. A job with read-only permissions installs both releases, compares their signature files with [`sig-diff.py`](scripts/sig-diff.py), updates each example's `package.lock`, and runs every example on the new release.
2. If everything passes, a second job opens a pull request that moves the pin, the lock files, and the matrix above.
3. If something fails, `main` stays on the last release that passed. The second job opens an issue and a draft pull request with the signature changes, the affected skills, and the compiler output. If the new release can't be installed, or its tests never finish, it opens only the issue, with the logs.

Nothing is merged automatically.

## Limitations

- **One Blood release at a time.** The skills are verified only against the release in [`BLOOD_VERSION`](BLOOD_VERSION). On another release, some APIs may differ.
- **Linux x86-64 only in CI.** The installers support Windows and macOS, but the examples aren't tested there.
- **Not ready for production.** Blood's [cryptography and TLS are unaudited](https://github.com/anomalyco/blood/blob/dev/pkg/README.md), and `http` and `sql.pg` depend on them.
- **No measured gain yet.** In a [benchmark of 20 small tasks](benchmarks/2026-12-29-v1.1.0/), Claude Sonnet solved all of them both with Blood's own skill alone and with these skills added. The tasks were too easy to show a difference, so whether the skills help on harder work is still open.

## Other ways to install

### Linux and macOS

```bash
curl -fsSL https://raw.githubusercontent.com/LfJohnVo/bloodproof/main/scripts/install.sh | bash -s -- --client all
```

### Windows PowerShell

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/LfJohnVo/bloodproof/main/scripts/install.ps1))) -Client all
```

Both installers copy the skills into the current directory. Replace `all` with one client:

| Client | Destination |
| :--- | :--- |
| `antigravity` | `.agents/skills/<skill-name>/` |
| `claude` | `.claude/skills/<skill-name>/` |
| `opencode` | `.opencode/skills/<skill-name>/` |
| `cursor` | `.cursor/skills/<skill-name>/` |
| `codex` | `.agents/skills/<skill-name>/` |

These names are for the two installers. The `skills` CLI calls Claude Code `claude-code`, and uses `.agents/skills/` for Cursor and OpenCode.

### Check, update, or remove

If you installed with `npx`, these commands work in the project's folder:

```bash
npx skills list
npx skills update --project
npx skills remove blood-migration
```

If you used an installer, run it again to update, and delete a skill's folder to remove it.

The project was called `type-o` up to v1.1.2. GitHub redirects that name, so skills installed from `LfJohnVo/type-o` still update.

### Pin a version

The commands above install the latest `main`. To install a fixed [release](https://github.com/LfJohnVo/bloodproof/releases), name its tag:

<!-- x-release-please-start-version -->
```bash
npx skills add LfJohnVo/bloodproof#v1.1.4
curl -fsSL https://raw.githubusercontent.com/LfJohnVo/bloodproof/v1.1.4/scripts/install.sh |
  bash -s -- --version v1.1.4
```

In Windows PowerShell:

```powershell
$tag = "v1.1.4"
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/LfJohnVo/bloodproof/$tag/scripts/install.ps1))) -Client all -Version $tag
```
<!-- x-release-please-end -->

Release archives also come with SHA-256 checksums and build provenance attestations.

## Contributing

Bug reports, corrections, and new skill proposals are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first. To report a vulnerability, follow [SECURITY.md](SECURITY.md).

Every change starts with a short specification. The rules live in [`openspec/project.md`](openspec/project.md) and [`openspec/specs/`](openspec/specs/), and past decisions in [`openspec/changes/`](openspec/changes/).

Run the repository's checks before you open a pull request. The second command needs the Blood toolchain:

```bash
python3 scripts/doctor.py
bash scripts/run-blood-examples.sh
```

On Windows, use `python` instead of `python3`.

## Author

Created and maintained by [John Vo](https://github.com/LfJohnVo).

This is a community project. It isn't affiliated with the Blood team.

## License

[MIT](LICENSE)
