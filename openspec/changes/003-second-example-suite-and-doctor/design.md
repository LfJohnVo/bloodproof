# Design: `003-second-example-suite-and-doctor`

## Decisions

1. **Two complementary packages per skill:** Keep every example package minimal, self-contained, and headless so cold/warm CI remains under 30s while covering distinct idioms per skill.
2. **Unified `scripts/doctor.py`:** Pure Python stdlib wrapper running `validate-openspec.py`, `validate-skills.py --check-tokens --check-structure`, `sig-diff.py --self-test`, `update-compat-matrix.py --check`, and `python -m unittest discover -s tests -v`, reporting pass/fail and elapsed time per check.
3. **End-to-end drift integration test:** Verify inside `tests/test_tooling.py` that a breaking `.sig` diff triggers `impacted_skills` in `sig-diff.py` and switches `badges/blood-compat.json` to `red` when fed into `update-compat-matrix.py`.
