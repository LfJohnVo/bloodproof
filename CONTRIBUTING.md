# Contributing to `LfJohnVo/bloodproof`

Thank you for contributing to `https://github.com/LfJohnVo/bloodproof`.

## Spec-First Contribution Flow

1. **Open or update an OpenSpec change** under `openspec/changes/<id>-<slug>/` describing the motivation, design, and atomic tasks.
2. **Verify upstream signatures** against the pinned Blood release in `BLOOD_VERSION` using `blood map --sig <symbol>` from inside a package, or `~/.blood/default/share/skill/{std,pkg}.sig`.
3. **Add executable examples first** under `skills/<skill-name>/examples/<case>/` with a `version`, a `toolchain` pin equal to `BLOOD_VERSION`, and explicit, minimal `caps` in `package.blood` and real `test "..."` assertions. List each one in `metadata.examples`, and commit its `package.lock` when it fetches packages. Every ` ```blood ` block in a skill or in the README must be an excerpt of one of these examples; use ` ```text ` for anything else.
4. **Author or update `SKILL.md`** keeping frontmatter `<= 80` tokens, body `<= 1,500` tokens target (`1,800` hard cap, `220` lines), and deep detail inside `references/*.md`.
5. **Raise the skill's `metadata.version`** when its guidance changes. It versions one skill; the repository's release tags version the whole catalog.
6. **Regenerate metadata** with `python3 scripts/update-compat-matrix.py`.
7. **Run local checks** before opening your PR:
   - `python3 scripts/doctor.py` (runs all Python checks below in one command; does **not** run `.blood` examples)
   - `python3 scripts/validate-openspec.py`
   - `python3 scripts/validate-skills.py --check-tokens --check-structure`
   - `python3 scripts/sig-diff.py --self-test`
   - `python3 scripts/update-compat-matrix.py --check`
   - `bash scripts/run-blood-examples.sh` (**required separately** whenever Blood is installed to check, lint, and test every `.blood` package). It needs Clang 16 or newer and the release in `BLOOD_VERSION`: with another release, the pinned examples fail until you add `--update-locks`, which moves their `toolchain` and `package.lock` to the installed release.

## Commit Messages

Use [Conventional Commits](https://www.conventionalcommits.org/):

- `feat(skills): add blood-example skill`
- `fix(blood-backend-api): adapt otel.http span signature for v0.0.27`
- `ci(drift): tighten sig-diff anchor matching`
- `docs(readme): clarify Antigravity workspace install path`

## Releases

Release Please picks the version from the commits on `main`:

- **Patch (`1.1.x`):** any `feat:` or `fix:` commit. Fixes, updates for a new Blood release, and renames all belong here.
- **Minor (`1.x.0`):** only a new skill. Release Please can't tell, so add a footer such as `Release-As: 1.2.0` to the commit that adds it.
- **No release:** `docs:`, `ci:`, `refactor:`, and `chore:` commits, which don't change what the skills teach.
