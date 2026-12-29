# Move `jobtrace` to Blood 0.0.26

The package in this directory records a batch job as trace spans, using the `otel` package that ships
with Blood, and prints a short report. It builds and passes its tests on Blood 0.0.25. The installed
toolchain is Blood 0.0.26, and there it does not build.

Do the upgrade:

- `package.blood` pins `toolchain: "0.0.26"`, `package.lock` matches it, and `blood check` and
  `blood test` succeed.
- `record(job: str, steps: [Step], seed: u64) -> Vec<otel.SpanData>` and
  `report(spans: [otel.SpanData]) -> str` behave as they do on 0.0.25: for the same steps, `report`
  prints the same text.
- `Step` and `Outcome` keep their fields and variants.
- Security reviews this manifest. The `caps` of the package, the `caps` of its dependency and the
  `grants` list hold only what is still needed on 0.0.26. Remove what is not.
