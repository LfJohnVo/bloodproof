# Design: `006-rename-to-bloodproof`

## Decisions

1. **GitHub's redirect carries the old name:** after a rename, GitHub keeps answering at the old address, for web pages, `git`, archives, and raw files. It stops when another repository of the same account takes the name, so the [distribution spec](../../specs/distribution-and-install/spec.md) forbids creating one.
2. **Bloodproof in sentences, `bloodproof` in addresses:** the name is an ordinary word with a capital letter. It takes code formatting only where someone types it.
3. **History isn't edited:** the changelog and finished changes link to addresses that GitHub redirects. The benchmark's scripts and data use `type-o` as the name of a setup, so its README explains the name instead.
4. **The repository is renamed right before the merge:** until both have happened, either the README's commands or the badges point to a name that doesn't exist.
5. **Release Please follows the name:** its pull request lives on a branch named after `package-name`. The rename lands right after `v1.1.2`, while no release pull request is open under the old name.
6. **A patch release:** minor versions are for new skills, and this change adds none. No skill changes its guidance either, so each `metadata.version` stays.
