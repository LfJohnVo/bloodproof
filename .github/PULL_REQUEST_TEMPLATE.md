## Summary

<!-- Describe what this PR changes and link the relevant OpenSpec change or issue. -->

## Type of Change

- [ ] OpenSpec spec or change update (`openspec/`)
- [ ] Skill addition or update (`skills/`)
- [ ] Blood version compatibility / drift fix (`BLOOD_VERSION`)
- [ ] Tooling / scripts (`scripts/`)
- [ ] CI/CD or release workflow (`.github/workflows/`)
- [ ] Documentation (`README.md`, `CONTRIBUTING.md`, etc.)

## Pre-Merge Checklist

- [ ] Relevant `openspec/` specs or change tasks are updated.
- [ ] `python3 scripts/validate-openspec.py` passes (zero placeholders, workflow SHA pinning & minimal permissions).
- [ ] `python3 scripts/validate-skills.py --check-tokens --check-structure` passes (`SKILL.md <= 1,800` tokens / `220` lines).
- [ ] All `metadata.sig-anchors` match `share/skill/std.sig` or `share/skill/pkg.sig`.
- [ ] All example packages pass `blood check` and `blood test` without weakened invariants.
- [ ] `python3 scripts/update-compat-matrix.py --check` passes.
- [ ] Commit messages follow Conventional Commits.
