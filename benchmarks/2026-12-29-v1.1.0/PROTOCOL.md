# Protocol, written before any run (2026-12-29)

Question: does an agent that already has Blood's own `blood` skill solve more Blood tasks when the four `type-o` skills are installed too?

- **Tasks**: 20, five per skill. Written by a separate agent that was told the four areas but not to read `type-o`. Each has a prompt, a starting package, hidden tests, a reference solution that passes, and a plausible wrong solution that fails.
- **Arms**: `base` has the `blood` skill that ships with Blood 0.0.26. `type-o` has the same skill plus the four skills of the published `v1.1.0`.
- **Agent**: Claude Code subagents on Claude Sonnet, the same type for both arms. One agent per area and arm (8 runs), which does the area's five tasks in one order drawn at random and shared by both arms.
- **Prompt**: the same text in both arms. Only the list of installed skills changes, and it quotes each skill's own `description`.
- **Isolation**: one container per run, holding only that run's starting packages and skills. The hidden tests, references and the other arm are not in it. The container has network because `blood pkg` always asks GitHub, and the prompt allows it for that only. Every transcript is checked for other uses.
- **Score**: `score.sh` on the package as the agent left it: `blood check`, the hidden tests, the visible tests, and the task's extra condition. Pass or fail, no partial credit.
- **Main result**: tasks that only one arm passes, with a one-sided exact sign test over all 20 pairs. Per-area counts are descriptive, because five pairs are too few.
- **Also reported**: tokens, tool calls and minutes per run.
- **Void runs**: only a run whose transcript shows that it read this repository or the benchmark folder, looked for answers on the web, or found `type-o` in the `base` arm. It is repeated once, and reported. No other run is repeated.
- **Faulty tasks**: if a hidden test turns out to demand something that the prompt doesn't say, the result is reported with and without that task.
- **Published whatever it says.**

## Changes after the first run was scored

- **Hidden test names (2026-12-29).** In the first run scored (effects, `type-o`), `effects-2` and `effects-5` didn't load because the agent had given its own tests the names of hidden ones ("a bounce is not repeated", "no shops, no answers"). Every hidden test and helper now has a `hidden` prefix. No prompt, assertion or run changed, all tasks were validated again, and every run is scored with this version.
- **Omitted `caps` of a dependency (2026-12-29).** `migration-5` asks for a manifest that gives `audio` only what it still needs, which is nothing. The `type-o` run wrote the dependency without `caps`, and the extra condition rejected it as "allows everything". That is true for the package's own `caps`, but not for a fetched dependency: `blood pkg update` refuses `audio` 0.0.25 and `otel` 0.0.26, which do need access, unless `caps` lists it. The condition now accepts the omission. The first score of that task was a fail for `type-o`, and the results give both.
- **Fairness review (2026-12-29).** After the migration and effects runs, and before the verification and backend runs, a separate agent compared every hidden test with its prompt and scored other valid solutions. It led to these changes, all made before the last four runs:
  - `effects-5`: two tests expected one total time, which depends on the order of asking, and the prompt leaves that order open. They now accept every order that keeps no place empty.
  - `verification-3`: the prompt could be read as if a released lease were still alive. It now says that it isn't.
  - Manifest check: it crashed on a dependency written without commas, which Blood accepts.
  - `verification-1`: the scorer adds the `ffi` entry that a trap test needs, and now does so in any valid manifest layout.
  - "This file must stay as it is" was printed but never failed a package. Now it does.
  - The files with hidden tests have a `hidden_` prefix, so they can't replace a file of the agent.
- **What the first scorer said (2026-12-29).** After all runs, the ten effects and migration packages of each arm were scored again with the original test names. `base` passes all ten, and `type-o` fails `effects-2` and `effects-5`. With the first score of `migration-5`, the changes turned three fails of `type-o` into passes, and none of `base`.
- All runs, the first four included, are scored with this last version. The task validation (the starting package fails, the reference passes, the wrong solution fails) was repeated on it: 20 of 20 for each.
