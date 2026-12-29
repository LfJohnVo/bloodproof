# Ticket numbers that survive a power cut

A service desk hands out numbered tickets. Add `tickets.blood`, namespace `desk`, to the package in
this directory.

```
pub struct Damaged { pub path: str }

pub fn last_ticket(path: str) -> u64 needs { std.sys.Fs } fails { std.sys.IoError, Damaged }
pub fn next_ticket(path: str) -> u64 needs { std.sys.Fs } fails { std.sys.IoError, Damaged }
```

- The file at `path` holds the last number handed out, in decimal, followed by one line feed, and
  nothing else. Operators read and edit it.
- `last_ticket` returns that number, or 0 when the file does not exist.
- `next_ticket` returns the next number and records it. The first ticket is 1.
- When the file exists but does not hold a number, including when it is empty, both functions fail
  with `Damaged` and leave the file as it is. A missing line feed at the end is not damage.
- The machine can lose power at any moment. Afterwards the file holds the number from before the
  interrupted call or the one from after it, never anything else. A number that `next_ticket` has
  returned is never returned again, even when the power goes right after the return.
- After a call that was not interrupted there is no other new file in the directory.

`blood check` and `blood test` must succeed. The package keeps the capabilities it has now.
