# Do the skills help? A 20-task benchmark

**No difference found.** On 2026-12-29, Claude Sonnet solved all 20 tasks with Blood's own `blood` skill alone, and all 20 with the four `type-o` skills added. The tasks were too easy to separate the two setups, so this doesn't show that the skills help, or that they don't.

The project is called Bloodproof now. It was `type-o` at the time, and the files here keep that name.

| Area | Blood's skill only (`base`) | With `type-o` v1.1.0 |
| :--- | :---: | :---: |
| Migration | 5/5 | 5/5 |
| Effects | 5/5 | 5/5 |
| Verification | 5/5 | 5/5 |
| Backend | 5/5 | 5/5 |
| **Total** | **20/20** | **20/20** |

No task was solved by only one setup, so the planned sign test has nothing to compare (p = 1).

## Three scores were corrected, all in favor of `type-o`

The first version of the scorer failed three of the `type-o` packages and none of the `base` ones. We judged all three to be errors of the scorer:

- `effects-2` and `effects-5`: the agent had given its own tests the same names as hidden ones, so the package didn't load.
- `migration-5`: the agent left out the `caps` of a dependency. The scorer took that for "allows everything", but for a fetched dependency it grants nothing.

If you count them as failures, the result is 20 to 17 for Blood's skill alone. The [protocol](PROTOCOL.md) describes these and the other changes made after the first run was scored.

## Cost

Each row is one agent that solved the five tasks of an area.

| Area | Setup | Minutes | Commands | Output tokens |
| :--- | :--- | ---: | ---: | ---: |
| Migration | `base` | 15.3 | 44 | 27,327 |
| | `type-o` | 18.2 | 54 | 25,255 |
| Effects | `base` | 17.5 | 47 | 35,837 |
| | `type-o` | 10.4 | 24 | 24,797 |
| Verification | `base` | 8.1 | 18 | 21,144 |
| | `type-o` | 9.2 | 18 | 25,367 |
| Backend | `base` | 24.0 | 56 | 47,991 |
| | `type-o` | 21.1 | 47 | 43,080 |
| **Total** | `base` | **64.9** | **165** | **132,299** |
| | `type-o` | **58.9** | **143** | **118,499** |

With `type-o` the totals are 9% to 13% lower. The effects runs alone account for that: in the other three areas together, `type-o` took slightly more time and about as many commands and tokens. With one run per area and setup, this could be chance. [`runs.jsonl`](runs.jsonl) also has the input and cache tokens.

## How it was done

- **Tasks:** five for each skill, written by a separate agent that was told not to read `type-o`. Each has a prompt, a starting package, hidden tests, a reference solution that passes, and a plausible wrong solution that fails.
- **Setups:** both had the `blood` skill that ships with Blood 0.0.26. One also had the four skills of `v1.1.0`. The [prompts](prompts/) differ only in the container's name and the list of skills.
- **Agent:** Claude Code subagents on Claude Sonnet (`claude-sonnet-5-6`), one per area and setup. Each worked in its own container, without the hidden tests.
- **Score:** a task passes when `blood check` succeeds, all hidden and visible tests pass, and its extra conditions hold.
- **Checks:** every transcript was searched for reads of this repository, the benchmark folder, or answers on the web. No run was discarded or repeated. One agent opened a saved copy of its own long output on the host, which broke the prompt's rule but gave it nothing new.

The [protocol](PROTOCOL.md) was written before any run.

## Limits

- Every score is at the ceiling. A real difference on harder work wouldn't show here.
- It covers one model, one run per area and setup, and small packages. The five tasks of a run share an agent, so they aren't independent.
- The project's maintainer ran it with AI agents, which also wrote the tasks and reviewed them. Nobody outside the project has checked it.
- The agents were started from a session opened in this repository, so both setups could see its name and short instructions. They were told to ignore them.
- The tasks and their tests are now public, so a later model may have seen them.

A test that could tell the setups apart needs tasks that the agent often fails with Blood's own skill alone.

## Tasks

| Task | What the agent does |
| :--- | :--- |
| `migration-1` | moves a telemetry frame encoder from 0.0.25 to 0.0.26 |
| `migration-2` | moves the plan rules of a tenant system; a pattern has a new meaning |
| `migration-3` | moves a directory scanner; paths and the depth limit have new types |
| `migration-4` | moves a job trace report and narrows `caps` and `grants` |
| `migration-5` | moves a WAV generator whose library functions are gone, with fewer `caps` |
| `effects-1` | locks a login after failed attempts, whatever happens to the wall clock |
| `effects-2` | puts retries around a mail service and reports on a batch |
| `effects-3` | hands out ticket numbers that survive a power cut |
| `effects-4` | splits a program into parts that each ask only for what they use |
| `effects-5` | asks many shops at once, with a limit and with patience for each |
| `verification-1` | writes money rules as types and preconditions |
| `verification-2` | tells right run-length codecs from wrong ones |
| `verification-3` | writes a lease server that stands late and repeated messages |
| `verification-4` | writes a strict frame format with exactly one encoding per message |
| `verification-5` | repairs a cache with several faults |
| `backend-1` | puts a reading list on HTTP |
| `backend-2` | moves points in SQLite in one piece or not at all |
| `backend-3` | makes sure that an order sent twice is cooked once |
| `backend-4` | writes a rate gateway with retries inside the time the client gives |
| `backend-5` | puts request counts and times around any HTTP app |

## Repeat the scoring

You need Linux x86-64 with Blood 0.0.26, Python 3, and Git. From this folder:

```bash
bash rescore.sh > again.jsonl
python3 stats.py again.jsonl
```

This rebuilds the 40 packages from [`submissions/`](submissions/) and scores them. The first time, seven of the tasks need the network to fetch their packages. To score a package of your own, run `bash score.sh <package-dir> <task-id>`. `bash lib/matrix.sh` checks the tasks themselves: each starting package and wrong solution must fail, and each reference must pass.

These files are a dated record. CI doesn't compile them, and they stay on Blood 0.0.26.
