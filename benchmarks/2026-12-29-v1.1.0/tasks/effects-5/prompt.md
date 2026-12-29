# Ask many shops for a price

`shop.blood` defines the service `Shop` and the type `Answer`. Add `collect.blood`, namespace
`quotes`:

```
pub fn collect(shops: [str], at_once: u64, patience: std.time.Duration) -> Vec<Answer>
    needs { Shop, std.tasks.Tasks }
```

- It asks every shop once and returns one answer per shop, in the order of `shops`.
- It asks at most `at_once` shops at the same time, and `at_once` is at least 1. When an answer is in
  and shops are left, the next question goes out at once: a slow shop must not hold up the others.
- `patience` is the time one shop gets, counted from the moment it is asked. When a shop has not
  answered by then, `collect` cancels the question, notes `TooSlow` and goes on. A shop that is
  cancelled stops.
- A shop that raises `Closed` gives the answer `Closed` and does not disturb the others.

Leave `shop.blood` and `package.blood` as they are. `blood check` and `blood test` must succeed.
