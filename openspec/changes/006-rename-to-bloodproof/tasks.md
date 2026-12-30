# Tasks: `006-rename-to-bloodproof`

- [x] `T01` Replace the name and the address in the README, contributor documents, issue forms, specs, scripts, tests, workflows, and skill metadata. Check: outside history, `git grep -i type-o` finds only lines that explain the old name.
- [x] `T02` Add the rule that keeps the old address working to the `distribution-and-install` spec.
- [x] `T03` Regenerate `skills-manifest.json`, `compatibility.json`, and the README's matrix. Check: `update-compat-matrix.py --check` and the unit tests pass.
- [x] `T04` Rename the repository on GitHub and merge this change right after. Check: the README's badges load, and the old address leads to the new one.
- [x] `T05` Install the four skills with the README's commands, with `npx skills add LfJohnVo/type-o`, and with the installers of `v1.1.2`. Done when each one leaves the same files as the repository. The PowerShell command ran only in CI, with its network calls replaced.
- [x] `T06` Add the logo to the README, in versions for light and dark pages, and to the social preview.
- [x] `T07` Publish the release. Done when its archives are called `bloodproof-skills-<tag>`.
