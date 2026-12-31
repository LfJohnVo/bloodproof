# Protocol, written before any run (2026-12-30)

Question: does an agent that only has Blood's own `blood` skill fail at writing MCP servers? If it does, a fifth Bloodproof skill could help. If it doesn't, we won't write one.

- **Blood version**: 0.0.28. The MCP tasks that fail are repeated on 0.0.27.
- **Tasks**: six. Five are about MCP servers and one, the control, is about SQLite, which Blood already explains well. They are written by agents that are told not to read Bloodproof's skills. Each task has a statement, a starting package, hidden checks, two different valid solutions that pass, and a credible wrong solution that fails.
- **Review**: before the first run, an agent that didn't write the tasks compares every statement with its hidden checks. What a statement doesn't clearly ask for is corrected.
- **Agent**: Claude Code subagents on Claude Sonnet (`claude-sonnet-5-6`), the model of the [previous benchmark](../2026-12-29-v1.1.0/). Every attempt gets a new agent.
- **Setup**: one container per attempt, with Blood, its own `blood` skill, the statement and the starting package. The hidden checks, the solutions and this repository are not in it. The container has network because `blood pkg` downloads packages from GitHub, and the prompt allows it for that only. Every transcript is checked for other uses.
- **Pilot**: one attempt per task, which doesn't count. If all six pass, the tasks are made harder once, with requirements of the MCP specification and not with mistakes that the agents made. Faults that the pilot shows in a statement or in the scorer are corrected too. Every changed task goes through the review again before the attempts that count, and the changes are listed below.
- **Attempts**: three per task on 0.0.28, 18 in total. Then three on 0.0.27 for each MCP task that failed.
- **Score**: an attempt passes when the package, as the agent left it, compiles, passes its own tests and passes every hidden check. There is no partial credit. The result of each check is published too.
- **A task fails** when at least two of its three attempts fail.

## What decides

- **Threshold**: at least two of the five MCP tasks fail on both versions. Then we write the skill, and it covers only what failed.
- **Below the threshold** there is no MCP skill. The same measurement is repeated once with tasks about interfaces (`ui`, `tui`) and the same rule. If those don't reach it either, there is no new skill.
- **Control**: if the SQLite task fails, we look for a fault in its statement, its checks or the container before we decide anything. If there is one, we correct it and score or repeat the attempts it touched. If there is none, the agent also fails where Blood explains things well, so failing at MCP says nothing about missing guidance: the result is inconclusive and no skill is written.
- **With the skill**: if we write it, we repeat the same tasks with the same statements, model and number of attempts, and the skill added. It is published only if every task that failed now passes at least two of its three attempts, and no other task fails.

## What doesn't count

- **A compiler defect.** A small program must show it. The attempt is repeated once.
- **A check that demands something the statement doesn't clearly say.** The check is removed or corrected, and all attempts are scored again.
- **A void attempt**: one whose transcript shows that the agent read this repository or the benchmark folder, or looked for answers on the web. It is repeated once.

All three are reported, with the result before and after. If a repeated attempt doesn't count either, it stays without a result, which is neither a pass nor a failure. No other attempt is repeated. An agent that stops early is scored as it stands, and so is one that hasn't finished after 60 minutes.

**The result is published whatever it says.**

## Changes after this protocol was published

None yet.
