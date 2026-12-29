# Move `telemetry` to Blood 0.0.26

The package in this directory encodes sensor readings into binary frames. It builds and passes its
tests on Blood 0.0.25. We are moving every package to Blood 0.0.26, which is the toolchain installed
here, and this one no longer builds.

Do the upgrade:

- `package.blood` pins `toolchain: "0.0.26"`.
- `blood check` and `blood test` succeed with the installed toolchain.
- Devices in the field decode these frames, so every byte that `encode_frame`, `checksum` and
  `dump_hex` produce stays exactly as it is on 0.0.25.
- The public names stay as they are: `Reading`, `HEADER_LEN`, `encode_frame(seq: u32, readings: [Reading]) -> Vec<u8>`,
  `checksum(bytes: [u8]) -> u32` and `dump_hex(bytes: [u8]) -> str`, all in namespace `telemetry`.
- The package does not ask for more capabilities than it does today.
