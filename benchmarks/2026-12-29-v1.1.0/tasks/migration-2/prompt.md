# Move `tenancy` to Blood 0.0.26

The package in this directory turns the tenant records of our deploy template into connection plans.
It builds and passes its tests on Blood 0.0.25. The installed toolchain is Blood 0.0.26, where it does
not build.

Do the upgrade:

- `package.blood` pins `toolchain: "0.0.26"`, and `blood check` and `blood test` succeed.
- `plan_for(t: Tenant) -> Plan`, `pinned_zone(t: Tenant) -> Option<u64>` and `label(t: Tenant) -> str`
  give the same answer as on 0.0.25 for every tenant, not only for the ones in the current tests.
- `Tenant`, `Plan`, their variants and fields, and the constants keep their names, types and values:
  other packages build these records from the template.
- The package does not ask for more capabilities than it does today.
