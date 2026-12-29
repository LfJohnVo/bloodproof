# CI Security Hardening & Efficiency Audit (`LfJohnVo/type-o`)

Audit produced using `github-actions-hardening` and `github-actions-efficiency` methodology against live runs on `ubuntu-24.04` x86-64.

## 1. Security Hardening Audit (`github-actions-hardening`)

### Findings Summary

| Severity | Count | Status |
| :--- | :---: | :--- |
| CRITICAL | 0 | Clean |
| HIGH | 0 | Clean |
| MEDIUM | 0 | Clean |
| LOW | 0 | Clean |
| INFO | 1 | Tracked (Node.js 20 runner deprecation warning on `actions/checkout@11bd7190...`) |

### Controls Verified Across `.github/workflows/{ci,blood-drift-watch,release}.yml`

1. **Triggers & Trust Boundaries:**
   - `ci.yml` uses `pull_request` and `push` only (no `pull_request_target`, `workflow_run`, or `issue_comment` privileged triggers executing fork code).
   - `blood-drift-watch.yml` uses scheduled cron (`17 6 * * *` UTC) and `workflow_dispatch`.
   - `release.yml` runs on `push` to `main` only.
2. **Least-Privilege Permissions:**
   - All 3 workflows declare top-level `permissions: {}` (enforced continuously by `scripts/validate-openspec.py`).
   - Job-level write scopes are granted strictly to `verify-and-report` (`blood-drift-watch.yml`), `release-please`, and `package-and-attest` (`release.yml`).
3. **Script Injection Prevention:**
   - All dynamic `${{ ... }}` values (`inputs.target_version`, `inputs.force_run`, `needs.*.outputs.*`, `github.repository`) are passed through step `env:` variables rather than interpolated into `run:` shell scripts.
4. **Supply-Chain Pinning:**
   - Every external `uses:` action is pinned to an immutable 40-character commit SHA with trailing version comment and tracked weekly by [`.github/dependabot.yml`](../.github/dependabot.yml).
   - `actions/checkout` steps set `persist-credentials: false` on read-only jobs (`ci.yml`, `blood-drift-watch.yml` `check-upstream`).
   - `scripts/install-blood-ci.sh` verifies downloaded Blood archives against upstream `SHA256SUMS.txt`.
   - `release.yml` generates SLSA build provenance attestations (`actions/attest-build-provenance`).
5. **Observation (INFO):**
   - GitHub Actions emitted a deprecation annotation noting `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683` targets Node.js 20 while runners migrate to Node.js 24. Dependabot weekly `github-actions` PRs will surface the Node 24-compatible release cleanly.

## 2. Efficiency & Caching Audit (`github-actions-efficiency`)

### Live Measured Telemetry (`ubuntu-24.04`)

| Run | Cache State | `OpenSpec, Skill Tokens & Lint` | `Verify .blood Examples & .sig Anchors` | Parallel Wall-Clock |
| :--- | :--- | :---: | :---: | :---: |
| [`52437405826`](https://github.com/LfJohnVo/type-o/actions/runs/52437405826) | Cold (downloaded & cached Blood `0.0.26`) | 5s *(failed before lint on manifest SHA sort)* | **20s** *(includes tarball download, SHA-256 verify & cache save)* | ~21s |
| [`52437575172`](https://github.com/LfJohnVo/type-o/actions/runs/52437575172) | **Warm** (`Install pinned Blood toolchain` skipped) | **7s** *(incl. `markdownlint-cli2` + `lychee`)* | **16s** *(incl. `.sig` check, `blood check/lint/test` on 4 pkgs)* | **17s** |

### Applied Optimizations

1. **Parallelized CI jobs:** Removed sequential `needs: governance-and-lint` from `verify-blood-examples`, cutting PR wall-clock latency from ~23s to **17s** (well below the 90s budget).
2. **Two-tier Blood caching:** `~/.blood` keyed by `BLOOD_VERSION` + `~/.cache/blood` keyed by `BLOOD_VERSION` and `skills/**/examples/**` skips toolchain downloads completely on warm runs.
3. **Concurrency cancellation:** `ci.yml` cancels obsolete runs per `github.ref`, preventing wasted runner minutes on rapid PR pushes.
4. **Early-exit drift check:** `blood-drift-watch.yml` terminates in `< 10s` when `LATEST_TAG == BLOOD_VERSION` and `force_run` is false.
