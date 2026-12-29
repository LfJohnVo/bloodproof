# Tasks: `002-deepen-examples-and-ci-audit`

- [x] `T01` Extend `scripts/validate-openspec.py` to validate every change directory under `openspec/changes/*`.
- [x] `T02` Expand `skills/blood-migration/examples/api-upgrade-fixture/migration_tests.blood` with lower-bound clamp, `std.Malformed`, and `std.Overflow` tests.
- [x] `T03` Expand `skills/blood-effects-architecture/examples/hexagonal-ledger/ledger_tests.blood` with `std.sys.Env.Test` and fresh sequential `provide` isolation tests.
- [x] `T04` Expand `skills/blood-verification/examples/bounded-queue-verified/queue_verify_tests.blood` with exact `where` bounds (`1`, `64`) and full drain/re-open/post-close tests.
- [x] `T05` Expand `skills/blood-backend-api/examples/observable-order-api/order_api_tests.blood` with `std.json.Bad` recovery and `std.SecureMap` untrusted key handling.
- [x] `T06` Add `validate-openspec.py` and cross-platform `sha256_dir` unit tests to `tests/test_tooling.py`.
- [x] `T07` Write `docs/ci-security-and-efficiency-audit.md` grounded in live GitHub Actions run telemetry.
