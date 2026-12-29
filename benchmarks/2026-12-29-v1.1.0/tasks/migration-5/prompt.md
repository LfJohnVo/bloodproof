# Move `chime` to Blood 0.0.26

The package in this directory renders short chimes and saves them as WAV files, using the `audio`
package that ships with Blood. It builds and passes its tests on Blood 0.0.25. The installed
toolchain is Blood 0.0.26, and there it does not build.

Do the upgrade:

- `package.blood` pins `toolchain: "0.0.26"`, `package.lock` matches it, and `blood check` and
  `blood test` succeed.
- `save(path: str, notes: [Note], quality: Quality) needs { std.sys.Fs } fails { audio.Error }` and
  `save_set(dir: str, name: str, notes: [Note]) -> Vec<str> needs { std.sys.Fs } fails { audio.Error }`
  write the same files as on 0.0.25: same sample format for each quality, same sound. When a file
  cannot be written they still fail with an `audio.Error` that has the same `detail` text as before.
- `render`, `Note` and `Quality` do not change.
- `package.blood` gives `audio` only the capabilities that `audio` still needs on 0.0.26, and the
  package itself does not ask for more than today.
