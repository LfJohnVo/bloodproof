# Contributing to `LfJohnVo/type-o`

Thank you for contributing to `https://github.com/LfJohnVo/type-o`.

## Spec-First Contribution Flow

1. **Open or update an OpenSpec change** under `openspec/changes/<id>-<slug>/` describing the motivation, design, and atomic tasks.
2. **Verify upstream signatures** against the pinned Blood release in `BLOOD_VERSION` using `blood map --sig <symbol>` or `~/.blood/share/skill/{std,pkg}.sig`.
3. **Add executable examples first** under `skills/<skill-name>/examples/<case>/` with minimal `caps` in `package.blood` and real `test "..."` / `verify "..."` assertions.
4. **Author or update `SKILL.md`** keeping frontmatter `<= 80` tokens, body `<= 1,500` tokens target (`1,800` hard cap, `220` lines), and deep detail inside `references/*.md`.
5. **Regenerate metadata** with `python3 scripts/update-compat-matrix.py`.
6. **Run local checks** before opening your PR:
   - `python3 scripts/doctor.py` (runs all Python checks below in one command; does **not** run `.blood` examples)
   - `python3 scripts/validate-openspec.py`
   - `python3 scripts/validate-skills.py --check-tokens --check-structure`
   - `python3 scripts/sig-diff.py --self-test`
   - `python3 scripts/update-compat-matrix.py --check`
   - `bash scripts/run-blood-examples.sh` (**required separately** whenever Blood is installed to check, lint, and test every `.blood` package)

## Commit Messages

Use [Conventional Commits](https://www.conventionalcommits.org/):

- `feat(skills): add blood-example skill`
- `fix(blood-backend-api): adapt otel.http span signature for v0.0.27`
- `ci(drift): tighten sig-diff anchor matching`
- `docs(readme): clarify Antigravity workspace install path`
