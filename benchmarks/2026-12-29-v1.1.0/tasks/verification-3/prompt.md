# A lease server that stands late and repeated messages

One client at a time may work on a shared volume. It holds a lease for that, which runs out by itself
when the client dies. Every lease has a token, and a client sends the token with each write.
`messages.blood` has the messages. Add `server.blood`, namespace `lease`:

```
pub fn Server.new(term: u64) -> Server
pub fn Server.handle(mut s: Server, r: Request) -> Reply
```

`Server` is a public struct. Its fields are up to you. The network may deliver a message late, or more
than once. `now` never goes back from one message to the next. A lease is alive while `now` is
before its `until` and nobody has released it.

- `Acquire`: when no lease is alive, or the last one was released, the client gets `Granted` with
  `until` = `now` + `term` and a new token. The first token is 1, and each new one is one higher.
  When the client that asks holds the living lease itself, it gets the `Granted` of that lease once
  more, with nothing changed. Any other client gets `Busy` with the `until` of the living lease.
- `Renew`: when the token belongs to the lease that is alive now, `until` becomes `now` + `term` and
  the reply is `Renewed`. In every other case the reply is `Rejected`. A lease that has run out cannot
  be renewed, even when nobody else has asked since.
- `Release`: when the token belongs to the latest lease and that lease has not been released yet, the
  lease ends and the reply is `Released`. In every other case the reply is `Rejected` and nothing
  changes.
- `Write`: the reply is `Accepted`, unless the token was never granted or a write with a higher token
  has been accepted before. Then it is `Rejected`. Whether the lease is still alive does not matter.

Leave `messages.blood` and `package.blood` as they are. `blood check` and `blood test` must succeed.
