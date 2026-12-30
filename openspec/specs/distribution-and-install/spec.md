# Distribution and Install Specification

## Purpose

Ensure effortless, reproducible single-command installation of `LfJohnVo/bloodproof` skills across Antigravity, Claude Code, OpenCode, Cursor, and Codex with verified catalog metadata.

## Requirements

### Requirement: Open Registry Compatibility

The repository layout MUST expose every skill directly under `skills/<skill-name>/SKILL.md` so standard package managers work with zero configuration.

- `npx skills add LfJohnVo/bloodproof` and `npx skills add LfJohnVo/bloodproof --skill <name>` MUST discover all published skills.
- All documented URLs and install commands MUST resolve directly to `https://github.com/LfJohnVo/bloodproof`.

#### Scenario: Direct skills CLI installation path is valid

- **WHEN** a user runs `npx skills add LfJohnVo/bloodproof --skill blood-effects-architecture`
- **THEN** the skill folder contains `SKILL.md`, `references/`, and `examples/` directly at `skills/blood-effects-architecture/`.

### Requirement: skills.sh Page

`skills.sh.json` at the repository root groups the skills on the project's page at skills.sh. It MUST list every folder of `skills/` exactly once.

#### Scenario: New skill without a group

- **WHEN** a skill is added or renamed and `skills.sh.json` is not updated
- **THEN** the unit tests MUST fail.

### Requirement: Former Name Keeps Working

The repository was called `LfJohnVo/type-o` up to `v1.1.2`. Skills installed under that name, and the installers of those releases, depend on GitHub redirecting it.

- A repository or fork named `type-o` MUST NOT be created under the `LfJohnVo` account, because that ends the redirect.
- Skill names MUST NOT change when the project's name does.

#### Scenario: Old install command

- **WHEN** a user runs `npx skills add LfJohnVo/type-o`, or an installer from `v1.1.2` or earlier
- **THEN** GitHub redirects the download, and the skills are installed.

### Requirement: Zero-Dependency Multi-Agent Installers

The repository MUST provide both `scripts/install.sh` (POSIX) and `scripts/install.ps1` (Windows PowerShell) supporting selection by client, skill, version tag, and destination directory.

- Supported `--client` / `-Client` values MUST include `antigravity`, `claude`, `opencode`, `cursor`, `codex`, and `all`.
- Both installers MUST support a local copy mode (`--local` / `-Local`) for offline testing and air-gapped environments.
- Each client's destination MUST be the project folder that client's official documentation names. The table in `README.md` lists them, and `tests/test_tooling.py` checks both installers against it.
- `install.ps1` MUST retry a rename or delete that Windows refuses while another process still reads the copied files.

#### Scenario: Multi-client installation copies complete skill bundles

- **WHEN** a user runs `scripts/install.ps1 -Local -Client all -Target <dir>` or `scripts/install.sh --local --client all --target <dir>`
- **THEN** all 4 skills are installed intact into each agent's canonical skill directory under `<dir>`.

### Requirement: Tested Install Commands

`tests/test_tooling.py` MUST run every `curl` and PowerShell command of `README.md` that installs the skills, as written, replacing only the network calls.

- The PowerShell command MUST work under the `Restricted` execution policy, the default on Windows desktops. CI MUST run that test on Windows.
- Documented commands that pin a version, and `CITATION.cff`, MUST name the latest release. Release Please updates both in its release pull request.

#### Scenario: Documented command stops working

- **WHEN** a change makes a documented command fail, install an incomplete skill, or write outside the client's folder
- **THEN** the unit tests MUST fail in the pull request that introduces it.

#### Scenario: Documented version goes stale

- **WHEN** `README.md` or `CITATION.cff` names a version other than the one in `.release-please-manifest.json`
- **THEN** the unit tests MUST fail.

### Requirement: Verifiable Catalog Manifest

`skills-manifest.json` MUST be generated deterministically by `scripts/update-compat-matrix.py` and include:

- `repository` (`LfJohnVo/bloodproof`), `catalog_url` (`https://github.com/LfJohnVo/bloodproof`), `verified_blood_version`, and `generated_at_utc`.
- For each skill: `name`, `version`, `description`, `path`, `url`, `tokens`, `sha256`, `sig_anchors`, and `examples`.

#### Scenario: Manifest consistency check detects stale metadata

- **WHEN** a `SKILL.md` is modified without regenerating `skills-manifest.json`, `compatibility.json`, `badges/blood-compat.json`, and `README.md`
- **THEN** `scripts/update-compat-matrix.py --check` MUST fail with exit code `1`.

#### Scenario: Running an example leaves the manifest current

- **WHEN** an example writes files that `.gitignore` leaves out, such as its database or its built program
- **THEN** the skill's `sha256` MUST stay the same and `scripts/update-compat-matrix.py --check` MUST pass.
