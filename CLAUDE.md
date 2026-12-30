# Claude Code Instructions — `LfJohnVo/bloodproof`

See [AGENTS.md](AGENTS.md) for the authoritative rules governing this repository.

## Quick Checklist

- Read `openspec/project.md` and `openspec/specs/*/spec.md` before modifying repository contracts.
- Run `python3 scripts/validate-openspec.py`, `python3 scripts/validate-skills.py --check-tokens --check-structure`, and `python3 scripts/update-compat-matrix.py --check` before finishing changes (use `python` on Windows).
- When running on a machine with Blood installed, run `bash scripts/run-blood-examples.sh` and `python3 scripts/validate-skills.py --sig-dir "$HOME/.blood/default/share/skill"`.
- Never alter `BLOOD_VERSION` without passing signature anchor checks, `blood check`, and `blood test` across every skill.
