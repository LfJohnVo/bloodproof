# Make `tidy` testable

`main.blood` deletes old database dumps. Everything happens inside `main`, on the real machine, so
nobody dares to touch it. Split it so that each part can run without the machine. Add `prune.blood`,
namespace `tidy`:

```
pub struct Settings { pub dir: str, pub keep_days: u64 }
pub struct BadSetting { pub name: str }

@derive(Eq, Show)
pub struct Pruned { pub deleted: Vec<str>, pub stuck: Vec<str> }

pub fn settings() -> Settings fails { BadSetting }
pub fn prune(s: Settings) -> Pruned fails { std.sys.IoError }
pub fn report(p: Pruned) fails { std.sys.IoError }
```

- The `needs` of each function is not written above. Each function asks only for what its own job
  takes: `settings` reads the environment, `prune` looks at the date and the files, `report` prints.
- `settings` follows the same rules as today. `BadSetting.name` is the name of the variable that is
  missing or wrong.
- `prune` deletes the same dumps as today. `deleted` has the file names it deleted and `stuck` those
  it could not delete, each sorted by name. A dump that cannot be deleted does not stop the others.
  When the directory cannot be read, `prune` fails with that error.
- `report` writes `deleted <name>` for each deleted dump to standard output, and
  `cannot delete <name>` for each stuck one to standard error, one per line.
- `main` uses these three functions and prints what it prints today, including its messages for a bad
  setting and for a directory it cannot read.
- `package.blood` says nothing about capabilities, which means the program may do anything. Make it
  declare exactly the ones the program uses.

`blood check` and `blood test` must succeed.
