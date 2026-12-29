# OpenTelemetry Instrumentation (`pkg/otel`, `otel.http`, `otel.grpc`)

Instrument boundary handlers and repository calls using forwarding middleware layers paired with Blood's first-party `otel` packages (`otel`, `otel.http`, `otel.grpc`).

## Forwarding Layer Telemetry Pattern

1. **Wrap services without touching domain logic:** Use `pub layer OrderRepo.Observed: OrderRepo needs { OrderRepo, std.sys.Clock } { ... .. }` to intercept selected operations and forward the rest automatically.
2. **Measure latency deterministically in tests:** Read `std.sys.Clock.now()` inside `provide { std.sys.Clock.Test, ... }` so tests never rely on wall-clock sleeps or live collectors.
3. **Inspect exact package authorities:** Run `blood pkg search otel` and verify required capabilities (`Clock`, `Env`, `Fs`, `Net`, `Process`, `Random`, `Scheduler`) before adding `otel.http` or `otel.grpc`.
4. **Never attach secrets or raw SQL parameter values** (tokens, passwords, PII) to telemetry attributes.
5. **Keep unit tests offline:** Inject mock or no-op sinks during `blood test` rather than requiring a running OTLP collector daemon.
