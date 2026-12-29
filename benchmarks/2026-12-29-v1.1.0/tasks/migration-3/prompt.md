# Move `srcscan` to Blood 0.0.26

The package in this directory lists files below a directory, using the `walk` package that ships with
Blood. It builds and passes its tests on Blood 0.0.25. The installed toolchain is Blood 0.0.26, and
there it does not build.

Do the upgrade:

- `package.blood` pins `toolchain: "0.0.26"`, `package.lock` matches it, and `blood check` and
  `blood test` succeed.
- `scan(q: Query) -> Vec<Found> needs { std.sys.Fs }` and `outline(q: Query) -> str needs { std.sys.Fs }`
  return the same results as on 0.0.25 for every query.
- `Query` and `Found` keep their fields, types and defaults: `root: str`, `suffix: str`, `depth: u64`,
  `skip: Vec<str>`, and `rel: str`, `name: str`, `depth: u64`.
- Neither the package nor its dependency asks for more capabilities than today.
