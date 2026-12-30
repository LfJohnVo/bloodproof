# Proposal: `006-rename-to-bloodproof`

## Motivation

- `type-o` doesn't say what the project does, and two other projects in the Blood community already use the name, for an AI SDK and a static site generator.
- Bloodproof says it twice. The skills are made to hold when Blood changes, as in *waterproof*, and CI holds the proof: it compiles and tests every example.
- Few people depend on the old name yet, so changing it is cheap now and gets more expensive with every install.

On 2026-12-29 no repository on GitHub, no package on npm, crates.io, or PyPI, and no listing on skills.sh or [blood.so](https://blood.so) was called `bloodproof`.

## Scope

- Write Bloodproof in sentences and `LfJohnVo/bloodproof` in addresses, in every tracked file except the history listed below.
- Name the release archives `bloodproof-skills-<tag>`.
- Rename the repository on GitHub, and keep the old address working.
- Give the project a logo, and use it in the README and the social preview.

## Non-Goals

- Renaming the skills. They keep their `blood-*` names, so installed copies and prompts that name them still work.
- Rewriting history. The changelog, finished changes, and published benchmark keep the name they were written with.
- Changing what the skills teach.

## Success Metrics

- Outside history, `type-o` appears only where the old name is explained.
- `npx skills add LfJohnVo/type-o` and the installers of `v1.1.1` still install the four skills.
