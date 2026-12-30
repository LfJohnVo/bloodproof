# Tasks: `005-skill-accuracy-and-discoverability`

**Goal:** every instruction in the skills is right for the pinned Blood release, every documented command works, and people who look for Blood skills can find and judge the project.

**Architecture:** example packages are the source of truth. The validator ties the text of the skills to those packages and to the real signature files. CI runs all of it on each pull request, and the drift workflow repeats it on each new Blood release.

**Tech stack:** Blood `v0.0.26`, Python 3.12 standard library, Bash, PowerShell 5.1, GitHub Actions, Release Please.

**Spec:** [`proposal.md`](proposal.md), [`design.md`](design.md), [`premortem.md`](premortem.md), and the five files in [`openspec/specs/`](../../specs/).

## Global Constraints

- `BLOOD_VERSION` stays on `v0.0.26`.
- The Python scripts use only the standard library.
- `SKILL.md`: 1,500 tokens or fewer as a target; CI fails above 1,800 tokens or 220 lines. Files in `references/`: 2,500 tokens at most.
- Never weaken a `where` refinement or a test.
- Workflows keep a top-level `permissions: {}` and pin each action to a 40-character commit SHA.
- Commits follow Conventional Commits and carry no AI-assistant signatures.

## Review Focus

These are the five situations most likely to hurt a real user that the specs didn't mention. Each one has a test in `tests/test_tooling.py`.

1. A Windows desktop with the default execution policy, or an antivirus that is still reading the copied files: `test_readme_powershell_command_installs_every_skill_under_the_default_policy`.
2. An agent that reads a different folder from the one the installer fills: `test_shell_installer_fills_the_folder_each_client_reads` and `test_powershell_installer_fills_the_folder_each_client_reads`.
3. A Blood release that changes so much that the report no longer fits in a GitHub issue: `test_markdown_fits_in_an_issue_however_much_changed`.
4. A new kind of definition in the signature files: `test_definitions_of_an_unknown_kind_are_still_indexed_by_name`.
5. A README that pins an old version after a release: `test_documented_version_matches_the_last_release`.

## Block A — Accurate skills

- [x] `T01` Correct the signature path, the `verify` blocks, the rename rules, and the package commands in the four skills and their references. Check: `validate-skills.py --sig-dir` passes on the real `v0.0.26` files.
- [x] `T02` Declare `caps` in the eight existing examples. Check: `run-blood-examples.sh` passes, and removing a declared capability breaks the example that needs it.
- [x] `T03` Add `lease-model-checked`, a finite-state model checked with the `verify` package. Replace the random sweep in `bounded-queue-verified` with a `std.Tape` property, which is stricter. Check: both deliberately broken queues are caught.
- [x] `T04` Add `orders-http-sqlite`, an HTTP API over SQLite with a typed client in its tests. Check: `blood pkg fetch`, `check`, `lint`, and `test` pass from a clean checkout.

## Block B — Checks that keep them accurate

- [x] `T05` Make `validate-skills.py` reject a cited symbol without an anchor, a claim known to be wrong, a snippet that no example compiles, a manifest without `caps`, and a fetched package without a lock file.
- [x] `T06` Make `sig-diff.py` and `compare-sigs.sh` read the real signature format. Check: no impacted skill between `v0.0.25` and `v0.0.26`, where the old version reported five.
- [x] `T07` Make `run-blood-examples.sh` fetch locked packages, and add `--update-locks` for a new Blood release. Check: all 10 examples pass on `v0.0.25` with refreshed lock files, and return unchanged to `v0.0.26`.

## Block C — Drift watch and supply chain

- [x] `T08` Split the drift workflow into `verify`, which is read-only, and `report`, which can write. Check: six cases rehearsed on GitHub, with `gh` and `git push` replaced by stubs: everything passes, an example fails, the release can't be installed, the installer never ends, an example never ends, and the job stops before it writes any file.
- [x] `T09` Make `install-blood-ci.sh` stop on a missing or wrong checksum and on a missing signature file.
- [x] `T10` Give every CI job a time limit, allow manual runs, and cancel superseded runs only on pull requests.

## Block D — Installation and first impression

- [x] `T11` Fix the Antigravity folder in both installers. Make `install.ps1` retry while an antivirus holds the files, and unpack the archive without a script module. Run the README's commands as tests, on Windows too.
- [x] `T12` Rewrite the README: install command, working example, compatibility, limits, and author. Release Please updates the pinned version.
- [x] `T13` Add a code of conduct, a citation file, and a bug report form.
- [x] `T14` Fill in the GitHub page: description, website, 18 topics, and the labels that the workflows use.

## Block E — Launch

Owner: John Vo. Due: 2027-01-05.

- [x] `T15` Merge the pull request with a merge commit or a rebase, so that each commit reaches the changelog. Done when CI is green on `main`.
- [x] `T16` Approve the workflows on Release Please's pull request and merge it. Done when the release exists, and the README and `CITATION.cff` name its version. `v1.1.0` came out on 2026-12-29.
- [x] `T17` Run `npx skills add LfJohnVo/type-o` in an empty folder, and the PowerShell and shell commands on their own systems. Done when all four skills are in place each time. On 2026-12-29 the six commands of the README, with and without a pinned version, left the same files as the `v1.1.0` tag.
- [x] `T18` In the repository settings, turn on private vulnerability reporting, require a pull request and passing checks on `main`, and upload `.github/social-preview.png` as the social preview. Done when someone without write access can open the private report form.
- [x] `T19` Follow the first real drift run, on the next Blood release. Done when its pull request or issue exists and matches the workflow log. [Run 52671944330](https://github.com/LfJohnVo/type-o/actions/runs/52671944330), started by hand for `v0.0.27`, opened [issue 16](https://github.com/LfJohnVo/type-o/issues/16) with the same logs. It called a manifest that the release rejects an unknown result, so it opened no draft pull request; the example runner now reports that as a break.
- [ ] `T20` Check the listings on blood.so and skills.sh. [skills.sh](https://www.skills.sh/lfjohnvo/bloodproof) has a page for the project. [blood.so](https://blood.so/project/lfjohnvo--bloodproof/) shows it as a source listing, which search engines don't index. On 2026-12-30 its page asked for two things: where the Blood sources and manifests live, and a working example, a build command, or an entry point. `T23` adds them, and blood.so checks the project again by itself. Then propose the project to the maintained awesome lists for Blood, following each list's rules and saying who maintains it. Done when blood.so shows it as an automatic listing.
- [x] `T23` Turn `orders-http-sqlite` into a program that `blood run` starts, and list the manifest and the source files of all 10 examples in the README. Check: with the README's commands, an order placed with `curl` is still there after a restart, and Ctrl+C closes the database.

## Block F — First 30 days

Owner: John Vo. Due: 2027-02-04.

- [x] `T21` Measure whether the skills help. Give the same agent at least five tasks per skill, once with Blood's own skill and once with `type-o` added, and score them with `blood check` and hidden tests. Done when the results are published, whatever they say. Five wins out of five gives p ≈ 0.03 on a one-sided sign test; with one loss, it takes eight tasks. Published on 2026-12-29 in [`benchmarks/2026-12-29-v1.1.0`](../../../benchmarks/2026-12-29-v1.1.0/README.md): 20 of 20 in both setups, so it found no difference.
- [ ] `T22` Review the month: days the pin lagged behind Blood, installs, clones, and issues from people outside the project. Done when each elephant in the premortem has a decision.
