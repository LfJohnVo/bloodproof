# Sending an order twice must not cook it twice

Phones with a bad connection send the same order again when they hear nothing. Each request has a key
that the phone chose, and a repeated request has the same key. `kitchen.blood`, namespace `orders`, has
the types and the services. Add `desk.blood` with the public layer `Desk.Once`, which provides `Desk`
and needs only `Kitchen` and `std.sys.Clock`. It keeps what it knows in memory.

`Desk.request(key, order)` works like this:

- A new key: the order goes to `Kitchen.place`. The reply is `Placed` or `SoldOut`, with `again: false`.
- A key that has such a result: the reply is that result with `again: true`, and the kitchen is not
  called. This lasts 24 hours from the moment the kitchen gave the result. After that the key is new.
- A key whose order is still in the kitchen: the reply is `Running`, at once. The kitchen is not called a
  second time.
- In both of these cases, when the order is not equal to the one that came first with this key, the
  reply is `KeyInUse`. The kitchen is not called, and nothing changes for the first order.
- When the kitchen fails with `NoAnswer`, the reply is `NoAnswer`, and the key is new again.

Many requests come in at the same time, and the kitchen can take seconds for each of them. A request
never waits for the order of another one.

Leave `kitchen.blood` as it is. `blood check` and `blood test` must succeed. The package keeps the
capabilities it has now.
