# Proposal: `005-skill-accuracy-and-discoverability`

## Motivation

A review of `v1.0.1` found problems that keep people from finding, installing, or trusting the skills. Each one was confirmed on the real Blood `v0.0.25` and `v0.0.26` toolchains, on GitHub, or by running the documented command.

### Wrong advice

- All four `SKILL.md` files sent agents to `~/.blood/share/skill/`. An official install keeps those files in `~/.blood/default/share/skill/`.
- `blood-verification` and the `executable-verification` spec described `verify "..."` blocks. The compiler answers `syntax_error: unsupported item`.
- `blood-migration` recommended `.Replace` rules for renamed symbols. Blood has `.Rename` for that.
- None of the eight examples declared `caps`, so each one could use every host capability, in a catalog that teaches capability auditing.

### Advice without proof

- No example fetched a package. Everything the skills said about `http`, `sql`, and `verify` had never been compiled.

### False alarms

- `sig-diff.py` expected a file format that Blood doesn't use. Between `v0.0.25` and `v0.0.26` it reported five impacts on the skills, and all five were wrong.

### Too much trust

- The daily drift job ran a compiler it had just downloaded, with a token that could write to the repository.

### Broken first contact

- The PowerShell command in the README fails on a Windows desktop with the default execution policy.
- For Antigravity, both installers used a folder that Antigravity doesn't read inside a project.
- `install.ps1` sometimes stopped with "Access denied" while the antivirus was reading the files it had just copied.
- `install.ps1` couldn't unpack its download when an agent started from PowerShell 7 ran it under that policy.

### Hard to find and judge

- The GitHub page had no description, topics, or website.
- The README had no working Blood example, which directories such as [blood.so](https://blood.so) ask for.

## Scope

- Correct the four skills, their references, and their examples.
- Add example packages that compile and test the advice about HTTP, SQLite, and model checking.
- Make the validator reject the mistakes listed above.
- Rebuild `sig-diff.py` and the drift workflow around the real signature files, and keep write access away from downloaded compilers.
- Fix both installers and test the README's commands on Linux and Windows.
- Rewrite the README, add the missing community files, and fill in the GitHub page.
- Keep a premortem in [`premortem.md`](premortem.md) and the implementation plan in [`tasks.md`](tasks.md).

## Non-Goals

- Moving `BLOOD_VERSION`. The pin stays on `v0.0.26`.
- Running the `.blood` examples on Windows or macOS.
- Measuring how much the skills improve an agent. That is task `T21`, after the launch.
- Merging drift pull requests automatically.

## Success Metrics

- All 10 example packages pass `blood check`, `blood lint`, and `blood test` in CI on `v0.0.26`.
- `validate-skills.py --sig-dir` passes against the real `std.sig` and `pkg.sig`.
- `sig-diff.py` reports no impacted skill between `v0.0.25` and `v0.0.26`.
- The README's install commands pass their tests on Linux and on Windows PowerShell 5.1.
- The GitHub page shows a description, a website, and topics, and blood.so lists the project.
