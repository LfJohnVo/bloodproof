# Premortem: `005-skill-accuracy-and-discoverability`

It is 2027-02-04. The release that contains this change went out 30 days ago, and nobody uses `type-o`. This file lists what went wrong, so that the plan in [`tasks.md`](tasks.md) can prevent it.

- **Launch:** the release that contains this change, no later than 2027-01-05.
- **Fast-follow:** solved within 30 days of the launch, by 2027-02-04.
- **Track:** watched, and solved only if it happens.

## Tigers (Real Risks)

| # | What went wrong | Evidence | Urgency | Answer |
| :--- | :--- | :--- | :--- | :--- |
| 1 | An agent followed a skill and wrote Blood that doesn't compile. The user removed the skills and told others. | `v1.0.1` has four such mistakes; see the [proposal](proposal.md). | Launch-blocking | `T01`–`T06` |
| 2 | The first command a visitor copied failed. | Three installer bugs in `v1.0.1`, and a fourth found by the new Windows CI job. | Launch-blocking | `T11`, `T17` |
| 3 | The change was merged but never released, so pinned installs kept delivering the old skills. | The README pins `v1.0.1`. Workflows on Release Please's pull requests wait for a maintainer's approval. | Launch-blocking | `T16` |
| 4 | Someone found a vulnerability and couldn't report it in private. | `SECURITY.md` points to a GitHub form that is switched off in the repository settings. | Launch-blocking | `T18` |
| 5 | The rewritten drift workflow failed on the first new Blood release, and the pin stayed behind. | It has been rehearsed, with GitHub calls replaced by stubs, but has never run for real. Blood releases almost every day. | Fast-follow | `T08`, `T19` |
| 6 | A bad push to `main` reached every new user at once. | The install commands read `main`, and `main` has no branch rule. | Fast-follow | `T18` |
| 7 | People who search for Blood skills never saw the project. | blood.so had it in its review queue, and skills.sh didn't list it, on 2026-12-29. | Fast-follow | `T14`, `T20` |
| 8 | The skills are correct on the pinned release but wrong for a user on a newer one. | Every skill is verified on one release at a time. | Track | The README says so, and each skill tells the agent to check local signatures. |
| 9 | A hijacked Blood release reported a false pass. | `verify` runs the new compiler and writes the results that `report` publishes. | Track | The compiler can't write to the repository, and a maintainer reviews every drift pull request. |
| 10 | Someone shipped `http` or `sql.pg` to production. | Blood calls its cryptography and TLS unaudited. | Track | Stated in the README's limitations and in `blood-backend-api`. |

## Paper Tigers (Overblown Concerns)

- **"It has no stars."** Neither blood.so nor skills.sh requires them. blood.so looks at the README, the examples, and the manifests; skills.sh counts installs. Buying or trading stars would cost more trust than it brings.
- **"Other projects are called `type-o` too."** Two others in the Blood community use the name, for an AI SDK and a static site generator. The install command uses the owner's name, and the README's title says what this one does.
- **"The skills have no room left."** They are close to the 1,500-token target, but details belong in `references/`, which agents load only when they need them. The hard limit of 1,800 tokens stops slow growth.

## Elephants (Unspoken Worries)

- **Nobody has measured whether the skills help.** CI proves that the examples compile, not that an agent does better with the skills than with the skill that Blood itself ships. *Investigate:* `T21` compares both on the same tasks.
- **One person maintains a project that chases a daily release.** A holiday is enough to fall behind. *Investigate:* `T22` counts how many days the pin lagged. If it was more than seven days twice, verify one release a week or invite a second maintainer.
- **Blood may cover these topics itself or change direction.** It is pre-alpha, and its own skill grows with it. *Investigate:* at each minor release of `type-o`, compare the skills with Blood's own, and retire whatever it already covers.
- **Demand is unknown.** The project was built before anyone asked for it. *Investigate:* `T22` counts installs, clones, and issues opened by people outside the project.

## Action Plans for Launch-Blocking Tigers

| Risk | Mitigation | Owner | Due |
| :--- | :--- | :--- | :--- |
| 1. Wrong Blood in the skills | Correct the four mistakes, compile every snippet, and make the validator reject symbols that don't exist and claims known to be wrong. | John Vo | Before the merge |
| 2. Broken install commands | Fix both installers, run the README's commands as tests on Linux and Windows, and repeat them by hand from the published release. | John Vo | Before the merge; by hand on release day |
| 3. The change isn't released | Merge the release pull request on the same day. A unit test fails if the README and the release disagree. | John Vo | 2027-01-05 |
| 4. No private way to report a vulnerability | Turn on private vulnerability reporting in the repository settings. | John Vo | 2027-01-05 |
