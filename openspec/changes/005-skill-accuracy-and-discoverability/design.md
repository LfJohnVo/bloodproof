# Design: `005-skill-accuracy-and-discoverability`

## Decisions

1. **Compiled code comes before text:** every Blood snippet in a skill, a reference, or the README is an excerpt of an example package. `validate-skills.py` compares them and rejects a snippet that CI doesn't compile.
2. **Every cited symbol is anchored:** a `std` or package symbol named in a skill must be covered by `metadata.sig-anchors` and exist in the pinned signature files. The validator also keeps a short list of claims known to be wrong, so they can't come back.
3. **Real packages, locked:** an example may fetch first-party Blood packages if it commits `package.lock`. A lock file belongs to one Blood release, so the drift run refreshes it with `blood pkg update`, and `report` commits the result.
4. **Explicit `caps` everywhere:** each example declares the capabilities it needs, or `caps: []`. Leaving `caps` out grants all of them.
5. **Signatures are compared by name:** `sig-diff.py` indexes each line of `std.sig` and `pkg.sig` by the first dotted name, whatever the kind of definition. It reports a skill as impacted only when a symbol that the skill teaches was changed or removed. Its Markdown report has a fixed maximum size, because GitHub rejects bodies over 65,536 characters.
6. **Downloaded compilers run without write access:** the drift workflow has two jobs. `verify` runs the new release with a read-only token and uploads files. `report` can write, but runs only code from this repository. It also runs after a failed `verify`, so a release that can't be installed opens an issue instead of going unnoticed. A run that stops early never replaces an earlier result for the same release: the branch that `report` pushed for it is the record, or the title of its issue if the push failed. `validate-openspec.py` rejects a workflow that mixes both.
7. **The CI toolchain installer fails closed:** `install-blood-ci.sh` stops if the checksum is missing or wrong, or if a signature file is absent.
8. **The README shows before it explains:** install command, then a working example with its real output, then the details and the known limits.
9. **Documented commands are tested as written:** the unit tests read the install commands from the README and run them against a local copy of the repository, on Linux and on Windows PowerShell 5.1 with the default execution policy.
10. **One folder for Codex and Antigravity:** both read `.agents/skills/` inside a project, which is also where `npx skills` writes.
11. **Release Please owns the documented version:** it updates the pinned commands in the README and the version in `CITATION.cff`. A unit test fails if either one differs from the last release.
12. **No AI-assistant signatures:** commits, pull requests, releases, and files carry no co-author trailers or "generated with" lines. `AGENTS.md` states the rule.
13. **No root `workspace.blood`:** directories look for a manifest at the root, but a workspace keeps its `grants` in `workspace.blood`. An example that needs them, such as `orders-http-sqlite`, would then stop working once its skill is copied into another project. The README says where the manifests are instead.
14. **The README's example is a program, not only tests:** `orders-http-sqlite` has a `main.blood`, so a reader can start the API and call it. The program and its tests create the table with the same migration, so they can't drift apart.
