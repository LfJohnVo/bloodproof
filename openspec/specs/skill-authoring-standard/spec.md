# Skill Authoring Standard Specification

## Purpose

Define the mandatory metadata schema, directory layout, progressive-disclosure token budgets, and signature-grounding rules for every Agent Skill published in `https://github.com/LfJohnVo/bloodproof`.

## Requirements

### Requirement: Open Agent Skills Frontmatter Schema

Every `skills/<skill-name>/SKILL.md` MUST begin with valid YAML frontmatter compliant with the open Agent Skills specification.

- `name` MUST be lowercase kebab-case matching `^[a-z0-9]+(-[a-z0-9]+)*$`, at most 64 characters, and identical to its parent directory name.
- `description` MUST clearly describe what the skill does and when an agent should activate it, within 320 characters and 80 tokens.
- `license` MUST be `MIT`.
- `compatibility` MUST be present and at most 500 characters.
- `allowed-tools` MUST be declared as a space-separated string.
- `metadata` MUST define `author: LfJohnVo`, `repository: https://github.com/LfJohnVo/bloodproof`, `version`, `verified-blood-version`, `token-budget`, `sig-anchors`, and `examples`.

#### Scenario: Valid skill frontmatter passes validation

- **WHEN** `scripts/validate-skills.py` scans a skill directory whose `SKILL.md` contains all required fields with `name` matching the directory name and `repository` set to `https://github.com/LfJohnVo/bloodproof`
- **THEN** schema validation SHALL succeed with exit code `0`.

#### Scenario: Mismatched name or invalid metadata fails CI

- **WHEN** a `SKILL.md` omits `metadata.sig-anchors`, exceeds 320 characters in `description`, or sets `name` different from its parent folder
- **THEN** `scripts/validate-skills.py` MUST fail with a non-zero exit code and report the exact offending field.

### Requirement: Strict Token Budget and Progressive Disclosure

Every skill MUST protect agent context windows using progressive disclosure across `SKILL.md` and `references/*.md`.

- Core `SKILL.md` SHOULD stay at or below 1,500 tokens.
- Core `SKILL.md` MUST NOT exceed 1,800 tokens or 220 lines.
- Each file under `references/*.md` MUST NOT exceed 2,500 tokens.
- Every `SKILL.md` MUST include the 6 canonical sections: `When to Use & Prerequisite`, `Core Rules`, `Canonical Pattern`, `Agent Guardrails (Anti-Shortcuts)`, `Verification Loop`, and `Progressive Disclosure Index`.

#### Scenario: Overweight SKILL.md triggers hard failure

- **WHEN** a `SKILL.md` exceeds 1,800 estimated tokens or 220 lines
- **THEN** `scripts/validate-skills.py --check-tokens` MUST fail and instruct the author to move detailed guidance into `references/`.

#### Scenario: Internal reference link integrity is enforced

- **WHEN** a `SKILL.md` or `references/*.md` links to a relative file path that does not exist inside the skill directory
- **THEN** `scripts/validate-skills.py --check-structure` MUST fail with a broken-link error.

### Requirement: Anti-Hallucination Signature Anchoring

Every standard-library or first-party package symbol taught by a skill MUST be declared in `metadata.sig-anchors` and grounded against `share/skill/std.sig` and `share/skill/pkg.sig` from `anomalyco/blood`.

- A symbol cited in `SKILL.md` or `references/*.md`, such as `http.serve`, is taught. An anchor covers itself and its members: `std.sys.Fs` covers `std.sys.Fs.read_text`. It does not cover the definition that owns it: `std.sys.Env.Test` says nothing about `std.sys.Env`.
- `SKILL.md` MUST instruct agents to verify local signatures using `blood map --sig` or `~/.blood/default/share/skill/{std,pkg}.sig` before writing new code.
- `SKILL.md` MUST NOT duplicate general Blood syntax covered by `anomalyco/blood`'s official `skills/blood/SKILL.md`.

#### Scenario: Unknown signature anchor is rejected

- **WHEN** `scripts/validate-skills.py --sig-dir <path>` runs against `std.sig` and `pkg.sig` and finds an anchor or a cited symbol absent from both files
- **THEN** validation MUST fail and report the missing symbol and affected skill.

#### Scenario: Cited symbol without an anchor is rejected

- **WHEN** a skill cites a symbol that none of its `metadata.sig-anchors` covers
- **THEN** `scripts/validate-skills.py --check-structure` MUST fail and name the symbol and the file.

### Requirement: Compiled Snippets Only

Blood code shown to an agent MUST be code that CI compiles.

- Every `blood` code block in a `SKILL.md` or `references/*.md`, whatever fence it uses, MUST be an excerpt of one `.blood` file in one of that skill's `metadata.examples`. Blocks in `README.md` MUST be an excerpt of any published example. The fence MUST start on a line of its own, outside quotes and list markers, where the validator can read it.
- A block MAY change indentation and MAY skip code at a blank line. It MUST keep the line breaks, the text, and the order of its source. Syntax that no example can hold, such as a `Migration` file, MUST use a ` ```text ` block.
- Skills MUST NOT repeat a claim listed in `KNOWN_WRONG` in `scripts/validate-skills.py`, such as the `verify "..."` item, which Blood does not have.

#### Scenario: Snippet that no example contains is rejected

- **WHEN** a `SKILL.md`, a reference, or `README.md` shows a `blood` code block that differs from every example `.blood` file it may quote
- **THEN** `scripts/validate-skills.py --check-structure` MUST fail and print the snippet.

#### Scenario: Refuted claim is rejected

- **WHEN** a skill tells agents to read signatures from `~/.blood/share/skill`, a path official installs do not create
- **THEN** `scripts/validate-skills.py --check-structure` MUST fail and state the correct path.
