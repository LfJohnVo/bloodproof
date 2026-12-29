# Money rules that cannot be broken

Add `money.blood`, namespace `till`, to the package in this directory. Amounts are in cents.

```
/// A discount, 0 to 100.
pub type Percent = u64 ...
/// Between 1 and 12 payments.
pub type Parts = u64 ...

pub fn parse_percent(text: str) -> Option<Percent>
pub fn discounted(cents: u64, off: Percent) -> u64
pub fn split(total: u64, parts: Parts) -> Vec<u64>
pub fn change(due: u64, paid: u64) -> u64
```

- `Percent` and `Parts` cannot hold a value outside their range. `Percent.check(n)` and
  `Parts.check(n)` return `.None` for one that is.
- `parse_percent` reads `15%` or `15`, with spaces around it allowed. Anything else, a number over
  100 included, gives `.None`.
- `discounted` takes `off` percent off and rounds the result down to a whole cent. It is right for
  every `u64` amount.
- `split` divides `total` into `parts` payments. They add up to `total`, they differ by one cent at
  most, and the larger ones come first.
- `change` returns `paid - due`. Calling it with `paid` below `due` is a mistake in the caller: the
  function states this as a precondition, and such a call stops with a broken precondition
  (`requires`), not with an arithmetic error.

`blood check` and `blood test` must succeed. The package keeps the capabilities it has now.
