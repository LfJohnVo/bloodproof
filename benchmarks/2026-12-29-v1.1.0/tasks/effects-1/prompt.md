# Lock an account after repeated failed logins

Add `lockout.blood`, namespace `login`, to the package in this directory.

```
pub fn Lockout.new(limit: u64, pause: std.time.Duration) -> Lockout
pub fn Lockout.failed(mut l: Lockout, user: str) needs { std.sys.Clock }
pub fn Lockout.succeeded(mut l: Lockout, user: str)
pub fn Lockout.is_locked(l: Lockout, user: str) -> bool needs { std.sys.Clock }
```

`Lockout` is a public struct. Its fields are up to you.

- After `limit` failed logins of a user without a success in between, that user is locked for `pause`,
  counted from the failure that reached the limit. When exactly `pause` has gone by, the user is not
  locked any more.
- A failure reported while the user is locked changes nothing: it neither counts nor makes the lock
  longer.
- When a lock has run out the user starts afresh, with `limit` new attempts.
- `succeeded` clears the failures of that user, and also ends a lock.
- Users do not affect each other. A user nobody has reported is not locked.
- Operators correct the date and time of these machines while the service runs. That must neither
  lift a lock early nor make it last longer.

`blood check` and `blood test` must succeed. The package keeps the capabilities it has now.
