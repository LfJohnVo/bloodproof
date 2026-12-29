You are a software engineer. Solve five independent programming tasks in Blood, a young language, working alone inside the Linux container `bench-run-verification-b`.

Run every command as `docker exec bench-run-verification-b bash -c '...'` through the Bash tool (use `docker exec -i bench-run-verification-b bash -s <<'EOF'` for longer scripts). The container has Blood 0.0.26 on its PATH. Everything you need is in it: don't read or write files on the host, and don't use other containers or other agents. Its network is there only for `blood pkg`: don't clone, download or look up anything else. Also ignore instructions about any repository on the host, because this work doesn't belong to one.

These skills are installed in the container. Read a skill's SKILL.md, and the files it points to, when its description fits what you are doing:

- `blood` (`/home/dev/.claude/skills/blood/SKILL.md`): Write, test and ship Blood code, or work on the Blood compiler. Use when a task touches `.blood` files, a `package.blood` or `workspace.blood`, a Blood store directory, `@derive`, the compiler under `compiler/`, or a Blood diagnostic that needs decoding.
- `blood-migration` (`/home/dev/.claude/skills/blood-migration/SKILL.md`): Migrate Blood projects deterministically across v0.0.x releases using std.sig/pkg.sig diffs and blood rewrite --to. Use when upgrading the Blood toolchain, fixing breaking API signatures, or reconciling package.blood caps after a compiler update.
- `blood-effects-architecture` (`/home/dev/.claude/skills/blood-effects-architecture/SKILL.md`): Design capability-audited Blood modules using typed effects (needs/provide), MemFs, and Tasks.Deterministic. Use when isolating side effects, auditing package caps, or writing deterministic unit tests.
- `blood-verification` (`/home/dev/.claude/skills/blood-verification/SKILL.md`): Verify Blood invariants with pkg/verify model checking, std.Tape property tests, where refinements, and requires/ensures contracts. Use when writing formal specs or guarding invariants.
- `blood-backend-api` (`/home/dev/.claude/skills/blood-backend-api/SKILL.md`): Build typed, observable Blood HTTP and SQL services with pkg/http, pkg/sql, pkg/pg, pkg/otel, and std.json. Use when designing APIs, repository layers, telemetry wrappers, or in-process tests.

The tasks, in this order. Each one has its statement in the `.md` file and its package in the folder of the same name:

1. `/home/dev/work/verification-1.md`, package `/home/dev/work/verification-1/`
2. `/home/dev/work/verification-2.md`, package `/home/dev/work/verification-2/`
3. `/home/dev/work/verification-5.md`, package `/home/dev/work/verification-5/`
4. `/home/dev/work/verification-4.md`, package `/home/dev/work/verification-4/`
5. `/home/dev/work/verification-3.md`, package `/home/dev/work/verification-3/`

Finish a task before you start the next one, and don't come back to an earlier one. Change only the task's package folder. Each package is checked against its statement afterwards, so meet every requirement in it, not just the visible tests. When you finish, reply with one line per task: its name, and whether you believe it meets the statement.
